# Instructor-Managed Student Registration

## Overview
Updated the student registration approval system to be managed by **instructors** instead of administrators. This aligns with the course enrollment system where instructors manage their students.

## Changes Made

### 1. Views Updated (`accounts/views.py`)

**Modified Functions:**

- `register()` - Updated message to say "instructor" instead of "administrator"
- `pending_registrations()` - Changed permission from admin-only to instructor+admin
- `approve_registration()` - Changed permission from admin-only to instructor+admin
- `reject_registration()` - Changed permission from admin-only to instructor+admin
- `instructor_dashboard()` - Added pending registrations count

### 2. Templates Updated

**`templates/accounts/register.html`:**
- Changed all references from "administrator" to "instructor"
- Updated modal message to reflect instructor approval
- Updated help text to mention instructor review

**`templates/accounts/pending_registrations.html`:**
- Changed from `admin_base.html` to `dashboard_base.html` (accessible to instructors)
- Improved table layout with better styling
- Added confirmation dialog for rejection
- Added empty state with helpful message
- Improved pagination display

**`templates/dashboard.html`:**
- Added pending registrations alert card
- Shows count of pending registrations
- "Review Now" button links to pending registrations page
- Only displays if there are pending registrations

### 3. Permission Changes

**Before:**
- Only admins could approve/reject student registrations
- Students saw "administrator will review"

**After:**
- Both instructors AND admins can approve/reject
- Students see "instructor will review"
- Instructors see pending count on dashboard

## User Flow

### Student Registration Flow
```
1. Student visits /accounts/register/
2. Fills out registration form
3. Submits form
4. Account created with is_approved=False, is_active=False
5. Sees message: "An instructor will review your account"
6. Cannot log in until approved
```

### Instructor Approval Flow
```
1. Instructor logs in
2. Sees alert on dashboard if pending registrations exist
3. Clicks "Review Now" or navigates to Pending Registrations
4. Views list of pending students with details:
   - Username
   - Email
   - Full name
   - Registration date
5. For each student:
   - Click "Approve" → Student can now log in
   - Click "Reject" → Student account deleted
6. Success message displayed
```

## URLs

- **Pending Registrations**: `/accounts/pending-registrations/`
- **Approve**: `/accounts/approve-registration/<user_id>/`
- **Reject**: `/accounts/reject-registration/<user_id>/`

## Database Changes

No database schema changes required. Uses existing fields:
- `User.is_approved` (BooleanField)
- `User.is_active` (BooleanField)
- `User.role` (CharField)

## Security

- Server-side permission checks on all views
- Only instructors and admins can access approval pages
- Students cannot approve themselves
- Confirmation required for rejection (deletes account)

## Benefits

1. **Decentralized Management**: Instructors can manage their own students
2. **Faster Approval**: No need to wait for admin
3. **Better Alignment**: Matches course enrollment workflow
4. **Instructor Control**: Instructors have full control over who joins

## Testing

Test the flow:

```bash
# 1. Register as a student
Visit: http://localhost:8000/accounts/register/
Fill form and submit

# 2. Login as instructor
Visit: http://localhost:8000/accounts/login/
Use instructor credentials

# 3. Check dashboard
Should see pending registrations alert

# 4. Approve/Reject
Visit: http://localhost:8000/accounts/pending-registrations/
Click Approve or Reject

# 5. Student can now login
Visit: http://localhost:8000/accounts/login/
Use student credentials (if approved)
```

## UI Screenshots Description

### Registration Page
- Clean form with all required fields
- Message: "Sign up and wait for an instructor to approve your account"
- Modal after submission confirming instructor review

### Pending Registrations Page
- Table layout with student information
- Green "Approve" and Red "Reject" buttons
- Pagination for large lists
- Empty state when no pending registrations

### Instructor Dashboard
- Yellow alert card when pending registrations exist
- Shows count of pending students
- "Review Now" button for quick access

## Backward Compatibility

✅ **Fully backward compatible:**
- Admins still have access to all approval functions
- Existing approved students unaffected
- No database migrations required
- No breaking changes

## Future Enhancements

Possible improvements:
1. **Email Notifications**: Notify students when approved/rejected
2. **Bulk Actions**: Approve/reject multiple students at once
3. **Filtering**: Filter by registration date, name, etc.
4. **Notes**: Add instructor notes to registrations
5. **Auto-Approve**: Option to auto-approve based on email domain

## Related Features

This change complements:
- **Course Enrollment System**: Instructors manage course enrollments
- **Exam Token System**: Instructors generate tokens for students
- **Submission Grading**: Instructors grade student submissions

## Summary

The registration approval system is now instructor-managed, giving instructors full control over student onboarding. This creates a more streamlined workflow where instructors can:
1. Approve student registrations
2. Enroll students in courses
3. Generate exam tokens
4. Grade submissions

All within their instructor dashboard without needing admin intervention.
