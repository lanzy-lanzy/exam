from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from exams.models import Exam, ExamAttempt, AttemptItem
from testbank.models import Question
import random

class Command(BaseCommand):
    help = 'Populate the database with sample exam submissions for testing'

    def handle(self, *args, **options):
        User = get_user_model()
        
        # Get test users
        try:
            instructor = User.objects.get(username='instructor1')
            student1 = User.objects.get(username='student1')
            student2 = User.objects.get(username='student2')
        except User.DoesNotExist:
            self.stdout.write(self.style.ERROR('Required test users not found. Please run populate_exams first.'))
            return
        
        # Get test exams
        exams = Exam.objects.filter(created_by=instructor)
        if not exams.exists():
            self.stdout.write(self.style.ERROR('No exams found. Please run populate_exams first.'))
            return
        
        exam = exams.first()
        
        # Get some questions for this exam's template topics
        questions = Question.objects.filter(
            topic__in=exam.template.specification_cells.values_list('topic', flat=True),
            created_by=instructor
        )[:10]  # Get first 10 questions
        
        if not questions.exists():
            self.stdout.write(self.style.ERROR('No questions found for exam template topics.'))
            return
        
        # Create sample exam attempts
        attempt1 = ExamAttempt.objects.create(
            exam=exam,
            student=student1,
            started_at=timezone.now() - timezone.timedelta(hours=1),
            completed_at=timezone.now() - timezone.timedelta(minutes=30),
            score=85.50,
            is_submitted=True
        )
        
        attempt2 = ExamAttempt.objects.create(
            exam=exam,
            student=student2,
            started_at=timezone.now() - timezone.timedelta(hours=2),
            completed_at=timezone.now() - timezone.timedelta(minutes=90),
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
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully populated database with sample exam submissions.\n'
                f'Created 2 exam attempts with answers for {exam.title}\n'
                f'Instructor login: instructor1 / password123\n'
                f'Student logins: student1 / password123, student2 / password123'
            )
        )