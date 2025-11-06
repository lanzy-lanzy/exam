#!/usr/bin/env python
"""
Final verification that MCQ choices are working correctly
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
django.setup()

from django.contrib.auth import get_user_model
from exams.models import Exam, ExamToken, ExamAttempt
from testbank.models import Question

User = get_user_model()

def final_verification():
    print("🔍 FINAL VERIFICATION: MCQ Choices Implementation")
    print("=" * 60)
    
    # Check the exam setup
    instructor = User.objects.filter(role='instructor').first()
    exam = Exam.objects.filter(created_by=instructor, title="Test Student Token View Exam 3").first()
    student = User.objects.filter(username='test_student_mcq').first()
    token = ExamToken.objects.filter(exam=exam, student=student).first()
    
    print(f"📋 Exam: {exam.title}")
    print(f"👤 Student: {student.username}")
    print(f"🎫 Token: {token.token}")
    print()
    
    # Verify questions and choices
    exam_questions = exam.exam_questions.prefetch_related('question__choices').order_by('order')
    
    print("📝 QUESTION ANALYSIS:")
    print("-" * 40)
    
    mcq_count = 0
    mcq_with_choices = 0
    tf_count = 0
    sa_count = 0
    
    for eq in exam_questions:
        question = eq.question
        q_type = question.question_type
        
        if q_type == 'mcq':
            mcq_count += 1
            choices = question.choices.all()
            if choices.exists():
                mcq_with_choices += 1
                print(f"✅ Q{eq.order}: MCQ with {choices.count()} choices")
                for choice in choices:
                    mark = " 🎯" if choice.is_correct else ""
                    print(f"     {choice.choice_letter}. {choice.choice_text[:40]}...{mark}")
            else:
                print(f"❌ Q{eq.order}: MCQ without choices")
        elif q_type == 'tf':
            tf_count += 1
            print(f"✅ Q{eq.order}: True/False")
        elif q_type == 'sa':
            sa_count += 1
            print(f"✅ Q{eq.order}: Short Answer")
        
        print()
    
    print("📊 QUESTION SUMMARY:")
    print("-" * 40)
    print(f"Multiple Choice Questions: {mcq_count}")
    print(f"  ├─ With choices: {mcq_with_choices}")
    print(f"  └─ Without choices: {mcq_count - mcq_with_choices}")
    print(f"True/False Questions: {tf_count}")
    print(f"Short Answer Questions: {sa_count}")
    print(f"Total Questions: {exam_questions.count()}")
    print()
    
    # Check template rendering capability
    from django.template.loader import get_template
    from django.template import Context
    
    template = get_template('exams/take_exam.html')
    
    # Create a mock exam attempt
    attempt = ExamAttempt.objects.filter(exam=exam, student=student).first()
    if not attempt:
        attempt = ExamAttempt.objects.create(
            exam=exam,
            student=student,
            started_at=django.utils.timezone.now()
        )
    
    questions = [eq.question for eq in exam_questions]
    
    print("🎨 TEMPLATE VERIFICATION:")
    print("-" * 40)
    
    # Test template context
    context = {
        'attempt': attempt,
        'questions': questions,
        'duration': exam.duration_minutes or 60
    }
    
    try:
        rendered = template.render(context)
        
        # Count rendered elements
        radio_count = rendered.count('type="radio"')
        mcq_choice_sections = rendered.count('Select your answer')
        tf_sections = rendered.count('Select True or False')
        textarea_count = rendered.count('<textarea')
        
        print(f"✅ Template rendered successfully")
        print(f"📻 Radio buttons found: {radio_count}")
        print(f"🔘 MCQ choice sections: {mcq_choice_sections}")
        print(f"⚡ True/False sections: {tf_sections}")
        print(f"📝 Text areas found: {textarea_count}")
        
        # Verify specific choices are rendered
        choice_texts = [
            "Hypertext Markup Language",
            "JavaScript",
            "Paris"
        ]
        
        print(f"\n🔍 Specific choice verification:")
        for choice_text in choice_texts:
            if choice_text in rendered:
                print(f"✅ Found: {choice_text}")
            else:
                print(f"❌ Missing: {choice_text}")
        
    except Exception as e:
        print(f"❌ Template rendering failed: {e}")
    
    print()
    print("🚀 TESTING INSTRUCTIONS:")
    print("-" * 40)
    print("1. Open browser and go to: http://localhost:8000")
    print(f"2. Login with: {student.username} / student123")
    print("3. Navigate to 'My Tokens' in the sidebar")
    print(f"4. Use token: {token.token}")
    print("5. Verify that:")
    print("   ✓ MCQ questions show multiple choice options")
    print("   ✓ True/False questions show True/False buttons")
    print("   ✓ Short Answer questions show text areas")
    print()
    print("🔧 FIXES IMPLEMENTED:")
    print("-" * 40)
    print("✅ Updated take_exam view to prefetch question choices")
    print("✅ Fixed template to use 'question.choices.exists'")
    print("✅ Created MCQ questions with proper choices")
    print("✅ Added questions to test exam")
    print("✅ Generated test token for student")
    print()
    
    if mcq_with_choices == mcq_count and mcq_count > 0:
        print("🎉 SUCCESS: All MCQ questions have choices and should display correctly!")
    else:
        print("⚠️  WARNING: Some MCQ questions may not have choices")
    
    print("=" * 60)

if __name__ == "__main__":
    import django.utils.timezone
    final_verification()