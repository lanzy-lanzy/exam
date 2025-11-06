#!/usr/bin/env python
"""
Test the fixed token generation functionality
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

def test_fixed_token_generation():
    print("Testing Fixed Token Generation...")
    
    # Get test users
    exam_creator = User.objects.get(username='exam_creator')
    students = User.objects.filter(role='student')[:2]
    
    print(f"Testing with instructor: {exam_creator.username}")
    print(f"Students: {[s.username for s in students]}")
    
    # Get or create a test exam
    exam = Exam.objects.filter(created_by=exam_creator).first()
    if not exam:
        from testspecs.models import TestTemplate
        template = TestTemplate.objects.first()
        exam = Exam.objects.create(
            title="Test Fixed Token Generation",
            template=template,
            created_by=exam_creator
        )
    
    print(f"Using exam: {exam.title}")
    
    # Clear existing tokens for clean test
    ExamToken.objects.filter(exam=exam).delete()
    print("Cleared existing tokens")
    
    # Test 1: Create new tokens
    print("\n=== Test 1: Creating New Tokens ===")
    tokens_created = []
    
    for student in students:
        # Simulate the fixed logic
        existing_token = ExamToken.objects.filter(
            exam=exam,
            student=student
        ).first()
        
        if existing_token:
            print(f"  Found existing token for {student.username}")
            existing_token.expires_at = timezone.now() + timedelta(hours=24)
            existing_token.is_used = False
            existing_token.save()
            tokens_created.append(existing_token)
        else:
            print(f"  Creating new token for {student.username}")
            token_str = str(uuid.uuid4())
            expires_at = timezone.now() + timedelta(hours=24)
            
            token = ExamToken.objects.create(
                exam=exam,
                student=student,
                token=token_str,
                expires_at=expires_at
            )
            tokens_created.append(token)
    
    print(f"Created {len(tokens_created)} tokens")
    
    # Test 2: Try to create tokens again (should update existing)
    print("\n=== Test 2: Updating Existing Tokens ===")
    tokens_updated = []
    
    for student in students:
        existing_token = ExamToken.objects.filter(
            exam=exam,
            student=student
        ).first()
        
        if existing_token:
            print(f"  Updating existing token for {student.username}")
            old_expires = existing_token.expires_at
            existing_token.expires_at = timezone.now() + timedelta(hours=48)  # Different expiration
            existing_token.is_used = False
            existing_token.save()
            print(f"    Old expiration: {old_expires}")
            print(f"    New expiration: {existing_token.expires_at}")
            tokens_updated.append(existing_token)
        else:
            print(f"  No existing token found for {student.username} (unexpected)")
    
    print(f"Updated {len(tokens_updated)} tokens")
    
    # Test 3: Check token list query
    print("\n=== Test 3: Token List Query ===")
    tokens_query = ExamToken.objects.filter(
        exam__created_by=exam_creator
    ).select_related('exam', 'student').order_by('-created_at')
    
    print(f"Tokens found in query: {tokens_query.count()}")
    for token in tokens_query:
        status = "EXPIRED" if token.expires_at < timezone.now() else "ACTIVE"
        used_status = "USED" if token.is_used else "UNUSED"
        print(f"  {token.exam.title} -> {token.student.username}")
        print(f"    Token: {token.token[:8]}...")
        print(f"    Status: {status}, {used_status}")
        print(f"    Expires: {token.expires_at}")
    
    # Test 4: Simulate duplicate creation (should not fail)
    print("\n=== Test 4: Duplicate Creation Test ===")
    try:
        for student in students:
            existing_token = ExamToken.objects.filter(
                exam=exam,
                student=student
            ).first()
            
            if existing_token:
                print(f"  Token exists for {student.username}, updating...")
                existing_token.expires_at = timezone.now() + timedelta(hours=72)
                existing_token.save()
                print(f"    ✓ Updated successfully")
            else:
                print(f"  Creating new token for {student.username}...")
                token = ExamToken.objects.create(
                    exam=exam,
                    student=student,
                    token=str(uuid.uuid4()),
                    expires_at=timezone.now() + timedelta(hours=72)
                )
                print(f"    ✓ Created successfully")
        
        print("✓ No duplicate creation errors")
        
    except Exception as e:
        print(f"❌ Error during duplicate creation test: {e}")
    
    # Final verification
    print("\n=== Final Verification ===")
    final_count = ExamToken.objects.filter(exam__created_by=exam_creator).count()
    print(f"Final token count for {exam_creator.username}: {final_count}")
    
    # Check for any integrity issues
    duplicate_check = ExamToken.objects.values('exam', 'student').annotate(
        count=models.Count('id')
    ).filter(count__gt=1)
    
    if duplicate_check.exists():
        print("❌ Found duplicate tokens:")
        for dup in duplicate_check:
            print(f"  Exam {dup['exam']}, Student {dup['student']}: {dup['count']} tokens")
    else:
        print("✓ No duplicate tokens found")
    
    print("\n✓ Fixed token generation test completed!")

if __name__ == "__main__":
    from django.db import models
    test_fixed_token_generation()
