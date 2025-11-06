#!/usr/bin/env python
"""
Test the enhanced token list functionality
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

def test_enhanced_token_list():
    print("Testing Enhanced Token List Functionality...")
    
    # Get test users
    instructor = User.objects.filter(role='instructor').first()
    if not instructor:
        print("❌ No instructor found")
        return
    
    students = User.objects.filter(role='student')[:3]
    if not students:
        print("❌ No students found")
        return
    
    print(f"✓ Using instructor: {instructor.username}")
    print(f"✓ Using students: {[s.username for s in students]}")
    
    # Create test exams if they don't exist
    exams = []
    exam_titles = ["Math Final Exam", "Science Midterm", "History Quiz"]
    
    for title in exam_titles:
        exam = Exam.objects.filter(title=title, created_by=instructor).first()
        if not exam:
            from testspecs.models import TestTemplate
            template = TestTemplate.objects.first()
            if template:
                exam = Exam.objects.create(
                    title=title,
                    template=template,
                    created_by=instructor
                )
                print(f"✓ Created exam: {title}")
            else:
                print(f"❌ No template found to create exam: {title}")
                continue
        else:
            print(f"✓ Found existing exam: {title}")
        exams.append(exam)
    
    if not exams:
        print("❌ No exams available for testing")
        return
    
    # Clear existing tokens for clean test
    ExamToken.objects.filter(exam__created_by=instructor).delete()
    print("✓ Cleared existing tokens")
    
    # Create tokens for different exams and students
    print("\n=== Creating Test Tokens ===")
    
    for i, exam in enumerate(exams):
        # Create tokens for different numbers of students per exam
        exam_students = students[:i+1]  # First exam gets 1 student, second gets 2, etc.
        
        for j, student in enumerate(exam_students):
            # Create some used tokens and some active tokens
            is_used = j % 2 == 0  # Every other token is used
            expires_at = timezone.now() + timedelta(hours=24)
            
            if i == 2 and j == 0:  # Make one token expired
                expires_at = timezone.now() - timedelta(hours=1)
            
            token = ExamToken.objects.create(
                exam=exam,
                student=student,
                token=str(uuid.uuid4()),
                expires_at=expires_at,
                is_used=is_used
            )
            
            status = "USED" if is_used else ("EXPIRED" if expires_at < timezone.now() else "ACTIVE")
            print(f"  Created token for {exam.title} -> {student.username}: {status}")
    
    # Test the grouped token query
    print(f"\n=== Testing Grouped Token Query ===")
    from collections import defaultdict
    
    tokens = ExamToken.objects.filter(
        exam__created_by=instructor
    ).select_related('exam', 'student').order_by('exam__title', '-created_at')
    
    # Group tokens by exam
    grouped_tokens = defaultdict(list)
    for token in tokens:
        grouped_tokens[token.exam].append(token)
    
    # Convert to list of tuples for template
    exam_tokens = [(exam, tokens_list) for exam, tokens_list in grouped_tokens.items()]
    
    print(f"Total exams with tokens: {len(exam_tokens)}")
    
    for exam, token_list in exam_tokens:
        print(f"\n{exam.title}:")
        print(f"  Total tokens: {len(token_list)}")
        
        status_counts = {'active': 0, 'used': 0, 'expired': 0}
        for token in token_list:
            if token.is_used:
                status_counts['used'] += 1
            elif token.expires_at < timezone.now():
                status_counts['expired'] += 1
            else:
                status_counts['active'] += 1
            
            status = "USED" if token.is_used else ("EXPIRED" if token.expires_at < timezone.now() else "ACTIVE")
            print(f"    {token.student.username}: {status}")
        
        print(f"  Status summary: {status_counts['active']} active, {status_counts['used']} used, {status_counts['expired']} expired")
    
    # Test delete functionality (simulate)
    print(f"\n=== Testing Delete Functionality ===")
    
    # Find a token that can be deleted (not used)
    deletable_token = ExamToken.objects.filter(
        exam__created_by=instructor,
        is_used=False
    ).first()
    
    if deletable_token:
        print(f"Found deletable token: {deletable_token.exam.title} -> {deletable_token.student.username}")
        print(f"Token ID: {deletable_token.id}")
        print(f"Can delete: {'Yes' if not deletable_token.is_used else 'No (token is used)'}")
    else:
        print("No deletable tokens found")
    
    # Find a token that cannot be deleted (used)
    used_token = ExamToken.objects.filter(
        exam__created_by=instructor,
        is_used=True
    ).first()
    
    if used_token:
        print(f"Found used token: {used_token.exam.title} -> {used_token.student.username}")
        print(f"Can delete: {'No (token is used)' if used_token.is_used else 'Yes'}")
    
    print(f"\n✓ Enhanced token list test completed!")
    print(f"✓ Visit http://127.0.0.1:8000/exams/tokens/list/ to see the enhanced interface")

if __name__ == "__main__":
    test_enhanced_token_list()
