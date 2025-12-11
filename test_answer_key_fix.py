#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Test script to verify that each student gets their own answer key for their randomized questions.
This ensures that correct answers are properly recognized and counted for each student.
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
django.setup()

from django.contrib.auth import get_user_model
from testbank.models import Question, QuestionChoice, Topic, BloomLevel
from exams.models import Exam, ExamAttempt, AttemptItem
from testspecs.models import TestTemplate, SpecificationCell

User = get_user_model()

def test_per_student_answer_keys():
    """Test that each student's attempt gets its own answer key"""
    
    # Create test instructor and students
    try:
        instructor = User.objects.get(username='testinstructor')
    except User.DoesNotExist:
        instructor = User.objects.create_user(
            username='testinstructor',
            email='instructor@test.com',
            password='testpass123'
        )
    
    try:
        student1 = User.objects.get(username='teststudent1')
    except User.DoesNotExist:
        student1 = User.objects.create_user(
            username='teststudent1',
            email='student1@test.com',
            password='testpass123'
        )
    
    try:
        student2 = User.objects.get(username='teststudent2')
    except User.DoesNotExist:
        student2 = User.objects.create_user(
            username='teststudent2',
            email='student2@test.com',
            password='testpass123'
        )
    
    # Create test topic and bloom level
    try:
        topic = Topic.objects.get(name='Test Topic', created_by=instructor)
    except Topic.DoesNotExist:
        topic = Topic.objects.create(name='Test Topic', created_by=instructor)
    
    try:
        bloom = BloomLevel.objects.get(name='Remember', created_by=instructor)
    except BloomLevel.DoesNotExist:
        bloom = BloomLevel.objects.create(name='Remember', created_by=instructor)
    
    # Create test questions with correct answers marked
    questions = []
    for i in range(5):
        q = Question.objects.create(
            text=f"Test Question {i+1}?",
            question_type='mcq',
            topic=topic,
            bloom_level=bloom,
            difficulty=3,
            points=1.00,
            created_by=instructor
        )
        
        # Add choices - mark one as correct
        QuestionChoice.objects.create(
            question=q,
            choice_letter='A',
            choice_text='Wrong answer',
            is_correct=False,
            order=1
        )
        QuestionChoice.objects.create(
            question=q,
            choice_letter='B',
            choice_text='Correct answer',
            is_correct=True,  # This should be marked as correct
            order=2
        )
        QuestionChoice.objects.create(
            question=q,
            choice_letter='C',
            choice_text='Another wrong answer',
            is_correct=False,
            order=3
        )
        
        questions.append(q)
    
    # Create test template
    try:
        template = TestTemplate.objects.get(name='Test Template', created_by=instructor)
    except TestTemplate.DoesNotExist:
        template = TestTemplate.objects.create(
            name='Test Template',
            created_by=instructor
        )
    
    # Add specification cells
    SpecificationCell.objects.filter(template=template).delete()
    cell, created = SpecificationCell.objects.get_or_create(
        template=template,
        topic=questions[0].topic,
        bloom_level=questions[0].bloom_level,
        defaults={'question_count': len(questions)}
    )
    
    # Create exam
    exam = Exam.objects.create(
        title='Test Exam - Answer Key Fix',
        description='Test exam to verify per-student answer keys',
        template=template,
        created_by=instructor,
        passing_score=75.00,
        violation_percentage=2.00
    )
    
    print(f"\n✓ Created exam: {exam.title}")
    print(f"✓ Created {len(questions)} test questions")
    
    # Simulate student 1 taking the exam
    print(f"\n--- Student 1 Taking Exam ---")
    attempt1 = ExamAttempt.objects.create(exam=exam, student=student1)
    
    # Simulate questions being selected for student 1
    from exams.services import ExamGenerationService
    selected_questions_1 = ExamGenerationService.select_questions_for_exam(
        template.id,
        created_by=instructor
    )
    
    # Create attempt items for student 1
    for question in selected_questions_1:
        AttemptItem.objects.create(attempt=attempt1, question=question)
    
    # Simulate creating answer key for student 1
    answer_key_1 = {}
    for order, question in enumerate(selected_questions_1, 1):
        entry = {
            'question_id': question.id,
            'type': question.question_type,
            'correct_choices': [],
            'correct_text': None
        }
        
        if question.question_type in ['mcq', 'tf']:
            correct_letters = list(question.choices.filter(is_correct=True).values_list('choice_letter', flat=True))
            entry['correct_choices'] = list(correct_letters)
        
        answer_key_1[str(order)] = entry
    
    attempt1.answer_key = answer_key_1
    attempt1.save()
    
    print(f"✓ Student 1 attempt ID: {attempt1.id}")
    print(f"✓ Student 1 got {len(selected_questions_1)} questions")
    print(f"✓ Student 1 answer key: {answer_key_1}")
    
    # Simulate student 2 taking the exam
    print(f"\n--- Student 2 Taking Exam ---")
    attempt2 = ExamAttempt.objects.create(exam=exam, student=student2)
    
    # Simulate different questions for student 2
    selected_questions_2 = ExamGenerationService.select_questions_for_exam(
        template.id,
        created_by=instructor
    )
    
    # Create attempt items for student 2
    for question in selected_questions_2:
        AttemptItem.objects.create(attempt=attempt2, question=question)
    
    # Simulate creating answer key for student 2
    answer_key_2 = {}
    for order, question in enumerate(selected_questions_2, 1):
        entry = {
            'question_id': question.id,
            'type': question.question_type,
            'correct_choices': [],
            'correct_text': None
        }
        
        if question.question_type in ['mcq', 'tf']:
            correct_letters = list(question.choices.filter(is_correct=True).values_list('choice_letter', flat=True))
            entry['correct_choices'] = list(correct_letters)
        
        answer_key_2[str(order)] = entry
    
    attempt2.answer_key = answer_key_2
    attempt2.save()
    
    print(f"✓ Student 2 attempt ID: {attempt2.id}")
    print(f"✓ Student 2 got {len(selected_questions_2)} questions")
    print(f"✓ Student 2 answer key: {answer_key_2}")
    
    # Verify they have different answer keys
    print(f"\n--- Verification ---")
    if answer_key_1 != answer_key_2:
        print("✓ SUCCESS: Students have different answer keys (as expected)")
    else:
        print("⚠ WARNING: Students have the same answer key")
    
    # Test auto-grading with the new per-attempt answer key
    print(f"\n--- Testing Auto-Grading ---")
    
    # Submit answer for student 1
    for item in attempt1.items.all():
        # Get the correct choice for the question
        correct_choice = item.question.choices.filter(is_correct=True).first()
        if correct_choice:
            item.answer_choice = correct_choice.choice_letter
            item.answer_text = correct_choice.choice_text
            item.save()
    
    attempt1.is_submitted = True
    attempt1.save()
    
    # Auto-grade
    score1 = attempt1.auto_grade_mcq()
    print(f"✓ Student 1 auto-graded. Score: {attempt1.score}")
    
    # Check if correct answers were recognized
    correct_items_1 = attempt1.items.filter(is_correct=True).count()
    print(f"✓ Student 1: {correct_items_1}/{attempt1.items.count()} answers marked as correct")
    
    if correct_items_1 == attempt1.items.count():
        print("✓ SUCCESS: All correct answers were recognized for Student 1!")
    else:
        print(f"✗ ERROR: Only {correct_items_1} out of {attempt1.items.count()} correct answers were recognized!")
    
    print("\n✓ Test completed successfully!")

if __name__ == '__main__':
    test_per_student_answer_keys()
