from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='home'),
    path('teachers/', views.teacher_placeholder, name='teacher_placeholder'),

    path('students/', views.student_list, name='student_list'),
    path('students/add/', views.student_add, name='student_add'),
    path('edit/<int:id>/', views.student_edit, name='edit_student'),
    path('delete/<int:id>/', views.student_delete, name='delete_student'),

    path('marksheet/', views.marksheet_list, name='marksheet_list'),
    # removed duplicate homework/attendance routes
    path('homework/', views.homework_list, name='homework_list'),
    path('attendance/', views.attendance_all, name='attendance_all'),
    path('classes/', views.class_manage, name='class_manage'),
    path('classes/<int:class_id>/subjects/', views.subject_manage, name='subject_manage'),
    path('classes/<int:class_id>/subjects/<int:subject_id>/delete/', views.subject_delete, name='subject_delete'),
    path('exams/', views.exam_manage, name='exam_manage'),
    path('results/', views.result_view, name='result_view'),
    path('fees/', views.fees_report, name='fees_report'),
    path('fees/class/<int:class_id>/', views.fees_report_class_students, name='fees_report_class_students'),
    path('game/', views.dashboard, name='game'),
    path('student/<int:id>/', views.view_student, name='view_student'),
    path('student/<int:id>/marksheet/', views.student_marksheet, name='student_marksheet'),
    path('student/<int:id>/homework/', views.student_homework, name='student_homework'),
    path('student/<int:id>/attendance/', views.student_attendance, name='student_attendance'),
]
