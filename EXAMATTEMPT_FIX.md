# Fix for UNIQUE Constraint Error in ExamAttempt

## Issue Description
**Error**: `UNIQUE constraint failed: exams_examattempt.exam_id, exams_examattempt.student_id`

**Root Cause**: The system was trying to create a new ExamAttempt record when one already existed for the same student and exam, violating the unique constraint.

## Solution Applied

### 1. Modified `access_exam` View
**File**: `exams/views.py`

**Changes Made**:
- Added logic to check for existing ExamAttempt before creating new one
- Handle three scenarios:
  1. **No existing attempt**: Create new attempt
  2. **Existing unsubmitted attempt**: Resume existing attempt
  3. **Existing submitted attempt**: Redirect to results

### 2. Enhanced Token Used Logic
**Changes Made**:
- When token is marked as used, check if student has existing attempt
- Redirect appropriately based on attempt status
- Provide informative messages

### 3. Updated Access Template
**File**: `templates/exams/access_exam.html`

**Changes Made**:
- Display different UI based on existing attempt status
- Show "Resume Exam" button for unfinished attempts
- Show "View Results" link for completed attempts
- Provide clear status messages

## Key Code Changes

### View Logic (exams/views.py):
```python
# Check if student already has an attempt for this exam
existing_attempt = ExamAttempt.objects.filter(
    exam=exam_token.exam,
    student=request.user
).first()

if existing_attempt:
    if not existing_attempt.is_submitted:
        # Resume existing attempt
        return redirect('exams:take_exam', attempt_id=existing_attempt.id)
    else:
        # Already completed
        return redirect('exams:exam_results', attempt_id=existing_attempt.id)
else:
    # Create new attempt
    attempt = ExamAttempt.objects.create(...)
```

### Template Logic (access_exam.html):
```html
{% if existing_attempt %}
    {% if existing_attempt.is_submitted %}
        <!-- Show completed status -->
    {% else %}
        <!-- Show resume option -->
    {% endif %}
{% else %}
    <!-- Show start exam option -->
{% endif %}
```

## Database Constraint Maintained
The `unique_together = ('exam', 'student')` constraint on ExamAttempt model is **kept** because:
- Aligns with token-based access system design
- Ensures one attempt per student per exam
- Maintains data integrity
- Follows project specification for unique tokens per student per exam

## User Experience Improvements
1. **Clear Status Messages**: Students see appropriate messages based on attempt status
2. **Resume Functionality**: Can continue unfinished exams
3. **No More Errors**: Proper handling prevents constraint violations
4. **Intuitive Navigation**: Clear buttons for different scenarios

## Testing Scenarios
1. ✅ New student accessing exam for first time
2. ✅ Student resuming unfinished exam
3. ✅ Student trying to access completed exam
4. ✅ Student using already-used token with existing attempt
5. ✅ Multiple students accessing same exam (different attempts)

The fix ensures robust handling of exam access while maintaining system integrity and providing clear user feedback.