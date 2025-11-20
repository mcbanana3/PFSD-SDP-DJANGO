from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
import uuid


class User(AbstractUser):
    """Extended User model with additional fields"""
    ROLE_CHOICES = [
        ('student', 'Student'),
        ('instructor', 'Instructor'),
        ('admin', 'Admin'),
    ]
    
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='student')
    phone = models.CharField(max_length=20, blank=True, null=True)
    bio = models.TextField(blank=True, null=True)
    profile_image = models.ImageField(upload_to='profiles/', blank=True, null=True)
    thumbnail_url = models.URLField(max_length=500, blank=True, null=True)
    
    # Settings fields
    profile_public = models.BooleanField(default=True)
    show_email = models.BooleanField(default=False)
    show_activity = models.BooleanField(default=True)
    theme = models.CharField(max_length=10, default='light', choices=[
        ('light', 'Light'),
        ('dark', 'Dark'),
        ('auto', 'Auto')
    ])
    language = models.CharField(max_length=5, default='en')
    timezone = models.CharField(max_length=50, default='UTC')
    
    # Notification settings
    email_course_updates = models.BooleanField(default=True)
    email_assignments = models.BooleanField(default=True)
    email_messages = models.BooleanField(default=True)
    email_marketing = models.BooleanField(default=False)
    push_notifications = models.BooleanField(default=True)
    push_reminders = models.BooleanField(default=True)
    
    # Learning preferences
    auto_play_videos = models.BooleanField(default=False)
    show_transcripts = models.BooleanField(default=True)
    enable_subtitles = models.BooleanField(default=False)
    
    def __str__(self):
        return self.username


class Course(models.Model):
    """Course model"""
    DIFFICULTY_CHOICES = [
        ('Beginner', 'Beginner'),
        ('Intermediate', 'Intermediate'),
        ('Advanced', 'Advanced'),
    ]
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    instructor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='courses_created')
    created_at = models.DateTimeField(default=timezone.now)
    is_published = models.BooleanField(default=False)
    
    # Course enhancement fields
    thumbnail_url = models.URLField(max_length=500, blank=True, null=True)
    intro_video_url = models.URLField(max_length=500, blank=True, null=True)
    category = models.CharField(max_length=100, default='General')
    difficulty_level = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, default='Beginner')
    estimated_duration = models.CharField(max_length=50, blank=True, null=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    rating = models.FloatField(default=0.0)
    total_ratings = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return self.title


class Lesson(models.Model):
    """Lesson model"""
    VIDEO_TYPE_CHOICES = [
        ('youtube', 'YouTube'),
        ('vimeo', 'Vimeo'),
        ('direct', 'Direct Upload'),
    ]
    
    title = models.CharField(max_length=200)
    content = models.TextField()
    video_url = models.URLField(max_length=500, blank=True, null=True)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='lessons')
    order_index = models.IntegerField(default=0)
    created_at = models.DateTimeField(default=timezone.now)
    
    # Lesson enhancement fields
    duration = models.CharField(max_length=20, blank=True, null=True)
    video_type = models.CharField(max_length=20, choices=VIDEO_TYPE_CHOICES, default='youtube')
    thumbnail_url = models.URLField(max_length=500, blank=True, null=True)
    is_preview = models.BooleanField(default=False)
    resources = models.JSONField(default=dict, blank=True)
    
    class Meta:
        ordering = ['order_index']
    
    def __str__(self):
        return f"{self.course.title} - {self.title}"


class Assignment(models.Model):
    """Assignment model"""
    SUBMISSION_TYPE_CHOICES = [
        ('file', 'File Upload'),
        ('text', 'Text Submission'),
        ('both', 'Both File and Text'),
    ]
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='assignments')
    due_date = models.DateTimeField(blank=True, null=True)
    max_points = models.IntegerField(default=100)
    created_at = models.DateTimeField(default=timezone.now)
    
    # File upload fields
    assignment_file = models.FileField(upload_to='assignments/', blank=True, null=True)
    assignment_file_name = models.CharField(max_length=200, blank=True, null=True)
    file_description = models.TextField(blank=True, null=True)
    
    # Assignment settings
    allow_late_submission = models.BooleanField(default=True)
    late_penalty_percentage = models.FloatField(default=10.0)
    submission_type = models.CharField(max_length=20, choices=SUBMISSION_TYPE_CHOICES, default='file')
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.course.title} - {self.title}"


class AssignmentSubmission(models.Model):
    """Assignment submission model"""
    STATUS_CHOICES = [
        ('submitted', 'Submitted'),
        ('graded', 'Graded'),
        ('late', 'Late'),
    ]
    
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='submissions')
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name='submissions')
    content = models.TextField()
    file_path = models.FileField(upload_to='submissions/', blank=True, null=True)
    file_name = models.CharField(max_length=200, blank=True, null=True)
    submitted_at = models.DateTimeField(default=timezone.now)
    grade = models.IntegerField(blank=True, null=True)
    feedback = models.TextField(blank=True, null=True)
    
    # Submission status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='submitted')
    is_late = models.BooleanField(default=False)
    late_days = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['-submitted_at']
        unique_together = ['student', 'assignment']
    
    def __str__(self):
        return f"{self.student.username} - {self.assignment.title}"


class Enrollment(models.Model):
    """Course enrollment model"""
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='enrollments')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='enrollments')
    enrolled_at = models.DateTimeField(default=timezone.now)
    progress = models.IntegerField(default=0)  # percentage
    
    class Meta:
        unique_together = ['student', 'course']
        ordering = ['-enrolled_at']
    
    def __str__(self):
        return f"{self.student.username} enrolled in {self.course.title}"


class Quiz(models.Model):
    """Quiz model"""
    title = models.CharField(max_length=200)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='quizzes')
    created_at = models.DateTimeField(default=timezone.now)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.course.title} - {self.title}"


class QuizQuestion(models.Model):
    """Quiz question model"""
    QUESTION_TYPE_CHOICES = [
        ('multiple_choice', 'Multiple Choice'),
        ('true_false', 'True/False'),
        ('text', 'Text Answer'),
    ]
    
    question_text = models.TextField()
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='questions')
    question_type = models.CharField(max_length=20, choices=QUESTION_TYPE_CHOICES, default='multiple_choice')
    options = models.JSONField(default=list, blank=True)
    correct_answer = models.TextField()
    points = models.IntegerField(default=1)
    
    class Meta:
        ordering = ['id']
    
    def __str__(self):
        return f"{self.quiz.title} - Question {self.id}"


class Purchase(models.Model):
    """Course purchase model"""
    PAYMENT_METHOD_CHOICES = [
        ('credit_card', 'Credit Card'),
        ('paypal', 'PayPal'),
        ('stripe', 'Stripe'),
        ('bank_transfer', 'Bank Transfer'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    ]
    
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='purchases')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='purchases')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_method = models.CharField(max_length=50, choices=PAYMENT_METHOD_CHOICES, default='credit_card')
    transaction_id = models.CharField(max_length=100, unique=True, blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='completed')
    purchased_at = models.DateTimeField(default=timezone.now)
    
    class Meta:
        ordering = ['-purchased_at']
    
    def __str__(self):
        return f"{self.student.username} purchased {self.course.title}"
    
    def save(self, *args, **kwargs):
        if not self.transaction_id:
            self.transaction_id = str(uuid.uuid4())
        super().save(*args, **kwargs)