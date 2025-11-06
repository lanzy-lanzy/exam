#!/usr/bin/env python
"""
Reset and populate system with fresh data
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
django.setup()

from django.contrib.auth import get_user_model
from testbank.models import Question, QuestionChoice, Topic, BloomLevel
from exams.models import Exam, ExamToken, ExamAttempt, ExamQuestion, AttemptItem, ProctoringViolation
from testspecs.models import TestTemplate, SpecificationCell
from accounts.models import User
from django.utils import timezone
from datetime import timedelta
import uuid

User = get_user_model()

def reset_all_data():
    """Remove all existing data"""
    print("🧹 CLEANING EXISTING DATA...")
    print("-" * 40)
    
    # Delete in proper order to avoid foreign key constraints
    print("  Deleting proctoring violations...")
    ProctoringViolation.objects.all().delete()
    
    print("  Deleting attempt items...")
    AttemptItem.objects.all().delete()
    
    print("  Deleting exam attempts...")
    ExamAttempt.objects.all().delete()
    
    print("  Deleting exam tokens...")
    ExamToken.objects.all().delete()
    
    print("  Deleting exam questions...")
    ExamQuestion.objects.all().delete()
    
    print("  Deleting exams...")
    Exam.objects.all().delete()
    
    print("  Deleting question choices...")
    QuestionChoice.objects.all().delete()
    
    print("  Deleting questions...")
    Question.objects.all().delete()
    
    print("  Deleting specification cells...")
    SpecificationCell.objects.all().delete()
    
    print("  Deleting test templates...")
    TestTemplate.objects.all().delete()
    
    print("  Deleting topics...")
    Topic.objects.all().delete()
    
    print("  Deleting bloom levels...")
    BloomLevel.objects.all().delete()
    
    print("  Deleting users...")
    User.objects.all().delete()
    
    print("✅ All existing data cleaned!")

def create_fresh_users():
    """Create new users with fresh credentials"""
    print("\n👥 CREATING FRESH USERS...")
    print("-" * 40)
    
    # Create instructors
    instructors = [
        {
            'username': 'prof_smith',
            'email': 'john.smith@university.edu',
            'password': 'instructor2024',
            'first_name': 'John',
            'last_name': 'Smith',
            'role': 'instructor'
        },
        {
            'username': 'prof_johnson',
            'email': 'mary.johnson@university.edu', 
            'password': 'instructor2024',
            'first_name': 'Mary',
            'last_name': 'Johnson',
            'role': 'instructor'
        }
    ]
    
    created_instructors = []
    for instructor_data in instructors:
        user = User.objects.create_user(
            username=instructor_data['username'],
            email=instructor_data['email'],
            password=instructor_data['password'],
            first_name=instructor_data['first_name'],
            last_name=instructor_data['last_name'],
            role=instructor_data['role']
        )
        created_instructors.append(user)
        print(f"  ✅ Created instructor: {user.username} / {instructor_data['password']}")
    
    # Create students
    students = [
        {
            'username': 'alice_cooper',
            'email': 'alice.cooper@student.edu',
            'password': 'student2024',
            'first_name': 'Alice',
            'last_name': 'Cooper',
            'role': 'student'
        },
        {
            'username': 'bob_wilson',
            'email': 'bob.wilson@student.edu',
            'password': 'student2024',
            'first_name': 'Bob',
            'last_name': 'Wilson',
            'role': 'student'
        },
        {
            'username': 'carol_davis',
            'email': 'carol.davis@student.edu',
            'password': 'student2024',
            'first_name': 'Carol',
            'last_name': 'Davis',
            'role': 'student'
        },
        {
            'username': 'david_brown',
            'email': 'david.brown@student.edu',
            'password': 'student2024',
            'first_name': 'David',
            'last_name': 'Brown',
            'role': 'student'
        },
        {
            'username': 'emma_taylor',
            'email': 'emma.taylor@student.edu',
            'password': 'student2024',
            'first_name': 'Emma',
            'last_name': 'Taylor',
            'role': 'student'
        }
    ]
    
    created_students = []
    for student_data in students:
        user = User.objects.create_user(
            username=student_data['username'],
            email=student_data['email'],
            password=student_data['password'],
            first_name=student_data['first_name'],
            last_name=student_data['last_name'],
            role=student_data['role']
        )
        created_students.append(user)
        print(f"  ✅ Created student: {user.username} / {student_data['password']}")
    
    # Create admin
    admin = User.objects.create_user(
        username='admin_system',
        email='admin@examtos.system',
        password='admin2024',
        first_name='System',
        last_name='Administrator',
        role='admin'
    )
    print(f"  ✅ Created admin: {admin.username} / admin2024")
    
    return created_instructors, created_students, admin

def create_fresh_topics_and_bloom_levels():
    """Create fresh topics and bloom levels"""
    print("\n📚 CREATING TOPICS AND BLOOM LEVELS...")
    print("-" * 40)
    
    # Create Bloom Levels
    bloom_levels = [
        {'name': 'Remember', 'description': 'Recall facts and basic concepts'},
        {'name': 'Understand', 'description': 'Explain ideas or concepts'},
        {'name': 'Apply', 'description': 'Use information in new situations'},
        {'name': 'Analyze', 'description': 'Draw connections among ideas'},
        {'name': 'Evaluate', 'description': 'Justify a decision or course of action'},
        {'name': 'Create', 'description': 'Produce new or original work'}
    ]
    
    created_bloom_levels = []
    for bloom_data in bloom_levels:
        bloom_level, created = BloomLevel.objects.get_or_create(
            name=bloom_data['name'],
            defaults={'description': bloom_data['description']}
        )
        created_bloom_levels.append(bloom_level)
        status = "Created" if created else "Found existing"
        print(f"  ✅ {status} bloom level: {bloom_level.name}")
    
    # Create Topics
    topics = [
        {'name': 'Computer Science Fundamentals', 'description': 'Basic concepts in computer science'},
        {'name': 'Programming Languages', 'description': 'Various programming languages and paradigms'},
        {'name': 'Data Structures', 'description': 'Organization and storage of data'},
        {'name': 'Algorithms', 'description': 'Problem-solving procedures and methods'},
        {'name': 'Database Systems', 'description': 'Data storage and retrieval systems'},
        {'name': 'Web Development', 'description': 'Creating web applications and websites'},
        {'name': 'Software Engineering', 'description': 'Software development methodologies'},
        {'name': 'Computer Networks', 'description': 'Network protocols and communications'},
        {'name': 'Operating Systems', 'description': 'System software and resource management'},
        {'name': 'Cybersecurity', 'description': 'Information security and protection'}
    ]
    
    created_topics = []
    for topic_data in topics:
        topic, created = Topic.objects.get_or_create(
            name=topic_data['name'],
            defaults={'description': topic_data['description']}
        )
        created_topics.append(topic)
        status = "Created" if created else "Found existing"
        print(f"  ✅ {status} topic: {topic.name}")
    
    return created_topics, created_bloom_levels

def create_fresh_questions(instructors, topics, bloom_levels):
    """Create comprehensive question bank"""
    print("\n❓ CREATING FRESH QUESTIONS...")
    print("-" * 40)
    
    # Computer Science MCQ Questions
    cs_mcq_questions = [
        {
            'text': 'What does CPU stand for?',
            'topic': 'Computer Science Fundamentals',
            'bloom_level': 'Remember',
            'difficulty': 1,
            'choices': [
                ('A', 'Central Processing Unit', True),
                ('B', 'Computer Processing Unit', False),
                ('C', 'Central Program Unit', False),
                ('D', 'Computer Program Unit', False)
            ]
        },
        {
            'text': 'Which of the following is NOT a programming paradigm?',
            'topic': 'Programming Languages',
            'bloom_level': 'Understand',
            'difficulty': 2,
            'choices': [
                ('A', 'Object-Oriented Programming', False),
                ('B', 'Functional Programming', False),
                ('C', 'Procedural Programming', False),
                ('D', 'Sequential Programming', True)
            ]
        },
        {
            'text': 'What is the time complexity of binary search in a sorted array?',
            'topic': 'Algorithms',
            'bloom_level': 'Remember',
            'difficulty': 2,
            'choices': [
                ('A', 'O(n)', False),
                ('B', 'O(log n)', True),
                ('C', 'O(n²)', False),
                ('D', 'O(1)', False)
            ]
        },
        {
            'text': 'Which data structure follows the Last In, First Out (LIFO) principle?',
            'topic': 'Data Structures',
            'bloom_level': 'Understand',
            'difficulty': 2,
            'choices': [
                ('A', 'Queue', False),
                ('B', 'Stack', True),
                ('C', 'Array', False),
                ('D', 'Linked List', False)
            ]
        },
        {
            'text': 'What does SQL stand for?',
            'topic': 'Database Systems',
            'bloom_level': 'Remember',
            'difficulty': 1,
            'choices': [
                ('A', 'Structured Query Language', True),
                ('B', 'Standard Query Language', False),
                ('C', 'System Query Language', False),
                ('D', 'Sequential Query Language', False)
            ]
        },
        {
            'text': 'Which HTTP method is typically used to create a new resource?',
            'topic': 'Web Development',
            'bloom_level': 'Apply',
            'difficulty': 2,
            'choices': [
                ('A', 'GET', False),
                ('B', 'POST', True),
                ('C', 'PUT', False),
                ('D', 'DELETE', False)
            ]
        },
        {
            'text': 'What is the primary purpose of version control systems like Git?',
            'topic': 'Software Engineering',
            'bloom_level': 'Understand',
            'difficulty': 2,
            'choices': [
                ('A', 'Code compilation', False),
                ('B', 'Track changes in source code', True),
                ('C', 'Database management', False),
                ('D', 'User interface design', False)
            ]
        },
        {
            'text': 'Which protocol is primarily used for secure web communication?',
            'topic': 'Computer Networks',
            'bloom_level': 'Remember',
            'difficulty': 2,
            'choices': [
                ('A', 'HTTP', False),
                ('B', 'FTP', False),
                ('C', 'HTTPS', True),
                ('D', 'SMTP', False)
            ]
        },
        {
            'text': 'What is a process in an operating system?',
            'topic': 'Operating Systems',
            'bloom_level': 'Understand',
            'difficulty': 2,
            'choices': [
                ('A', 'A file stored on disk', False),
                ('B', 'A program in execution', True),
                ('C', 'A hardware component', False),
                ('D', 'A network connection', False)
            ]
        },
        {
            'text': 'What does encryption primarily provide?',
            'topic': 'Cybersecurity',
            'bloom_level': 'Understand',
            'difficulty': 2,
            'choices': [
                ('A', 'Data compression', False),
                ('B', 'Data confidentiality', True),
                ('C', 'Data duplication', False),
                ('D', 'Data deletion', False)
            ]
        }
    ]
    
    # True/False Questions
    tf_questions = [
        {
            'text': 'Python is a compiled programming language.',
            'topic': 'Programming Languages',
            'bloom_level': 'Remember',
            'difficulty': 1,
            'answer': False
        },
        {
            'text': 'A queue data structure follows the First In, First Out (FIFO) principle.',
            'topic': 'Data Structures',
            'bloom_level': 'Remember',
            'difficulty': 1,
            'answer': True
        },
        {
            'text': 'HTML is a programming language.',
            'topic': 'Web Development',
            'bloom_level': 'Understand',
            'difficulty': 1,
            'answer': False
        },
        {
            'text': 'TCP/IP is a network protocol suite.',
            'topic': 'Computer Networks',
            'bloom_level': 'Remember',
            'difficulty': 1,
            'answer': True
        },
        {
            'text': 'RAM is a type of non-volatile memory.',
            'topic': 'Computer Science Fundamentals',
            'bloom_level': 'Understand',
            'difficulty': 2,
            'answer': False
        }
    ]
    
    # Short Answer Questions
    sa_questions = [
        {
            'text': 'Explain the difference between a compiler and an interpreter.',
            'topic': 'Programming Languages',
            'bloom_level': 'Analyze',
            'difficulty': 3
        },
        {
            'text': 'Describe how a hash table works and its time complexity for basic operations.',
            'topic': 'Data Structures',
            'bloom_level': 'Analyze',
            'difficulty': 4
        },
        {
            'text': 'What are the advantages of using a relational database over a flat file system?',
            'topic': 'Database Systems',
            'bloom_level': 'Evaluate',
            'difficulty': 3
        }
    ]
    
    # Long Answer Questions
    la_questions = [
        {
            'text': 'Design and explain a secure authentication system for a web application. Include considerations for password storage, session management, and multi-factor authentication.',
            'topic': 'Cybersecurity',
            'bloom_level': 'Create',
            'difficulty': 5
        },
        {
            'text': 'Compare and contrast different software development methodologies (Waterfall, Agile, DevOps). Discuss their advantages, disadvantages, and appropriate use cases.',
            'topic': 'Software Engineering',
            'bloom_level': 'Evaluate',
            'difficulty': 4
        }
    ]
    
    # Create questions
    created_questions = []
    instructor = instructors[0]  # Use first instructor
    
    # Create MCQ questions
    for q_data in cs_mcq_questions:
        topic = next(t for t in topics if t.name == q_data['topic'])
        bloom_level = next(b for b in bloom_levels if b.name == q_data['bloom_level'])
        
        question = Question.objects.create(
            text=q_data['text'],
            question_type='mcq',
            topic=topic,
            bloom_level=bloom_level,
            difficulty=q_data['difficulty'],
            points=1.0,
            created_by=instructor
        )
        
        # Create choices
        for choice_data in q_data['choices']:
            letter, text, is_correct = choice_data
            QuestionChoice.objects.create(
                question=question,
                choice_letter=letter,
                choice_text=text,
                is_correct=is_correct,
                order=ord(letter) - ord('A')
            )
        
        created_questions.append(question)
        print(f"  ✅ Created MCQ: {question.text[:50]}...")
    
    # Create True/False questions
    for q_data in tf_questions:
        topic = next(t for t in topics if t.name == q_data['topic'])
        bloom_level = next(b for b in bloom_levels if b.name == q_data['bloom_level'])
        
        question = Question.objects.create(
            text=q_data['text'],
            question_type='tf',
            topic=topic,
            bloom_level=bloom_level,
            difficulty=q_data['difficulty'],
            points=1.0,
            created_by=instructor,
            tags=f"answer:{q_data['answer']}"  # Store correct answer in tags
        )
        
        created_questions.append(question)
        print(f"  ✅ Created T/F: {question.text[:50]}...")
    
    # Create Short Answer questions
    for q_data in sa_questions:
        topic = next(t for t in topics if t.name == q_data['topic'])
        bloom_level = next(b for b in bloom_levels if b.name == q_data['bloom_level'])
        
        question = Question.objects.create(
            text=q_data['text'],
            question_type='sa',
            topic=topic,
            bloom_level=bloom_level,
            difficulty=q_data['difficulty'],
            points=2.0,
            created_by=instructor
        )
        
        created_questions.append(question)
        print(f"  ✅ Created SA: {question.text[:50]}...")
    
    # Create Long Answer questions
    for q_data in la_questions:
        topic = next(t for t in topics if t.name == q_data['topic'])
        bloom_level = next(b for b in bloom_levels if b.name == q_data['bloom_level'])
        
        question = Question.objects.create(
            text=q_data['text'],
            question_type='la',
            topic=topic,
            bloom_level=bloom_level,
            difficulty=q_data['difficulty'],
            points=5.0,
            created_by=instructor
        )
        
        created_questions.append(question)
        print(f"  ✅ Created LA: {question.text[:50]}...")
    
    return created_questions

def create_test_templates_and_exams(instructors, questions):
    """Create test templates and sample exams"""
    print("\n📋 CREATING TEST TEMPLATES AND EXAMS...")
    print("-" * 40)
    
    instructor = instructors[0]
    
    # Create a basic test template
    template = TestTemplate.objects.create(
        name="Computer Science Assessment Template",
        description="Comprehensive CS assessment covering multiple topics and question types",
        created_by=instructor
    )
    print(f"  ✅ Created template: {template.name}")
    
    # Create sample exams
    exams_data = [
        {
            'title': 'Computer Science Fundamentals Quiz',
            'description': 'Basic quiz covering fundamental CS concepts',
            'duration_minutes': 30,
            'question_types': ['mcq', 'tf'],
            'max_questions': 8
        },
        {
            'title': 'Programming and Data Structures Exam',
            'description': 'Comprehensive exam on programming concepts and data structures',
            'duration_minutes': 60,
            'question_types': ['mcq', 'tf', 'sa'],
            'max_questions': 12
        },
        {
            'title': 'Advanced Computer Science Assessment',
            'description': 'Advanced assessment including all question types',
            'duration_minutes': 90,
            'question_types': ['mcq', 'tf', 'sa', 'la'],
            'max_questions': 15
        }
    ]
    
    created_exams = []
    for exam_data in exams_data:
        exam = Exam.objects.create(
            title=exam_data['title'],
            description=exam_data['description'],
            template=template,
            created_by=instructor,
            duration_minutes=exam_data['duration_minutes']
        )
        
        # Add questions to exam
        eligible_questions = [q for q in questions if q.question_type in exam_data['question_types']]
        selected_questions = eligible_questions[:exam_data['max_questions']]
        
        for i, question in enumerate(selected_questions, 1):
            ExamQuestion.objects.create(
                exam=exam,
                question=question,
                order=i
            )
        
        created_exams.append(exam)
        print(f"  ✅ Created exam: {exam.title} ({len(selected_questions)} questions)")
    
    return created_exams

def create_sample_tokens(exams, students):
    """Create sample tokens for students"""
    print("\n🎫 CREATING SAMPLE TOKENS...")
    print("-" * 40)
    
    created_tokens = []
    
    # Create tokens for first exam for all students
    exam = exams[0]  # Fundamentals Quiz
    for student in students:
        token = ExamToken.objects.create(
            exam=exam,
            student=student,
            token=str(uuid.uuid4()),
            expires_at=timezone.now() + timedelta(days=7)
        )
        created_tokens.append(token)
        print(f"  ✅ Created token for {student.username}: {token.token}")
    
    # Create tokens for second exam for first 3 students
    exam = exams[1]  # Programming Exam
    for student in students[:3]:
        token = ExamToken.objects.create(
            exam=exam,
            student=student,
            token=str(uuid.uuid4()),
            expires_at=timezone.now() + timedelta(days=5)
        )
        created_tokens.append(token)
        print(f"  ✅ Created token for {student.username}: {token.token}")
    
    return created_tokens

def generate_fresh_data():
    """Main function to generate all fresh data"""
    print("🚀 GENERATING FRESH EXAMTOS DATA")
    print("=" * 60)
    
    # Step 1: Clean existing data
    reset_all_data()
    
    # Step 2: Create fresh users
    instructors, students, admin = create_fresh_users()
    
    # Step 3: Create topics and bloom levels
    topics, bloom_levels = create_fresh_topics_and_bloom_levels()
    
    # Step 4: Create questions
    questions = create_fresh_questions(instructors, topics, bloom_levels)
    
    # Step 5: Create exams
    exams = create_test_templates_and_exams(instructors, questions)
    
    # Step 6: Create sample tokens
    tokens = create_sample_tokens(exams, students)
    
    # Summary
    print("\n🎉 FRESH DATA GENERATION COMPLETE!")
    print("=" * 60)
    print(f"👥 Users created: {len(instructors)} instructors, {len(students)} students, 1 admin")
    print(f"📚 Topics created: {len(topics)}")
    print(f"📊 Bloom levels created: {len(bloom_levels)}")
    print(f"❓ Questions created: {len(questions)}")
    print(f"📋 Exams created: {len(exams)}")
    print(f"🎫 Tokens created: {len(tokens)}")
    
    print("\n🔑 LOGIN CREDENTIALS:")
    print("-" * 40)
    print("INSTRUCTORS:")
    for instructor in instructors:
        print(f"  {instructor.username} / instructor2024")
    
    print("\nSTUDENTS:")
    for student in students:
        print(f"  {student.username} / student2024")
    
    print(f"\nADMIN:")
    print(f"  {admin.username} / admin2024")
    
    print("\n🎯 SAMPLE TOKENS FOR TESTING:")
    print("-" * 40)
    for token in tokens[:5]:  # Show first 5 tokens
        print(f"  {token.student.username}: {token.token}")
    
    print(f"\n✨ System is ready for testing!")

if __name__ == "__main__":
    generate_fresh_data()