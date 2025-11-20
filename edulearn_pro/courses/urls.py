from django.urls import path
from . import views

urlpatterns = [
    # Main pages
    path('', views.index, name='index'),
    path('courses/', views.courses_list, name='courses'),
    path('course/<int:course_id>/', views.course_detail, name='course_detail'),
    path('lesson/<int:lesson_id>/', views.lesson_detail, name='lesson_detail'),
    
    # Authentication
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('register/', views.user_register, name='register'),
    
    # User dashboard
    path('dashboard/', views.dashboard, name='dashboard'),
    path('student-dashboard/', views.student_dashboard, name='student_dashboard'),
    path('instructor-dashboard/', views.instructor_dashboard, name='instructor_dashboard'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('profile/', views.profile, name='profile'),
    path('settings/', views.settings, name='settings'),
    
    # Course enrollment
    path('course/<int:course_id>/enroll/', views.enroll_course, name='enroll_course'),
    path('course/<int:course_id>/purchase/', views.purchase_course, name='purchase_course'),
    path('payment_success/<int:course_id>/', views.payment_success, name='payment_success'),
    
    # Course management
    path('create-course/', views.create_course, name='create_course'),
    path('course/<int:course_id>/add-lesson/', views.add_lesson, name='add_lesson'),
    path('course/<int:course_id>/add-assignment/', views.add_assignment, name='add_assignment'),
    
    # Assignment actions
    path('assignment/<int:assignment_id>/submit/', views.submit_assignment, name='submit_assignment'),
    path('assignment/<int:assignment_id>/grade/<int:submission_id>/', views.grade_assignment, name='grade_assignment'),
    path('assignment/<int:assignment_id>/', views.assignment_detail, name='assignment_detail'),
    
    # File downloads
    path('download/assignment/<int:assignment_id>/', views.download_assignment, name='download_assignment'),
    path('download/submission/<int:submission_id>/', views.download_submission, name='download_submission'),
    
    # Profile management
    path('upload-profile-image/', views.upload_profile_image, name='upload_profile_image'),
    path('update-profile/', views.update_profile, name='update_profile'),
    path('change-password/', views.change_password, name='change_password'),
    path('update-account-settings/', views.update_account_settings, name='update_account_settings'),
    path('update-privacy-settings/', views.update_privacy_settings, name='update_privacy_settings'),
    path('update-notification-settings/', views.update_notification_settings, name='update_notification_settings'),
    path('update-appearance-settings/', views.update_appearance_settings, name='update_appearance_settings'),
    path('update-preferences/', views.update_preferences, name='update_preferences'),
    
    # Instructor views
    path('instructor/assignments/', views.instructor_assignments, name='instructor_assignments'),
    path('instructor/pending-grades/', views.instructor_pending_grades, name='instructor_pending_grades'),
    
    # Admin views
    path('admin/users/', views.admin_users, name='admin_users'),
    path('admin/users/create/', views.admin_create_user, name='admin_create_user'),
    path('admin/users/<int:user_id>/edit/', views.admin_edit_user, name='admin_edit_user'),
    path('admin/users/<int:user_id>/delete/', views.admin_delete_user, name='admin_delete_user'),
    path('admin/users/<int:user_id>/transfer-courses/', views.admin_transfer_courses, name='admin_transfer_courses'),
    path('admin/courses/', views.admin_courses, name='admin_courses'),
    path('admin/assignments/', views.admin_assignments, name='admin_assignments'),
    path('admin/pending-grades/', views.admin_pending_grades, name='admin_pending_grades'),
    path('admin/analytics/', views.admin_analytics, name='admin_analytics'),
    path('admin/settings/', views.admin_settings, name='admin_settings'),
]
