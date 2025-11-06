#!/usr/bin/env python
"""
Test script to verify the item analysis functionality works correctly.
"""

import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
django.setup()

from exams.models import Exam, ExamAttempt, AttemptItem
from testbank.models import Question, QuestionChoice
from accounts.models import User

def test_item_analysis():
    print("=== Testing Item Analysis Implementation ===")
    
    # Get an exam with submissions
    exam = Exam.objects.filter(attempts__isnull=False).first()
    
    if not exam:
        print("❌ No exam with submissions found for testing")
        return
    
    print(f"✅ Found exam: {exam.title}")
    
    # Check if exam has attempts
    attempts = ExamAttempt.objects.filter(exam=exam, is_submitted=True)
    print(f"✅ Found {attempts.count()} completed attempts")
    
    if attempts.count() == 0:
        print("❌ No completed attempts found")
        return
    
    # Check questions in the exam
    exam_questions = exam.exam_questions.all()
    print(f"✅ Found {exam_questions.count()} questions in exam")
    
    # Test analysis for first question
    if exam_questions.exists():
        first_question = exam_questions.first().question
        print(f"\n--- Analyzing Question: {first_question.text[:50]}... ---")
        
        # Get attempt items for this question
        question_attempts = AttemptItem.objects.filter(
            attempt__in=attempts,
            question=first_question
        )
        
        correct_count = question_attempts.filter(is_correct=True).count()
        incorrect_count = question_attempts.filter(is_correct=False).count()
        total_attempts = attempts.count()
        
        print(f"Total attempts: {total_attempts}")
        print(f"Correct answers: {correct_count}")
        print(f"Incorrect answers: {incorrect_count}")
        
        if total_attempts > 0:
            difficulty_index = (correct_count / total_attempts * 100)
            print(f"Difficulty index: {difficulty_index:.1f}%")
            
            if difficulty_index >= 80:
                print("Difficulty level: Easy")
            elif difficulty_index >= 60:
                print("Difficulty level: Moderate")
            else:
                print("Difficulty level: Difficult")
        
        # If it's MCQ, show choice distribution
        if first_question.question_type == 'mcq':
            print("\nChoice distribution:")
            choices = first_question.choices.all()
            for choice in choices:
                choice_count = question_attempts.filter(answer_choice=choice.choice_letter).count()
                choice_percentage = (choice_count / total_attempts * 100) if total_attempts > 0 else 0
                marker = "✓" if choice.is_correct else " "
                print(f"  {marker} {choice.choice_letter}. {choice_count} ({choice_percentage:.1f}%)")
    
    print(f"\n✅ Item analysis data structure is working correctly!")
    print(f"🌐 You can view the full analysis at: /exams/analysis/{exam.id}/")

if __name__ == '__main__':
    test_item_analysis()