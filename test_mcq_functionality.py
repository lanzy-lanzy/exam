#!/usr/bin/env python
"""
Test the multiple choice question functionality
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
django.setup()

from django.contrib.auth import get_user_model
from testbank.models import Question, Topic, BloomLevel, QuestionChoice

User = get_user_model()

def test_mcq_functionality():
    print("Testing Multiple Choice Question Functionality...")
    
    # Get an instructor
    instructor = User.objects.filter(role='instructor').first()
    if not instructor:
        print("❌ No instructor found")
        return
    
    print(f"✓ Using instructor: {instructor.username}")
    
    # Get required objects
    topic = Topic.objects.first()
    bloom_level = BloomLevel.objects.first()
    
    if not topic or not bloom_level:
        print("❌ Missing topic or bloom level")
        return
    
    print(f"✓ Using topic: {topic.name}")
    print(f"✓ Using bloom level: {bloom_level.name}")
    
    # Create a multiple choice question
    question = Question.objects.create(
        text="What is the capital of France?",
        question_type='mcq',
        topic=topic,
        bloom_level=bloom_level,
        difficulty=2,
        points=1.0,
        tags="geography,capitals,france",
        created_by=instructor
    )
    
    print(f"✓ Created MCQ question: {question.id}")
    
    # Create choices
    choices_data = [
        ('A', 'London', False),
        ('B', 'Berlin', False),
        ('C', 'Paris', True),
        ('D', 'Madrid', False),
    ]
    
    created_choices = []
    for i, (letter, text, is_correct) in enumerate(choices_data):
        choice = QuestionChoice.objects.create(
            question=question,
            choice_letter=letter,
            choice_text=text,
            is_correct=is_correct,
            order=i
        )
        created_choices.append(choice)
        print(f"✓ Created choice {letter}: {text} {'(CORRECT)' if is_correct else ''}")
    
    # Test retrieving the question with choices
    print("\n=== Testing Question Retrieval ===")
    retrieved_question = Question.objects.get(id=question.id)
    choices = retrieved_question.choices.all().order_by('order', 'choice_letter')
    
    print(f"Question: {retrieved_question.text}")
    print(f"Type: {retrieved_question.get_question_type_display()}")
    print(f"Choices count: {choices.count()}")
    
    for choice in choices:
        status = "✓ CORRECT" if choice.is_correct else "  "
        print(f"  {status} {choice.choice_letter}. {choice.choice_text}")
    
    # Test finding correct answer
    correct_choice = choices.filter(is_correct=True).first()
    if correct_choice:
        print(f"✓ Correct answer: {correct_choice.choice_letter}. {correct_choice.choice_text}")
    else:
        print("❌ No correct answer found")
    
    # Test validation
    print("\n=== Testing Validation ===")
    
    # Check that only one correct answer exists
    correct_count = choices.filter(is_correct=True).count()
    print(f"Correct answers count: {correct_count}")
    if correct_count == 1:
        print("✓ Validation passed: Exactly one correct answer")
    else:
        print("❌ Validation failed: Should have exactly one correct answer")
    
    # Check that all choices have unique letters
    letters = list(choices.values_list('choice_letter', flat=True))
    unique_letters = set(letters)
    if len(letters) == len(unique_letters):
        print("✓ Validation passed: All choice letters are unique")
    else:
        print("❌ Validation failed: Duplicate choice letters found")
    
    # Test question statistics
    print("\n=== Question Statistics ===")
    total_questions = Question.objects.count()
    mcq_questions = Question.objects.filter(question_type='mcq').count()
    mcq_with_choices = Question.objects.filter(
        question_type='mcq',
        choices__isnull=False
    ).distinct().count()
    
    print(f"Total questions: {total_questions}")
    print(f"MCQ questions: {mcq_questions}")
    print(f"MCQ with choices: {mcq_with_choices}")
    
    # Test choice statistics
    total_choices = QuestionChoice.objects.count()
    correct_choices = QuestionChoice.objects.filter(is_correct=True).count()
    
    print(f"Total choices: {total_choices}")
    print(f"Correct choices: {correct_choices}")
    
    # Test admin functionality
    print("\n=== Testing Admin Integration ===")
    try:
        from django.contrib import admin
        from testbank.admin import QuestionAdmin, QuestionChoiceAdmin
        print("✓ Admin classes imported successfully")
        
        # Test inline functionality
        question_admin = QuestionAdmin(Question, admin.site)
        inlines = question_admin.get_inlines(None, question)
        if inlines:
            print("✓ MCQ question shows choice inline in admin")
        else:
            print("❌ MCQ question doesn't show choice inline in admin")
            
    except Exception as e:
        print(f"❌ Admin integration error: {e}")
    
    # Clean up test data
    print("\n=== Cleaning Up Test Data ===")
    QuestionChoice.objects.filter(question=question).delete()
    question.delete()
    print("✓ Test data cleaned up")
    
    print("\n✓ Multiple Choice Question functionality test completed!")

if __name__ == "__main__":
    test_mcq_functionality()
