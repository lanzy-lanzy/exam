from django.db import models
from django.contrib.auth.models import AbstractUser

class User(AbstractUser):
    ROLE_CHOICES = [
        ('student', 'Student'),
        ('instructor', 'Instructor'),
        ('admin', 'Administrator'),
    ]
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='student')
    email = models.EmailField(unique=True)
    # Whether the account has been approved by an admin (for student registrations)
    is_approved = models.BooleanField(default=True)
    
    # Student organization fields
    course = models.CharField(max_length=100, blank=True, null=True, help_text="Course name (e.g., Computer Science, Mathematics)")
    class_code = models.CharField(max_length=50, blank=True, null=True, help_text="Class code or section (e.g., CS101-A, MATH201-B)")
    
    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"

# Create your models here.
