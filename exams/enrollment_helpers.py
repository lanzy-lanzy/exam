"""
Helper functions for course enrollment and class code management
"""
import secrets
import string
from django.utils import timezone
from .models import Course, Enrollment


def generate_class_code(length=8):
    """Generate a unique class code using uppercase letters and digits"""
    alphabet = string.ascii_uppercase + string.digits
    while True:
        code = ''.join(secrets.choice(alphabet) for _ in range(length))
        if not Course.objects.filter(class_code=code).exists():
            return code


def validate_class_code(code):
    """
    Validate a class code and return the course if valid
    Returns (course, error_message) tuple
    """
    if not code:
        return None, "Class code is required"
    
    code = code.strip().upper()
    
    try:
        course = Course.objects.get(class_code=code)
    except Course.DoesNotExist:
        return None, "Invalid class code"
    
    # Check if code has expired
    if course.class_code_expires and course.class_code_expires < timezone.now():
        return None, "This class code has expired"
    
    return course, None


def check_enrollment_for_exam(student, exam):
    """
    Check if a student has approved enrollment for an exam's course
    Returns (is_approved, error_message) tuple
    """
    # If exam doesn't have a course, allow access (backward compatibility)
    if not hasattr(exam, 'course') or not exam.course:
        return True, None
    
    try:
        enrollment = Enrollment.objects.get(student=student, course=exam.course)
        if enrollment.status == Enrollment.Status.APPROVED:
            return True, None
        elif enrollment.status == Enrollment.Status.PENDING:
            return False, "Your enrollment is pending instructor approval"
        else:
            return False, "Your enrollment was rejected"
    except Enrollment.DoesNotExist:
        return False, "You must be enrolled in this course to access this exam"
