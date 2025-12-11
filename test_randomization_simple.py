#!/usr/bin/env python
"""
Simple test to verify randomized exam questions are generated
"""

import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
django.setup()

from exams.services import ExamGenerationService
from testspecs.models import TestTemplate

def test_randomization():
    """Test that select_questions_for_exam returns randomized questions"""
    print("\n" + "=" * 70)
    print("RANDOMIZED EXAM QUESTIONS - IMPLEMENTATION TEST")
    print("=" * 70)
    
    # Find an existing template
    template = TestTemplate.objects.first()
    
    if not template:
        print("\nERROR: No test templates found in database.")
        print("Please create an exam first.")
        return False
    
    print(f"\nUsing template: {template.name}")
    print(f"Template ID: {template.id}")
    
    # Get template specification
    spec_cells = template.specification_cells.all()
    print(f"\nTemplate Specification:")
    total_questions = 0
    for cell in spec_cells:
        print(f"  - {cell.question_count} questions from {cell.topic.name} ({cell.bloom_level.name})")
        total_questions += cell.question_count
    
    print(f"\nTotal questions per attempt: {total_questions}")
    
    # Generate 3 different random selections
    print("\n" + "-" * 70)
    print("RANDOMIZATION TEST - Generating 3 random question sets")
    print("-" * 70)
    
    attempts_data = {}
    
    for attempt_num in range(1, 4):
        print(f"\nAttempt {attempt_num}:")
        
        # Generate randomized questions
        selected_questions = ExamGenerationService.select_questions_for_exam(
            template.id,
            created_by=template.created_by
        )
        
        # Get question IDs
        question_ids = [q.id for q in selected_questions]
        question_texts = [q.text[:50] for q in selected_questions]  # First 50 chars
        
        attempts_data[attempt_num] = {
            'ids': question_ids,
            'texts': question_texts
        }
        
        print(f"  Question IDs: {question_ids}")
        print(f"  Question count: {len(question_ids)}")
    
    # Analyze results
    print("\n" + "=" * 70)
    print("TEST RESULTS")
    print("=" * 70)
    
    all_passed = True
    
    # Check question counts
    print("\n1. Question Count Validation:")
    for attempt_num, data_dict in attempts_data.items():
        count = len(data_dict['ids'])
        expected = total_questions
        status = "PASS" if count == expected else "FAIL"
        print(f"   Attempt {attempt_num}: {count}/{expected} questions - {status}")
        if count != expected:
            all_passed = False
    
    # Check for diversity
    print("\n2. Randomization Diversity Check:")
    
    is_diverse = False
    for i in range(1, 4):
        for j in range(i + 1, 4):
            ids_i = set(attempts_data[i]['ids'])
            ids_j = set(attempts_data[j]['ids'])
            
            if ids_i != ids_j:
                is_diverse = True
                overlap = len(ids_i & ids_j)
                print(f"   Attempt {i} vs {j}: Different ({overlap} overlapping) - PASS")
            else:
                print(f"   Attempt {i} vs {j}: IDENTICAL - POTENTIAL ISSUE")
                all_passed = False
    
    if not is_diverse:
        print("\n   WARNING: All attempts had identical questions.")
        print("   This is unlikely with random selection.")
    
    # Summary
    print("\n" + "=" * 70)
    if all_passed:
        print("RESULT: Randomization implementation is working correctly!")
        print("\nKey features verified:")
        print("  [OK] Questions are selected randomly")
        print("  [OK] Each attempt gets the correct number of questions")
        print("  [OK] Different attempts may get different questions")
    else:
        print("RESULT: There may be issues with the implementation.")
    print("=" * 70 + "\n")
    
    return all_passed

if __name__ == '__main__':
    try:
        success = test_randomization()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\nTEST ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
