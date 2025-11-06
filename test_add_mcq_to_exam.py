#!/usr/bin/env python
"""
Add MCQ questions with choices to an existing exam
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

def add_mcq_to_exam():
    print("Adding MCQ questions with choices to exam...")
    
    # Get an instructor
    instructor = User.objects.filter(role='instructor').first()
    if not instructor:
        print("❌ No instructor found")
        return
    
    print(f"✓ Using instructor: {instructor.username}")
    
    # Get MCQ questions with choices
    mcq_questions_with_choices = []
    mcq_questions = Question.objects.filter(question_type='mcq', created_by=instructor)
    
    for question in mcq_questions:
        if question.choices.exists():
            mcq_questions_with_choices.append(question)
    
    print(f"✓ Found {len(mcq_questions_with_choices)} MCQ questions with choices")
    
    if not mcq_questions_with_choices:
        print("❌ No MCQ questions with choices found")
        return
    
    # Get or create an exam
    exam = Exam.objects.filter(created_by=instructor).first()
    if not exam:
        # Create a new exam
        template = TestTemplate.objects.first()
        if not template:
            print("❌ No test template found")
            return
        
        exam = Exam.objects.create(
            title="MCQ Test Exam",
            description="Test exam with multiple choice questions",
            template=template,
            created_by=instructor,
            duration_minutes=45
        )
        print(f"✓ Created new exam: {exam.title}")
    else:
        print(f"✓ Using existing exam: {exam.title}")
    
    # Clear existing questions from exam
    exam.exam_questions.all().delete()
    print("✓ Cleared existing questions from exam")
    
    # Add MCQ questions with choices to exam
    for i, question in enumerate(mcq_questions_with_choices[:10]):  # Add max 10 questions
        exam_question = ExamQuestion.objects.create(
            exam=exam,
            question=question,
            order=i + 1
        )
        print(f"  ✓ Added question {i+1}: {question.text[:50]}... ({question.choices.count()} choices)")
    
    # Add some True/False questions
    tf_questions = Question.objects.filter(question_type='tf', created_by=instructor)[:3]
    order_counter = len(mcq_questions_with_choices) + 1
    
    for question in tf_questions:
        exam_question = ExamQuestion.objects.create(
            exam=exam,
            question=question,
            order=order_counter
        )
        print(f"  ✓ Added T/F question {order_counter}: {question.text[:50]}...")
        order_counter += 1
    
    # Add some Short Answer questions
    sa_questions = Question.objects.filter(question_type='sa', created_by=instructor)[:2]
    
    for question in sa_questions:
        exam_question = ExamQuestion.objects.create(
            exam=exam,
            question=question,
            order=order_counter
        )
        print(f"  ✓ Added SA question {order_counter}: {question.text[:50]}...")
        order_counter += 1
    
    # Display final exam summary
    print(f"\n=== Exam Summary ===")
    print(f"Exam: {exam.title}")
    print(f"Total questions: {exam.exam_questions.count()}")
    
    question_types = {}
    for eq in exam.exam_questions.all():
        q_type = eq.question.get_question_type_display()
        question_types[q_type] = question_types.get(q_type, 0) + 1
    
    for q_type, count in question_types.items():
        print(f"  {q_type}: {count}")
    
    # Verify MCQ choices are accessible
    print(f"\n=== Verifying MCQ Choices ===")
    mcq_exam_questions = exam.exam_questions.filter(question__question_type='mcq').prefetch_related('question__choices')
    
    for eq in mcq_exam_questions:
        question = eq.question
        choices = question.choices.all()
        print(f"Question {eq.order}: {question.text[:40]}...")
        print(f"  Choices: {choices.count()}")
        for choice in choices:
            correct_mark = " ✓" if choice.is_correct else ""
            print(f"    {choice.choice_letter}. {choice.choice_text}{correct_mark}")
    
    print(f"\n✓ Exam setup completed successfully!")
    print(f"You can now test the exam by taking it as a student.")
    print(f"Exam ID: {exam.id}")

if __name__ == "__main__":
    add_mcq_to_exam()