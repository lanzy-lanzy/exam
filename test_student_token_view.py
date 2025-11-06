#!/usr/bin/env python
"""
Test the student token view functionality
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
django.setup()

from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse
from exams.models import Exam, ExamToken
from testspecs.models import TestTemplate
from django.utils import timezone
from datetime import timedelta
import uuid

User = get_user_model()

def test_student_token_view():
    print("Testing Student Token View...")
    
    # Get or create test users
    try:
        student = User.objects.get(username='test_student')
    except User.DoesNotExist:
        student = User.objects.create_user(
            username='test_student',
            email='test_student@example.com',
            password='testpass123',
            role='student',
            first_name='Test',
            last_name='Student'
        )
    
    try:
        instructor = User.objects.filter(role='instructor').first()
        if not instructor:
            instructor = User.objects.create_user(
                username='test_instructor',
                email='test_instructor@example.com',
                password='testpass123',
                role='instructor',
                first_name='Test',
                last_name='Instructor'
            )
    except Exception as e:
        print(f"Could not create instructor: {e}")
        return
    
    print(f"✓ Using student: {student.username}")
    print(f"✓ Using instructor: {instructor.username}")
    
    # Get or create test exams
    template = TestTemplate.objects.first()
    if not template:
        print("❌ No test template found")
        return
    
    # Create multiple exams for testing
    exam1 = Exam.objects.filter(created_by=instructor, title="Test Student Token View Exam 1").first()
    if not exam1:
        exam1 = Exam.objects.create(
            title="Test Student Token View Exam 1",
            description="Test exam 1 for student token view",
            template=template,
            created_by=instructor,
            duration_minutes=60
        )
    
    exam2 = Exam.objects.filter(created_by=instructor, title="Test Student Token View Exam 2").first()
    if not exam2:
        exam2 = Exam.objects.create(
            title="Test Student Token View Exam 2",
            description="Test exam 2 for student token view",
            template=template,
            created_by=instructor,
            duration_minutes=90
        )
    
    exam3 = Exam.objects.filter(created_by=instructor, title="Test Student Token View Exam 3").first()
    if not exam3:
        exam3 = Exam.objects.create(
            title="Test Student Token View Exam 3",
            description="Test exam 3 for student token view",
            template=template,
            created_by=instructor,
            duration_minutes=45
        )
    
    print(f"✓ Using exams: {exam1.title}, {exam2.title}, {exam3.title}")
    
    # Clear existing tokens for clean test
    ExamToken.objects.filter(student=student).delete()
    
    # Create test tokens for the student (one per exam)
    token1 = ExamToken.objects.create(
        exam=exam1,
        student=student,
        token=str(uuid.uuid4()),
        expires_at=timezone.now() + timedelta(hours=24),
        is_used=False
    )
    
    token2 = ExamToken.objects.create(
        exam=exam2,
        student=student,
        token=str(uuid.uuid4()),
        expires_at=timezone.now() - timedelta(hours=1),  # Expired token
        is_used=False
    )
    
    token3 = ExamToken.objects.create(
        exam=exam3,
        student=student,
        token=str(uuid.uuid4()),
        expires_at=timezone.now() + timedelta(hours=12),
        is_used=True  # Used token
    )
    
    print(f"✓ Created 3 test tokens for student")
    
    # Create tokens for another student (should not be visible)
    try:
        other_student = User.objects.exclude(id=student.id).filter(role='student').first()
        if not other_student:
            other_student = User.objects.create_user(
                username='other_test_student',
                email='other_test_student@example.com',
                password='testpass123',
                role='student'
            )
        
        other_token = ExamToken.objects.create(
            exam=exam1,  # Use same exam as token1
            student=other_student,
            token=str(uuid.uuid4()),
            expires_at=timezone.now() + timedelta(hours=24),
            is_used=False
        )
        print(f"✓ Created token for other student (should not be visible)")
        
    except Exception as e:
        print(f"Could not create other student token: {e}")
    
    # Test the view
    client = Client()
    
    # Test access without login (should redirect)
    print("\n=== Testing Access Control ===")
    response = client.get(reverse('exams:student_my_tokens'))
    print(f"Access without login: {response.status_code} (should be 302 redirect)")
    
    # Test login as student
    login_success = client.login(username='test_student', password='testpass123')
    print(f"Student login: {'SUCCESS' if login_success else 'FAILED'}")
    
    if login_success:
        # Test access as student
        response = client.get(reverse('exams:student_my_tokens'))
        print(f"Student access: {response.status_code} (should be 200)")
        
        if response.status_code == 200:
            content = response.content.decode('utf-8')
            
            # Check if student's tokens are visible
            token_count = content.count(token1.token)
            print(f"Student's own tokens visible: {token_count > 0}")
            
            # Check if other student's tokens are NOT visible
            if 'other_token' in locals():
                other_token_visible = other_token.token in content
                print(f"Other student's tokens hidden: {not other_token_visible}")
            
            # Check if exam title is visible
            exam_title_visible = exam1.title in content or exam2.title in content or exam3.title in content
            print(f"Exam title visible: {exam_title_visible}")
            
            # Check for status indicators
            active_status = 'Active' in content
            expired_status = 'Expired' in content
            used_status = 'Used' in content
            print(f"Status indicators present: Active={active_status}, Expired={expired_status}, Used={used_status}")
        
        # Test as instructor (should be denied)
        client.logout()
        instructor_login = client.login(username=instructor.username, password='testpass123')
        print(f"Instructor login: {'SUCCESS' if instructor_login else 'FAILED'}")
        
        if instructor_login:
            response = client.get(reverse('exams:student_my_tokens'))
            print(f"Instructor access to student tokens: {response.status_code} (should be 302 redirect)")
    
    print("\n=== Test Summary ===")
    student_tokens = ExamToken.objects.filter(student=student).count()
    total_tokens = ExamToken.objects.filter(exam__in=[exam1, exam2, exam3]).count()
    print(f"Student has {student_tokens} tokens")
    print(f"Total tokens for exams: {total_tokens}")
    print(f"✓ Student token view test completed!")

if __name__ == "__main__":
    test_student_token_view()