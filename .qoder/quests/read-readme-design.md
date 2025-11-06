# EXAMTOS - Online Exam Management System Design Document

## 1. Overview

EXAMTOS is a comprehensive Django-based online examination platform designed for educational institutions. The system provides advanced test generation capabilities, secure exam delivery mechanisms, and detailed analytics for assessment management.

### 1.1 Core Features

- **Test Bank Management**: Organize questions by topics and Bloom's taxonomy
- **Template-Based Exam Generation**: Create exams using specification templates
- **Secure Exam Delivery**: Token-based access with proctoring capabilities
- **Real-time Analytics**: Comprehensive reporting and statistics
- **Multi-role Support**: Instructors, students, and administrators

### 1.2 Technology Stack

#### Backend
- **Django 5.0**: Web framework
- **Python 3.11+**: Programming language
- **SQLite**: Database (easily upgradeable to PostgreSQL)
- **uv**: Package and environment management

#### Frontend
- **Tailwind CSS**: Utility-first CSS framework
- **Alpine.js**: Lightweight JavaScript framework
- **HTML5**: Modern semantic markup
- **Responsive Design**: Mobile-first approach

## 2. Architecture

### 2.1 System Components

The system is organized into several Django apps, each responsible for specific functionality:

```
EXAMTOS/
├── accounts/               # User management
├── testbank/               # Question management
├── testspecs/              # Test templates
├── exams/                  # Exam delivery
├── templates/              # HTML templates
└── static/                 # Static files
```

### 2.2 Component Interactions

```mermaid
graph TD
    A[User Interface] --> B[Django Views]
    B --> C[Business Logic Services]
    C --> D[Database Models]
    C --> E[External APIs]
    D --> C
    E --> C
    C --> B
    B --> A
```

## 3. Data Models

### 3.1 Core Entities

#### User Management
- **User**: Custom user model with role support (instructor, student, admin)

#### Test Bank
- **Question**: Question bank with metadata (topics, Bloom levels, difficulty, points, tags)
- **Topic**: Hierarchical topic organization
- **BloomLevel**: Cognitive taxonomy levels

#### Test Specifications
- **TestTemplate**: Exam specification templates
- **SpecificationCell**: Defines question requirements by topic/Bloom level

#### Exam Delivery
- **Exam**: Generated exam instances
- **ExamAttempt**: Student exam sessions
- **AttemptItem**: Individual question responses

### 3.2 Entity Relationships

```mermaid
erDiagram
    USER ||--o{ EXAMATTEMPT : takes
    USER ||--o{ TESTTEMPLATE : creates
    QUESTION ||--o{ ATTEMITEM : has
    TOPIC ||--o{ QUESTION : categorizes
    BLOOMLEVEL ||--o{ QUESTION : classifies
    TESTTEMPLATE ||--o{ SPECIFICATIONCELL : contains
    TESTTEMPLATE ||--o{ EXAM : generates
    EXAM ||--o{ EXAMATTEMPT : instance
    EXAMATTEMPT ||--o{ ATTEMITEM : includes
```

## 4. API Endpoints

### 4.1 Exam Generation
```
POST /api/exams/generate/
{
    "template_id": "uuid",
    "title": "Exam Title",
    "description": "Exam Description"
}
```

### 4.2 Token Management
```
POST /api/exams/generate-tokens/
{
    "exam_id": "uuid",
    "students": [
        {"email": "student@example.com", "name": "Student Name", "id": "123"}
    ],
    "expires_in_hours": 24
}
```

### 4.3 Template Validation
```
POST /api/exams/validate-template/
{
    "template_id": "uuid"
}
```

## 5. Business Logic

### 5.1 Exam Generation Process

The exam generation follows these steps:
1. Template validation to ensure sufficient questions exist
2. Intelligent question selection based on template specifications
3. Randomization of questions and answer choices
4. Exam instance creation with access tokens

### 5.2 Security Features

- **Token-based Access**: Secure, time-limited exam access
- **IP Restrictions**: Optional network-based access control
- **CSRF Protection**: Cross-site request forgery prevention
- **Role-based Permissions**: Instructor/student/admin access levels

## 6. User Interface

### 6.1 Frontend Architecture

The frontend uses a component-based approach with:
- **Base Templates**: Common layout and styling
- **App-specific Templates**: Dedicated UI for each functional area
- **Interactive Components**: Alpine.js for dynamic behavior
- **Responsive Design**: Mobile-first approach with Tailwind CSS

### 6.2 Key UI Components

1. **Dashboard**: Role-specific interfaces for different user types
2. **Question Management**: CRUD interface for test bank items
3. **Template Editor**: Matrix-based specification editor
4. **Exam Interface**: Real-time exam taking with progress tracking
5. **Analytics Views**: Reporting and statistics dashboards

## 7. Testing Strategy

### 7.1 Test Categories

- **Unit Tests**: Individual component testing
- **Integration Tests**: API endpoint validation
- **Interface Tests**: UI component verification
- **End-to-End Tests**: Complete workflow validation

### 7.2 Test Commands

```
# Test API endpoints
python manage.py test_api_endpoints --test-generation
python manage.py test_api_endpoints --test-validation
python manage.py test_api_endpoints --test-tokens

# Test exam interface
python manage.py test_exam_interface --test-interface
python manage.py test_exam_interface --test-navigation
python manage.py test_exam_interface --test-submission

# Create test exam with questions
python manage.py create_test_exam --create
```