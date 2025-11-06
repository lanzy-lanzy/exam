#!/usr/bin/env python
"""
Test the bulk token generation functionality
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
django.setup()

from django.contrib.auth import get_user_model
from exams.models import Exam, ExamToken
from testspecs.models import TestTemplate

User = get_user_model()

def test_bulk_token_generation():
    print("Testing Bulk Token Generation...")
    
    # Get an instructor
    instructor = User.objects.filter(role='instructor').first()
    if not instructor:
        print("❌ No instructor found")
        return
    
    print(f"✓ Using instructor: {instructor.username}")
    
    # Get an exam
    exam = Exam.objects.filter(created_by=instructor).first()
    if not exam:
        print("❌ No exam found for instructor")
        return
    
    print(f"✓ Using exam: {exam.title}")
    
    # Get students
    students = User.objects.filter(role='student')[:5]  # Get first 5 students
    if not students:
        print("❌ No students found")
        return
    
    print(f"✓ Found {students.count()} students")
    
    # Check existing tokens
    existing_tokens = ExamToken.objects.filter(exam=exam)
    print(f"✓ Existing tokens for this exam: {existing_tokens.count()}")
    
    # Test the check_existing_tokens functionality
    print("\n=== Testing Existing Token Check ===")
    for token in existing_tokens[:3]:  # Show first 3
        print(f"  - {token.student.username}: {token.token[:8]}... (expires: {token.expires_at})")
    
    # Test bulk generation simulation
    print("\n=== Testing Bulk Generation Simulation ===")
    student_ids = [str(student.id) for student in students]
    print(f"Student IDs for bulk generation: {student_ids}")
    
    # Check which students already have tokens
    students_with_tokens = []
    students_without_tokens = []
    
    for student in students:
        has_token = ExamToken.objects.filter(exam=exam, student=student).exists()
        if has_token:
            students_with_tokens.append(student.username)
        else:
            students_without_tokens.append(student.username)
    
    print(f"Students with existing tokens: {students_with_tokens}")
    print(f"Students without tokens: {students_without_tokens}")
    
    # Test search functionality simulation
    print("\n=== Testing Search Functionality ===")
    search_terms = ['john', 'student', '@example.com']
    
    for term in search_terms:
        matching_students = User.objects.filter(
            role='student'
        ).filter(
            models.Q(username__icontains=term) |
            models.Q(first_name__icontains=term) |
            models.Q(last_name__icontains=term) |
            models.Q(email__icontains=term)
        )
        print(f"Search '{term}': {matching_students.count()} matches")
    
    print("\n✓ Bulk token generation test completed!")

if __name__ == "__main__":
    from django.db import models
    test_bulk_token_generation()
