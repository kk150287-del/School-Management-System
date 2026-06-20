from datetime import date as date_type, time as time_type
import calendar
import re

from django.shortcuts import get_object_or_404, redirect, render
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone

from .models import Attendance, Exam, Homework, Marks, SchoolClass, Student, Subject


def _validate_phone(value):
    value = (value or "").strip()
    if not value:
        return True, None
    if not value.isdigit():
        return False, "Invalid - only numbers"
    if len(value) < 10:
        return False, "Enter at least 10 digits"
    if len(value) > 10:
        return False, "Enter maximum 10 digits"
    return True, None


def _class_sort_key(name):
    value = (name or "").strip().lower()
    explicit_order = {
        "nursery": 0,
        "lkg": 1,
        "ukg": 2,
        "kg": 3,
    }
    if value in explicit_order:
        return (explicit_order[value], 0, value)

    digit_match = re.search(r"\d+", value)
    if digit_match:
        return (10, int(digit_match.group()), value)

    if "nursery" in value:
        return (0, 0, value)
    if "lkg" in value:
        return (1, 0, value)
    if "ukg" in value or "ukj" in value:
        return (2, 0, value)

    return (99, 0, value)


def _sorted_classes_qs():
    classes = list(SchoolClass.objects.all())
    classes.sort(key=lambda c: _class_sort_key(c.name))
    return classes


def dashboard(request):
    return render(request, "home1.html")


def teacher_placeholder(request):
    return render(request, "teacher_placeholder.html")


def _exam_result_status(exam, today=None):
    today = today or timezone.localdate()
    if exam.exam_date and exam.exam_date > today:
        return "exam_pending", "Exam Pending"

    students_count = Student.objects.filter(school_class=exam.school_class).count()
    subjects_count = Subject.objects.filter(school_class=exam.school_class).count()
    if students_count == 0 or subjects_count == 0:
        return "exam_pending", "Exam Pending"

    marks_count = Marks.objects.filter(exam=exam).count()
    expected = students_count * subjects_count
    if expected and marks_count >= expected:
        return "result_declared", "Result Declared"
    if marks_count > 0:
        return "result", "Result"
    if exam.exam_date and exam.exam_date <= today:
        return "result", "Result"
    return "exam_pending", "Exam Pending"


def student_list(request):
    from itertools import groupby

    classes = SchoolClass.objects.all().order_by('name')

    search_query = request.GET.get("search", "").strip()
    students_qs = Student.objects.select_related("school_class").all()
    if search_query:
        students_qs = students_qs.filter(Q(name__icontains=search_query) | Q(phone__icontains=search_query))

    class_order = {c.id: i for i, c in enumerate(_sorted_classes_qs())}
    students = sorted(
        students_qs,
        key=lambda s: (class_order.get(s.school_class_id, 9999), (s.school_class.name if s.school_class else "zzz"), s.name.lower()),
    )

    class_groups = []
    for school_class, group in groupby(students, key=lambda s: s.school_class):
        class_groups.append({"school_class": school_class, "students": list(group)})

    return render(
        request,
        "home.html",
        {"class_groups": class_groups, "students": students, "search_query": search_query, "classes": classes, "class_id": request.GET.get("class_id")},
    )


def student_add(request):
    classes = _sorted_classes_qs()
    message = None

    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        class_id = (request.POST.get("school_class_id") or "").strip()
        phone = request.POST.get("phone", "").strip()
        phone2 = request.POST.get("phone2", "").strip()
        parent_name = request.POST.get("parent_name", "").strip()
        address = request.POST.get("address", "").strip()
        fees_paid_str = request.POST.get("fees_paid", "0").strip()
        action = request.POST.get("action", "save")

        if not name:
            message = "Name cannot be blank!"
        elif not class_id:
            message = "Please select a class!"

        ok1, err1 = _validate_phone(phone)
        if not ok1:
            message = f"Phone: {err1}"
        ok2, err2 = _validate_phone(phone2)
        if not ok2:
            message = f"Phone 2: {err2}"

        try:
            fees_paid = int(fees_paid_str) if fees_paid_str else 0
        except ValueError:
            fees_paid = 0

        school_class = SchoolClass.objects.filter(id=class_id).first() if class_id else None
        if not school_class:
            message = message or "Invalid class selected."

        if not message:
            student = Student(
                name=name,
                school_class=school_class,
                phone=phone,
                phone2=phone2,
                parent_name=parent_name,
                address=address,
                fees_paid=fees_paid,
            )
            student.save()
            if action == "save_next":
                return redirect("student_add")
            return redirect("student_list")

    return render(
        request,
        "student_form.html",
        {
            "classes": classes,
            "message": message,
            "edit_student": None,
            "class_fees_map": {str(c.id): c.fees for c in classes},
        },
    )


def student_edit(request, id):
    student = get_object_or_404(Student, id=id)
    classes = _sorted_classes_qs()
    message = None

    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        class_id = (request.POST.get("school_class_id") or "").strip()
        phone = request.POST.get("phone", "").strip()
        phone2 = request.POST.get("phone2", "").strip()
        parent_name = request.POST.get("parent_name", "").strip()
        address = request.POST.get("address", "").strip()
        fees_paid_str = request.POST.get("fees_paid", "0").strip()

        if not name:
            message = "Name cannot be blank!"
        elif not class_id:
            message = "Please select a class!"

        ok1, err1 = _validate_phone(phone)
        if not ok1:
            message = f"Phone: {err1}"
        ok2, err2 = _validate_phone(phone2)
        if not ok2:
            message = f"Phone 2: {err2}"

        try:
            fees_paid = int(fees_paid_str) if fees_paid_str else 0
        except ValueError:
            fees_paid = 0

        school_class = SchoolClass.objects.filter(id=class_id).first() if class_id else None
        if not school_class:
            message = message or "Invalid class selected."

        if not message:
            student.name = name
            student.school_class = school_class
            student.phone = phone
            student.phone2 = phone2
            student.parent_name = parent_name
            student.address = address
            student.fees_paid = fees_paid
            student.save()
            return redirect("student_list")

    return render(
        request,
        "student_form.html",
        {
            "classes": classes,
            "message": message,
            "edit_student": student,
            "class_fees_map": {str(c.id): c.fees for c in classes},
        },
    )


def student_delete(request, id):
    student = Student.objects.filter(id=id).first()
    if student:
        student.delete()
    return redirect("student_list")


def view_student(request, id):
    student = get_object_or_404(Student, id=id)
    return render(request, "student_info.html", {"student": student})


def marksheet_list(request):
    students = Student.objects.select_related("school_class").all().order_by("name", "id")
    return render(
        request,
        "marksheet_list.html",
        {"students": students, "today_iso": timezone.localdate().isoformat()},
    )


def student_marksheet(request, id):
    student = get_object_or_404(Student.objects.select_related("school_class"), id=id)
    message = None

    exams = Exam.objects.filter(school_class=student.school_class).order_by("-exam_date", "-id") if student.school_class else Exam.objects.none()
    subjects = Subject.objects.filter(school_class=student.school_class).order_by("name", "id") if student.school_class else Subject.objects.none()

    if request.method == "POST":
        exam_id = (request.POST.get("exam_id") or "").strip()
        subject_id = (request.POST.get("subject_id") or "").strip()
        max_marks_str = (request.POST.get("max_marks") or "100").strip()
        marks_obtained_str = (request.POST.get("marks_obtained") or "").strip()

        exam = exams.filter(id=exam_id).first() if exam_id else None
        subject = subjects.filter(id=subject_id).first() if subject_id else None

        try:
            max_marks = int(max_marks_str or 100)
        except ValueError:
            max_marks = 100
        try:
            marks_obtained = int(marks_obtained_str)
        except ValueError:
            marks_obtained = None

        if not exam:
            message = "Exam select करें।"
        elif not subject:
            message = "Subject select करें।"
        elif marks_obtained is None:
            message = "Marks सही number में डालिए।"
        elif marks_obtained > max_marks:
            message = "Marks, max marks से ज्यादा नहीं हो सकते।"
        else:
            Marks.objects.update_or_create(
                exam=exam,
                student=student,
                subject=subject,
                defaults={"max_marks": max_marks, "marks_obtained": marks_obtained},
            )
            return redirect("student_marksheet", id=student.id)

    selected_exam_id = request.GET.get("exam_id") or (exams.first().id if exams else "")
    selected_exam = exams.filter(id=selected_exam_id).first() if selected_exam_id else None

    marks_qs = Marks.objects.select_related("subject").filter(student=student)
    if selected_exam:
        marks_qs = marks_qs.filter(exam=selected_exam)
    marks_by_subject_id = {m.subject_id: m for m in marks_qs}

    subject_rows = [{"subject": sub, "mark": marks_by_subject_id.get(sub.id)} for sub in subjects]

    total_obtained = sum(m.marks_obtained for m in marks_qs)
    total_max = sum(m.max_marks for m in marks_qs)
    percentage = round((total_obtained / total_max) * 100, 2) if total_max else None

    return render(
        request,
        "student_marksheet.html",
        {
            "student": student,
            "exams": exams,
            "subjects": subjects,
            "selected_exam": selected_exam,
            "subject_rows": subject_rows,
            "message": message,
            "total_obtained": total_obtained,
            "total_max": total_max,
            "percentage": percentage,
            "today_iso": timezone.localdate().isoformat(),
        },
    )


def homework_list(request):
    classes = _sorted_classes_qs()
    today = timezone.localdate()
    message = None

    class_id = (request.GET.get("class_id") or request.POST.get("class_id") or "").strip()
    if not class_id and classes:
        class_id = str(classes[0].id)

    try:
        selected_class_pk = int(class_id) if class_id else None
    except ValueError:
        selected_class_pk = None

    selected_class = SchoolClass.objects.filter(id=selected_class_pk).first() if selected_class_pk else None
    subjects = Subject.objects.filter(school_class=selected_class).order_by("name", "id") if selected_class else Subject.objects.none()

    if request.method == "POST":
        title = (request.POST.get("title") or "").strip()
        description = (request.POST.get("description") or "").strip()
        subject_id = (request.POST.get("subject_id") or "").strip()
        assigned_date_str = (request.POST.get("assigned_date") or "").strip()
        due_date_str = (request.POST.get("due_date") or "").strip()

        subject = subjects.filter(id=subject_id).first() if subject_id else None

        if not selected_class:
            message = "पहले class select करें।"
        elif not title:
            message = "Homework title खाली नहीं हो सकता।"
        else:
            assigned_date = None
            due_date = None
            if assigned_date_str:
                try:
                    assigned_date = timezone.datetime.fromisoformat(assigned_date_str).date()
                except ValueError:
                    assigned_date = None
            if due_date_str:
                try:
                    due_date = timezone.datetime.fromisoformat(due_date_str).date()
                except ValueError:
                    due_date = None

            Homework.objects.create(
                school_class=selected_class,
                subject=subject,
                title=title,
                description=description,
                assigned_date=assigned_date,
                due_date=due_date,
            )
            return redirect(f"{reverse('homework_list')}?class_id={selected_class.id}")

    homeworks = Homework.objects.filter(school_class=selected_class).select_related("subject").all() if selected_class else Homework.objects.none()
    return render(
        request,
        "homework_list.html",
        {
            "classes": classes,
            "class_id": class_id,
            "selected_class": selected_class,
            "subjects": subjects,
            "homeworks": homeworks,
            "today_iso": today.isoformat(),
            "message": message,
        },
    )


def student_homework(request, id):
    student = get_object_or_404(Student.objects.select_related("school_class"), id=id)
    message = None

    subjects = Subject.objects.filter(school_class=student.school_class).order_by("name", "id") if student.school_class else Subject.objects.none()

    if request.method == "POST":
        title = (request.POST.get("title") or "").strip()
        description = (request.POST.get("description") or "").strip()
        subject_id = (request.POST.get("subject_id") or "").strip()
        assigned_date_str = (request.POST.get("assigned_date") or "").strip()
        due_date_str = (request.POST.get("due_date") or "").strip()

        subject = subjects.filter(id=subject_id).first() if subject_id else None

        if not title:
            message = "Homework title खाली नहीं हो सकता।"
        elif student.school_class is None:
            message = "Student की class set नहीं है।"
        else:
            assigned_date = None
            due_date = None
            if assigned_date_str:
                try:
                    assigned_date = timezone.datetime.fromisoformat(assigned_date_str).date()
                except ValueError:
                    assigned_date = None
            if due_date_str:
                try:
                    due_date = timezone.datetime.fromisoformat(due_date_str).date()
                except ValueError:
                    due_date = None

            Homework.objects.create(
                school_class=student.school_class,
                subject=subject,
                title=title,
                description=description,
                assigned_date=assigned_date,
                due_date=due_date,
            )
            return redirect("student_homework", id=student.id)

    homeworks = Homework.objects.filter(school_class=student.school_class).select_related("subject").all()
    today = timezone.localdate()
    return render(
        request,
        "student_homework.html",
        {
            "student": student,
            "homeworks": homeworks,
            "message": message,
            "subjects": subjects,
            "today_iso": today.isoformat(),
        },
    )


def attendance_all(request):
    today = timezone.localdate()
    classes = _sorted_classes_qs()
    message = None

    class_id = (request.GET.get("class_id") or request.POST.get("class_id") or "").strip()
    if not class_id and classes:
        class_id = str(classes[0].id)

    try:
        selected_class_pk = int(class_id) if class_id else None
    except ValueError:
        selected_class_pk = None

    selected_class = SchoolClass.objects.filter(id=selected_class_pk).first() if selected_class_pk else None

    month_str = (request.GET.get("month") or request.POST.get("month") or "").strip()
    entry_date_str = (request.GET.get("date") or request.POST.get("entry_date") or "").strip()
    show_entry_form = request.GET.get("create") == "1" or bool(entry_date_str) or (
        request.method == "POST" and request.POST.get("save_today") == "1"
    )
    if entry_date_str and request.method != "POST":
        try:
            picked = date_type.fromisoformat(entry_date_str)
            month_str = picked.strftime("%Y-%m")
        except ValueError:
            pass
    elif show_entry_form and request.method != "POST" and not entry_date_str:
        month_str = today.strftime("%Y-%m")
    if not month_str:
        month_str = today.strftime("%Y-%m")

    try:
        year, month = map(int, month_str.split("-"))
        if month < 1 or month > 12:
            raise ValueError
    except (ValueError, AttributeError):
        year, month = today.year, today.month
        month_str = today.strftime("%Y-%m")

    month_start = date_type(year, month, 1)
    last_day = calendar.monthrange(year, month)[1]
    month_end = date_type(year, month, last_day)
    month_days = list(range(1, last_day + 1))
    today_day = today.day if today.year == year and today.month == month else None

    month_day_headers = []
    for day in month_days:
        day_date = date_type(year, month, day)
        month_day_headers.append(
            {
                "day": day,
                "weekday": day_date.strftime("%a"),
                "iso": day_date.isoformat(),
                "is_today": day_date == today,
            }
        )

    if entry_date_str:
        try:
            entry_date = date_type.fromisoformat(entry_date_str)
        except ValueError:
            entry_date = today
    else:
        entry_date = today

    students = Student.objects.none()
    if selected_class_pk:
        students = (
            Student.objects.filter(school_class_id=selected_class_pk)
            .select_related("school_class")
            .order_by("name", "id")
        )

    attendance_lookup = {}
    if selected_class_pk and students.exists():
        att_qs = Attendance.objects.filter(
            student__in=students,
            date__gte=month_start,
            date__lte=month_end,
        )
        for a in att_qs:
            attendance_lookup[(a.student_id, a.date.day)] = a

    status_short = {"Present": "P", "Absent": "A", "Leave": "L"}

    if request.method == "POST" and request.POST.get("save_today") == "1":
        if not selected_class_pk:
            message = "Class select करें।"
        else:
            students = Student.objects.filter(school_class_id=selected_class_pk).order_by("name", "id")
            for s in students:
                status = (request.POST.get(f"status_{s.id}") or "Present").strip()
                note = (request.POST.get(f"note_{s.id}") or "").strip()
                if status in dict(Attendance.STATUS_CHOICES):
                    Attendance.objects.update_or_create(
                        student=s,
                        date=entry_date,
                        defaults={"status": status, "note": note},
                    )
            url = reverse("attendance_all") + f"?class_id={selected_class_pk}&month={entry_date.strftime('%Y-%m')}&date={entry_date.isoformat()}"
            return redirect(url)

    monthly_rows = []
    for s in students:
        day_cells = []
        for header in month_day_headers:
            day = header["day"]
            att = attendance_lookup.get((s.id, day))
            day_cells.append(
                {
                    "day": day,
                    "iso": header["iso"],
                    "status": att.status if att else "",
                    "note": att.note if att else "",
                    "short": status_short.get(att.status, "—") if att else "—",
                    "is_today": header["is_today"],
                }
            )
        monthly_rows.append({"student": s, "day_cells": day_cells})

    entry_rows = []
    if show_entry_form and selected_class_pk:
        entry_att = {
            a.student_id: a
            for a in Attendance.objects.filter(student__in=students, date=entry_date)
        }
        for s in students:
            att = entry_att.get(s.id)
            entry_rows.append(
                {
                    "student": s,
                    "status": att.status if att else "Present",
                    "note": att.note if att else "",
                }
            )

    month_label = month_start.strftime("%B %Y")

    return render(
        request,
        "attendance_all.html",
        {
            "classes": classes,
            "class_id": class_id,
            "selected_class_pk": selected_class_pk,
            "selected_class": selected_class,
            "month_str": month_str,
            "month_label": month_label,
            "month_days": month_days,
            "month_day_headers": month_day_headers,
            "today_day": today_day,
            "monthly_rows": monthly_rows,
            "entry_rows": entry_rows,
            "show_entry_form": show_entry_form,
            "entry_date": entry_date,
            "entry_date_str": entry_date.isoformat(),
            "today_iso": today.isoformat(),
            "message": message,
            "status_choices": Attendance.STATUS_CHOICES,
            "status_short": status_short,
        },
    )


def student_attendance(request, id):
    student = get_object_or_404(Student, id=id)
    message = None

    if request.method == "POST":
        date_str = (request.POST.get("date") or "").strip()
        status = (request.POST.get("status") or "").strip()
        note = (request.POST.get("note") or "").strip()

        if not date_str:
            message = "Date select करना जरूरी है।"
        elif status not in dict(Attendance.STATUS_CHOICES):
            message = "Attendance status invalid है।"
        else:
            try:
                day = timezone.datetime.fromisoformat(date_str).date()
            except ValueError:
                day = None

            if not day:
                message = "Date format गलत है।"
            else:
                Attendance.objects.update_or_create(
                    student=student,
                    date=day,
                    defaults={"status": status, "note": note},
                )
                return redirect("student_attendance", id=student.id)

    attendances = student.attendances.all()
    today = timezone.localdate()
    return render(
        request,
        "student_attendance.html",
        {"student": student, "attendances": attendances, "message": message, "today_iso": today.isoformat(), "status_choices": Attendance.STATUS_CHOICES},
    )


def class_manage(request):
    message = None
    if request.method == "POST":
        name = (request.POST.get("name") or "").strip()
        fees_str = (request.POST.get("fees") or "0").strip()
        try:
            fees = int(fees_str or 0)
        except ValueError:
            fees = 0
        if not name:
            message = "Class name जरूरी है।"
        else:
            SchoolClass.objects.update_or_create(name=name, defaults={"fees": max(0, fees)})
            return redirect("class_manage")

    classes = _sorted_classes_qs()
    classes = SchoolClass.objects.all()

    for c in classes:
        c.student_count = Student.objects.filter(school_class=c).count()    
        
    return render(
        request,
        "class_manage.html",
        {
            "classes": classes, 
            "message": message, 
            "today_iso": timezone.localdate().isoformat(), 
        },
    )


def subject_manage(request, class_id):
    school_class = get_object_or_404(SchoolClass, id=class_id)
    message = None
    if request.method == "POST":
        name = (request.POST.get("name") or "").strip()
        is_optional = (request.POST.get("is_optional") or "") == "1"
        if not name:
            message = "Subject name जरूरी है।"
        else:
            Subject.objects.get_or_create(school_class=school_class, name=name, defaults={"is_optional": is_optional})
            return redirect("subject_manage", class_id=school_class.id)

    subjects = Subject.objects.filter(school_class=school_class).order_by("name", "id")
    return render(request, "subject_manage.html", {"school_class": school_class, "subjects": subjects, "message": message})


def subject_delete(request, class_id, subject_id):
    school_class = get_object_or_404(SchoolClass, id=class_id)
    subject = get_object_or_404(Subject, id=subject_id, school_class=school_class)
    subject.delete()
    return redirect("subject_manage", class_id=school_class.id)


def exam_manage(request):
    today = timezone.localdate()
    default_time = time_type(9, 0)
    classes = _sorted_classes_qs()
    message = None
    if request.method == "POST":
        class_id = (request.POST.get("class_id") or "").strip()
        name = (request.POST.get("name") or "").strip()
        exam_date_str = (request.POST.get("exam_date") or "").strip()
        exam_time_str = (request.POST.get("exam_time") or "").strip()
        school_class = SchoolClass.objects.filter(id=class_id).first() if class_id else None
        exam_date = None
        if exam_date_str:
            try:
                exam_date = timezone.datetime.fromisoformat(exam_date_str).date()
            except ValueError:
                exam_date = None
        if not exam_date:
            exam_date = today

        exam_time = None
        if exam_time_str:
            try:
                parts = exam_time_str.strip().split(":")
                h = int(parts[0])
                m = int(parts[1]) if len(parts) > 1 else 0
                exam_time = time_type(h, min(m, 59))
            except (ValueError, IndexError):
                exam_time = default_time
        else:
            exam_time = default_time

        if not school_class:
            message = "Class select करें।"
        elif not name:
            message = "Exam name जरूरी है।"
        else:
            Exam.objects.update_or_create(
                school_class=school_class,
                name=name,
                defaults={"exam_date": exam_date, "exam_time": exam_time},
            )
            return redirect("exam_manage")

    exams = Exam.objects.select_related("school_class").all().order_by("-exam_date", "-id")
    exam_rows = []
    exam_type_names = []
    for e in exams:
        status_key, status_label = _exam_result_status(e, today)
        exam_rows.append(
            {
                "exam": e,
                "result_status_key": status_key,
                "result_status_label": status_label,
            }
        )
        if e.name and e.name not in exam_type_names:
            exam_type_names.append(e.name)
    exam_type_names.sort()

    return render(
        request,
        "exam_manage.html",
        {
            "classes": classes,
            "exams": exams,
            "exam_rows": exam_rows,
            "exam_type_names": exam_type_names,
            "message": message,
            "today_iso": today.isoformat(),
            "default_exam_time": default_time.strftime("%H:%M"),
        },
    )


def result_view(request):
    exam_id = (request.GET.get("exam_id") or "").strip()
    exams = Exam.objects.select_related("school_class").all().order_by("-exam_date", "-id")
    exam = exams.filter(id=exam_id).first() if exam_id else exams.first()

    rows = []
    if exam:
        students = Student.objects.filter(school_class=exam.school_class).order_by("name", "id")
        subjects = Subject.objects.filter(school_class=exam.school_class).order_by("name", "id")
        for s in students:
            marks_qs = Marks.objects.filter(exam=exam, student=s)
            total_obtained = sum(m.marks_obtained for m in marks_qs)
            total_max = sum(m.max_marks for m in marks_qs) or (len(subjects) * 100)
            percent = round((total_obtained / total_max) * 100, 2) if total_max else None
            rows.append({"student": s, "total_obtained": total_obtained, "total_max": total_max, "percent": percent})

    return render(request, "result_view.html", {"exams": exams, "exam": exam, "rows": rows})


def fees_report(request):
    classes = _sorted_classes_qs()
    class_id = (request.GET.get("class_id") or "").strip()
    selected_class = SchoolClass.objects.filter(id=class_id).first() if class_id else None
    display_classes = [selected_class] if selected_class else classes

    class_rows = []
    for c in display_classes:
        if not c:
            continue
        class_students = Student.objects.filter(school_class=c).all()
        total_class_fees = sum(s.fees for s in class_students)
        total_class_paid = sum(s.fees_paid for s in class_students)
        total_class_pending = sum(s.fees_pending for s in class_students)
        class_rows.append(
            {
                "school_class": c,
                "student_count": class_students.count(),
                "total_fees": total_class_fees,
                "total_paid": total_class_paid,
                "total_pending": total_class_pending,
            }
        )

    selected_class_name = selected_class.name if selected_class else ""

    return render(
        request,
        "fees_report.html",
        {
            "classes": classes,
            "class_rows": class_rows,
            "class_id": class_id,
            "selected_class": selected_class,
            "selected_class_name": selected_class_name,
        },
    )

        
def fees_report_class_students(request, class_id):
    school_class = get_object_or_404(SchoolClass, id=class_id)
    students = Student.objects.select_related("school_class").filter(school_class=school_class).order_by("name", "id")
    total_fees = sum(s.fees for s in students)
    total_paid = sum(s.fees_paid for s in students)
    total_pending = sum(s.fees_pending for s in students)
    return render(
        request,
        "fees_class_students.html",
        {
            "school_class": school_class,
            "students": students,
            "total_fees": total_fees,
            "total_paid": total_paid,
            "total_pending": total_pending,
        },
    )