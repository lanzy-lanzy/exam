#!/usr/bin/env python
"""
Debug template rendering for MCQ choices
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
django.setup()

from django.contrib.auth import get_user_model
from django.template import Template, Context
from exams.models import Exam, ExamQuestion
from testbank.models import Question

User = get_user_model()

def debug_template_rendering():
    print("Debugging template rendering for MCQ choices...")
    
    # Get the exam with MCQ questions
    instructor = User.objects.filter(role='instructor').first()
    exam = Exam.objects.filter(created_by=instructor, title="Test Student Token View Exam 3").first()
    
    if not exam:
        print("❌ Test exam not found")
        return
    
    print(f"✓ Found exam: {exam.title}")
    
    # Get questions with proper prefetch
    exam_questions = exam.exam_questions.select_related('question__topic', 'question__bloom_level').prefetch_related('question__choices').order_by('order')
    questions = [eq.question for eq in exam_questions]
    
    print(f"✓ Found {len(questions)} questions")
    
    # Test each question type
    for i, question in enumerate(questions[:5]):  # Test first 5
        print(f"\n--- Question {i+1} ---")
        print(f"Type: {question.question_type}")
        print(f"Text: {question.text[:50]}...")
        
        if question.question_type == 'mcq':
            choices = question.choices.all()
            print(f"Choices exists: {choices.exists()}")
            print(f"Choices count: {choices.count()}")
            
            if choices.exists():
                print("Choices:")
                for choice in choices:
                    print(f"  {choice.choice_letter}. {choice.choice_text} ({'✓' if choice.is_correct else ''})")
            else:
                print("  ❌ No choices found!")
        elif question.question_type == 'tf':
            print("True/False question - should show True/False options")
        else:
            print(f"{question.get_question_type_display()} question - should show text area")
    
    # Test template rendering snippet
    template_content = """
    {% for question in questions %}
        <div class="question" data-type="{{ question.question_type }}">
            <h3>{{ question.text }}</h3>
            {% if question.question_type == 'mcq' %}
                {% if question.choices.exists %}
                    <div class="mcq-choices">
                        {% for choice in question.choices.all %}
                            <label>
                                <input type="radio" name="question_{{ question.id }}" value="{{ choice.choice_text }}">
                                {{ choice.choice_letter }}. {{ choice.choice_text }}
                            </label>
                        {% endfor %}
                    </div>
                {% else %}
                    <input type="text" name="question_{{ question.id }}" placeholder="No choices available - text input">
                {% endif %}
            {% elif question.question_type == 'tf' %}
                <div class="tf-options">
                    <label><input type="radio" name="question_{{ question.id }}" value="True"> True</label>
                    <label><input type="radio" name="question_{{ question.id }}" value="False"> False</label>
                </div>
            {% else %}
                <textarea name="question_{{ question.id }}" placeholder="Enter your answer"></textarea>
            {% endif %}
        </div>
    {% endfor %}
    """
    
    template = Template(template_content)
    context = Context({'questions': questions})
    rendered = template.render(context)
    
    print(f"\n=== Template Rendering Test ===")
    print("Looking for key indicators in rendered HTML:")
    
    # Check for MCQ elements
    mcq_indicators = [
        'mcq-choices',
        'choice_letter',
        'choice_text',
        'type="radio"'
    ]
    
    for indicator in mcq_indicators:
        count = rendered.count(indicator)
        print(f"  '{indicator}': {count} occurrences")
    
    # Check for TF elements  
    tf_indicators = [
        'tf-options',
        'value="True"',
        'value="False"'
    ]
    
    for indicator in tf_indicators:
        count = rendered.count(indicator)
        print(f"  '{indicator}': {count} occurrences")
    
    # Print sample rendered HTML for first MCQ question
    mcq_questions = [q for q in questions if q.question_type == 'mcq']
    if mcq_questions:
        print(f"\n=== Sample MCQ HTML ===")
        # Extract the relevant part for the first MCQ
        lines = rendered.split('\n')
        in_mcq = False
        for line in lines:
            if 'data-type="mcq"' in line:
                in_mcq = True
            if in_mcq:
                print(line.strip())
                if '</div>' in line and 'question' in line:
                    break

if __name__ == "__main__":
    debug_template_rendering()