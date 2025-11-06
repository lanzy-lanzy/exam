#!/usr/bin/env python
"""
Check what data is available for each instructor
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
django.setup()

from django.contrib.auth import get_user_model
from testspecs.models import TestTemplate
from exams.models import Exam
from testbank.models import Question

User = get_user_model()

def check_instructor_data():
    print("Checking data for each instructor...")
    
    instructors = User.objects.filter(role='instructor')
    
    for instructor in instructors:
        print(f"\n=== {instructor.username} ===")
        
        # Check templates
        templates = TestTemplate.objects.filter(created_by=instructor)
        print(f"Templates: {templates.count()}")
        for template in templates:
            print(f"  - {template.name}")
        
        # Check questions
        questions = Question.objects.filter(created_by=instructor)
        print(f"Questions: {questions.count()}")
        
        # Check exams
        exams = Exam.objects.filter(created_by=instructor)
        print(f"Exams: {exams.count()}")
        for exam in exams:
            print(f"  - {exam.title} (Created: {exam.created_at})")

if __name__ == "__main__":
    check_instructor_data()
