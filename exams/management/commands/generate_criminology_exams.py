from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from exams.models import Exam
from testspecs.models import TestTemplate
from datetime import timedelta

class Command(BaseCommand):
    help = 'Generate sample Criminology exams using the created templates'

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
        
        # Get templates
        try:
            midterm_template = TestTemplate.objects.get(name='Criminology Midterm Exam Template')
            final_template = TestTemplate.objects.get(name='Criminology Final Exam Template')
        except TestTemplate.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(
                    'Criminology templates not found. Please run "populate_criminology_templates" command first.'
                )
            )
            return
        
        # Create midterm exam
        midterm_exam, created = Exam.objects.get_or_create(
            title='Criminology 101 - Midterm Exam',
            defaults={
                'description': 'Midterm examination covering classical criminology, criminal law, and criminal procedure',
                'template': midterm_template,
                'created_by': instructor,
                'duration_minutes': 90,
                'scheduled_at': timezone.now() + timedelta(days=7)
            }
        )
        
        if created:
            self.stdout.write(f'Created midterm exam: {midterm_exam.title}')
        else:
            self.stdout.write(f'Midterm exam already exists: {midterm_exam.title}')
        
        # Create final exam
        final_exam, created = Exam.objects.get_or_create(
            title='Criminology 101 - Final Exam',
            defaults={
                'description': 'Final examination covering all course topics',
                'template': final_template,
                'created_by': instructor,
                'duration_minutes': 120,
                'scheduled_at': timezone.now() + timedelta(days=30)
            }
        )
        
        if created:
            self.stdout.write(f'Created final exam: {final_exam.title}')
        else:
            self.stdout.write(f'Final exam already exists: {final_exam.title}')
        
        self.stdout.write(
            self.style.SUCCESS(
                '\nSuccessfully generated Criminology exams!\n'
                'You can now generate tokens for students to access these exams.\n'
                'Midterm: Criminology 101 - Midterm Exam\n'
                'Final: Criminology 101 - Final Exam'
            )
        )