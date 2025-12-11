# Implementation Checklist - Randomization Feature

## Code Changes Applied ✓

### exams/services.py
- [x] Added `ExamQuestion` import
- [x] Modified `generate_exam_from_template()` to select and assign questions
- [x] Added loop to create `ExamQuestion` records during exam creation
- [x] Modified `ExamAttemptService.start_exam_attempt()` to use pre-selected questions
- [x] Changed from `select_questions_for_exam()` to `ExamQuestion.filter()` + `random.shuffle()`
- [x] Updated docstrings to reflect new behavior

### exams/views.py
- [x] Added `ExamQuestion` import in `take_exam()` function
- [x] Modified `generate_exam_page()` to use `ExamGenerationService.generate_exam_from_template()`
- [x] Removed direct `Exam.objects.create()` call
- [x] Updated `take_exam()` to retrieve questions from `ExamQuestion` table
- [x] Replaced `select_questions_for_exam()` call with shuffle-only logic
- [x] Updated answer key generation to use shuffled questions

---

## Testing Checklist

### Phase 1: Unit Testing
- [ ] Import the services module successfully
  ```python
  from exams.services import ExamGenerationService
  # Should not raise ImportError
  ```

- [ ] Create a test template with 10 questions required
  ```python
  template = TestTemplate.objects.create(...)
  # Specify: 3 + 3 + 4 = 10 questions from different topics
  ```

- [ ] Verify test questions exist in test bank
  ```python
  from testbank.models import Question
  # At least 10 questions per topic combination
  ```

- [ ] Call `generate_exam_from_template()` successfully
  ```python
  exam = ExamGenerationService.generate_exam_from_template(
      template_id=1,
      title="Test",
      created_by=instructor
  )
  # Should return Exam object without errors
  ```

### Phase 2: Database Verification
- [ ] Check ExamQuestion records were created
  ```sql
  SELECT COUNT(*) FROM exams_examquestion WHERE exam_id = 1;
  # Should return: 10
  ```

- [ ] Verify ExamQuestion table structure
  ```sql
  SELECT * FROM exams_examquestion WHERE exam_id = 1 LIMIT 5;
  # Should show: exam_id, question_id, order
  ```

- [ ] Check question IDs are stored correctly
  ```sql
  SELECT question_id FROM exams_examquestion 
  WHERE exam_id = 1 ORDER BY order;
  # Should show 10 question IDs
  ```

### Phase 3: Student Testing
- [ ] Generate tokens for 3 test students
  - Student A (test_a@example.com)
  - Student B (test_b@example.com)
  - Student C (test_c@example.com)

- [ ] Student A takes exam
  - [ ] Login as Student A
  - [ ] Go to "My Exams"
  - [ ] Enter exam token
  - [ ] Click "Start Exam"
  - [ ] Record question IDs and order: `[Q_IDs]`
  - [ ] Take screenshot
  - [ ] Don't submit yet

- [ ] Student B takes exam
  - [ ] Logout Student A
  - [ ] Login as Student B
  - [ ] Go to "My Exams"
  - [ ] Enter exam token
  - [ ] Click "Start Exam"
  - [ ] Record question IDs and order: `[Q_IDs]` (different order?)
  - [ ] Take screenshot
  - [ ] Don't submit yet

- [ ] Student C takes exam
  - [ ] Logout Student B
  - [ ] Login as Student C
  - [ ] Go to "My Exams"
  - [ ] Enter exam token
  - [ ] Click "Start Exam"
  - [ ] Record question IDs and order: `[Q_IDs]` (different order?)
  - [ ] Take screenshot
  - [ ] Don't submit yet

### Phase 4: Verification
- [ ] All three students see same question IDs
  ```
  Student A: [Q1, Q5, Q23, Q7, Q45, Q2, Q89, Q12, Q56, Q34]
  Student B: [Q1, Q5, Q23, Q7, Q45, Q2, Q89, Q12, Q56, Q34] ← Same IDs
  Student C: [Q1, Q5, Q23, Q7, Q45, Q2, Q89, Q12, Q56, Q34] ← Same IDs
  ```
  - [ ] Verify in database
    ```sql
    SELECT DISTINCT array_agg(question_id ORDER BY question_id)
    FROM exams_attemptitem
    GROUP BY attempt_id;
    # All should be identical
    ```

- [ ] Order is different for each student
  ```
  Student A display: [Q23, Q1, Q45, Q5, Q2, Q89, Q7, Q34, Q12, Q56]
  Student B display: [Q7, Q45, Q23, Q1, Q34, Q56, Q2, Q12, Q89, Q5] ← Different order
  Student C display: [Q45, Q7, Q2, Q23, Q1, Q34, Q56, Q5, Q12, Q89] ← Different order
  ```

- [ ] Answer keys are correct for each student
  - [ ] Student A's answer key maps their question order
  - [ ] Student B's answer key maps their question order
  - [ ] Student C's answer key maps their question order

### Phase 5: Exam Submission
- [ ] Student A submits exam
  - [ ] Click "Submit Exam"
  - [ ] Confirm submission
  - [ ] Should not have errors
  - [ ] Submission should save with correct questions

- [ ] Student B submits exam
  - [ ] Click "Submit Exam"
  - [ ] Confirm submission
  - [ ] Verify submission saved

- [ ] Student C submits exam
  - [ ] Click "Submit Exam"
  - [ ] Confirm submission
  - [ ] Verify submission saved

### Phase 6: Grading Verification
- [ ] Check submissions in admin
  - [ ] Go to Exams → [Exam Name] → Submissions
  - [ ] Should show 3 submissions
  - [ ] Each should have correct 10 questions

- [ ] Auto-grade test submission
  - [ ] Go to one submission
  - [ ] Check "Auto-grade MCQs" button works
  - [ ] Should calculate score correctly
  - [ ] Questions should match student's randomized order

- [ ] Verify answer key accuracy
  - [ ] In each submission, check that answers match correct responses
  - [ ] Ensure answer key reflects student's question order
  - [ ] Grading should be based on student's actual answers

---

## Performance Testing

- [ ] Exam creation speed
  ```python
  import time
  start = time.time()
  exam = ExamGenerationService.generate_exam_from_template(...)
  elapsed = time.time() - start
  print(f"Exam creation: {elapsed:.3f}s")
  # Expected: < 0.5s
  ```

- [ ] Student start speed
  ```python
  import time
  start = time.time()
  # Simulate take_exam() first load
  ExamQuestion.objects.filter(exam=exam)
  random.shuffle(...)
  AttemptItem.objects.create(...)
  elapsed = time.time() - start
  print(f"Student start: {elapsed:.3f}s")
  # Expected: < 0.05s
  ```

- [ ] Database query count
  ```python
  from django.test.utils import override_settings
  from django.db import connection
  from django.test import TestCase
  
  # Should use fewer queries than before
  # Before: ~5 queries per student (filter, sample, create)
  # After: ~2 queries per student (load pre-selected, create)
  ```

---

## Edge Cases Testing

- [ ] Exam with exactly required questions
  - [ ] Template requires 10, test bank has exactly 10
  - [ ] Should work fine

- [ ] Exam with more than required questions
  - [ ] Template requires 10, test bank has 300+
  - [ ] Should select random 10 from pool

- [ ] Multiple exams from same template
  - [ ] Create Exam 1 from Template
  - [ ] Create Exam 2 from same Template
  - [ ] Each exam should have different random 10 (or same? - depends on requirement)
  - [ ] Each student should get different orders

- [ ] Student takes exam multiple times (if allowed)
  - [ ] Same 10 questions should appear in different order each time
  - [ ] Answer keys should be different for each attempt

- [ ] Delete exam
  - [ ] ExamQuestion records should be cascade deleted
  - [ ] AttemptItem records should remain (for history)

- [ ] Large question pool (1000+ questions)
  - [ ] Filtering should still work
  - [ ] Selection should still work
  - [ ] Performance should remain acceptable

---

## Rollback Testing

- [ ] Before rollback: Document current behavior
  - [ ] Take screenshots of exams
  - [ ] Document exam question IDs
  - [ ] Document student attempts

- [ ] Rollback code changes
  - [ ] Revert exams/services.py
  - [ ] Revert exams/views.py

- [ ] Test old behavior still works
  - [ ] Create new exam with reverted code
  - [ ] Verify different random questions per student

- [ ] Restore new code
  - [ ] Restore changes to exams/services.py
  - [ ] Restore changes to exams/views.py

---

## Documentation Generated ✓

- [x] RANDOMIZATION_IMPLEMENTATION.md - Detailed implementation docs
- [x] RANDOMIZATION_FLOW_DIAGRAM.md - Visual flow diagrams
- [x] TEST_RANDOMIZATION_IMPLEMENTATION.md - Testing procedures
- [x] IMPLEMENTATION_SUMMARY_RANDOMIZATION.md - Quick summary
- [x] RANDOMIZATION_QUICK_REFERENCE.md - One-page reference
- [x] IMPLEMENTATION_CHECKLIST.md - This file

---

## Final Sign-Off

- [ ] All code changes implemented
- [ ] All tests passed
- [ ] Documentation reviewed
- [ ] Performance acceptable
- [ ] No breaking changes
- [ ] Ready for production

**Date Completed:** _____________
**Tested By:** _____________
**Approved By:** _____________

---

## Troubleshooting Guide

### Issue: ExamQuestion records not created
- [ ] Check that `generate_exam_from_template()` is called
- [ ] Verify loop in `generate_exam_from_template()` executes
- [ ] Check for exceptions in application logs
- [ ] Verify `select_questions_for_exam()` returns results

### Issue: Students see different questions
- [ ] Check ExamQuestion table populated
- [ ] Verify `take_exam()` loads from ExamQuestion, not `select_questions_for_exam()`
- [ ] Check for duplicate logic

### Issue: All students see same order
- [ ] Verify `random.shuffle()` is called in `take_exam()`
- [ ] Check random seed isn't fixed
- [ ] Test with different students

### Issue: Grading shows wrong answers
- [ ] Verify answer_key in ExamAttempt matches shuffled order
- [ ] Check auto-grading logic reads from answer_key
- [ ] Test with simple MCQ first

---

## Success Criteria

✅ **All of the following must be true:**

1. Exam creation selects 10 questions once
   - [ ] ExamQuestion records created
   - [ ] Exactly 10 records per exam

2. Same 10 questions for all students
   - [ ] Multiple students see same question IDs
   - [ ] Verified in database

3. Order randomized per student
   - [ ] Different students see different order
   - [ ] Verified visually and in database

4. Grading works correctly
   - [ ] Answer keys match student's order
   - [ ] Auto-grading calculates correct score
   - [ ] Manual grading shows correct questions

5. Performance improved
   - [ ] Fewer database queries per student
   - [ ] Exam creation acceptable speed
   - [ ] Student start time improved

6. No breaking changes
   - [ ] Existing functionality still works
   - [ ] Backward compatibility maintained
   - [ ] Old exams not affected

---

When all checkboxes are complete, the implementation is ready for production.

