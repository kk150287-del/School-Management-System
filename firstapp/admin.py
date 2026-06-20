from django.contrib import admin

from .models import Attendance, Exam, Homework, Marks, SchoolClass, Student, Subject


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "school_class", "phone", "fees", "fees_paid", "created_at")
    search_fields = ("name", "phone", "phone2", "parent_name")
    list_filter = ("school_class", "created_at")


@admin.register(SchoolClass)
class SchoolClassAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "fees", "created_at")
    search_fields = ("name",)


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ("id", "school_class", "name", "is_optional", "created_at")
    search_fields = ("name", "school_class__name")
    list_filter = ("school_class", "is_optional")


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ("id", "school_class", "name", "exam_date", "created_at")
    search_fields = ("name", "school_class__name")
    list_filter = ("school_class", "exam_date")


@admin.register(Marks)
class MarksAdmin(admin.ModelAdmin):
    list_display = ("id", "exam", "student", "subject", "marks_obtained", "max_marks", "created_at")
    search_fields = ("student__name", "subject__name", "exam__name", "exam__school_class__name")
    list_filter = ("exam__school_class", "exam__name", "subject")


@admin.register(Homework)
class HomeworkAdmin(admin.ModelAdmin):
    list_display = ("id", "school_class", "subject", "title", "assigned_date", "due_date", "created_at")
    search_fields = ("title", "school_class__name", "subject__name")
    list_filter = ("school_class", "due_date", "created_at")


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ("id", "student", "date", "status", "note", "created_at")
    search_fields = ("student__name", "note")
    list_filter = ("status", "date", "created_at")
