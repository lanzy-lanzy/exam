# Token Generation Form Submission Fix

## Issue Summary
When submitting the "By Course" or "By Class Code" forms, the system was throwing an error:
```
Error generating tokens: invalid literal for int() with base 10: ''
```

## Root Cause Analysis

### Primary Issue
The hidden input fields in each form (`exam_id` and `expires_in_hours`) were **not initialized with values on page load**. They only received values when the user **changed** the exam or expiration fields.

**Problematic Flow:**
1. User loads the page
2. Exam dropdown has a default selection (or user selects one)
3. Expiration field has default value of 24
4. User switches to "By Course" tab
5. User selects a course
6. User clicks "Generate Tokens for Course"
7. **Hidden inputs are still empty** because no change event fired
8. Backend receives empty string for `expires_in_hours`
9. `int('')` throws ValueError

### Secondary Issue
The backend was not handling the conversion error gracefully, leading to a generic error message instead of a helpful one.

## Fixes Implemented

### 1. Frontend Fixes (`templates/exams/generate_tokens.html`)

#### Fix 1.1: Initialize Hidden Inputs on Page Load
**Lines 422-447**

Created a `syncFormValues()` function that copies values from the common fields to all hidden inputs:

```javascript
// Function to sync values to all hidden inputs
function syncFormValues() {
    const examId = examSelect.value;
    const expires = expiresInput.value;
    
    document.querySelectorAll('.exam-id-input').forEach(input => {
        input.value = examId;
    });
    
    document.querySelectorAll('.expires-input').forEach(input => {
        input.value = expires;
    });
}

// Initialize hidden inputs with current values on page load
syncFormValues();
```

**Result:** Hidden inputs are now populated immediately when the page loads.

#### Fix 1.2: Sync Before Form Submission
**Lines 686-746**

Added `syncFormValues()` call at the start of each form's submit handler:

```javascript
courseForm.addEventListener('submit', function(e) {
    // Sync values before validation
    syncFormValues();
    
    // ... validation logic
});
```

**Result:** Even if the user doesn't trigger change events, values are synced right before submission.

#### Fix 1.3: Enhanced Validation
Added validation for the expiration hours field:

```javascript
if (!expiresHours || expiresHours < 1) {
    e.preventDefault();
    alert('Please set a valid token expiration time (at least 1 hour).');
    return false;
}
```

**Result:** Users get immediate feedback if the expiration value is invalid.

### 2. Backend Fixes (`exams/views.py`)

#### Fix 2.1: Safe Integer Conversion
**Lines 619-641**

Changed from direct `int()` conversion to safe conversion with error handling:

**Before:**
```python
expires_in_hours = int(request.POST.get('expires_in_hours', 24))
```

**After:**
```python
expires_in_hours_str = request.POST.get('expires_in_hours', '24')

try:
    expires_in_hours = int(expires_in_hours_str) if expires_in_hours_str else 24
    if expires_in_hours < 1 or expires_in_hours > 720:
        messages.error(request, 'Token expiration must be between 1 and 720 hours.')
        return redirect('exams:generate_tokens_page')
except (ValueError, TypeError):
    messages.error(request, f'Invalid expiration time: "{expires_in_hours_str}". Please enter a valid number of hours.')
    return redirect('exams:generate_tokens_page')
```

**Result:** Graceful error handling with informative messages.

#### Fix 2.2: Course Validation
**Lines 652-678**

Added validation to ensure the course exists and belongs to the instructor:

```python
try:
    if request.user.role == 'admin':
        course = Course.objects.get(id=course_id)
    else:
        course = Course.objects.get(id=course_id, instructor=request.user)
except Course.DoesNotExist:
    messages.error(request, 'Invalid course selected or you do not have permission to access this course.')
    return redirect('exams:generate_tokens_page')
```

**Result:** Better security and more helpful error messages.

#### Fix 2.3: Improved Warning Messages
Enhanced the "no students found" message to include the course title:

```python
if not students:
    messages.warning(request, f'No approved students found in the course "{course.title}". Please approve student enrollments first.')
    return redirect('exams:generate_tokens_page')
```

**Result:** Users know exactly which course has no students and what to do next.

## How It Works Now

### User Flow: Generate by Course

1. **Page Load**
   - Exam dropdown shows available exams
   - Expiration field defaults to 24 hours
   - JavaScript immediately syncs these values to all hidden inputs ✅

2. **User Selects Exam**
   - Change event fires
   - `syncFormValues()` updates all hidden inputs
   - Existing tokens check runs

3. **User Switches to "By Course" Tab**
   - Tab content changes
   - Hidden inputs already have correct values ✅

4. **User Selects Course**
   - Course dropdown value changes
   - No sync needed (course_id is in this form directly)

5. **User Clicks "Generate Tokens for Course"**
   - Submit event fires
   - `syncFormValues()` runs again (safety measure)
   - Validation checks:
     - ✅ Exam selected?
     - ✅ Course selected?
     - ✅ Valid expiration hours?
   - Form submits to backend

6. **Backend Processing**
   - Safely converts `expires_in_hours` to integer
   - Validates course exists and belongs to instructor
   - Queries approved enrollments
   - Generates/updates tokens
   - Shows success message with count

### User Flow: Generate by Class Code

Same as above, but:
- Step 4: User selects class code instead of course
- Step 6: Backend queries students by class code instead of enrollments

### User Flow: Manual Selection

Same as above, but:
- Step 4: User filters and selects individual students
- Step 5: Validation also checks that at least one student is selected
- Step 6: Backend uses selected student IDs

## Testing Checklist

### Test Case 1: By Course (Happy Path)
- [ ] Load the token generation page
- [ ] Select an exam
- [ ] Switch to "By Course" tab
- [ ] Select a course with approved enrollments
- [ ] Click "Generate Tokens for Course"
- [ ] **Expected:** Success message showing number of tokens created

### Test Case 2: By Course (No Students)
- [ ] Select a course with no approved enrollments
- [ ] Click "Generate Tokens for Course"
- [ ] **Expected:** Warning message: "No approved students found in the course..."

### Test Case 3: By Course (No Exam Selected)
- [ ] Don't select an exam
- [ ] Switch to "By Course" tab
- [ ] Select a course
- [ ] Click "Generate Tokens for Course"
- [ ] **Expected:** Alert: "Please select an exam."

### Test Case 4: By Class Code (Happy Path)
- [ ] Select an exam
- [ ] Switch to "By Class Code" tab
- [ ] Select a class code
- [ ] Click "Generate Tokens for Class Code"
- [ ] **Expected:** Success message showing number of tokens created

### Test Case 5: Manual Selection (Happy Path)
- [ ] Select an exam
- [ ] Switch to "Manual Selection" tab
- [ ] Select some students
- [ ] Click "Generate Tokens for Selected"
- [ ] **Expected:** Success message showing number of tokens created

### Test Case 6: Invalid Expiration
- [ ] Set expiration to 0 or negative number
- [ ] Try to submit any form
- [ ] **Expected:** Alert: "Please set a valid token expiration time..."

## Files Modified

1. ✅ `templates/exams/generate_tokens.html`
   - Added `syncFormValues()` function
   - Initialize hidden inputs on page load
   - Enhanced form validation

2. ✅ `exams/views.py`
   - Safe integer conversion with error handling
   - Course validation and ownership check
   - Improved error messages

## Verification

Run the verification script to ensure data exists:
```bash
python verify_token_generation_data.py
```

Or populate test data:
```bash
python populate_token_generation_test_data.py
```

Then test all three generation methods as described in the testing checklist above.

