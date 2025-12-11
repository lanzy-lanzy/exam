# Implementation Plan

- [x] 1. Create InstructorRegistrationForm in accounts/forms.py





  - Add InstructorRegistrationForm class that extends UserCreationForm
  - Include fields: username, email, first_name, last_name, password1, password2
  - Implement save() method to set role='instructor', is_approved=True, is_active=True
  - _Requirements: 1.1, 1.2, 1.5, 4.1, 4.2, 5.1_
-

- [x] 2. Create instructor_register view in accounts/views.py




  - Implement instructor_register function to handle GET and POST requests
  - Handle GET: render empty registration form
  - Handle POST: validate form, create user, authenticate, login, redirect to instructor dashboard
  - Add success message: "Registration successful! Welcome to EXAMTOS."
  - Add error handling for form validation failures
  - _Requirements: 1.2, 1.3, 1.4, 3.1, 3.2, 3.4, 5.2_

- [x] 3. Create instructor registration template





  - Create templates/accounts/register_instructor.html
  - Extend base.html template
  - Add heading: "Create an Instructor Account"
  - Add description text explaining instructor capabilities
  - Implement 2-column responsive grid layout for form fields
  - Add form fields with labels and error display
  - Add link to login page for existing users
  - Add link to student registration page
  - Style consistently with existing register.html (colors, spacing, card layout)
  - _Requirements: 1.1, 2.2, 2.3, 2.4, 2.5, 5.3_

- [x] 4. Add URL pattern for instructor registration





  - Add path('register-instructor/', views.instructor_register, name='register_instructor') to accounts/urls.py
  - _Requirements: 2.1, 5.4_
- [x] 5. Update student registration template with link to instructor registration




- [ ] 5. Update student registration template with link to instructor registration

  - Add link in templates/accounts/register.html footer section
  - Link text: "Are you an instructor? Register here"
  - Link to {% url 'accounts:register_instructor' %}
  - _Requirements: 2.5_

- [x] 6. Verify instructor dashboard access after registration





  - Ensure instructor_dashboard view displays correctly for newly registered instructors
  - Verify dashboard shows: questions_count, templates_count, exams_count, tokens_count
  - _Requirements: 3.3_

- [ ]* 7. Write tests for instructor registration
  - Create test_instructor_registration.py in accounts/
  - Test InstructorRegistrationForm creates user with role='instructor'
  - Test InstructorRegistrationForm sets is_approved=True and is_active=True
  - Test instructor_register view GET request returns form
  - Test instructor_register view POST with valid data creates user and redirects
  - Test instructor_register view POST with invalid data shows errors
  - Test duplicate username/email validation
  - _Requirements: 1.2, 1.4, 1.5, 4.1, 4.2_
