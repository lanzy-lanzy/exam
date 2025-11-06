#!/usr/bin/env python
"""
Create token for new test student and test the flow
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

def create_token_for_new_student():
    print("Creating token for new test student...")
    
    # Get the exam and student
    instructor = User.objects.filter(role='instructor').first()
    exam = Exam.objects.filter(created_by=instructor, title="Test Student Token View Exam 3").first()
    student = User.objects.filter(username='test_student_mcq').first()
    
    if not all([exam, student]):
        print("❌ Required data not found")
        return None, None
    
    print(f"✓ Found exam: {exam.title}")
    print(f"✓ Found student: {student.username}")
    
    # Delete existing token if any
    ExamToken.objects.filter(exam=exam, student=student).delete()
    
    # Create new token
    token = ExamToken.objects.create(
        exam=exam,
        student=student,
        token=str(uuid.uuid4()),
        expires_at=timezone.now() + timedelta(hours=24)
    )
    
    print(f"✓ Created token: {token.token}")
    return student, token

if __name__ == "__main__":
    create_token_for_new_student()