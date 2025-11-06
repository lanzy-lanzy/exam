# EXAMTOS - Examination Token-based Online System

EXAMTOS is a Django-based web application for creating and managing online examinations with token-based access control.

## Features

### Instructor Features
- **Course Management**: Create and manage courses with unique class codes
- **Enrollment Management**: Approve or reject student enrollment requests
- **Question Bank Management**: Create, edit, and organize questions by topics and Bloom's taxonomy levels
- **Test Template Creation**: Design exam templates specifying the number and type of questions for each topic/Bloom level combination
- **Exam Generation**: Generate exams from templates with automatic question selection
- **Token-based Access Control**: Generate unique tokens for students to access exams
- **Exam Submission Review**: View and evaluate student exam submissions with detailed answers and scoring
- **Manual Grading**: Grade student submissions with point allocation and feedback
- **Analytics Dashboard**: Monitor exam statistics and student performance

### Student Features
- **Open Registration**: Create an account and log in immediately without approval
- **Course Enrollment**: Join courses using class codes provided by instructors
- **Enrollment Status Tracking**: View pending, approved, or rejected enrollment status
- **Token-based Exam Access**: Access exams using unique tokens provided by instructors (requires approved enrollment)
- **Exam Taking Interface**: User-friendly interface for taking exams with timer
- **Results Viewing**: View exam results and scores after grading
- **Status Tracking**: See grading status (Under Review / Graded) for submitted exams

## Getting Started

### Prerequisites
- Python 3.8+
- Django 4.2+
- PostgreSQL or SQLite (for development)

### Installation
1. Clone the repository
2. Create a virtual environment: `python -m venv venv`
3. Activate the virtual environment: `source venv/bin/activate` (Linux/Mac) or `venv\Scripts\activate` (Windows)
4. Install dependencies: `pip install -r requirements.txt`
5. Run migrations: `python manage.py migrate`
6. Create a superuser: `python manage.py createsuperuser`
7. Start the development server: `python manage.py runserver`

### Sample Data Population
To populate the database with sample data for testing:
```bash
python manage.py populate_exams
```

This creates:
- Instructor user: `instructor1` / `password123`
- Student users: `student1` / `password123`, `student2` / `password123`
- Sample exams and tokens for testing

For Criminology-specific data:
```bash
python manage.py populate_criminology
python manage.py populate_criminology_templates
python manage.py generate_criminology_exams
python manage.py generate_criminology_tokens

uv run django populate_criminology
uv run django populate_criminology_templates
uv run django generate_criminology_exams
uv run django generate_criminology_tokens
```

To grade sample exams for testing:
```bash
python manage.py grade_sample_exam --auto-grade
```

## Usage

### Instructor Workflow
1. **Create Course**: Create a course and generate a unique class code
2. **Manage Enrollments**: Approve or reject student enrollment requests
3. **Create Questions**: Add questions to the question bank, categorizing them by topic and Bloom's level
4. **Design Templates**: Create test templates specifying question distribution
5. **Generate Exams**: Create exams from templates (optionally link to course)
6. **Distribute Tokens**: Generate and distribute unique tokens to students
7. **Review Submissions**: View and evaluate student exam submissions
8. **Grade Exams**: Manually grade exams by assigning points to each question
9. **Provide Feedback**: Add instructor notes for each question

### Student Workflow
1. **Register**: Create an account (auto-approved, can log in immediately)
2. **Join Course**: Enter the class code provided by instructor to request enrollment
3. **Wait for Approval**: Instructor approves or rejects enrollment request
4. **Access Exam**: Enter the provided token to access an exam (requires approved enrollment)
5. **Take Exam**: Complete the exam within the time limit
6. **Submit Exam**: Submit the exam for grading
7. **View Status**: Check grading status (Under Review / Graded)
8. **View Results**: See results, scores, and instructor feedback after grading

## Course Enrollment System

EXAMTOS includes an instructor-managed course enrollment system with class codes:

### Features
- **Unique Class Codes**: Each course gets a unique 8-character code (uppercase letters + digits)
- **Optional Expiration**: Class codes can have time-to-live (TTL) for temporary access
- **Approval Workflow**: Student enrollment requests require instructor approval
- **Access Control**: Students must have approved enrollment to access course exams
- **Dual Authentication**: Both enrollment approval AND exam token required for exam access

### How It Works
1. **Student** registers and can log in immediately (no approval needed)
2. **Instructor** creates a course and generates a class code
3. **Student** enters the class code to request course enrollment
4. **Instructor** reviews and approves/rejects the enrollment request
5. **Student** can access course exams only after approval (with valid token)

For detailed documentation, see [COURSE_ENROLLMENT_GUIDE.md](COURSE_ENROLLMENT_GUIDE.md)

## Exam Submission Review and Grading

Instructors can review and grade student exam submissions through the "Exam Submissions" section in the instructor dashboard. This feature provides:

- **List of All Submissions**: View all exam submissions from students with key details
- **Exam-specific Submissions**: See all submissions for a specific exam
- **Detailed Submission View**: Review individual student answers with:
  - Question text
  - Student's answer
  - Point allocation interface
  - Instructor notes section
  - Automatic score calculation
- **Grading Workflow**:
  1. View submission details
  2. Assign points to each question (up to the question's maximum points)
  3. Add instructor notes for feedback
  4. Save grades to automatically calculate overall score
- **Navigation**: Easy navigation between different views and exams

To access the submission review:
1. Log in as an instructor
2. Navigate to "Exam Submissions" in the sidebar
3. Browse submissions by student or exam
4. Click "View Details" to see a specific submission
5. Assign points and add notes for each question
6. Click "Save Grades" to finalize grading

## Project Structure
- `accounts/`: User authentication and authorization
- `exams/`: Exam management, token handling, and attempt tracking
- `testbank/`: Question bank management
- `testspecs/`: Test template and specification management
- `templates/`: HTML templates for the user interface

## Contributing
1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a pull request

## License
This project is licensed under the MIT License - see the LICENSE file for details.