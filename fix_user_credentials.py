#!/usr/bin/env python
"""
Check user credentials and set proper passwords
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
django.setup()

from django.contrib.auth import get_user_model

User = get_user_model()

def check_and_fix_users():
    print("Checking and fixing user credentials...")
    
    # Get admin user (student)
    admin_user = User.objects.filter(username='admin').first()
    if admin_user:
        print(f"✓ Found admin user: {admin_user.username}")
        print(f"  Role: {admin_user.role}")
        print(f"  Email: {admin_user.email}")
        
        # Set a known password
        admin_user.set_password('admin123')
        admin_user.save()
        print(f"✓ Set password for admin user: admin123")
    
    # Create a dedicated student if needed
    student, created = User.objects.get_or_create(
        username='test_student_mcq',
        defaults={
            'email': 'test_student_mcq@example.com',
            'role': 'student',
            'first_name': 'Test',
            'last_name': 'Student'
        }
    )
    
    if created:
        print(f"✓ Created new student: {student.username}")
    else:
        print(f"✓ Found existing student: {student.username}")
    
    student.set_password('student123')
    student.save()
    print(f"✓ Set password for student: student123")
    
    print(f"\n=== Available Login Credentials ===")
    print(f"Admin (student role): admin / admin123")
    print(f"Test Student: test_student_mcq / student123")
    
    return student

if __name__ == "__main__":
    check_and_fix_users()