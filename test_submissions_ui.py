#!/usr/bin/env python
"""
Test script to create exam submissions for testing the enhanced UI.
"""

import os
import django
from datetime import datetime, timedelta
import random

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
django.setup()

from django.utils import timezone
from exams.models import Exam, ExamAttempt
from accounts.models import User
from testspecs.models import TestTemplate

def create_test_submissions():
    print("=== Creating Test Submissions for Enhanced UI Demo ===")
    
    # Get or create instructor
    instructor, created = User.objects.get_or_create(
        username='ui_test_instructor',
        defaults={
            'email': 'uitest@example.com',
            'role': 'instructor',
            'first_name': 'UI',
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
        name='UI Test Template',
        defaults={
            'description': 'Template for testing enhanced UI',
            'created_by': instructor
        }
    )
    if created:
        print(f"Created template: {template.name}")
    else:
        print(f"Using existing template: {template.name}")
    
    # Create test exam
    exam, created = Exam.objects.get_or_create(
        title='Enhanced UI Test Exam',
        defaults={
            'description': 'Exam for testing enhanced submission UI',
            'template': template,
            'created_by': instructor,
            'duration_minutes': 90
        }
    )
    if created:
        print(f"Created exam: {exam.title}")
    else:
        print(f"Using existing exam: {exam.title}")
    
    # Create diverse students
    students_data = [
        ('Alice', 'Johnson', 'alice.johnson@example.com'),
        ('Bob', 'Smith', 'bob.smith@example.com'),
        ('Carol', 'Davis', 'carol.davis@example.com'),
        ('David', 'Wilson', 'david.wilson@example.com'),
        ('Emma', 'Brown', 'emma.brown@example.com'),
        ('Frank', 'Miller', 'frank.miller@example.com'),
        ('Grace', 'Taylor', 'grace.taylor@example.com'),
        ('Henry', 'Anderson', 'henry.anderson@example.com'),
    ]
    
    students = []
    for first, last, email in students_data:
        username = f'{first.lower()}.{last.lower()}'
        student, created = User.objects.get_or_create(
            username=username,
            defaults={
                'email': email,
                'role': 'student',
                'first_name': first,
                'last_name': last
            }
        )
        if created:
            student.set_password('testpass123')
            student.save()
        students.append(student)
    
    print(f"Using {len(students)} students for submissions")
    
    # Create diverse exam attempts with different scores and times
    attempts_created = 0
    base_time = timezone.now() - timedelta(days=2)
    
    # Score ranges for different performance levels
    score_ranges = [
        (85, 95),  # High performers
        (75, 84),  # Good performers  
        (60, 74),  # Average performers
        (45, 59),  # Below average
        (None, None),  # Ungraded
    ]
    
    for i, student in enumerate(students):
        try:
            # Delete existing attempt if it exists
            ExamAttempt.objects.filter(exam=exam, student=student).delete()
            
            # Vary submission times
            started_time = base_time + timedelta(hours=i*2, minutes=random.randint(0, 59))
            completed_time = started_time + timedelta(minutes=random.randint(30, 120))
            
            # Assign score range based on student index
            score_range = score_ranges[i % len(score_ranges)]
            
            if score_range[0] is not None:
                score = random.uniform(score_range[0], score_range[1])
                is_graded = True
            else:
                score = None
                is_graded = False
            
            # Create exam attempt
            attempt = ExamAttempt.objects.create(
                exam=exam,
                student=student,
                started_at=started_time,
                completed_at=completed_time,
                score=score,
                is_submitted=True,
                is_graded=is_graded
            )
            
            status = "GRADED" if is_graded else "UNGRADED"
            score_display = f"{score:.1f}%" if score else "N/A"
            print(f"✓ Created submission for {student.get_full_name()} - Score: {score_display} ({status})")
            
            attempts_created += 1
            
        except Exception as e:
            print(f"✗ Error creating submission for {student.get_full_name()}: {e}")
    
    print(f"\n=== Summary ===")
    print(f"Created {attempts_created} exam submissions")
    print(f"- High scores (85-95%): {len([s for s in students[:2]])}")
    print(f"- Good scores (75-84%): {len([s for s in students[2:4]])}")
    print(f"- Average scores (60-74%): {len([s for s in students[4:6]])}")
    print(f"- Below average (<60%): {len([s for s in students[6:7]])}")
    print(f"- Ungraded: {len([s for s in students[7:]])}")
    print(f"\nExam ID: {exam.id}")
    print(f"Instructor: {instructor.username}")
    print(f"\n=== Test URLs ===")
    print(f"Submissions Page: http://127.0.0.1:8000/exams/submissions/{exam.id}/all/")
    print(f"Login as instructor: {instructor.username} / testpass123")
    
    return exam, attempts_created

if __name__ == '__main__':
    exam, count = create_test_submissions()
    print(f"\n✓ Test setup completed! Created {count} submissions for testing enhanced UI.")
