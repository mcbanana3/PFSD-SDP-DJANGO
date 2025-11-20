from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.utils import timezone
from django.conf import settings
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
import os
import uuid
from .models import User, Course, Lesson, Assignment, AssignmentSubmission, Enrollment, Purchase


def index(request):
    """Home page"""
    courses = Course.objects.filter(is_published=True).order_by('-created_at')[:6]
    context = {
        'courses': courses,
    }
    return render(request, 'index.html', context)


def courses_list(request):
    """List all courses"""
    courses = Course.objects.filter(is_published=True).order_by('-created_at')
    
    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        courses = courses.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(instructor__username__icontains=search_query)
        )
    
    # Category filter
    category = request.GET.get('category')
    if category:
        courses = courses.filter(category=category)
    
    # Difficulty filter
    difficulty = request.GET.get('difficulty')
    if difficulty:
        courses = courses.filter(difficulty_level=difficulty)
    
    # Pagination
    paginator = Paginator(courses, 9)
    page_number = request.GET.get('page')
    courses = paginator.get_page(page_number)
    
    context = {
        'courses': courses,
        'search_query': search_query,
        'category': category,
        'difficulty': difficulty,
    }
    return render(request, 'courses.html', context)


def course_detail(request, course_id):
    """Course detail page"""
    course = get_object_or_404(Course, id=course_id)
    lessons = course.lessons.all().order_by('order_index')
    assignments = course.assignments.all().order_by('-created_at')
    
    # Check if user is enrolled
    enrollment = None
    if request.user.is_authenticated:
        enrollment = Enrollment.objects.filter(
            student=request.user,
            course=course
        ).first()
    
    context = {
        'course': course,
        'lessons': lessons,
        'assignments': assignments,
        'enrollment': enrollment,
        'current_time': timezone.now(),
    }
    return render(request, 'course_detail.html', context)


def lesson_detail(request, lesson_id):
    """Lesson detail page"""
    lesson = get_object_or_404(Lesson, id=lesson_id)
    course = lesson.course
    
    # Check if user has access
    if not request.user.is_authenticated:
        messages.error(request, 'You must be logged in to view lessons')
        return redirect('login')
    
    # Check if user is enrolled or is the instructor
    enrollment = Enrollment.objects.filter(
        student=request.user,
        course=course
    ).first()
    
    if not enrollment and request.user != course.instructor and request.user.role != 'admin':
        messages.error(request, 'You must be enrolled in this course to view lessons')
        return redirect('course_detail', course_id=course.id)
    
    context = {
        'lesson': lesson,
        'course': course,
    }
    return render(request, 'lesson_detail.html', context)


@login_required
def dashboard(request):
    """User dashboard"""
    user = request.user
    
    if user.role == 'admin':
        # Admin dashboard
        total_users = User.objects.count()
        total_courses = Course.objects.count()
        total_assignments = Assignment.objects.count()
        total_enrollments = Enrollment.objects.count()
        
        user_stats = {
            'students': User.objects.filter(role='student').count(),
            'instructors': User.objects.filter(role='instructor').count(),
            'admins': User.objects.filter(role='admin').count()
        }
        
        course_stats = {
            'published': Course.objects.filter(is_published=True).count(),
            'draft': Course.objects.filter(is_published=False).count()
        }
        
        context = {
            'total_users': total_users,
            'total_courses': total_courses,
            'total_assignments': total_assignments,
            'total_enrollments': total_enrollments,
            'user_stats': user_stats,
            'course_stats': course_stats,
        }
        return render(request, 'admin_dashboard.html', context)
    
    elif user.role == 'instructor':
        # Instructor dashboard
        courses = Course.objects.filter(instructor=user).order_by('-created_at')
        
        # Assignment statistics
        total_assignments = Assignment.objects.filter(course__instructor=user).count()
        pending_grades = AssignmentSubmission.objects.filter(
            assignment__course__instructor=user,
            status='submitted'
        ).count()
        
        context = {
            'courses': courses,
            'total_assignments': total_assignments,
            'pending_grades': pending_grades,
        }
        return render(request, 'instructor_dashboard.html', context)
    
    else:
        # Student dashboard
        enrollments = Enrollment.objects.filter(student=user).order_by('-enrolled_at')
        
        # Recent submissions
        recent_submissions = AssignmentSubmission.objects.filter(
            student=user
        ).order_by('-submitted_at')[:5]
        
        context = {
            'enrollments': enrollments,
            'recent_submissions': recent_submissions,
        }
        return render(request, 'student_dashboard.html', context)


@login_required
def student_dashboard(request):
    """Student dashboard"""
    if request.user.role != 'student':
        messages.error(request, 'Access denied. Student privileges required.')
        return redirect('dashboard')
    
    # Get student's enrolled courses
    enrolled_courses = Course.objects.filter(
        enrollments__student=request.user
    ).distinct().order_by('-enrollments__enrolled_at')[:6]
    
    # Get recent assignments
    recent_assignments = Assignment.objects.filter(
        course__enrollments__student=request.user
    ).order_by('-created_at')[:5]
    
    # Get student's submissions
    recent_submissions = AssignmentSubmission.objects.filter(
        student=request.user
    ).order_by('-submitted_at')[:5]
    
    # Get progress statistics
    total_courses = enrolled_courses.count()
    completed_assignments = AssignmentSubmission.objects.filter(
        student=request.user,
        status='graded'
    ).count()
    
    context = {
        'enrolled_courses': enrolled_courses,
        'recent_assignments': recent_assignments,
        'recent_submissions': recent_submissions,
        'total_courses': total_courses,
        'completed_assignments': completed_assignments,
        'current_time': timezone.now(),
    }
    return render(request, 'student_dashboard.html', context)


@login_required
def instructor_dashboard(request):
    """Instructor dashboard"""
    if request.user.role not in ['instructor', 'admin']:
        messages.error(request, 'Access denied. Instructor privileges required.')
        return redirect('dashboard')
    
    # Get instructor's courses
    courses = Course.objects.filter(instructor=request.user).order_by('-created_at')
    
    # Assignment statistics
    total_assignments = Assignment.objects.filter(course__instructor=request.user).count()
    pending_grades = AssignmentSubmission.objects.filter(
        assignment__course__instructor=request.user,
        status='submitted'
    ).count()
    
    # Recent assignments
    recent_assignments = Assignment.objects.filter(
        course__instructor=request.user
    ).order_by('-created_at')[:5]
    
    # Recent submissions
    recent_submissions = AssignmentSubmission.objects.filter(
        assignment__course__instructor=request.user
    ).order_by('-submitted_at')[:5]
    
    context = {
        'courses': courses,
        'total_assignments': total_assignments,
        'pending_grades': pending_grades,
        'recent_assignments': recent_assignments,
        'recent_submissions': recent_submissions,
        'current_time': timezone.now(),
    }
    return render(request, 'instructor_dashboard.html', context)


@login_required
def admin_dashboard(request):
    """Admin dashboard"""
    if request.user.role != 'admin':
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('dashboard')
    
    # System statistics
    total_users = User.objects.count()
    total_courses = Course.objects.count()
    total_assignments = Assignment.objects.count()
    total_enrollments = Enrollment.objects.count()
    
    user_stats = {
        'students': User.objects.filter(role='student').count(),
        'instructors': User.objects.filter(role='instructor').count(),
        'admins': User.objects.filter(role='admin').count()
    }
    
    course_stats = {
        'published': Course.objects.filter(is_published=True).count(),
        'draft': Course.objects.filter(is_published=False).count()
    }
    
    # Recent activity
    recent_users = User.objects.order_by('-date_joined')[:5]
    recent_courses = Course.objects.order_by('-created_at')[:5]
    recent_submissions = AssignmentSubmission.objects.order_by('-submitted_at')[:5]
    
    context = {
        'total_users': total_users,
        'total_courses': total_courses,
        'total_assignments': total_assignments,
        'total_enrollments': total_enrollments,
        'user_stats': user_stats,
        'course_stats': course_stats,
        'recent_users': recent_users,
        'recent_courses': recent_courses,
        'recent_submissions': recent_submissions,
        'current_time': timezone.now(),
    }
    return render(request, 'admin_dashboard.html', context)


def user_login(request):
    """User login"""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            messages.success(request, f'Welcome back, {user.username}!')
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password')
    
    return render(request, 'login.html')


@login_required
def user_logout(request):
    """User logout"""
    logout(request)
    messages.success(request, 'You have been logged out successfully')
    return redirect('index')


def user_register(request):
    """User registration"""
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        role = request.POST.get('role', 'student')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        
        # Check if username or email already exists
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists')
            return render(request, 'register.html')
        
        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already exists')
            return render(request, 'register.html')
        
        # Create user
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            role=role,
            first_name=first_name,
            last_name=last_name
        )
        
        messages.success(request, 'Account created successfully! Please log in.')
        return redirect('login')
    
    return render(request, 'register.html')


@login_required
def profile(request):
    """User profile page"""
    if request.method == 'POST':
        user = request.user
        user.first_name = request.POST.get('first_name', user.first_name)
        user.last_name = request.POST.get('last_name', user.last_name)
        user.email = request.POST.get('email', user.email)
        user.phone = request.POST.get('phone', user.phone)
        user.bio = request.POST.get('bio', user.bio)
        user.save()
        
        messages.success(request, 'Profile updated successfully!')
        return redirect('profile')
    
    return render(request, 'profile.html')


@login_required
def enroll_course(request, course_id):
    """Enroll in a course"""
    if request.user.role != 'student':
        messages.error(request, 'Only students can enroll in courses')
        return redirect('course_detail', course_id=course_id)
    
    course = get_object_or_404(Course, id=course_id)
    
    # Check if already enrolled
    if Enrollment.objects.filter(student=request.user, course=course).exists():
        messages.info(request, 'You are already enrolled in this course')
        return redirect('course_detail', course_id=course_id)
    
    # Create enrollment
    Enrollment.objects.create(student=request.user, course=course)
    messages.success(request, f'Successfully enrolled in {course.title}!')
    
    return redirect('course_detail', course_id=course_id)


@login_required
def purchase_course(request, course_id):
    """Purchase a course"""
    if request.user.role != 'student':
        messages.error(request, 'Only students can purchase courses')
        return redirect('course_detail', course_id=course_id)
    
    course = get_object_or_404(Course, id=course_id)
    
    # Check if already enrolled
    if Enrollment.objects.filter(student=request.user, course=course).exists():
        messages.info(request, 'You are already enrolled in this course')
        return redirect('course_detail', course_id=course_id)
    
    # Create purchase and enrollment
    purchase = Purchase.objects.create(
        student=request.user,
        course=course,
        amount=course.price
    )
    
    Enrollment.objects.create(student=request.user, course=course)
    messages.success(request, f'Successfully purchased {course.title}!')
    
    return redirect('course_detail', course_id=course_id)


@login_required
def create_course(request):
    """Create a new course"""
    if request.user.role not in ['instructor', 'admin']:
        messages.error(request, 'Only instructors can create courses')
        return redirect('dashboard')
    
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        category = request.POST.get('category', 'General')
        difficulty_level = request.POST.get('difficulty_level', 'Beginner')
        estimated_duration = request.POST.get('estimated_duration')
        price = request.POST.get('price', 0)
        is_published = request.POST.get('is_published') == 'on'
        
        course = Course.objects.create(
            title=title,
            description=description,
            instructor=request.user,
            category=category,
            difficulty_level=difficulty_level,
            estimated_duration=estimated_duration,
            price=float(price) if price else 0.0,
            is_published=is_published
        )
        
        messages.success(request, f'Course "{course.title}" created successfully!')
        return redirect('course_detail', course_id=course.id)
    
    return render(request, 'create_course.html')


@login_required
def add_lesson(request, course_id):
    """Add a lesson to a course"""
    course = get_object_or_404(Course, id=course_id)
    
    if request.user != course.instructor and request.user.role != 'admin':
        messages.error(request, 'Only the course instructor can add lessons')
        return redirect('course_detail', course_id=course_id)
    
    if request.method == 'POST':
        title = request.POST.get('title')
        content = request.POST.get('content')
        video_url = request.POST.get('video_url')
        duration = request.POST.get('duration')
        video_type = request.POST.get('video_type', 'youtube')
        is_preview = request.POST.get('is_preview') == 'on'
        
        lesson = Lesson.objects.create(
            title=title,
            content=content,
            course=course,
            video_url=video_url,
            duration=duration,
            video_type=video_type,
            is_preview=is_preview
        )
        
        messages.success(request, f'Lesson "{lesson.title}" added successfully!')
        return redirect('course_detail', course_id=course_id)
    
    return render(request, 'add_lesson.html', {'course': course})


@login_required
def add_assignment(request, course_id):
    """Add an assignment to a course"""
    course = get_object_or_404(Course, id=course_id)
    
    if request.user != course.instructor and request.user.role != 'admin':
        messages.error(request, 'Only the course instructor can add assignments')
        return redirect('course_detail', course_id=course_id)
    
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        due_date = request.POST.get('due_date')
        max_points = request.POST.get('max_points', 100)
        submission_type = request.POST.get('submission_type', 'file')
        allow_late_submission = request.POST.get('allow_late_submission') == 'on'
        
        assignment = Assignment.objects.create(
            title=title,
            description=description,
            course=course,
            due_date=due_date if due_date else None,
            max_points=int(max_points),
            submission_type=submission_type,
            allow_late_submission=allow_late_submission
        )
        
        messages.success(request, f'Assignment "{assignment.title}" created successfully!')
        return redirect('course_detail', course_id=course_id)
    
    return render(request, 'add_assignment.html', {'course': course})


@login_required
def submit_assignment(request, assignment_id):
    """Submit an assignment"""
    if request.user.role != 'student':
        messages.error(request, 'Only students can submit assignments')
        return redirect('dashboard')
    
    assignment = get_object_or_404(Assignment, id=assignment_id)
    
    # Check if user is enrolled
    enrollment = Enrollment.objects.filter(
        student=request.user,
        course=assignment.course
    ).first()
    
    if not enrollment:
        messages.error(request, 'You must be enrolled in this course to submit assignments')
        return redirect('course_detail', course_id=assignment.course.id)
    
    if request.method == 'POST':
        content = request.POST.get('content')
        
        # Handle file upload if provided
        file_path = None
        file_name = None
        if 'file' in request.FILES:
            uploaded_file = request.FILES['file']
            file_name = uploaded_file.name
            file_path = default_storage.save(f'submissions/{uuid.uuid4()}_{file_name}', uploaded_file)
        
        # Check if already submitted
        existing_submission = AssignmentSubmission.objects.filter(
            student=request.user,
            assignment=assignment
        ).first()
        
        if existing_submission:
            # Update existing submission
            existing_submission.content = content
            if file_path:
                existing_submission.file_path = file_path
                existing_submission.file_name = file_name
            existing_submission.submitted_at = timezone.now()
            existing_submission.save()
            messages.success(request, 'Assignment updated successfully!')
        else:
            # Create new submission
            AssignmentSubmission.objects.create(
                student=request.user,
                assignment=assignment,
                content=content,
                file_path=file_path,
                file_name=file_name
            )
            messages.success(request, 'Assignment submitted successfully!')
        
        return redirect('course_detail', course_id=assignment.course.id)
    
    return render(request, 'submit_assignment.html', {'assignment': assignment})


@login_required
def assignment_detail(request, assignment_id):
    """Assignment detail view"""
    assignment = get_object_or_404(Assignment, id=assignment_id)
    
    # Get user's submission if they're a student
    user_submission = None
    if request.user.role == 'student':
        user_submission = AssignmentSubmission.objects.filter(
            student=request.user,
            assignment=assignment
        ).first()
    
    # Get all submissions for instructors/admins
    submissions = []
    total_submissions = 0
    pending_submissions = 0
    graded_submissions = 0
    late_submissions = 0
    
    if request.user.role in ['instructor', 'admin'] and (
        request.user == assignment.course.instructor or request.user.role == 'admin'
    ):
        submissions = AssignmentSubmission.objects.filter(assignment=assignment).order_by('-submitted_at')
        total_submissions = submissions.count()
        pending_submissions = submissions.filter(status='submitted').count()
        graded_submissions = submissions.filter(status='graded').count()
        late_submissions = submissions.filter(is_late=True).count()
    
    return render(request, 'assignment_detail.html', {
        'assignment': assignment,
        'user_submission': user_submission,
        'submissions': submissions,
        'total_submissions': total_submissions,
        'pending_submissions': pending_submissions,
        'graded_submissions': graded_submissions,
        'late_submissions': late_submissions,
        'current_time': timezone.now()
    })


@login_required
def grade_assignment(request, assignment_id, submission_id):
    """Grade an assignment submission"""
    assignment = get_object_or_404(Assignment, id=assignment_id)
    submission = get_object_or_404(AssignmentSubmission, id=submission_id, assignment=assignment)
    
    if request.user != assignment.course.instructor and request.user.role != 'admin':
        messages.error(request, 'Only the course instructor can grade assignments')
        return redirect('course_detail', course_id=assignment.course.id)
    
    if request.method == 'POST':
        grade = request.POST.get('grade')
        feedback = request.POST.get('feedback')
        
        submission.grade = int(grade) if grade else None
        submission.feedback = feedback
        submission.status = 'graded'
        submission.save()
        
        messages.success(request, f'Assignment graded successfully! Grade: {grade}')
        return redirect('assignment_detail', assignment_id=assignment.id)
    
    return render(request, 'assignment_detail.html', {
        'assignment': assignment,
        'submission': submission
    })


# Admin Views
@login_required
def admin_users(request):
    """Admin user management"""
    if request.user.role != 'admin':
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('dashboard')
    
    users = User.objects.all().order_by('-date_joined')
    
    # Pagination
    paginator = Paginator(users, 10)
    page_number = request.GET.get('page')
    users = paginator.get_page(page_number)
    
    return render(request, 'admin_users.html', {'users': users})


@login_required
def admin_courses(request):
    """Admin course management"""
    if request.user.role != 'admin':
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('dashboard')
    
    courses = Course.objects.all().order_by('-created_at')
    
    # Pagination
    paginator = Paginator(courses, 10)
    page_number = request.GET.get('page')
    courses = paginator.get_page(page_number)
    
    return render(request, 'admin_courses.html', {'courses': courses})


@login_required
def admin_assignments(request):
    """Admin assignment management"""
    if request.user.role != 'admin':
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('dashboard')
    
    assignments = Assignment.objects.all().order_by('-created_at')
    
    # Pagination
    paginator = Paginator(assignments, 10)
    page_number = request.GET.get('page')
    assignments = paginator.get_page(page_number)
    
    return render(request, 'admin_assignments.html', {
        'assignments': assignments,
        'current_time': timezone.now()
    })


@login_required
def admin_pending_grades(request):
    """Admin pending grades management"""
    if request.user.role != 'admin':
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('dashboard')
    
    pending_submissions = AssignmentSubmission.objects.filter(
        status='submitted'
    ).order_by('-submitted_at')
    
    # Pagination
    paginator = Paginator(pending_submissions, 10)
    page_number = request.GET.get('page')
    pending_submissions = paginator.get_page(page_number)
    
    return render(request, 'admin_pending_grades.html', {
        'pending_submissions': pending_submissions,
        'current_time': timezone.now()
    })


@login_required
def admin_analytics(request):
    """Admin analytics dashboard"""
    if request.user.role != 'admin':
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('dashboard')
    
    # Analytics data
    analytics_data = {
        'total_users': User.objects.count(),
        'total_courses': Course.objects.count(),
        'total_assignments': Assignment.objects.count(),
        'total_enrollments': Enrollment.objects.count(),
        'user_growth': User.objects.filter(date_joined__gte=timezone.now().replace(day=1)).count(),
        'course_growth': Course.objects.filter(created_at__gte=timezone.now().replace(day=1)).count(),
    }
    
    return render(request, 'admin_analytics.html', analytics_data)


@login_required
def admin_settings(request):
    """Admin settings"""
    if request.user.role != 'admin':
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('dashboard')
    
    return render(request, 'admin_settings.html')


# Additional missing views
@login_required
def settings(request):
    """User settings page"""
    return render(request, 'settings.html')


@login_required
def upload_profile_image(request):
    """Upload profile image"""
    if request.method == 'POST':
        if 'profile_image' in request.FILES:
            uploaded_file = request.FILES['profile_image']
            file_name = f"{uuid.uuid4()}_{uploaded_file.name}"
            file_path = default_storage.save(f'profiles/{file_name}', uploaded_file)
            
            request.user.profile_image = file_path
            request.user.save()
            messages.success(request, 'Profile image updated successfully!')
        else:
            messages.error(request, 'No file selected')
    
    return redirect('profile')


@login_required
def update_profile(request):
    """Update user profile"""
    if request.method == 'POST':
        request.user.first_name = request.POST.get('first_name', '')
        request.user.last_name = request.POST.get('last_name', '')
        request.user.email = request.POST.get('email', '')
        request.user.phone = request.POST.get('phone', '')
        request.user.bio = request.POST.get('bio', '')
        request.user.save()
        messages.success(request, 'Profile updated successfully!')
    
    return redirect('profile')


@login_required
def change_password(request):
    """Change user password"""
    if request.method == 'POST':
        current_password = request.POST.get('current_password')
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')
        
        if not request.user.check_password(current_password):
            messages.error(request, 'Current password is incorrect')
        elif new_password != confirm_password:
            messages.error(request, 'New passwords do not match')
        elif len(new_password) < 8:
            messages.error(request, 'Password must be at least 8 characters long')
        else:
            request.user.set_password(new_password)
            request.user.save()
            messages.success(request, 'Password changed successfully!')
    
    return redirect('profile')


@login_required
def update_account_settings(request):
    """Update account settings"""
    if request.method == 'POST':
        request.user.profile_public = request.POST.get('profile_public') == 'on'
        request.user.show_email = request.POST.get('show_email') == 'on'
        request.user.show_activity = request.POST.get('show_activity') == 'on'
        request.user.theme = request.POST.get('theme', 'light')
        request.user.language = request.POST.get('language', 'en')
        request.user.timezone = request.POST.get('timezone', 'UTC')
        request.user.save()
        messages.success(request, 'Account settings updated successfully!')
    
    return redirect('settings')


@login_required
def update_privacy_settings(request):
    """Update privacy settings"""
    if request.method == 'POST':
        request.user.profile_public = request.POST.get('profile_public') == 'on'
        request.user.show_email = request.POST.get('show_email') == 'on'
        request.user.show_activity = request.POST.get('show_activity') == 'on'
        request.user.save()
        messages.success(request, 'Privacy settings updated successfully!')
    
    return redirect('settings')


@login_required
def update_notification_settings(request):
    """Update notification settings"""
    if request.method == 'POST':
        request.user.email_course_updates = request.POST.get('email_course_updates') == 'on'
        request.user.email_assignments = request.POST.get('email_assignments') == 'on'
        request.user.email_messages = request.POST.get('email_messages') == 'on'
        request.user.email_marketing = request.POST.get('email_marketing') == 'on'
        request.user.push_notifications = request.POST.get('push_notifications') == 'on'
        request.user.push_reminders = request.POST.get('push_reminders') == 'on'
        request.user.save()
        messages.success(request, 'Notification settings updated successfully!')
    
    return redirect('settings')


@login_required
def update_appearance_settings(request):
    """Update appearance settings"""
    if request.method == 'POST':
        request.user.theme = request.POST.get('theme', 'light')
        request.user.language = request.POST.get('language', 'en')
        request.user.timezone = request.POST.get('timezone', 'UTC')
        request.user.save()
        messages.success(request, 'Appearance settings updated successfully!')
    
    return redirect('settings')


@login_required
def update_preferences(request):
    """Update learning preferences"""
    if request.method == 'POST':
        request.user.auto_play_videos = request.POST.get('auto_play_videos') == 'on'
        request.user.show_transcripts = request.POST.get('show_transcripts') == 'on'
        request.user.enable_subtitles = request.POST.get('enable_subtitles') == 'on'
        request.user.save()
        messages.success(request, 'Learning preferences updated successfully!')
    
    return redirect('settings')


@login_required
def instructor_assignments(request):
    """Instructor assignments view"""
    if request.user.role not in ['instructor', 'admin']:
        messages.error(request, 'Access denied. Instructor privileges required.')
        return redirect('dashboard')
    
    # Get assignments for instructor's courses
    assignments = Assignment.objects.filter(course__instructor=request.user).order_by('-created_at')
    
    # Pagination
    paginator = Paginator(assignments, 10)
    page_number = request.GET.get('page')
    assignments = paginator.get_page(page_number)
    
    return render(request, 'instructor_assignments.html', {
        'assignments': assignments,
        'current_time': timezone.now()
    })


@login_required
def instructor_pending_grades(request):
    """Instructor pending grades view"""
    if request.user.role not in ['instructor', 'admin']:
        messages.error(request, 'Access denied. Instructor privileges required.')
        return redirect('dashboard')
    
    # Get pending submissions for instructor's courses
    pending_submissions = AssignmentSubmission.objects.filter(
        assignment__course__instructor=request.user,
        status='submitted'
    ).order_by('-submitted_at')
    
    # Pagination
    paginator = Paginator(pending_submissions, 10)
    page_number = request.GET.get('page')
    pending_submissions = paginator.get_page(page_number)
    
    return render(request, 'instructor_pending_grades.html', {
        'pending_submissions': pending_submissions,
        'current_time': timezone.now()
    })


@login_required
def admin_create_user(request):
    """Admin create user"""
    if request.user.role != 'admin':
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        role = request.POST.get('role')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists')
        elif User.objects.filter(email=email).exists():
            messages.error(request, 'Email already exists')
        else:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                role=role,
                first_name=first_name,
                last_name=last_name
            )
            messages.success(request, f'User {username} created successfully!')
            return redirect('admin_users')
    
    return render(request, 'admin_create_user.html')


@login_required
def admin_edit_user(request, user_id):
    """Admin edit user"""
    if request.user.role != 'admin':
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('dashboard')
    
    user = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        user.username = request.POST.get('username')
        user.email = request.POST.get('email')
        user.role = request.POST.get('role')
        user.first_name = request.POST.get('first_name')
        user.last_name = request.POST.get('last_name')
        
        new_password = request.POST.get('password')
        if new_password:
            user.set_password(new_password)
        
        user.save()
        messages.success(request, f'User {user.username} updated successfully!')
        return redirect('admin_users')
    
    return render(request, 'admin_edit_user.html', {'user': user})


@login_required
def admin_delete_user(request, user_id):
    """Admin delete user"""
    if request.user.role != 'admin':
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('dashboard')
    
    user = get_object_or_404(User, id=user_id)
    
    # Prevent deleting self
    if user.id == request.user.id:
        messages.error(request, 'Cannot delete your own account')
        return redirect('admin_users')
    
    # Handle instructor deletion
    if user.role == 'instructor':
        # Check if instructor has courses
        instructor_courses = Course.objects.filter(instructor=user)
        if instructor_courses.exists():
            # Get another instructor to transfer courses to
            other_instructor = User.objects.filter(
                role='instructor'
            ).exclude(id=user.id).first()
            
            if other_instructor:
                # Transfer courses to another instructor
                instructor_courses.update(instructor=other_instructor)
                messages.success(request, f'Instructor deleted successfully! {instructor_courses.count()} courses transferred to {other_instructor.username}.')
            else:
                # No other instructor available, delete courses
                for course in instructor_courses:
                    # Delete course assignments first
                    for assignment in course.assignments.all():
                        # Delete assignment submissions
                        assignment.submissions.all().delete()
                        assignment.delete()
                    
                    # Delete course enrollments
                    course.enrollments.all().delete()
                    
                    # Delete course lessons
                    course.lessons.all().delete()
                    
                    course.delete()
                messages.success(request, f'Instructor deleted successfully! {instructor_courses.count()} courses were also deleted.')
        else:
            messages.success(request, 'Instructor deleted successfully!')
    
    # Handle student deletion
    elif user.role == 'student':
        # Delete student submissions
        AssignmentSubmission.objects.filter(student=user).delete()
        
        # Delete student enrollments
        Enrollment.objects.filter(student=user).delete()
        
        # Delete student purchases
        Purchase.objects.filter(student=user).delete()
        
        messages.success(request, 'Student deleted successfully!')
    
    # Delete the user
    user.delete()
    return redirect('admin_users')


@login_required
def admin_transfer_courses(request, user_id):
    """Admin transfer courses"""
    if request.user.role != 'admin':
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('dashboard')
    
    user = get_object_or_404(User, id=user_id)
    
    if user.role != 'instructor':
        messages.error(request, 'Only instructors have courses to transfer')
        return redirect('admin_users')
    
    instructor_courses = Course.objects.filter(instructor=user)
    
    if request.method == 'POST':
        new_instructor_id = request.POST.get('new_instructor_id')
        selected_course_ids = request.POST.getlist('selected_courses')
        
        if not new_instructor_id:
            messages.error(request, 'Please select an instructor to transfer courses to')
            return redirect('admin_transfer_courses', user_id=user_id)
        
        if not selected_course_ids:
            messages.error(request, 'Please select at least one course to transfer')
            return redirect('admin_transfer_courses', user_id=user_id)
        
        new_instructor = get_object_or_404(User, id=new_instructor_id)
        if new_instructor.role != 'instructor':
            messages.error(request, 'Invalid instructor selected')
            return redirect('admin_transfer_courses', user_id=user_id)
        
        # Transfer only selected courses
        selected_courses = Course.objects.filter(
            id__in=selected_course_ids,
            instructor=user
        )
        
        if selected_courses.exists():
            selected_courses.update(instructor=new_instructor)
            messages.success(request, f'Successfully transferred {selected_courses.count()} course(s) to {new_instructor.username}')
        else:
            messages.error(request, 'No valid courses found to transfer')
        
        return redirect('admin_users')
    
    # Get other instructors
    other_instructors = User.objects.filter(
        role='instructor'
    ).exclude(id=user.id)
    
    return render(request, 'admin_transfer_courses.html', {
        'user': user,
        'courses': instructor_courses,
        'other_instructors': other_instructors
    })


def download_assignment(request, assignment_id):
    """Download assignment file"""
    assignment = get_object_or_404(Assignment, id=assignment_id)
    
    if not assignment.assignment_file:
        messages.error(request, 'No file available for download')
        return redirect('assignment_detail', assignment_id=assignment_id)
    
    # Check if user has access
    if request.user.role not in ['instructor', 'admin'] and not Enrollment.objects.filter(
        student=request.user, course=assignment.course
    ).exists():
        messages.error(request, 'Access denied')
        return redirect('assignment_detail', assignment_id=assignment_id)
    
    response = HttpResponse(assignment.assignment_file.read(), content_type='application/octet-stream')
    response['Content-Disposition'] = f'attachment; filename="{assignment.assignment_file_name or "assignment_file"}"'
    return response


def download_submission(request, submission_id):
    """Download submission file"""
    submission = get_object_or_404(AssignmentSubmission, id=submission_id)
    
    if not submission.file_path:
        messages.error(request, 'No file available for download')
        return redirect('assignment_detail', assignment_id=submission.assignment.id)
    
    # Check if user has access
    if request.user.role not in ['instructor', 'admin'] and submission.student != request.user:
        messages.error(request, 'Access denied')
        return redirect('assignment_detail', assignment_id=submission.assignment.id)
    
    response = HttpResponse(submission.file_path.read(), content_type='application/octet-stream')
    response['Content-Disposition'] = f'attachment; filename="{submission.file_name or "submission_file"}"'
    return response


@login_required
def payment_success(request, course_id):
    """Payment success page"""
    course = get_object_or_404(Course, id=course_id)
    
    # Create purchase record
    purchase, created = Purchase.objects.get_or_create(
        student=request.user,
        course=course,
        defaults={'amount': course.price, 'payment_status': 'completed'}
    )
    
    if created:
        messages.success(request, f'Payment successful! You now have access to {course.title}.')
    else:
        messages.info(request, f'You already have access to {course.title}.')
    
    return render(request, 'payment_success.html', {
        'course': course,
        'purchase': purchase
    })