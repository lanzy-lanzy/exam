#!/usr/bin/env python
"""
Test script to create some exam tokens for testing bulk deletion functionality.
"""

import os
import django
from datetime import datetime, timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
django.setup()

from django.utils import timezone
from exams.models import Exam, ExamToken
from accounts.models import User
from testspecs.models import TestTemplate

def create_test_tokens():
    print("=== Creating Test Tokens for Bulk Deletion Demo ===")
    
    # Get or create instructor
    instructor, created = User.objects.get_or_create(
        username='bulktest_instructor',
        defaults={
            'email': 'bulktest@example.com',
            'role': 'instructor',
            'first_name': 'Bulk',
            'last_name': 'Test'
        }
    )
    if created:
        instructor.set_password('testpass123')
        instructor.save()
        print(f"Created instructor: {instructor.username}")
    else:
        print(f"Using existing instructor: {instructor.username}")
    
    # Get or create test template
    template, created = TestTemplate.objects.get_or_create(
        name='Bulk Test Template',
        defaults={
            'description': 'Template for testing bulk deletion',
            'created_by': instructor
        }
    )
    if created:
        print(f"Created template: {template.name}")
    else:
        print(f"Using existing template: {template.name}")
    
    # Create test exam
    exam, created = Exam.objects.get_or_create(
        title='Bulk Deletion Test Exam',
        defaults={
            'description': 'Exam for testing bulk token deletion',
            'template': template,
            'created_by': instructor,
            'duration_minutes': 60
        }
    )
    if created:
        print(f"Created exam: {exam.title}")
    else:
        print(f"Using existing exam: {exam.title}")
    
    # Get some students (create if needed)
    students = []
    for i in range(5):
        student, created = User.objects.get_or_create(
            username=f'bulktest_student{i+1}',
            defaults={
                'email': f'bulktest_student{i+1}@example.com',
                'role': 'student',
                'first_name': f'Student',
                'last_name': f'{i+1}'
            }
        )
        if created:
            student.set_password('testpass123')
            student.save()
        students.append(student)
    
    print(f"Using {len(students)} students for token creation")
    
    # Create tokens for each student
    tokens_created = 0
    for i, student in enumerate(students):
        try:
            # Delete existing token if it exists
            ExamToken.objects.filter(exam=exam, student=student).delete()
            
            # Create new token
            token = ExamToken.objects.create(
                exam=exam,
                student=student,
                token=f'BULK_TEST_TOKEN_{i+1}_{datetime.now().strftime("%Y%m%d%H%M%S")}',
                expires_at=timezone.now() + timedelta(hours=24)
            )
            
            # Mark some tokens as used for testing
            if i < 2:  # Mark first 2 tokens as used
                token.is_used = True
                token.save()
                print(f"✓ Created USED token for {student.get_full_name()}")
            else:
                print(f"✓ Created UNUSED token for {student.get_full_name()}")
            
            tokens_created += 1
            
        except Exception as e:
            print(f"✗ Error creating token for {student.get_full_name()}: {e}")
    
    print(f"\n=== Summary ===")
    print(f"Created {tokens_created} tokens")
    print(f"- 2 tokens marked as USED (cannot be bulk deleted)")
    print(f"- {tokens_created - 2} tokens marked as UNUSED (can be bulk deleted)")
    print(f"\nExam ID: {exam.id}")
    print(f"Instructor: {instructor.username}")
    print(f"\n=== Test URLs ===")
    print(f"Token List: http://127.0.0.1:8000/exams/tokens/list/")
    print(f"Login as instructor: {instructor.username} / testpass123")
    
    return exam, tokens_created

if __name__ == '__main__':
    exam, count = create_test_tokens()
    print(f"\n✓ Test setup completed! Created {count} tokens for testing bulk deletion.")
