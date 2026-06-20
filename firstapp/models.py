from django.db import models


class SchoolClass(models.Model):
    name = models.CharField(max_length=50, unique=True)  # e.g. "1st", "2nd", "10th-A"
    fees = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name", "id"]

    def __str__(self):
        return self.name


class Subject(models.Model):
    school_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, related_name="subjects")
    name = models.CharField(max_length=100)
    is_optional = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name", "id"]
        constraints = [
            models.UniqueConstraint(fields=["school_class", "name"], name="unique_subject_per_class")
        ]

    def __str__(self):
        return f"{self.school_class.name} - {self.name}"


class Student(models.Model):
    name = models.CharField(max_length=100)
    school_class = models.ForeignKey(SchoolClass, null=True, blank=True, on_delete=models.SET_NULL, related_name="students")
    phone = models.CharField(max_length=15, blank=True)
    phone2 = models.CharField(max_length=15, blank=True)
    parent_name = models.CharField(max_length=200, blank=True)
    address = models.TextField(blank=True)
    fees = models.PositiveIntegerField(default=0)
    fees_paid = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def fees_pending(self):
        return max(0, self.fees - self.fees_paid)

    def save(self, *args, **kwargs):
        if self.school_class_id and (not self.fees):
            self.fees = self.school_class.fees
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} - {self.school_class.name if self.school_class else 'No Class'}"


class Exam(models.Model):
    school_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, related_name="exams")
    name = models.CharField(max_length=100)  # Midterm / Final
    exam_date = models.DateField(null=True, blank=True)
    exam_time = models.TimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-exam_date", "-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["school_class", "name"], name="unique_exam_per_class")
        ]

    def __str__(self):
        return f"{self.school_class.name} - {self.name}"


class Marks(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name="marks")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="marks")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="marks")
    max_marks = models.PositiveIntegerField(default=100)
    marks_obtained = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["subject__name", "id"]
        constraints = [
            models.UniqueConstraint(fields=["exam", "student", "subject"], name="unique_marks_per_exam_student_subject")
        ]

    def __str__(self):
        return f"{self.student.name} - {self.exam} - {self.subject.name} ({self.marks_obtained}/{self.max_marks})"


class Homework(models.Model):
    school_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, related_name="homeworks")
    subject = models.ForeignKey(Subject, null=True, blank=True, on_delete=models.SET_NULL, related_name="homeworks")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    assigned_date = models.DateField(null=True, blank=True)
    due_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-due_date", "-created_at", "-id"]

    def __str__(self):
        return f"{self.school_class.name} - {self.title}"


class Attendance(models.Model):
    STATUS_CHOICES = [
        ("Present", "Present"),
        ("Absent", "Absent"),
        ("Leave", "Leave"),
    ]

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="attendances")
    date = models.DateField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="Present")
    note = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["student", "date"], name="unique_attendance_per_student_per_date")
        ]

    def __str__(self):
        return f"{self.student.name} - {self.date} - {self.status}"
