# Token Generation - Enrollment Filtering

## Overview
Updated the token generation page to intelligently filter students based on course enrollment when an exam is linked to a course.

## Changes Made

### 1. Token Generation Page (`exams/views.py` - `generate_tokens_page`)

**Smart Student Filtering:**

```python
# If exam is selected and linked to a course
if selected_exam.course:
    # Show only students with APPROVED enrollment
    students = enrolled_students_only
else:
    # Show all students (backward compatible)
    students = all_students
```

**Logic Flow:**
1. Check if an exam is selected in the URL (`?exam_id=123`)
2. Check if that exam is linked to a course
3. If YES → Show only approved enrolled students
4. If NO → Show all students (existing behavior)

### 2. Exam Generation (`exams/views.py` - `generate_exam_page`)

**Added Course Linking:**
- Instructors can now optionally link an exam to a course when creating it
- Added `course_id` parameter to POST request
- Added `courses` to template context

## User Experience

### Scenario 1: Exam Linked to Course
```
Instructor creates exam → Links to "CS101 Course"
Instructor goes to generate tokens
→ Only sees students enrolled in CS101 ✓
→ Cannot accidentally give tokens to non-enrolled students
```

### Scenario 2: Exam NOT Linked to Course
```
Instructor creates exam → No course selected
Instructor goes to generate tokens
→ Sees ALL students (existing behavior) ✓
→ Backward compatible with old exams
```

## Benefits

✅ **Prevents Mistakes**: Can't give tokens to students not in the course
✅ **Better Organization**: Clear separation between courses
✅ **Automatic Filtering**: No manual checking needed
✅ **Backward Compatible**: Old exams still work the same way
✅ **Flexible**: Instructors can choose to link or not link

## Example Workflow

### With Course Enrollment:

1. **Instructor creates course** "Database Systems"
2. **Generates class code** and shares with students
3. **Students join** using class code
4. **Instructor approves** enrollments (e.g., 30 students approved)
5. **Instructor creates exam** and links to "Database Systems"
6. **Goes to generate tokens**
   - ✅ Sees only the 30 approved students
   - ❌ Doesn't see other students
7. **Selects students** and generates tokens
8. **Students access exam** (need both enrollment + token)

### Without Course Enrollment (Old Way):

1. **Instructor creates exam** (no course link)
2. **Goes to generate tokens**
   - ✅ Sees ALL students in the system
3. **Selects any students** and generates tokens
4. **Students access exam** (only need token)

## Technical Details

### Database Query
```python
# Get approved enrollments for the course
enrolled_student_ids = Enrollment.objects.filter(
    course=selected_exam.course,
    status=Enrollment.Status.APPROVED
).values_list('student_id', flat=True)

# Filter students by enrollment
students = User.objects.filter(
    id__in=enrolled_student_ids,
    role='student'
)
```

### Performance
- Uses `values_list` for efficient ID lookup
- Single query to get enrolled student IDs
- Filtered query for student details
- No N+1 query issues

## UI Behavior

### Token Generation Page

**Before selecting exam:**
- Shows all students
- Message: "Select an exam to see available students"

**After selecting exam (with course):**
- Shows only enrolled students
- Message: "Showing students enrolled in [Course Name]"
- Count updates to show filtered number

**After selecting exam (no course):**
- Shows all students
- Message: "Showing all students (exam not linked to course)"

## Security

✅ **Instructor Scoped**: Only shows instructor's own courses
✅ **Approved Only**: Only shows students with approved enrollment
✅ **Server-Side**: All filtering done server-side (not client-side)
✅ **No Bypass**: Students can't access exams without both enrollment + token

## Testing

Test the filtering:

```bash
# 1. Create a course and enroll some students
Visit: /exams/courses/
Create course, generate code, have students join, approve them

# 2. Create an exam linked to that course
Visit: /exams/generate/
Select template, enter title, SELECT COURSE, generate

# 3. Go to token generation
Visit: /exams/tokens/?exam_id=<exam_id>
Should only see enrolled students ✓

# 4. Create an exam WITHOUT course link
Visit: /exams/generate/
Select template, enter title, DON'T select course, generate

# 5. Go to token generation
Visit: /exams/tokens/?exam_id=<exam_id>
Should see ALL students ✓
```

## Future Enhancements

Possible improvements:
1. **Visual Indicator**: Badge showing "Filtered by course enrollment"
2. **Quick Stats**: "X of Y students enrolled"
3. **Bulk Actions**: "Generate tokens for all enrolled students"
4. **Export List**: Download list of enrolled students
5. **Enrollment Status**: Show pending/approved/rejected counts

## Summary

The token generation page now intelligently filters students based on course enrollment:

- **Exam linked to course** → Shows only approved enrolled students
- **Exam not linked** → Shows all students (backward compatible)

This prevents instructors from accidentally giving tokens to students who aren't enrolled in the course, while maintaining full backward compatibility with existing exams.
