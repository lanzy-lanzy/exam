# Dynamic Violation Percentage Feature

## Overview

This feature allows instructors to dynamically set a violation penalty percentage for each exam. When students take the exam, every proctoring violation (tab switching, face detection issues, window blur, etc.) will deduct the configured percentage from their final score.

## Files Modified

### 1. Database Model (`exams/models.py`)
Added new field to the `Exam` model:
- **Field**: `violation_percentage` (DecimalField)
- **Default**: 2.00 (2% per violation)
- **Range**: 0-100%
- **Help Text**: "Percentage deducted per violation (e.g., tab switch, face detection)"

### 2. Database Migration (`exams/migrations/0013_exam_violation_percentage.py`)
Created migration to add the `violation_percentage` field to the Exam table.

To apply the migration, run:
```bash
python manage.py migrate
```

### 3. Views (`exams/views.py`)

#### Exam Generation View (lines 22-73)
- Added form field parsing for `violation_percentage`
- Validation: Ensures value is between 0-100%
- Default value: 2.00 if not provided
- Saves to exam creation

#### Violation Processing - Proctoring Violations (lines 972-1000)
```python
# Uses exam's configured violation percentage
exam_violation_percentage = float(attempt.exam.violation_percentage)
# Each violation deducts the configured percentage
grade_deduction=exam_violation_percentage
# Recalculates total deduction: count × percentage
total_violation_deduction = len(violations_list) * exam_violation_percentage
```

#### Violation Processing - Tab Violations (lines 1002-1028)
```python
# Uses exam's configured violation percentage
exam_violation_percentage = float(attempt.exam.violation_percentage)
# Each tab switch deducts the configured percentage
grade_deduction=exam_violation_percentage
# Recalculates total deduction based on actual violation count
tab_deduction = len(violations_list) * exam_violation_percentage
```

### 4. Admin Interface (`exams/admin.py`)

Updated `ExamAdmin` class to:
- Display `violation_percentage` in list view
- Added organized fieldsets for better UI
- Grouped related settings together

```python
list_display = ('title', 'template', 'created_by', 'duration_minutes', 'violation_percentage', 'passing_score', 'is_active')
fieldsets = (
    ('Exam Details', {...}),
    ('Exam Settings', {...}),  # Contains violation_percentage
    ('Answer Key', {...})
)
```

### 5. Template (`templates/exams/generate_exam.html`)

Added new form section for Violation Penalty:
- Input field: `violation_percentage`
- Default value: 2.00%
- Range: 0-100%
- Clear label and description explaining the feature
- Styled with red color scheme to indicate importance

**Form Location**: Between "Passing Score" and "Action Buttons" sections

## How It Works

### During Exam Creation
1. Instructor navigates to "Generate New Exam"
2. Fills in exam details (title, template, etc.)
3. Sets "Violation Penalty Per Incident (%)" (e.g., 2%, 5%, 10%)
4. Creates the exam

### During Exam Submission
1. Student's violations are recorded (tab switches, face detection issues, etc.)
2. Each violation is deducted at the configured percentage
3. Formula: `Final Score = Preliminary Score - (Violation Count × Violation Percentage)`

### Example
- Exam violation percentage: 5%
- Student's preliminary score: 80%
- Student violations: 3 tab switches
- **Calculation**: 80% - (3 × 5%) = 80% - 15% = 65%
- **Final Score**: 65%

## API Integration

The violation processing automatically uses `attempt.exam.violation_percentage` when creating `ProctoringViolation` records:

```python
violation_obj = ProctoringViolation.objects.create(
    attempt=attempt,
    violation_type=violation.get('type', 'tab_switch'),
    reason=violation.get('reason', 'Tab switching detected'),
    grade_deduction=exam_violation_percentage  # Uses exam setting
)
```

## Database Migration Instructions

To apply this feature to your database:

```bash
# Run the migration
python manage.py migrate

# Or if you need to create it first
python manage.py makemigrations
python manage.py migrate
```

## Testing

To test the feature:

1. Create a new exam with a custom violation percentage (e.g., 5%)
2. Generate a token and take the exam as a student
3. Trigger violations (tab switches, etc.)
4. Submit the exam
5. Verify the score calculation includes violation deductions at the configured percentage

## Backward Compatibility

- Existing exams without a violation percentage will default to 2%
- The feature is fully backward compatible with previous exam submissions
- No breaking changes to the API or admin interface

## Future Enhancements

Potential improvements could include:
- Different penalties for different violation types
- Progressive penalties (first violation = 1%, second = 2%, etc.)
- Violation caps (maximum total deduction)
- Instructor ability to edit violation percentage for existing exams
