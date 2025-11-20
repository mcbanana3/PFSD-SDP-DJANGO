from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, Course, Lesson, Assignment, AssignmentSubmission, Enrollment, Quiz, QuizQuestion, Purchase


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Custom User Admin"""
    list_display = ('username', 'email', 'first_name', 'last_name', 'role', 'is_active', 'date_joined')
    list_filter = ('role', 'is_active', 'is_staff', 'date_joined')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    ordering = ('-date_joined',)
    
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Profile Information', {
            'fields': ('role', 'phone', 'bio', 'profile_image', 'thumbnail_url')
        }),
        ('Settings', {
            'fields': ('profile_public', 'show_email', 'show_activity', 'theme', 'language', 'timezone')
        }),
        ('Notifications', {
            'fields': ('email_course_updates', 'email_assignments', 'email_messages', 'email_marketing', 'push_notifications', 'push_reminders')
        }),
        ('Learning Preferences', {
            'fields': ('auto_play_videos', 'show_transcripts', 'enable_subtitles')
        }),
    )
    
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Profile Information', {
            'fields': ('role', 'phone', 'bio', 'profile_image')
        }),
    )


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    """Course Admin"""
    list_display = ('title', 'instructor', 'category', 'difficulty_level', 'price', 'is_published', 'created_at')
    list_filter = ('is_published', 'category', 'difficulty_level', 'created_at')
    search_fields = ('title', 'description', 'instructor__username')
    ordering = ('-created_at',)
    raw_id_fields = ('instructor',)


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    """Lesson Admin"""
    list_display = ('title', 'course', 'order_index', 'duration', 'is_preview', 'created_at')
    list_filter = ('is_preview', 'video_type', 'created_at')
    search_fields = ('title', 'content', 'course__title')
    ordering = ('course', 'order_index')
    raw_id_fields = ('course',)


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    """Assignment Admin"""
    list_display = ('title', 'course', 'due_date', 'max_points', 'submission_type', 'created_at')
    list_filter = ('submission_type', 'allow_late_submission', 'created_at')
    search_fields = ('title', 'description', 'course__title')
    ordering = ('-created_at',)
    raw_id_fields = ('course',)


@admin.register(AssignmentSubmission)
class AssignmentSubmissionAdmin(admin.ModelAdmin):
    """Assignment Submission Admin"""
    list_display = ('student', 'assignment', 'status', 'grade', 'is_late', 'submitted_at')
    list_filter = ('status', 'is_late', 'submitted_at')
    search_fields = ('student__username', 'assignment__title')
    ordering = ('-submitted_at',)
    raw_id_fields = ('student', 'assignment')


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    """Enrollment Admin"""
    list_display = ('student', 'course', 'progress', 'enrolled_at')
    list_filter = ('enrolled_at',)
    search_fields = ('student__username', 'course__title')
    ordering = ('-enrolled_at',)
    raw_id_fields = ('student', 'course')


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    """Quiz Admin"""
    list_display = ('title', 'course', 'created_at')
    search_fields = ('title', 'course__title')
    ordering = ('-created_at',)
    raw_id_fields = ('course',)


@admin.register(QuizQuestion)
class QuizQuestionAdmin(admin.ModelAdmin):
    """Quiz Question Admin"""
    list_display = ('question_text', 'quiz', 'question_type', 'points')
    list_filter = ('question_type',)
    search_fields = ('question_text', 'quiz__title')
    ordering = ('quiz', 'id')
    raw_id_fields = ('quiz',)


@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    """Purchase Admin"""
    list_display = ('student', 'course', 'amount', 'payment_method', 'status', 'purchased_at')
    list_filter = ('status', 'payment_method', 'purchased_at')
    search_fields = ('student__username', 'course__title', 'transaction_id')
    ordering = ('-purchased_at',)
    raw_id_fields = ('student', 'course')