# Design Document

## Overview

This design implements a separate instructor registration flow that mirrors the existing student registration but with automatic approval and direct dashboard access. The implementation will create a new form, view, template, and URL pattern while maintaining the existing student registration functionality unchanged.

## Architecture

The instructor registration feature follows Django's MVT (Model-View-Template) pattern:

1. **Form Layer**: `InstructorRegistrationForm` - Handles data validation and user creation
2. **View Layer**: `instructor_register` - Processes registration requests and manages redirects
3. **Template Layer**: `register_instructor.html` - Provides the user interface
4. **URL Layer**: New URL pattern for instructor registration endpoint

The feature integrates with the existing authentication system and reuses the User model with role-based differentiation.

## Components and Interfaces

### 1. InstructorRegistrationForm (accounts/forms.py)

**Purpose**: Validate instructor registration data and create instructor user accounts

**Fields**:
- `username` (CharField, required)
- `email` (EmailField, required, unique validation)
- `first_name` (CharField, optional)
- `last_name` (CharField, optional)
- `password1` (CharField, required)
- `password2` (CharField, required, must match password1)

**Methods**:
- `save(commit=True)`: Creates User instance with:
  - `role='instructor'`
  - `is_approved=True`
  - `is_active=True`

**Validation**:
- Inherits Django's UserCreationForm validation (username uniqueness, password strength)
- Email format validation
- Password confirmation matching

### 2. instructor_register View (accounts/views.py)

**Purpose**: Handle instructor registration requests

**HTTP Methods**:
- GET: Display empty registration form
- POST: Process registration submission

**Flow**:
```
POST Request
    ↓
Validate Form
    ↓
Valid? → No → Return form with errors
    ↓ Yes
Create User (role='instructor', is_approved=True, is_active=True)
    ↓
Authenticate User
    ↓
Login User (create session)
    ↓
Display Success Message
    ↓
Redirect to instructor_dashboard
```

**Error Handling**:
- Form validation errors: Re-render form with error messages
- Database errors: Display generic error message
- Duplicate username/email: Display specific validation error

**Security**:
- CSRF protection via {% csrf_token %}
- Password hashing via Django's authentication system
- Form validation prevents injection attacks

### 3. register_instructor.html Template

**Purpose**: Provide instructor registration user interface

**Layout Structure**:
```
Container (centered, max-width)
    ↓
Card Component
    ↓
    ├── Header Section
    │   ├── Icon (instructor/user icon)
    │   ├── Title: "Create an Instructor Account"
    │   └── Description: Instructor capabilities
    ↓
    ├── Messages Section (success/error alerts)
    ↓
    ├── Form Section
    │   ├── Username field
    │   ├── Email field
    │   ├── First name field
    │   ├── Last name field
    │   ├── Password field
    │   ├── Confirm password field
    │   └── Submit button
    ↓
    └── Footer Section
        ├── Link to login page
        └── Link to student registration
```

**Styling**:
- Reuse existing styles from student registration (register.html)
- Consistent color scheme: #F0A500 (accent orange), #1B1A17 (primary dark)
- Responsive grid layout (2 columns on desktop, 1 column on mobile)
- Form input styling with focus states
- Error message styling (red background/text)

**Template Inheritance**:
- Extends `base.html`
- Uses `form_extras` template tag for CSS class addition

### 4. URL Configuration (accounts/urls.py)

**New URL Pattern**:
```python
path('register-instructor/', views.instructor_register, name='register_instructor')
```

**Integration Points**:
- Student registration remains at: `accounts/register/`
- Login page: `accounts/login/`
- Instructor dashboard: `accounts/instructor-dashboard/`

## Data Models

**No new models required**. Uses existing User model from accounts/models.py:

```python
class User(AbstractUser):
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='student')
    email = models.EmailField(unique=True)
    is_approved = models.BooleanField(default=True)
    # ... other fields
```

**Field Values for Instructor Registration**:
- `role`: 'instructor'
- `is_approved`: True (auto-approved)
- `is_active`: True (can login immediately)
- `is_staff`: False (not Django admin)
- `is_superuser`: False (not superuser)

## Error Handling

### Form Validation Errors

**Username Errors**:
- Empty username: "This field is required."
- Duplicate username: "A user with that username already exists."
- Invalid characters: "Enter a valid username."

**Email Errors**:
- Empty email: "This field is required."
- Invalid format: "Enter a valid email address."
- Duplicate email: "A user with that email already exists."

**Password Errors**:
- Passwords don't match: "The two password fields didn't match."
- Password too short: "This password is too short. It must contain at least 8 characters."
- Password too common: "This password is too common."
- Password entirely numeric: "This password is entirely numeric."

### System Errors

**Database Connection Errors**:
- Display: "An error occurred during registration. Please try again."
- Log error details for debugging

**Session Creation Errors**:
- Fallback: Create user but redirect to login page with message
- Display: "Registration successful! Please log in."

## Testing Strategy

### Unit Tests

**Form Tests** (test_forms.py):
1. Test valid instructor registration data creates user with correct role
2. Test is_approved and is_active are set to True
3. Test duplicate username validation
4. Test duplicate email validation
5. Test password mismatch validation
6. Test required field validation

**View Tests** (test_views.py):
1. Test GET request returns registration form
2. Test POST with valid data creates instructor user
3. Test POST with valid data logs user in
4. Test POST with valid data redirects to instructor dashboard
5. Test POST with invalid data returns form with errors
6. Test POST with duplicate username shows error
7. Test unauthenticated access is allowed (public registration)

### Integration Tests

**End-to-End Registration Flow**:
1. Navigate to instructor registration page
2. Fill out form with valid data
3. Submit form
4. Verify user created in database with role='instructor'
5. Verify user is logged in (session exists)
6. Verify redirect to instructor dashboard
7. Verify dashboard displays instructor-specific content

**Cross-Browser Testing**:
- Test form rendering in Chrome, Firefox, Safari, Edge
- Test responsive layout on mobile devices
- Test form submission and validation

### Manual Testing Checklist

- [ ] Registration form displays correctly
- [ ] All form fields accept valid input
- [ ] Form validation displays appropriate error messages
- [ ] Successful registration creates instructor user
- [ ] User is automatically logged in after registration
- [ ] User is redirected to instructor dashboard
- [ ] Dashboard displays instructor-specific features
- [ ] Link to login page works correctly
- [ ] Link to student registration works correctly
- [ ] Existing student registration still works
- [ ] Mobile responsive layout works correctly

## Implementation Notes

### Code Reuse

The implementation will closely follow the existing student registration pattern:
- Copy structure from `RegistrationForm` → `InstructorRegistrationForm`
- Copy structure from `register` view → `instructor_register` view
- Copy template from `register.html` → `register_instructor.html`
- Modify role assignment and messaging for instructor context

### Backward Compatibility

- Existing student registration at `/accounts/register/` remains unchanged
- Existing user authentication and authorization logic unchanged
- No database migrations required (uses existing User model fields)

### Security Considerations

- CSRF protection enabled on all forms
- Password hashing via Django's default PBKDF2 algorithm
- Email uniqueness enforced at database level
- Username uniqueness enforced at database level
- No sensitive data logged or exposed in error messages

### Performance Considerations

- Single database write operation per registration
- No additional queries for role assignment (set during user creation)
- Form validation happens in memory before database access
- Session creation is standard Django operation (minimal overhead)
