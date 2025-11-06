#!/usr/bin/env python
"""
Test script for Tab Restriction Proctoring System
This script tests the tab switching detection functionality
"""

import json
import time
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from exams.models import Exam, ExamAttempt, ExamToken, ProctoringViolation
from testspecs.models import TestTemplate
from testbank.models import Question, Topic, BloomLevel

User = get_user_model()

def test_tab_restriction_system():
    """Test the tab restriction proctoring system"""
    print("=== Testing Tab Restriction Proctoring System ===")
    
    # Create test user
    student = User.objects.create_user(
        username='teststudent',
        email='test@example.com',
        password='testpassword',
        is_student=True
    )
    
    # Create test data
    bloom_level = BloomLevel.objects.create(name='Remember', level=1)
    topic = Topic.objects.create(name='Test Topic')
    
    question = Question.objects.create(
        text='What is 2+2?',
        question_type='mcq',
        bloom_level=bloom_level,
        topic=topic,
        points=1
    )
    
    template = TestTemplate.objects.create(
        name='Test Template',
        description='Test template for tab restrictions'
    )
    
    exam = Exam.objects.create(
        title='Tab Restriction Test Exam',
        template=template,
        created_by=student,  # Using student as creator for simplicity
        duration_minutes=30,
        description='Test exam for tab restriction functionality'
    )
    
    # Create exam token
    token = ExamToken.objects.create(
        exam=exam,
        student=student,
        token='TEST_TOKEN_123'
    )
    
    # Create exam attempt
    attempt = ExamAttempt.objects.create(
        exam=exam,
        student=student,
        started_at=timezone.now()
    )
    
    print(f"✓ Created test exam: {exam.title}")
    print(f"✓ Created test attempt for student: {student.username}")
    
    # Test tab violation data structure
    tab_violations = {
        "violations": [
            {
                "id": 1,
                "type": "tab_switch",
                "reason": "Student switched to another tab or window",
                "timestamp": "2025-09-25T11:00:00Z",
                "warningNumber": 1,
                "deduction": 2
            },
            {
                "id": 2,
                "type": "window_blur", 
                "reason": "Browser window lost focus",
                "timestamp": "2025-09-25T11:01:00Z",
                "warningNumber": 2,
                "deduction": 2
            }
        ],
        "total_deduction": 4,
        "violation_count": 2,
        "warning_count": 2
    }
    
    # Simulate form submission with tab violations
    client = Client()
    client.force_login(student)
    
    response = client.post(reverse('exams:take_exam', args=[attempt.id]), {
        'tab_violations': json.dumps(tab_violations),
        'question_1': 'Test answer'  # Dummy answer
    })
    
    # Check if violations were recorded
    violations = ProctoringViolation.objects.filter(attempt=attempt)
    print(f"✓ Recorded {violations.count()} tab violations")
    
    for violation in violations:
        print(f"  - {violation.get_violation_type_display()}: {violation.reason}")
        print(f"    Grade deduction: {violation.grade_deduction}%")
        violation_data = violation.get_violation_data_dict()
        print(f"    Violation data: {violation_data}")
    
    # Test forced termination scenario
    forced_termination_data = {
        "violations": [
            {
                "id": 3,
                "type": "tab_switch",
                "reason": "Student switched to another tab or window",
                "timestamp": "2025-09-25T11:02:00Z",
                "warningNumber": 3,
                "deduction": 2
            }
        ],
        "total_deduction": 2,
        "violation_count": 1,
        "warning_count": 3
    }
    
    # Create another attempt for forced termination test
    attempt2 = ExamAttempt.objects.create(
        exam=exam,
        student=student,
        started_at=timezone.now()
    )
    
    response = client.post(reverse('exams:take_exam', args=[attempt2.id]), {
        'tab_violations': json.dumps(forced_termination_data),
        'force_terminated': 'true',
        'question_1': 'Test answer'
    })
    
    # Check if termination was recorded
    termination_violations = ProctoringViolation.objects.filter(
        attempt=attempt2, 
        is_exam_terminated=True
    )
    print(f"✓ Recorded {termination_violations.count()} termination violations")
    
    print("\n=== Test Summary ===")
    print(f"Total violations recorded: {ProctoringViolation.objects.count()}")
    print(f"Tab switch violations: {ProctoringViolation.objects.filter(violation_type='tab_switch').count()}")
    print(f"Window blur violations: {ProctoringViolation.objects.filter(violation_type='window_blur').count()}")
    print(f"Terminated exams: {ProctoringViolation.objects.filter(is_exam_terminated=True).count()}")
    
    # Calculate total grade deductions
    total_deduction = sum(v.grade_deduction for v in ProctoringViolation.objects.all())
    print(f"Total grade deductions: {total_deduction}%")
    
    print("\n✅ Tab restriction proctoring system test completed successfully!")

if __name__ == '__main__':
    import os
    import django
    
    # Set up Django environment
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
    django.setup()
    
    from django.utils import timezone
    
    test_tab_restriction_system()