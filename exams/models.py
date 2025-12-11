from django.db import models
from accounts.models import User
from testbank.models import Question
from testspecs.models import TestTemplate

class Exam(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    template = models.ForeignKey(TestTemplate, on_delete=models.CASCADE, related_name='exams')
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='exams')
    course = models.ForeignKey('Course', on_delete=models.SET_NULL, null=True, blank=True, related_name='exams')
    created_at = models.DateTimeField(auto_now_add=True)
    scheduled_at = models.DateTimeField(null=True, blank=True)
    duration_minutes = models.IntegerField(default=60)
    passing_score = models.DecimalField(max_digits=5, decimal_places=2, default=75.00, help_text="Minimum score required to pass (percentage)")
    violation_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=2.00, help_text="Percentage deducted per violation (e.g., tab switch, face detection)")
    is_active = models.BooleanField(default=True)
    # Store answer key as JSON: mapping of question order -> answer info
    # Example: {"1": {"question_id": 12, "type": "mcq", "correct_choices": ["A"]}, ...}
    answer_key = models.JSONField(null=True, blank=True, default=dict)
    
    def __str__(self):
        return self.title
    
    class Meta:
        ordering = ['-created_at']

class ExamQuestion(models.Model):
    """Model to represent questions assigned to a specific exam"""
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='exam_questions')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    order = models.IntegerField(default=0)  # Order of question in exam
    
    def __str__(self):
        return f"{self.exam.title} - Question {self.order}"
    
    class Meta:
        ordering = ['order']
        unique_together = ('exam', 'question')

class ExamToken(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='tokens')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='exam_tokens')
    token = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)
    
    def __str__(self):
        return f"Token for {self.exam.title} - {self.student.username}"
    
    class Meta:
        unique_together = ('exam', 'student')

class ExamAttempt(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='attempts')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='exam_attempts')
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    score = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    is_submitted = models.BooleanField(default=False)
    is_graded = models.BooleanField(default=False)  # New field to track if instructor has graded
    answer_key = models.JSONField(null=True, blank=True, default=dict)  # Per-attempt answer key for student's randomized questions
    
    def __str__(self):
        return f"{self.exam.title} - {self.student.username}"
    
    def calculate_score(self):
        """Calculate the score for this attempt based on graded items and apply violation deductions"""
        if not self.is_submitted:
            return None
            
        total_points = 0
        earned_points = 0
        
        # Get all attempt items
        items = self.items.all()
        
        for item in items:
            # Add question's total points
            total_points += float(item.question.points)
            
            # Add earned points if graded
            if item.points_awarded is not None:
                earned_points += float(item.points_awarded)
        
        # Calculate base percentage
        if total_points > 0:
            base_score = (earned_points / total_points) * 100
        else:
            base_score = 0
        
        # Apply violation deductions
        total_deduction = 0
        violations = self.violations.all()
        for violation in violations:
            if violation.grade_deduction:
                total_deduction += float(violation.grade_deduction)
        
        # Apply deductions (minimum score is 0)
        final_score = max(0, base_score - total_deduction)
        
        return round(final_score, 2)
    
    def get_total_violation_deduction(self):
        """Calculate total percentage deduction from violations"""
        return sum(violation.grade_deduction for violation in self.violations.all() if violation.grade_deduction)
    
    def auto_grade_mcq(self):
        """Automatically grade multiple choice / tf questions using the attempt.answer_key.

        This updates AttemptItem.is_correct and points_awarded for MCQ/TF items and
        recalculates the attempt score.
        """
        if not self.items.exists():
            return None

        # Use attempt-specific answer key (for this student's randomized questions)
        answer_key = self.answer_key or {}

        # Build a mapping question_id -> entry for quick lookup
        qmap = {}
        for k, v in (answer_key.items() if isinstance(answer_key, dict) else []):
            try:
                qmap[int(v.get('question_id'))] = v
            except Exception:
                continue

        # Iterate through attempt items and grade
        for item in self.items.select_related('question').all():
            q = item.question
            entry = qmap.get(q.id)
            if not entry:
                # No answer key entry - skip
                continue

            qtype = entry.get('type')
            if qtype in ['mcq', 'tf']:
                correct_choices = entry.get('correct_choices') or []

                # Determine student's submitted choice letter
                student_choice_letter = (item.answer_choice or '').strip()
                student_answer_text = (item.answer_text or '').strip()

                # Try to map the student's answer to a choice letter
                # First check if answer_choice is already set
                if not student_choice_letter and student_answer_text:
                    # Try to find matching choice by text
                    for choice in q.choices.all():
                        choice_text = (choice.choice_text or '').strip()
                        choice_letter = (choice.choice_letter or '').strip()
                        
                        # Case-insensitive comparison
                        if choice_text.lower() == student_answer_text.lower() or choice_letter.lower() == student_answer_text.lower():
                            student_choice_letter = choice_letter
                            break

                # Also check if the student submitted text matches a correct choice text directly
                is_correct_by_text = False
                if student_answer_text:
                    # Get all correct choices for this question
                    correct_choice_objects = q.choices.filter(choice_letter__in=correct_choices)
                    for correct_choice in correct_choice_objects:
                        if (correct_choice.choice_text or '').strip().lower() == student_answer_text.lower():
                            is_correct_by_text = True
                            student_choice_letter = correct_choice.choice_letter
                            break

                # Mark correctness - check both by letter and by text
                is_correct_by_letter = student_choice_letter and student_choice_letter in correct_choices
                
                if is_correct_by_letter or is_correct_by_text:
                    item.is_correct = True
                    item.points_awarded = q.points
                    item.instructor_notes = (item.instructor_notes or '') + f"\nAuto-graded: Correct ({student_choice_letter or student_answer_text})"
                else:
                    item.is_correct = False
                    item.points_awarded = 0
                    item.instructor_notes = (item.instructor_notes or '') + f"\nAuto-graded: Incorrect (submitted: {student_choice_letter or student_answer_text})"

                item.save()

        # Recalculate overall score and mark graded if all items graded
        self.score = self.calculate_score()
        # Determine if all items have points_awarded not None
        all_graded = all(it.points_awarded is not None for it in self.items.all())
        self.is_graded = all_graded
        self.save()
        return self.score
    
    class Meta:
        unique_together = ('exam', 'student')

class AttemptItem(models.Model):
    attempt = models.ForeignKey(ExamAttempt, on_delete=models.CASCADE, related_name='items')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    answer_text = models.TextField(blank=True)
    answer_choice = models.CharField(max_length=10, blank=True)  # For MCQ answers
    is_correct = models.BooleanField(null=True, blank=True)
    points_awarded = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    instructor_notes = models.TextField(blank=True)  # New field for instructor feedback
    
    def __str__(self):
        return f"Attempt item for {self.attempt}"
    
    class Meta:
        unique_together = ('attempt', 'question')

class ProctoringViolation(models.Model):
    """Model to track proctoring violations during exams"""
    VIOLATION_TYPES = [
        ('multiple_faces', 'Multiple Faces Detected'),
        ('no_face', 'No Face Detected'),
        ('no_face_timeout', 'Extended No Face Detection'),
        ('camera_disabled', 'Camera Disabled'),
        ('tab_switch', 'Tab Switching Detected'),
        ('window_blur', 'Window Focus Lost'),
        ('other', 'Other Violation')
    ]
    
    attempt = models.ForeignKey(ExamAttempt, on_delete=models.CASCADE, related_name='violations')
    violation_type = models.CharField(max_length=20, choices=VIOLATION_TYPES)
    reason = models.TextField()
    violation_data = models.TextField(default='{}', blank=True, help_text='JSON data stored as text')  # Store detailed violation information as JSON string
    timestamp = models.DateTimeField(auto_now_add=True)
    is_exam_terminated = models.BooleanField(default=False)
    grade_deduction = models.DecimalField(max_digits=5, decimal_places=2, default=0, help_text="Percentage deduction from final grade")
    
    def __str__(self):
        return f"Violation: {self.get_violation_type_display()} - {self.attempt.exam.title} ({self.attempt.student.username})"
    
    def get_violation_data_dict(self):
        """Parse violation_data JSON string and return as dictionary"""
        if not self.violation_data:
            return {}
        try:
            import json
            return json.loads(self.violation_data)
        except json.JSONDecodeError:
            return {}
    
    def set_violation_data_dict(self, data_dict):
        """Set violation_data from dictionary"""
        import json
        self.violation_data = json.dumps(data_dict)
    
    class Meta:
        ordering = ['-timestamp']

# Create your models here.
import secrets
import string
from django.utils import timezone

class Course(models.Model):
    instructor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='courses_taught')
    title = models.CharField(max_length=200)
    class_code = models.CharField(max_length=8, unique=True, blank=True, null=True)
    class_code_expires = models.DateTimeField(blank=True, null=True)

    def generate_class_code(self, ttl_minutes=0):
        alphabet = string.ascii_uppercase + string.digits
        while True:
            code = ''.join(secrets.choice(alphabet) for _ in range(8))
            if not Course.objects.filter(class_code=code).exists():
                self.class_code = code
                if ttl_minutes > 0:
                    self.class_code_expires = timezone.now() + timezone.timedelta(minutes=ttl_minutes)
                else:
                    self.class_code_expires = None
                self.save()
                return code

    def __str__(self):
        return self.title

class Enrollment(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        APPROVED = 'approved', 'Approved'
        REJECTED = 'rejected', 'Rejected'

    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='enrollments')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='enrollments')
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    requested_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_enrollments')

    class Meta:
        unique_together = ('student', 'course')

    def __str__(self):
        return f'{self.student.username} - {self.course.title} ({self.status})'