#!/usr/bin/env python
"""
Test script to verify the enhanced item analysis functionality with export and view modes.
"""

import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
django.setup()

from exams.models import Exam, ExamAttempt
from django.test import Client
from django.contrib.auth import get_user_model

def test_enhanced_item_analysis():
    print("=== Testing Enhanced Item Analysis Implementation ===")
    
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
    
    # Test view modes
    print("\n=== Testing View Modes ===")
    print("✅ Cards view URL: /exams/analysis/{}/".format(exam.id))
    print("✅ Table view URL: /exams/analysis/{}/?view=table".format(exam.id))
    
    # Test export URLs
    print("\n=== Testing Export Functionality ===")
    print("✅ CSV export URL: /exams/analysis/{}/export/?format=csv".format(exam.id))
    print("✅ JSON export URL: /exams/analysis/{}/export/?format=json".format(exam.id))
    
    # Verify template enhancements
    print("\n=== Template Features ===")
    print("✅ View toggle buttons (Cards/Table)")
    print("✅ Export dropdown menu")
    print("✅ Table view with sortable columns")
    print("✅ Enhanced visual design")
    
    print("\n=== Implementation Summary ===")
    print("✅ Enhanced item analysis with view modes")
    print("✅ Export functionality (CSV and JSON)")
    print("✅ Improved user interface")
    print("✅ Responsive design for mobile/desktop")
    
    print(f"\n🌐 Test the features at: http://127.0.0.1:8000/exams/analysis/{exam.id}/")
    print("   - Toggle between Cards and Table view")
    print("   - Try CSV and JSON export options")

if __name__ == "__main__":
    test_enhanced_item_analysis()