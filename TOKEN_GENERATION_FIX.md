# Token Generation Dropdown Fix

## Issue Summary
The token generation page was showing "No class codes available" and "No courses available" in the dropdowns, even when data existed in the database.

## Root Cause
The issue was caused by a mismatch between the view functions handling GET and POST requests:

1. **GET requests** (displaying the form) were handled by `generate_tokens_page` view
2. **POST requests** (processing the form) were handled by `generate_exam_tokens` view

The problem: I initially updated only the `generate_exam_tokens` view to include `instructor_courses` and `class_codes` in the template context, but this view was only being called for POST requests. The GET request handler (`generate_tokens_page`) was missing these context variables.

## Files Modified

### 1. `exams/views.py`

#### Change 1: Updated `generate_tokens_page` function (lines 495-517)
**Added context variables for courses and class codes:**

```python
# Get instructor's courses for bulk generation
instructor_courses = Course.objects.filter(instructor=request.user).order_by('title')

# Get unique class codes from students
class_codes = User.objects.filter(
    role='student',
    is_approved=True,
    class_code__isnull=False
).exclude(class_code='').values_list('class_code', flat=True).distinct().order_by('class_code')

context = {
    'exams': exams,
    'students': students,
    'selected_exam_id': selected_exam_id,
    'total_students': total_students,
    'instructor_courses': instructor_courses,  # NEW
    'class_codes': class_codes,                # NEW
}
```

#### Change 2: Cleaned up `generate_exam_tokens` function (lines 757-762)
**Removed redundant GET handler:**

The `generate_exam_tokens` function had a GET request handler that was never being used (since the URL routing directs GET requests to `generate_tokens_page`). This was removed to avoid confusion and ensure consistency.

**Before:**
```python
# For GET requests, show the form
exams = Exam.objects.filter(created_by=request.user).order_by('-created_at')
students = User.objects.filter(role='student', is_approved=True)...
# ... more code
return render(request, 'exams/generate_tokens.html', {...})
```

**After:**
```python
# If not POST, redirect to the tokens page (GET requests should use generate_tokens_page view)
return redirect('exams:generate_tokens_page')
```

## URL Routing (for reference)
```python
# exams/urls.py
path('tokens/', views.generate_tokens_page, name='generate_tokens_page'),        # GET
path('tokens/generate/', views.generate_exam_tokens, name='generate_exam_tokens'), # POST
```

## How It Works Now

### GET Request Flow (Displaying the Form)
1. User navigates to `/exams/tokens/`
2. Django routes to `generate_tokens_page` view
3. View queries:
   - `Course.objects.filter(instructor=request.user)` → instructor's courses
   - `User.objects.filter(role='student', class_code__isnull=False)` → unique class codes
4. Context includes `instructor_courses` and `class_codes`
5. Template renders dropdowns with the data

### POST Request Flow (Submitting the Form)
1. User submits form to `/exams/tokens/generate/`
2. Django routes to `generate_exam_tokens` view
3. View processes the form based on `generation_method`:
   - `by_course`: Queries `Enrollment` model for approved students
   - `by_class_code`: Queries `User` model for students with the class code
   - `manual`: Uses selected student IDs from checkboxes
4. Generates/updates tokens
5. Redirects to token list page with success message

## Verification Steps

### 1. Run the verification script
```bash
python verify_token_generation_data.py
```

This will check:
- Instructors in the database
- Courses and their enrollments
- Students with class codes
- Breakdown by class code

### 2. Check the database manually
```python
# In Django shell (python manage.py shell)
from accounts.models import User
from exams.models import Course, Enrollment

# Check courses
Course.objects.all()

# Check students with class codes
User.objects.filter(role='student', class_code__isnull=False).exclude(class_code='')

# Check enrollments
Enrollment.objects.filter(status='approved')
```

### 3. Test the UI
1. Log in as an instructor
2. Navigate to **Exams** → **Generate Tokens**
3. Verify:
   - "By Course" tab shows your courses in the dropdown
   - "By Class Code" tab shows available class codes in the dropdown
   - "Manual Selection" tab shows students with filters

## Expected Behavior

### If No Courses Exist
- Dropdown shows: "No courses available"
- **Solution**: Create courses via **Exams** → **My Courses** → **Create New Course**

### If No Class Codes Exist
- Dropdown shows: "No class codes available"
- **Solution**: Assign class codes to students in their user profiles

### If Data Exists
- **By Course** dropdown: Lists all courses where you are the instructor
- **By Class Code** dropdown: Lists all unique class codes from approved students
- **Manual Selection**: Shows all students (can be filtered by course/class code)

## Testing Checklist

- [x] Fixed `generate_tokens_page` to include context variables
- [x] Removed redundant GET handler from `generate_exam_tokens`
- [x] Verified URL routing is correct
- [x] Created verification script
- [ ] Test with actual data in the database
- [ ] Verify dropdowns populate correctly
- [ ] Test token generation for each method

## Additional Notes

### Database Requirements
For the dropdowns to populate, you need:

1. **For "By Course" method**:
   - At least one `Course` object where `instructor = current_user`
   - Created via the course management interface

2. **For "By Class Code" method**:
   - At least one `User` with `role='student'`, `is_approved=True`, and `class_code` not null/empty
   - Class codes are assigned in student profiles

### Future Improvements
- Add a "Create Course" button directly on the token generation page
- Add a "Manage Class Codes" link for quick access
- Show helpful messages when dropdowns are empty (e.g., "No courses yet. Create one here.")

