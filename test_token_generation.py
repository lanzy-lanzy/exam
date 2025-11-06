#!/usr/bin/env python
"""
Test token generation for a specific user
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
import uuid
from datetime import timedelta

User = get_user_model()

def test_token_generation():
    print("Testing Token Generation Process...")
    
    # Get the exam_creator user (the one with no tokens)
    exam_creator = User.objects.get(username='exam_creator')
    print(f"Testing with user: {exam_creator.username} (ID: {exam_creator.id})")
    
    # Check if this user has any exams
    user_exams = Exam.objects.filter(created_by=exam_creator)
    print(f"Exams created by {exam_creator.username}: {user_exams.count()}")
    
    for exam in user_exams:
        print(f"  - {exam.title} (ID: {exam.id})")
    
    if user_exams.exists():
        # Use the first exam for testing
        test_exam = user_exams.first()
        print(f"\nUsing exam: {test_exam.title}")
        
        # Get some students to generate tokens for
        students = User.objects.filter(role='student')[:2]
        print(f"Students to generate tokens for:")
        for student in students:
            print(f"  - {student.username} (ID: {student.id})")
        
        # Generate tokens manually (simulating the view logic)
        print(f"\nGenerating tokens...")
        
        for student in students:
            # Check if token already exists
            existing_token = ExamToken.objects.filter(
                exam=test_exam,
                student=student
            ).first()
            
            if existing_token:
                print(f"  Token already exists for {student.username}: {existing_token.token[:8]}...")
                continue
            
            # Generate new token
            token_str = str(uuid.uuid4())
            expires_at = timezone.now() + timedelta(hours=24)
            
            token = ExamToken.objects.create(
                exam=test_exam,
                student=student,
                token=token_str,
                expires_at=expires_at
            )
            
            print(f"  ✓ Generated token for {student.username}: {token.token[:8]}...")
        
        # Now check if tokens show up in the query
        print(f"\nChecking token list query...")
        tokens = ExamToken.objects.filter(
            exam__created_by=exam_creator
        ).select_related('exam', 'student').order_by('-created_at')
        
        print(f"Tokens found for {exam_creator.username}: {tokens.count()}")
        for token in tokens:
            print(f"  - {token.exam.title} -> {token.student.username} ({token.token[:8]}...)")
    
    else:
        print(f"\nNo exams found for {exam_creator.username}. Creating a test exam...")
        
        # Get required objects for exam creation
        from testspecs.models import TestTemplate
        template = TestTemplate.objects.first()
        
        if template:
            # Create a test exam
            test_exam = Exam.objects.create(
                title="Test Token Generation Exam",
                description="Test exam for token generation",
                template=template,
                created_by=exam_creator
            )
            print(f"Created test exam: {test_exam.title}")
            
            # Generate tokens for students
            students = User.objects.filter(role='student')[:2]
            for student in students:
                token_str = str(uuid.uuid4())
                expires_at = timezone.now() + timedelta(hours=24)
                
                token = ExamToken.objects.create(
                    exam=test_exam,
                    student=student,
                    token=token_str,
                    expires_at=expires_at
                )
                
                print(f"  ✓ Generated token for {student.username}: {token.token[:8]}...")
        else:
            print("No test templates available to create exam")
    
    # Final check
    print(f"\n=== Final Token Count Check ===")
    all_tokens_for_user = ExamToken.objects.filter(
        exam__created_by=exam_creator
    ).count()
    print(f"Total tokens for {exam_creator.username}: {all_tokens_for_user}")

if __name__ == "__main__":
    test_token_generation()
