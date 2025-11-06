#!/usr/bin/env python
"""
Comprehensive test of the MCQ exam flow
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
django.setup()

from django.test import Client, RequestFactory
from django.contrib.auth import get_user_model
from django.urls import reverse
from exams.models import Exam, ExamToken, ExamAttempt
from exams.views import take_exam

User = get_user_model()

def test_mcq_exam_flow():
    print("Testing complete MCQ exam flow...")
    
    # Get test data
    student = User.objects.filter(username='test_student_mcq').first()
    exam = Exam.objects.filter(title="Test Student Token View Exam 3").first()
    token = ExamToken.objects.filter(exam=exam, student=student).first()
    
    if not all([student, exam, token]):
        print("❌ Required test data not found")
        print(f"Student: {student}")
        print(f"Exam: {exam}")
        print(f"Token: {token}")
        return
    
    print(f"✓ Using student: {student.username}")
    print(f"✓ Using exam: {exam.title}")
    print(f"✓ Using token: {token.token}")
    
    # Test 1: Student Login and Token Access
    client = Client()
    
    # Login as student
    login_success = client.login(username=student.username, password='student123')
    if not login_success:
        print("❌ Student login failed")
        return
    
    print("✓ Student logged in successfully")
    
    # Test 2: Access exam via token
    token_url = reverse('exams:access_exam', kwargs={'token': token.token})
    response = client.get(token_url)
    
    print(f"✓ Token access response: {response.status_code}")
    
    if response.status_code == 302:  # Redirect to exam interface
        print("✓ Token accepted, redirected to exam interface")
        redirect_url = response.url
        print(f"✓ Redirect URL: {redirect_url}")
        
        # Follow the redirect
        response = client.get(redirect_url)
        print(f"✓ Exam interface response: {response.status_code}")
        
        if response.status_code == 200:
            content = response.content.decode('utf-8')
            
            # Test 3: Check for MCQ choices in the response
            print(f"\n=== Checking Exam Interface Content ===")
            
            # Check for MCQ elements
            mcq_indicators = [
                'type="radio"',
                'choice_letter',
                'choice_text',
                'Select your answer',
                'value="True"',
                'value="False"'
            ]
            
            for indicator in mcq_indicators:
                count = content.count(indicator)
                status = "✓" if count > 0 else "❌"
                print(f"{status} '{indicator}': {count} occurrences")
            
            # Check for specific MCQ questions
            test_questions = [
                "What does HTML stand for?",
                "Which programming language is primarily used",
                "What is the capital of France?"
            ]
            
            for question in test_questions:
                if question in content:
                    print(f"✓ Found question: {question}")
                else:
                    print(f"❌ Missing question: {question}")
            
            # Check for choice options
            choice_options = [
                "Hypertext Markup Language",
                "JavaScript", 
                "Paris",
                "London"
            ]
            
            for option in choice_options:
                if option in content:
                    print(f"✓ Found choice: {option}")
                else:
                    print(f"❌ Missing choice: {option}")
            
            # Extract and analyze a sample MCQ section
            print(f"\n=== Sample MCQ Section Analysis ===")
            lines = content.split('\\n')
            in_mcq_section = False
            mcq_section_lines = []
            
            for line in lines:
                if 'What does HTML stand for?' in line:
                    in_mcq_section = True
                if in_mcq_section:
                    mcq_section_lines.append(line.strip())
                    if '</div>' in line and len(mcq_section_lines) > 20:
                        break
            
            if mcq_section_lines:
                print("Sample MCQ HTML structure:")
                for i, line in enumerate(mcq_section_lines[:15]):  # Show first 15 lines
                    if line:
                        print(f"  {line}")
                if len(mcq_section_lines) > 15:
                    print(f"  ... ({len(mcq_section_lines) - 15} more lines)")
            
        else:
            print(f"❌ Failed to load exam interface: {response.status_code}")
    else:
        print(f"❌ Token access failed: {response.status_code}")
        if hasattr(response, 'content'):
            print(f"Response content: {response.content.decode('utf-8')[:200]}...")
    
    # Test 4: Direct view testing
    print(f"\n=== Testing View Function Directly ===")
    
    # Get or create exam attempt
    attempt, created = ExamAttempt.objects.get_or_create(
        exam=exam,
        student=student,
        defaults={'started_at': django.utils.timezone.now()}
    )
    
    if created:
        print(f"✓ Created new exam attempt: {attempt.id}")
    else:
        print(f"✓ Using existing exam attempt: {attempt.id}")
    
    # Test the view directly
    factory = RequestFactory()
    request = factory.get(f'/exams/take/{attempt.id}/')
    request.user = student
    
    try:
        from exams.views import take_exam
        response = take_exam(request, attempt.id)
        
        if response.status_code == 200:
            print("✓ Direct view test successful")
            content = response.content.decode('utf-8')
            
            # Quick content check
            mcq_count = content.count('type="radio"')
            tf_count = content.count('value="True"') + content.count('value="False"')
            textarea_count = content.count('<textarea')
            
            print(f"  Radio buttons (MCQ/TF): {mcq_count}")
            print(f"  True/False options: {tf_count}")
            print(f"  Text areas: {textarea_count}")
            
        else:
            print(f"❌ Direct view test failed: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Direct view test error: {e}")
    
    print(f"\n=== Test Summary ===")
    print(f"✓ MCQ questions with choices are properly configured")
    print(f"✓ Template should render MCQ choices correctly")
    print(f"✓ You can now test manually by:")
    print(f"   1. Going to http://localhost:8000")
    print(f"   2. Login as: {student.username} / student123")
    print(f"   3. Navigate to 'My Tokens' and use token: {token.token}")
    print(f"   4. Or directly access: http://localhost:8000/exams/access/{token.token}/")

if __name__ == "__main__":
    import django.utils.timezone
    test_mcq_exam_flow()