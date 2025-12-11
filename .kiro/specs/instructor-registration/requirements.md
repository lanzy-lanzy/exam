# Requirements Document

## Introduction

This feature enables instructors to self-register on the EXAMTOS platform without requiring admin approval. Upon successful registration, instructors will be automatically redirected to their dashboard and can immediately begin creating exams, questions, and managing their courses. This streamlines the onboarding process for instructors while maintaining the existing student registration flow.

## Glossary

- **Registration_System**: The EXAMTOS user registration and authentication system
- **Instructor_User**: A user account with the role of 'instructor' in the system
- **Student_User**: A user account with the role of 'student' in the system
- **Registration_Form**: The web form interface for creating new user accounts
- **Instructor_Dashboard**: The main interface for instructors to manage exams, questions, and courses
- **Auto_Approval**: The process of automatically setting user accounts to active and approved status without manual intervention

## Requirements

### Requirement 1

**User Story:** As a prospective instructor, I want to register for an account directly on the platform, so that I can start creating exams and managing courses without waiting for admin approval.

#### Acceptance Criteria

1. WHEN an instructor accesses the registration page, THE Registration_System SHALL display a registration form with fields for username, email, first name, last name, password, and password confirmation
2. WHEN an instructor submits valid registration data, THE Registration_System SHALL create an instructor account with role set to 'instructor', is_approved set to True, and is_active set to True
3. WHEN an instructor account is successfully created, THE Registration_System SHALL redirect the user to the instructor dashboard
4. WHEN an instructor submits invalid registration data, THE Registration_System SHALL display validation error messages and retain the entered data in the form fields
5. THE Registration_System SHALL validate that the username is unique across all users

### Requirement 2

**User Story:** As a user visiting the registration page, I want to clearly understand whether I'm registering as a student or instructor, so that I can choose the appropriate registration path.

#### Acceptance Criteria

1. THE Registration_System SHALL provide separate registration URLs for student and instructor registration
2. WHEN a user accesses the instructor registration page, THE Registration_System SHALL display a heading indicating "Create an Instructor Account"
3. WHEN a user accesses the instructor registration page, THE Registration_System SHALL display descriptive text explaining instructor account capabilities
4. THE Registration_System SHALL provide a link on the instructor registration page to navigate to the login page for existing users
5. THE Registration_System SHALL provide a link on the student registration page to navigate to the instructor registration page

### Requirement 3

**User Story:** As a newly registered instructor, I want to be automatically logged in and redirected to my dashboard, so that I can immediately start using the platform without additional steps.

#### Acceptance Criteria

1. WHEN an instructor successfully registers, THE Registration_System SHALL authenticate the user and create an active session
2. WHEN an instructor session is created, THE Registration_System SHALL redirect the user to the instructor dashboard URL
3. WHEN an instructor reaches the dashboard, THE Registration_System SHALL display instructor-specific features including questions count, templates count, exams count, and tokens count
4. THE Registration_System SHALL display a success message confirming successful registration and login

### Requirement 4

**User Story:** As a system administrator, I want instructor registrations to be automatically approved, so that instructors can start working immediately without manual intervention.

#### Acceptance Criteria

1. WHEN an instructor registration is submitted, THE Registration_System SHALL set the is_approved field to True
2. WHEN an instructor registration is submitted, THE Registration_System SHALL set the is_active field to True
3. THE Registration_System SHALL not require any admin action to activate instructor accounts
4. THE Registration_System SHALL maintain the existing student registration flow without modification

### Requirement 5

**User Story:** As a developer, I want the instructor registration to use a dedicated form and view, so that the code is maintainable and follows separation of concerns.

#### Acceptance Criteria

1. THE Registration_System SHALL implement a dedicated InstructorRegistrationForm class that extends UserCreationForm
2. THE Registration_System SHALL implement a dedicated instructor_register view function to handle instructor registration
3. THE Registration_System SHALL create a dedicated instructor registration template at templates/accounts/register_instructor.html
4. THE Registration_System SHALL add a URL pattern for instructor registration at 'accounts/register-instructor/'
5. THE Registration_System SHALL maintain the existing student registration at 'accounts/register/' without modification
