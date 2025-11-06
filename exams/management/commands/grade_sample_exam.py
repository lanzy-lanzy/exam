from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from exams.models import ExamAttempt, AttemptItem

class Command(BaseCommand):
    help = 'Grade a sample exam submission for testing purposes'

    def add_arguments(self, parser):
        parser.add_argument('--attempt-id', type=int, help='ID of the exam attempt to grade')
        parser.add_argument('--auto-grade', action='store_true', help='Automatically grade all ungraded attempts')

    def handle(self, *args, **options):
        User = get_user_model()
        
        if options['auto_grade']:
            # Automatically grade all ungraded attempts
            ungraded_attempts = ExamAttempt.objects.filter(is_graded=False, is_submitted=True)
            self.stdout.write(f'Found {ungraded_attempts.count()} ungraded attempts')
            
            for attempt in ungraded_attempts:
                self.grade_attempt(attempt)
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'Successfully graded {ungraded_attempts.count()} exam attempts'
                )
            )
            return
        
        if options['attempt_id']:
            try:
                attempt = ExamAttempt.objects.get(id=options['attempt_id'])
                self.grade_attempt(attempt)
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Successfully graded exam attempt ID {attempt.id}'
                    )
                )
            except ExamAttempt.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(
                        f'Exam attempt with ID {options["attempt_id"]} does not exist'
                    )
                )
            return
        
        # Show available ungraded attempts
        ungraded_attempts = ExamAttempt.objects.filter(is_graded=False, is_submitted=True)
        if ungraded_attempts.exists():
            self.stdout.write('Available ungraded exam attempts:')
            for attempt in ungraded_attempts:
                self.stdout.write(
                    f'  ID: {attempt.id} | Exam: {attempt.exam.title} | Student: {attempt.student.username}'
                )
            self.stdout.write('\nUse --attempt-id <id> to grade a specific attempt')
            self.stdout.write('Use --auto-grade to grade all ungraded attempts')
        else:
            self.stdout.write('No ungraded exam attempts found')
    
    def grade_attempt(self, attempt):
        """Grade an exam attempt by assigning points to each item"""
        items = attempt.items.all()
        
        total_points = 0
        earned_points = 0
        
        for item in items:
            # Assign points (70-100% of question value for demo)
            max_points = float(item.question.points)
            awarded_points = max_points * (0.7 + 0.3 * (item.id % 3) / 2)  # Varying scores for demo
            awarded_points = round(awarded_points, 2)
            
            item.points_awarded = awarded_points
            item.instructor_notes = f"Good answer demonstrating understanding of {item.question.topic.name}"
            item.save()
            
            total_points += max_points
            earned_points += awarded_points
        
        # Calculate and save overall score
        if total_points > 0:
            attempt.score = round((earned_points / total_points) * 100, 2)
        else:
            attempt.score = 0
            
        attempt.is_graded = True
        attempt.save()