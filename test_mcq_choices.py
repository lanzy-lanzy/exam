#!/usr/bin/env python
"""
Test and verify MCQ choices in exams
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
django.setup()

from django.contrib.auth import get_user_model
from testbank.models import Question, QuestionChoice, Topic, BloomLevel
from exams.models import Exam, ExamQuestion
from testspecs.models import TestTemplate

User = get_user_model()

def test_mcq_choices():
    print("Testing MCQ choices in exam questions...")
    
    # Get an instructor
    instructor = User.objects.filter(role='instructor').first()
    if not instructor:
        print("❌ No instructor found")
        return
    
    print(f"✓ Using instructor: {instructor.username}")
    
    # Check if we have any MCQ questions with choices
    mcq_questions = Question.objects.filter(question_type='mcq', created_by=instructor)
    print(f"✓ Found {mcq_questions.count()} MCQ questions by instructor")
    
    # Check choices for each MCQ question
    questions_with_choices = 0
    questions_without_choices = 0
    
    for question in mcq_questions[:5]:  # Check first 5
        choices = question.choices.all()
        print(f"\nQuestion: {question.text[:50]}...")
        print(f"Choices count: {choices.count()}")
        
        if choices.exists():
            questions_with_choices += 1
            for choice in choices:
                correct_indicator = "(Correct)" if choice.is_correct else ""
                print(f"  {choice.choice_letter}. {choice.choice_text} {correct_indicator}")
        else:
            questions_without_choices += 1
            print("  ❌ No choices found for this MCQ question")
    
    print(f"\n=== Summary ===")
    print(f"MCQ questions with choices: {questions_with_choices}")
    print(f"MCQ questions without choices: {questions_without_choices}")
    
    # Check if we need to create some sample MCQ questions with choices
    if questions_without_choices > 0 or mcq_questions.count() == 0:
        print(f"\n=== Creating Sample MCQ Questions ===")
        create_sample_mcq_questions(instructor)
    
    # Check existing exams
    print(f"\n=== Checking Exams ===")
    exams = Exam.objects.filter(created_by=instructor)[:3]
    
    for exam in exams:
        print(f"\nExam: {exam.title}")
        exam_questions = exam.exam_questions.prefetch_related('question__choices').all()
        print(f"Total questions: {exam_questions.count()}")
        
        mcq_count = 0
        mcq_with_choices = 0
        
        for eq in exam_questions:
            question = eq.question
            if question.question_type == 'mcq':
                mcq_count += 1
                if question.choices.exists():
                    mcq_with_choices += 1
                    print(f"  ✓ MCQ with {question.choices.count()} choices: {question.text[:30]}...")
                else:
                    print(f"  ❌ MCQ without choices: {question.text[:30]}...")
        
        print(f"  MCQ questions: {mcq_count}")
        print(f"  MCQ with choices: {mcq_with_choices}")

def create_sample_mcq_questions(instructor):
    """Create sample MCQ questions with choices"""
    
    # Get or create required objects
    topic, _ = Topic.objects.get_or_create(
        name="Sample Topic",
        defaults={'description': 'Sample topic for testing'}
    )
    
    bloom_level, _ = BloomLevel.objects.get_or_create(
        name="Remember",
        defaults={'level': 1, 'description': 'Basic recall'}
    )
    
    # Create sample MCQ questions
    sample_questions = [
        {
            'text': 'What is the capital of France?',
            'choices': [
                ('A', 'London', False),
                ('B', 'Paris', True),
                ('C', 'Berlin', False),
                ('D', 'Madrid', False)
            ]
        },
        {
            'text': 'Which programming language is primarily used for web development?',
            'choices': [
                ('A', 'Python', False),
                ('B', 'JavaScript', True),
                ('C', 'C++', False),
                ('D', 'Java', False)
            ]
        },
        {
            'text': 'What does HTML stand for?',
            'choices': [
                ('A', 'Hypertext Markup Language', True),
                ('B', 'High Tech Modern Language', False),
                ('C', 'Home Tool Markup Language', False),
                ('D', 'Hyperlink and Text Markup Language', False)
            ]
        }
    ]
    
    for q_data in sample_questions:
        # Check if question already exists
        existing = Question.objects.filter(
            text=q_data['text'],
            created_by=instructor
        ).first()
        
        if existing:
            print(f"  Question already exists: {q_data['text'][:30]}...")
            continue
        
        # Create question
        question = Question.objects.create(
            text=q_data['text'],
            question_type='mcq',
            topic=topic,
            bloom_level=bloom_level,
            difficulty=2,
            points=1.0,
            created_by=instructor
        )
        
        # Create choices
        for choice_data in q_data['choices']:
            letter, text, is_correct = choice_data
            QuestionChoice.objects.create(
                question=question,
                choice_letter=letter,
                choice_text=text,
                is_correct=is_correct,
                order=ord(letter) - ord('A')  # A=0, B=1, etc.
            )
        
        print(f"  ✓ Created MCQ question: {question.text[:30]}... with {len(q_data['choices'])} choices")
    
    print(f"✓ Sample MCQ questions created successfully!")

if __name__ == "__main__":
    test_mcq_choices()