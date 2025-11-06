from django.contrib.auth.decorators import user_passes_test
from django.core.exceptions import PermissionDenied

def instructor_required(view_func):
    """
    Decorator for views that require instructor role
    """
    def check_role(user):
        if user.role == 'instructor' or user.role == 'admin':
            return True
        return False
    return user_passes_test(check_role)

def admin_required(view_func):
    """
    Decorator for views that require admin role
    """
    def check_role(user):
        if user.role == 'admin':
            return True
        return False
    return user_passes_test(check_role)

def student_required(view_func):
    """
    Decorator for views that require student role
    """
    def check_role(user):
        if user.role == 'student':
            return True
        return False
    return user_passes_test(check_role)