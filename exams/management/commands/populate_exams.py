from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from exams.models import Exam, ExamToken, ExamAttempt, AttemptItem
from testspecs.models import TestTemplate
from testbank.models import Question
import uuid
from datetime import timedelta
import random

class Command(BaseCommand):
    help = 'Populate the database with sample exams and tokens for testing'

    def handle(self, *args, **options):
        User = get_user_model()
        
        # Get or create test users
        instructor, created = User.objects.get_or_create(
            username='instructor1',
            defaults={
                'email': 'instructor1@example.com',
                'role': 'instructor',
                'first_name': 'John',
                'last_name': 'Instructor'
            }
        )
        if created:
            instructor.set_password('password123')
            instructor.save()
            self.stdout.write(f'Created instructor user: {instructor.username}')
        
        student1, created = User.objects.get_or_create(
            username='student1',
            defaults={
                'email': 'student1@example.com',
                'role': 'student',
                'first_name': 'Alice',
                'last_name': 'Student'
            }
        )
        if created:
            student1.set_password('password123')
            student1.save()
            self.stdout.write(f'Created student user: {student1.username}')
        
        student2, created = User.objects.get_or_create(
            username='student2',
            defaults={
                'email': 'student2@example.com',
                'role': 'student',
                'first_name': 'Bob',
                'last_name': 'Student'
            }
        )
        if created:
            student2.set_password('password123')
            student2.save()
            self.stdout.write(f'Created student user: {student2.username}')
        
        # Get or create a test template
        template, created = TestTemplate.objects.get_or_create(
            name='Sample Midterm Template',
            defaults={
                'description': 'A sample template for testing purposes',
                'created_by': instructor
            }
        )
        if created:
            self.stdout.write(f'Created test template: {template.name}')
        
        # Create sample exams
        exam1, created = Exam.objects.get_or_create(
            title='Sample Midterm Exam',
            defaults={
                'description': 'A sample midterm exam for testing',
                'template': template,
                'created_by': instructor,
                'duration_minutes': 60
            }
        )
        if created:
            self.stdout.write(f'Created exam: {exam1.title}')
        
        exam2, created = Exam.objects.get_or_create(
            title='Sample Final Exam',
            defaults={
                'description': 'A sample final exam for testing',
                'template': template,
                'created_by': instructor,
                'duration_minutes': 120
            }
        )
        if created:
            self.stdout.write(f'Created exam: {exam2.title}')
        
        # Create exam tokens for students
        token1, created = ExamToken.objects.get_or_create(
            exam=exam1,
            student=student1,
            defaults={
                'token': str(uuid.uuid4()),
                'expires_at': timezone.now() + timedelta(hours=24)
            }
        )
        if created:
            self.stdout.write(f'Created token for {student1.username} for {exam1.title}')
        
        token2, created = ExamToken.objects.get_or_create(
            exam=exam1,
            student=student2,
            defaults={
                'token': str(uuid.uuid4()),
                'expires_at': timezone.now() + timedelta(hours=24)
            }
        )
        if created:
            self.stdout.write(f'Created token for {student2.username} for {exam1.title}')
        
        token3, created = ExamToken.objects.get_or_create(
            exam=exam2,
            student=student1,
            defaults={
                'token': str(uuid.uuid4()),
                'expires_at': timezone.now() + timedelta(hours=48)
            }
        )
        if created:
            self.stdout.write(f'Created token for {student1.username} for {exam2.title}')
        
        # Create sample exam attempts (submissions)
        # Get some questions for the exams
        questions = Question.objects.filter(created_by=instructor)[:5]
        
        if questions.exists():
            # Create sample exam attempts
            attempt1 = ExamAttempt.objects.create(
                exam=exam1,
                student=student1,
                started_at=timezone.now() - timedelta(hours=1),
                completed_at=timezone.now() - timedelta(minutes=30),
                score=85.50,
                is_submitted=True
            )
            
            attempt2 = ExamAttempt.objects.create(
                exam=exam1,
                student=student2,
                started_at=timezone.now() - timedelta(hours=2),
                completed_at=timezone.now() - timedelta(minutes=90),
                score=92.75,
                is_submitted=True
            )
            
            # Create attempt items (answers) for attempt1
            for i, question in enumerate(questions):
                AttemptItem.objects.create(
                    attempt=attempt1,
                    question=question,
                    answer_text=f"This is a sample answer for question {i+1}. The student has provided a detailed response showing their understanding of the topic.",
                    is_correct=random.choice([True, False, None]),
                    points_awarded=random.uniform(0, float(question.points))
                )
            
            # Create attempt items (answers) for attempt2
            for i, question in enumerate(questions):
                AttemptItem.objects.create(
                    attempt=attempt2,
                    question=question,
                    answer_text=f"Another sample answer for question {i+1}. This student has demonstrated excellent knowledge of the subject matter.",
                    is_correct=random.choice([True, False, None]),
                    points_awarded=random.uniform(0, float(question.points))
                )
            
            self.stdout.write(f'Created sample exam attempts with answers')
        
        self.stdout.write(
            self.style.SUCCESS(
                'Successfully populated database with sample exams, tokens, and submissions.\n'
                'Instructor login: instructor1 / password123\n'
                'Student logins: student1 / password123, student2 / password123'
            )
        )