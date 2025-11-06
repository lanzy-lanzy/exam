# Course Enrollment System - Implementation Guide

## Overview

This document describes the instructor-managed course enrollment system with class codes integrated into the EXAMTOS platform.

## Features Implemented

### 1. Course Management (Instructor)
- Instructors can create multiple courses
- Each course has a unique 8-character class code
- Class codes can have optional TTL (time-to-live) expiration
- Class codes use uppercase letters and digits for easy sharing

### 2. Enrollment Management (Instructor)
- View pending enrollment requests
- Approve or reject student enrollment requests
- View all approved and rejected enrollments
- Track who approved each enrollment and when

### 3. Student Enrollment
- Students can join courses using class codes
- Enrollment requests are created in "pending" status
- Students can view their enrollment status
- Students receive feedback on approval/rejection

### 4. Exam Access Control
- Exams can be linked to courses (optional)
- Students must have approved enrollment to access course exams
- Existing exam token system is preserved
- Both enrollment approval AND valid token required for exam access

## Database Models

### Course Model
```python
class Course(models.Model):
    instructor = ForeignKey(User)  # Course owner
    title = CharField(max_length=200)
    class_code = CharField(max_length=8, unique=True)  # Unique code
    class_code_expires = DateTimeField(null=True)  # Optional expiry
```

### Enrollment Model
```python
class Enrollment(models.Model):
    student = ForeignKey(User)
    course = ForeignKey(Course)
    status = CharField(choices=['pending', 'approved', 'rejected'])
    requested_at = DateTimeField(auto_now_add=True)
    approved_at = DateTimeField(null=True)
    approved_by = ForeignKey(User, null=True)
```

### Exam Model (Updated)
```python
class Exam(models.Model):
    # ... existing fields ...
    course = ForeignKey(Course, null=True, blank=True)  # Optional link
```

## URL Routes

### Instructor Routes
- `/exams/courses/` - List all courses
- `/exams/courses/create/` - Create new course
- `/exams/courses/<id>/generate-code/` - Generate/regenerate class code
- `/exams/courses/<id>/enrollments/` - View enrollments for a course
- `/exams/enrollments/<id>/approve/` - Approve enrollment
- `/exams/enrollments/<id>/reject/` - Reject enrollment

### Student Routes
- `/exams/join-course/` - Join course by class code
- `/exams/my-enrollments/` - View enrollment status

## Usage Flow

### Instructor Workflow

1. **Create a Course**
   ```
   Navigate to: /exams/courses/
   Click: "Create Course"
   Enter: Course title
   ```

2. **Generate Class Code**
   ```
   On course list page
   Enter TTL (0 = no expiry, or minutes)
   Click: "Generate Class Code"
   Share code with students
   ```

3. **Manage Enrollments**
   ```
   Click: "Manage Enrollments" on course
   View pending requests
   Click: "Approve" or "Reject" for each student
   ```

4. **Link Exam to Course (Optional)**
   ```
   When creating exam, select course
   Only approved students can access
   ```

### Student Workflow

1. **Join Course**
   ```
   Navigate to: /exams/join-course/
   Enter: 8-character class code
   Submit: Enrollment request created
   ```

2. **Check Status**
   ```
   Navigate to: /exams/my-enrollments/
   View: Pending/Approved/Rejected status
   ```

3. **Access Exam**
   ```
   Must have:
   - Approved enrollment in course
   - Valid exam token
   Both required to start exam
   ```

## Security Features

### Server-Side Validation
- All enrollment checks performed server-side
- Instructor can only manage their own courses
- Students can only view their own enrollments
- Exam access requires both enrollment AND token

### Class Code Security
- Generated using `secrets` module (cryptographically secure)
- 8 characters: uppercase letters + digits
- Unique constraint enforced at database level
- Optional expiration for time-limited access

### Rate Limiting (Recommended)
- Implement rate limiting on join attempts
- Log all code generation and approval actions
- Monitor for suspicious enrollment patterns

## Helper Functions

### `generate_class_code(length=8)`
Generates a unique class code using secure random generation.

### `validate_class_code(code)`
Validates a class code and checks expiration.
Returns: `(course, error_message)` tuple

### `check_enrollment_for_exam(student, exam)`
Checks if student has approved enrollment for exam's course.
Returns: `(is_approved, error_message)` tuple

## Testing

Run the test suite:
```bash
python manage.py test exams.tests_course_enrollment
```

Test coverage includes:
- Model methods (code generation, validation)
- View access control (RBAC)
- Enrollment workflow (request -> approve -> access)
- Integration tests (complete flow)
- Unique code generation
- TTL expiry validation

## Migration Commands

```bash
# Create migrations
python manage.py makemigrations exams

# Apply migrations
python manage.py migrate exams

# Run tests
python manage.py test exams.tests_course_enrollment
```

## Admin Interface

Both Course and Enrollment models are registered in Django admin:
- `/admin/exams/course/` - Manage courses
- `/admin/exams/enrollment/` - Manage enrollments

## Templates Created

1. `templates/exams/instructor_courses.html` - Course list and creation
2. `templates/exams/course_enrollments.html` - Enrollment management
3. `templates/exams/join_course.html` - Student join form
4. `templates/exams/student_enrollments.html` - Student enrollment list

## Backward Compatibility

- Exams without a course link work as before
- Existing exam token system unchanged
- No breaking changes to existing functionality
- Course field on Exam is optional (null=True, blank=True)

## Optional Enhancements (Not Implemented)

These features can be added in future iterations:

1. **Auto-Approve Toggle**
   - Per-course setting to auto-approve enrollments
   - Useful for open courses

2. **Class Code History**
   - Track all generated codes
   - Audit trail for security

3. **Email Notifications**
   - Notify students on approval/rejection
   - Notify instructors of new requests

4. **Bulk Operations**
   - Approve/reject multiple enrollments at once
   - Export enrollment lists

5. **Course Capacity Limits**
   - Maximum enrollment per course
   - Waitlist functionality

## Troubleshooting

### Students Can't Access Exam
Check:
1. Is enrollment status "approved"?
2. Is exam token valid and not expired?
3. Is exam linked to the correct course?
4. Has token been used already?

### Class Code Not Working
Check:
1. Is code entered correctly (case-insensitive)?
2. Has code expired (check class_code_expires)?
3. Does course still exist?

### Instructor Can't See Enrollments
Check:
1. Is user logged in as instructor?
2. Does course belong to this instructor?
3. Are there any pending enrollments?

## API Endpoints (Future)

For mobile/external integrations, consider adding:
- `POST /api/courses/` - Create course
- `GET /api/courses/<id>/enrollments/` - List enrollments
- `POST /api/enrollments/join/` - Join by code
- `PATCH /api/enrollments/<id>/` - Approve/reject

## Performance Considerations

- Enrollment checks cached per request
- Indexes on foreign keys (automatic)
- Unique constraint on class_code (indexed)
- Select_related used for enrollment queries

## Conclusion

The course enrollment system provides a secure, instructor-controlled way to manage student access to exams. It integrates seamlessly with the existing exam token system while maintaining backward compatibility.

For questions or issues, refer to the test suite in `exams/tests_course_enrollment.py` for usage examples.
