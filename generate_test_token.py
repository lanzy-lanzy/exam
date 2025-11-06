#!/usr/bin/env python
"""
Generate a token for testing the MCQ exam
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
django.setup()

from django.contrib.auth import get_user_model
from exams.models import Exam, ExamToken
from django.utils import timezone
from datetime import timedelta
import uuid

User = get_user_model()

def generate_test_token():
    print("Generating test token for MCQ exam...")
    
    # Get the exam we just set up
    instructor = User.objects.filter(role='instructor').first()
    if not instructor:
        print("❌ No instructor found")
        return
    
    exam = Exam.objects.filter(created_by=instructor, title="Test Student Token View Exam 3").first()
    if not exam:
        print("❌ Exam not found")
        return
    
    print(f"✓ Found exam: {exam.title}")
    print(f"✓ Exam has {exam.exam_questions.count()} questions")
    
    # Get or create a student
    student = User.objects.filter(role='student').first()
    if not student:
        student = User.objects.create_user(
            username='mcq_test_student',
            email='mcq_test@example.com',
            password='testpass123',
            role='student',
            first_name='MCQ',
            last_name='Tester'
        )
        print(f"✓ Created test student: {student.username}")
    else:
        print(f"✓ Using existing student: {student.username}")
    
    # Delete existing token if any
    ExamToken.objects.filter(exam=exam, student=student).delete()
    
    # Create new token
    token = ExamToken.objects.create(
        exam=exam,
        student=student,
        token=str(uuid.uuid4()),
        expires_at=timezone.now() + timedelta(hours=24)
    )
    
    print(f"\n=== Test Token Generated ===")
    print(f"Student: {student.username}")
    print(f"Exam: {exam.title}")
    print(f"Token: {token.token}")
    print(f"Expires: {token.expires_at}")
    print(f"\n✓ You can now test the MCQ choices by:")
    print(f"1. Login as student: {student.username} / testpass123")
    print(f"2. Go to 'My Tokens' and use the token: {token.token}")
    print(f"3. Or directly access the exam with the token")

if __name__ == "__main__":
    generate_test_token()