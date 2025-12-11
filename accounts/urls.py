from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('instructor-dashboard/', views.instructor_dashboard, name='instructor_dashboard'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('profile/', views.profile, name='profile'),
    path('settings/', views.settings, name='settings'),
    path('user-management/', views.user_management, name='user_management'),
    path('instructors/', views.instructors_list, name='instructors'),
    path('students/', views.students_list, name='students'),
    path('add-user/', views.add_user, name='add_user'),
    path('add-instructor/', views.add_instructor, name='add_instructor'),
    path('add-student/', views.add_student, name='add_student'),
    path('register/', views.register, name='register'),
    path('register-instructor/', views.instructor_register, name='register_instructor'),
    path('pending-registrations/', views.pending_registrations, name='pending_registrations'),
    path('pending-registrations/<int:user_id>/approve/', views.approve_registration, name='approve_registration'),
    path('pending-registrations/<int:user_id>/reject/', views.reject_registration, name='reject_registration'),
    path('edit-user/<int:user_id>/', views.edit_user, name='edit_user'),
    path('delete-user/<int:user_id>/', views.delete_user, name='delete_user'),
    path('export-users/', views.export_users, name='export_users'),
    path('export-instructors/', views.export_instructors, name='export_instructors'),
    path('export-students/', views.export_students, name='export_students'),
    path('content-overview/', views.content_overview, name='content_overview'),
    path('questions/', views.questions_list, name='questions'),
    path('exams/', views.exams_list, name='exams'),
    path('create-exam/', views.create_exam, name='create_exam'),
    path('edit-exam/<int:exam_id>/', views.edit_exam, name='edit_exam'),
    path('delete-exam/<int:exam_id>/', views.delete_exam, name='delete_exam'),
    path('export-exams/', views.export_exams, name='export_exams'),
    path('edit-question/<int:question_id>/', views.edit_question, name='edit_question'),
    path('delete-question/<int:question_id>/', views.delete_question, name='delete_question'),
]