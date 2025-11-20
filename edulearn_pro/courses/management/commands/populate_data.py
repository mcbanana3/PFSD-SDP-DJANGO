from django.core.management.base import BaseCommand
from courses.models import User, Course, Lesson, Assignment, AssignmentSubmission, Enrollment, Purchase
from django.utils import timezone
from decimal import Decimal


class Command(BaseCommand):
    help = 'Populate database with sample data'

    def handle(self, *args, **options):
        # Create sample users
        self.stdout.write('Creating sample users...')
        
        # Create instructor
        instructor, created = User.objects.get_or_create(
            username='instructor1',
            defaults={
                'email': 'instructor1@example.com',
                'role': 'instructor',
                'first_name': 'John',
                'last_name': 'Doe',
                'is_active': True
            }
        )
        if created:
            instructor.set_password('password')
            instructor.save()
            self.stdout.write(f'Created instructor: {instructor.username}')
        
        # Create student
        student, created = User.objects.get_or_create(
            username='student1',
            defaults={
                'email': 'student1@example.com',
                'role': 'student',
                'first_name': 'Jane',
                'last_name': 'Smith',
                'is_active': True
            }
        )
        if created:
            student.set_password('password')
            student.save()
            self.stdout.write(f'Created student: {student.username}')
        
        # Create sample courses
        self.stdout.write('Creating sample courses...')
        
        course1, created = Course.objects.get_or_create(
            title='Python Programming Basics',
            defaults={
                'description': 'Learn the fundamentals of Python programming language from scratch. This course covers variables, data types, control structures, functions, and object-oriented programming.',
                'instructor': instructor,
                'is_published': True,
                'category': 'Programming',
                'difficulty_level': 'Beginner',
                'estimated_duration': '20 hours',
                'price': Decimal('49.99'),
                'rating': 4.8,
                'total_ratings': 150,
                'thumbnail_url': 'https://images.unsplash.com/photo-1516321318423-f06f85e504b3?w=400&h=200&fit=crop'
            }
        )
        if created:
            self.stdout.write(f'Created course: {course1.title}')
        
        course2, created = Course.objects.get_or_create(
            title='Web Development with Django',
            defaults={
                'description': 'Master web development using Django framework. Build dynamic web applications with database integration, user authentication, and deployment.',
                'instructor': instructor,
                'is_published': True,
                'category': 'Web Development',
                'difficulty_level': 'Intermediate',
                'estimated_duration': '30 hours',
                'price': Decimal('79.99'),
                'rating': 4.9,
                'total_ratings': 89,
                'thumbnail_url': 'https://images.unsplash.com/photo-1517077304055-6e89abbf09b0?w=400&h=200&fit=crop'
            }
        )
        if created:
            self.stdout.write(f'Created course: {course2.title}')
        
        course3, created = Course.objects.get_or_create(
            title='Data Science Fundamentals',
            defaults={
                'description': 'Introduction to data science using Python. Learn data analysis, visualization, machine learning basics, and statistical concepts.',
                'instructor': instructor,
                'is_published': True,
                'category': 'Data Science',
                'difficulty_level': 'Advanced',
                'estimated_duration': '40 hours',
                'price': Decimal('99.99'),
                'rating': 4.7,
                'total_ratings': 67,
                'thumbnail_url': 'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=400&h=200&fit=crop'
            }
        )
        if created:
            self.stdout.write(f'Created course: {course3.title}')
        
        # Create sample lessons
        self.stdout.write('Creating sample lessons...')
        
        lesson1, created = Lesson.objects.get_or_create(
            title='Introduction to Python',
            course=course1,
            defaults={
                'content': 'Welcome to Python programming! In this lesson, we will cover the basics of Python syntax, variables, and data types.',
                'video_url': 'https://www.youtube.com/watch?v=kqtD5dpb9h8',
                'video_type': 'youtube',
                'duration': '15 minutes',
                'order_index': 1,
                'is_preview': True
            }
        )
        if created:
            self.stdout.write(f'Created lesson: {lesson1.title}')
        
        lesson2, created = Lesson.objects.get_or_create(
            title='Variables and Data Types',
            course=course1,
            defaults={
                'content': 'Learn about Python variables and different data types including strings, numbers, and booleans.',
                'video_url': 'https://www.youtube.com/watch?v=cQT33yu9pY8',
                'video_type': 'youtube',
                'duration': '20 minutes',
                'order_index': 2
            }
        )
        if created:
            self.stdout.write(f'Created lesson: {lesson2.title}')
        
        # Create sample assignments
        self.stdout.write('Creating sample assignments...')
        
        assignment1, created = Assignment.objects.get_or_create(
            title='Python Basics Assignment',
            course=course1,
            defaults={
                'description': 'Complete the following Python exercises to practice basic concepts.',
                'max_points': 100,
                'due_date': timezone.now() + timezone.timedelta(days=7),
                'submission_type': 'both',
                'allow_late_submission': True,
                'late_penalty_percentage': 10.0
            }
        )
        if created:
            self.stdout.write(f'Created assignment: {assignment1.title}')
        
        # Create sample enrollment
        self.stdout.write('Creating sample enrollment...')
        
        enrollment, created = Enrollment.objects.get_or_create(
            student=student,
            course=course1,
            defaults={
                'progress': 25
            }
        )
        if created:
            self.stdout.write(f'Created enrollment: {student.username} -> {course1.title}')
        
        # Create sample purchase
        self.stdout.write('Creating sample purchase...')
        
        purchase, created = Purchase.objects.get_or_create(
            student=student,
            course=course1,
            defaults={
                'amount': course1.price,
                'status': 'completed'
            }
        )
        if created:
            self.stdout.write(f'Created purchase: {student.username} -> {course1.title}')
        
        self.stdout.write(self.style.SUCCESS('Sample data created successfully!'))
        self.stdout.write('You can now login with:')
        self.stdout.write('- Admin: admin / password')
        self.stdout.write('- Instructor: instructor1 / password')
        self.stdout.write('- Student: student1 / password')
