#!/usr/bin/env python
"""
Quick test to verify randomized exam questions implementation
"""

import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
django.setup()

from accounts.models import User
from testbank.models import Topic, BloomLevel, Question, QuestionChoice
from testspecs.models import TestTemplate, SpecificationCell
from exams.models import Exam, ExamAttempt
from exams.services import ExamGenerationService
from django.utils import timezone
from datetime import timedelta

def setup_test_data():
    """Create test data for randomization testing"""
    print("Setting up test data...")
    
    # Create instructor
    instructor, _ = User.objects.get_or_create(
        username='randtest_instructor',
        defaults={'password': 'test123', 'role': 'instructor', 'email': 'randtest@test.com'}
    )
    
    # Create students
    students = []
    for i in range(3):
        student, _ = User.objects.get_or_create(
            username=f'randtest_student{i+1}',
            defaults={'password': 'test123', 'role': 'student', 'email': f'randtest_student{i+1}@test.com'}
        )
        students.append(student)
    
    # Create topic and bloom level
    topic, _ = Topic.objects.get_or_create(name='Test Topic', created_by=instructor)
    bloom_level, _ = BloomLevel.objects.get_or_create(name='Knowledge')
    
    # Create 10 MCQ questions
    questions = []
    for i in range(1, 11):
        q, created = Question.objects.get_or_create(
            text=f'Test Question {i}',
            topic=topic,
            bloom_level=bloom_level,
            created_by=instructor,
            defaults={'question_type': 'mcq', 'points': 1, 'difficulty': 'medium'}
        )
        if created:
            # Add choices
            for j, letter in enumerate(['A', 'B', 'C', 'D']):
                QuestionChoice.objects.create(
                    question=q,
                    choice_letter=letter,
                    choice_text=f'Option {letter}',
                    is_correct=(j == 0)
                )
        questions.append(q)
    
    # Create template
    template, _ = TestTemplate.objects.get_or_create(
        title='Randomization Test Template',
        created_by=instructor,
        defaults={'description': 'Template for testing randomization'}
    )
    
    # Add specification cell (5 questions from topic)
    spec_cell, _ = SpecificationCell.objects.get_or_create(
        template=template,
        topic=topic,
        bloom_level=bloom_level,
        defaults={'question_count': 5, 'order': 1}
    )
    
    # Create exam
    exam, _ = Exam.objects.get_or_create(
        title='Randomization Test Exam',
        template=template,
        created_by=instructor,
        defaults={'description': 'Testing question randomization', 'passing_score': 70.0}
    )
    
    return {
        'instructor': instructor,
        'students': students,
        'exam': exam,
        'template': template,
        'questions': questions
    }

def test_randomization():
    """Test that each student gets different randomized questions"""
    print("\nTesting Randomization Implementation...")
    print("=" * 60)
    
    # Setup
    data = setup_test_data()
    exam = data['exam']
    students = data['students']
    template = data['template']
    
    student_questions = {}
    
    # Simulate each student taking the exam
    for idx, student in enumerate(students, 1):
        print(f"\nStudent {idx} ({student.username}):")
        
        # Create attempt
        attempt = ExamAttempt.objects.create(
            exam=exam,
            student=student
        )
        
        # Generate randomized questions (first time access)
        selected_questions = ExamGenerationService.select_questions_for_exam(
            template.id,
            created_by=exam.created_by
        )
        
        # Get question IDs
        question_ids = [q.id for q in selected_questions]
        question_texts = [q.text for q in selected_questions]
        
        student_questions[student.username] = {
            'ids': question_ids,
            'texts': question_texts
        }
        
        print(f"  Question IDs: {question_ids}")
        print(f"  Questions: {question_texts}")
    
    # Test Results
    print("\n" + "=" * 60)
    print("TEST RESULTS:")
    print("=" * 60)
    
    # Check that each student got 5 questions
    all_passed = True
    
    print("\n1. Question Count Check:")
    for username, data_dict in student_questions.items():
        count = len(data_dict['ids'])
        status = "✓ PASS" if count == 5 else "✗ FAIL"
        print(f"   {username}: {count} questions {status}")
        if count != 5:
            all_passed = False
    
    # Check that students got different questions
    print("\n2. Question Uniqueness Check:")
    usernames = list(student_questions.keys())
    for i in range(len(usernames)):
        for j in range(i + 1, len(usernames)):
            user1 = usernames[i]
            user2 = usernames[j]
            
            ids1 = set(student_questions[user1]['ids'])
            ids2 = set(student_questions[user2]['ids'])
            
            # Calculate overlap
            overlap = ids1 & ids2
            overlap_count = len(overlap)
            
            # It's OK if there's some overlap (randomization doesn't guarantee uniqueness)
            # But there should be SOME difference
            if ids1 == ids2:
                status = "✗ FAIL - IDENTICAL QUESTIONS"
                all_passed = False
            else:
                status = f"✓ PASS ({overlap_count}/5 questions overlap)"
            
            print(f"   {user1} vs {user2}: {status}")
    
    # Overall result
    print("\n" + "=" * 60)
    if all_passed:
        print("✓ RANDOMIZATION TESTS PASSED!")
        print("\nEach student receives:")
        print("  - The correct number of questions (5)")
        print("  - Different questions from other students")
        print("\nThe randomization feature is working correctly.")
    else:
        print("✗ RANDOMIZATION TESTS FAILED")
        print("\nPlease review the implementation.")
    
    print("=" * 60)
    
    return all_passed

if __name__ == '__main__':
    try:
        success = test_randomization()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n✗ TEST ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
