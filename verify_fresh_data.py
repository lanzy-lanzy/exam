#!/usr/bin/env python
"""
Verify that fresh data generation was successful
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
django.setup()

from django.contrib.auth import get_user_model
from testbank.models import Question, QuestionChoice, Topic, BloomLevel
from exams.models import Exam, ExamToken, ExamQuestion

User = get_user_model()

def verify_fresh_data():
    print("🔍 VERIFYING FRESH DATA GENERATION")
    print("=" * 50)
    
    # Verify users
    instructors = User.objects.filter(role='instructor')
    students = User.objects.filter(role='student')
    admins = User.objects.filter(role='admin')
    
    print(f"👥 USERS:")
    print(f"  Instructors: {instructors.count()}")
    print(f"  Students: {students.count()}")
    print(f"  Admins: {admins.count()}")
    
    # Verify topics and bloom levels
    topics = Topic.objects.all()
    bloom_levels = BloomLevel.objects.all()
    
    print(f"\n📚 ACADEMIC STRUCTURE:")
    print(f"  Topics: {topics.count()}")
    print(f"  Bloom Levels: {bloom_levels.count()}")
    
    # Verify questions
    mcq_questions = Question.objects.filter(question_type='mcq')
    tf_questions = Question.objects.filter(question_type='tf')
    sa_questions = Question.objects.filter(question_type='sa')
    la_questions = Question.objects.filter(question_type='la')
    
    print(f"\n❓ QUESTIONS:")
    print(f"  Multiple Choice: {mcq_questions.count()}")
    print(f"  True/False: {tf_questions.count()}")
    print(f"  Short Answer: {sa_questions.count()}")
    print(f"  Long Answer: {la_questions.count()}")
    print(f"  Total: {Question.objects.count()}")
    
    # Verify MCQ choices
    mcq_with_choices = 0
    total_choices = 0
    
    for question in mcq_questions:
        choices = question.choices.all()
        if choices.exists():
            mcq_with_choices += 1
            total_choices += choices.count()
    
    print(f"\n🔘 MCQ CHOICES:")
    print(f"  MCQ questions with choices: {mcq_with_choices}/{mcq_questions.count()}")
    print(f"  Total choices: {total_choices}")
    
    # Verify exams
    exams = Exam.objects.all()
    print(f"\n📋 EXAMS:")
    print(f"  Total exams: {exams.count()}")
    
    for exam in exams:
        question_count = exam.exam_questions.count()
        print(f"  - {exam.title}: {question_count} questions")
    
    # Verify tokens
    tokens = ExamToken.objects.all()
    print(f"\n🎫 TOKENS:")
    print(f"  Total tokens: {tokens.count()}")
    
    # Group tokens by exam
    for exam in exams:
        exam_tokens = tokens.filter(exam=exam)
        print(f"  - {exam.title}: {exam_tokens.count()} tokens")
    
    # Test login credentials
    print(f"\n🔐 CREDENTIAL VERIFICATION:")
    
    # Test instructor login
    instructor = instructors.first()
    if instructor and instructor.check_password('instructor2024'):
        print(f"  ✅ Instructor login works: {instructor.username}")
    else:
        print(f"  ❌ Instructor login failed")
    
    # Test student login
    student = students.first()
    if student and student.check_password('student2024'):
        print(f"  ✅ Student login works: {student.username}")
    else:
        print(f"  ❌ Student login failed")
    
    # Test admin login
    admin = admins.first()
    if admin and admin.check_password('admin2024'):
        print(f"  ✅ Admin login works: {admin.username}")
    else:
        print(f"  ❌ Admin login failed")
    
    # Sample MCQ verification
    print(f"\n🎯 SAMPLE MCQ VERIFICATION:")
    sample_mcq = mcq_questions.first()
    if sample_mcq:
        print(f"  Question: {sample_mcq.text}")
        choices = sample_mcq.choices.all()
        for choice in choices:
            correct_mark = " ✅" if choice.is_correct else ""
            print(f"    {choice.choice_letter}. {choice.choice_text}{correct_mark}")
    
    # Overall status
    print(f"\n🎉 VERIFICATION SUMMARY:")
    print(f"=" * 50)
    
    checks = [
        (instructors.count() >= 2, "Instructors created"),
        (students.count() >= 5, "Students created"),
        (admins.count() >= 1, "Admin created"),
        (topics.count() >= 10, "Topics created"),
        (bloom_levels.count() >= 6, "Bloom levels created"),
        (mcq_questions.count() >= 10, "MCQ questions created"),
        (tf_questions.count() >= 5, "T/F questions created"),
        (mcq_with_choices == mcq_questions.count(), "All MCQs have choices"),
        (exams.count() >= 3, "Exams created"),
        (tokens.count() >= 8, "Tokens created")
    ]
    
    passed = 0
    for check, description in checks:
        status = "✅" if check else "❌"
        print(f"  {status} {description}")
        if check:
            passed += 1
    
    print(f"\n📊 FINAL SCORE: {passed}/{len(checks)} checks passed")
    
    if passed == len(checks):
        print(f"🎉 ALL CHECKS PASSED! Fresh data generation was successful!")
        print(f"\n🚀 Ready to test:")
        print(f"   1. Start server: python manage.py runserver")
        print(f"   2. Login as student: alice_cooper / student2024")
        print(f"   3. Go to 'My Tokens' and test exam taking")
        print(f"   4. Verify MCQ choices display correctly")
    else:
        print(f"⚠️  Some checks failed. Please review the output above.")

if __name__ == "__main__":
    verify_fresh_data()