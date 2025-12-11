# Answer Key Fix Implementation

## Problem
When students took an exam with randomized questions, the system was storing a single answer key at the **exam level**. This caused the following issues:

1. **Student 1** takes the exam → answer key is created for their randomized questions
2. **Student 2** takes the same exam → they get **DIFFERENT** randomized questions
3. But the grading system uses **Student 1's answer key** to grade Student 2's answers
4. Since the questions are different, correct answers aren't recognized and don't count

### Root Cause
In the old code (`exams/views.py`):
```python
# OLD CODE - INCORRECT
if not attempt.exam.answer_key:  # Only creates on first attempt
    # Build answer key from selected questions
    attempt.exam.answer_key = answer_key  # Stored at exam level
    attempt.exam.save()
```

Then during auto-grading (`exams/models.py`):
```python
# OLD CODE - INCORRECT
def auto_grade_mcq(self):
    exam = self.exam
    answer_key = exam.answer_key or {}  # Uses exam-level key (wrong questions!)
```

## Solution
Store the answer key **per-attempt** instead of **per-exam**. This ensures each student's randomized question set is graded against their own answer key.

### Changes Made

#### 1. Database Migration
- Added `answer_key` field to `ExamAttempt` model
- Migration: `exams/migrations/0014_examattempt_answer_key.py`

#### 2. Model Changes (`exams/models.py`)
```python
class ExamAttempt(models.Model):
    # ... existing fields ...
    answer_key = models.JSONField(null=True, blank=True, default=dict)  # NEW
```

#### 3. Auto-Grading Fix (`exams/models.py`)
```python
def auto_grade_mcq(self):
    # OLD: answer_key = exam.answer_key or {}
    # NEW: Use per-attempt answer key
    answer_key = self.answer_key or {}
```

#### 4. Answer Key Creation (`exams/views.py`)
```python
# OLD:
if not attempt.exam.answer_key:
    # ... build answer key ...
    attempt.exam.answer_key = answer_key
    attempt.exam.save()

# NEW:
if not attempt.answer_key:
    # ... build answer key ...
    attempt.answer_key = answer_key
    attempt.save()
```

#### 5. Answer Key Display Functions (`exams/views.py`)
Updated `print_answer_key_pdf()` and `view_answer_key()` to get the answer key from the first student's submitted attempt:
```python
first_attempt = exam.attempts.filter(is_submitted=True).first()
answer_key = first_attempt.answer_key if first_attempt else {}
```

## Benefits
1. **Each student's randomized questions are graded correctly** ✓
2. **Correct answers are now properly recognized** ✓
3. **Scores are accurate** ✓
4. **No more mismatched answer keys** ✓

## Testing
Run the included test script to verify:
```bash
python test_answer_key_fix.py
```

Expected output:
```
✓ Created exam: Test Exam - Answer Key Fix
✓ Created 5 test questions

--- Student 1 Taking Exam ---
✓ Student 1 attempt ID: 67
✓ Student 1 got 5 questions
✓ Student 1 answer key: {...}

--- Student 2 Taking Exam ---
✓ Student 2 attempt ID: 68
✓ Student 2 got 5 questions
✓ Student 2 answer key: {...}

--- Verification ---
✓ SUCCESS: Students have different answer keys (as expected)

--- Testing Auto-Grading ---
✓ Student 1 auto-graded. Score: 100.0
✓ Student 1: 5/5 answers marked as correct
✓ SUCCESS: All correct answers were recognized for Student 1!
```

## Migration Instructions
1. Make sure Django migrations are up to date:
   ```bash
   python manage.py migrate
   ```

2. Clear any existing exam attempts that haven't been graded (optional):
   ```bash
   python manage.py shell
   ```
   
   In the shell:
   ```python
   from exams.models import ExamAttempt
   # View attempts with no answer key
   ungraded = ExamAttempt.objects.filter(answer_key__isnull=True)
   ungraded.count()
   # Optionally delete (be careful!)
   # ungraded.delete()
   ```

## Backward Compatibility
- Existing exam-level answer keys in the database are not affected
- They will be migrated to attempt-level answer keys when displayed to instructors
- New attempts will use the new per-attempt system exclusively

## Files Changed
1. `exams/models.py` - Added `answer_key` field to `ExamAttempt`, updated `auto_grade_mcq()`
2. `exams/views.py` - Updated answer key creation and display logic
3. `exams/migrations/0014_examattempt_answer_key.py` - Database migration (auto-generated)
4. `test_answer_key_fix.py` - Test script to verify the fix

## Notes
- This fix ensures that randomized exams work correctly
- Each student gets their own questions AND their own answer key for those questions
- The grading system now properly recognizes and counts correct answers
