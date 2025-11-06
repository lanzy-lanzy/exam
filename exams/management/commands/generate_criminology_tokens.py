from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from exams.models import Exam, ExamToken
import uuid
from datetime import timedelta

class Command(BaseCommand):
    help = 'Generate exam tokens for Criminology students'

    def handle(self, *args, **options):
        User = get_user_model()
        
        # Get the criminology instructor
        try:
            instructor = User.objects.get(username='criminology_prof')
        except User.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(
                    'Criminology instructor not found. Please run "populate_criminology" command first.'
                )
            )
            return
        
        # Get students
        try:
            student1 = User.objects.get(username='crim_student1')
            student2 = User.objects.get(username='crim_student2')
        except User.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(
                    'Criminology students not found. Please run "populate_criminology" command first.'
                )
            )
            return
        
        # Get exams
        try:
            midterm_exam = Exam.objects.get(title='Criminology 101 - Midterm Exam')
            final_exam = Exam.objects.get(title='Criminology 101 - Final Exam')
        except Exam.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(
                    'Criminology exams not found. Please run "generate_criminology_exams" command first.'
                )
            )
            return
        
        # Generate tokens for midterm exam
        students = [student1, student2]
        exams = [midterm_exam, final_exam]
        
        tokens_created = 0
        for exam in exams:
            for student in students:
                token, created = ExamToken.objects.get_or_create(
                    exam=exam,
                    student=student,
                    defaults={
                        'token': str(uuid.uuid4()),
                        'expires_at': timezone.now() + timedelta(days=7)  # Tokens valid for 7 days
                    }
                )
                
                if created:
                    tokens_created += 1
                    self.stdout.write(f'Created token for {student.username} for {exam.title}')
                else:
                    self.stdout.write(f'Token already exists for {student.username} for {exam.title}')
        
        self.stdout.write(
            self.style.SUCCESS(
                f'\nSuccessfully generated {tokens_created} exam tokens!\n'
                'Students can now access the exams using these tokens.\n'
                'Login credentials:\n'
                'Instructor: criminology_prof / password123\n'
                'Student 1: crim_student1 / password123\n'
                'Student 2: crim_student2 / password123'
            )
        )