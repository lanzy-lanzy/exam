import os
import django

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
django.setup()

from accounts.models import User
from django.db import transaction

def create_sample_accounts():
    # Create instructors
    instructors = [
        {
            'username': 'instructor1',
            'email': 'instructor1@examtos.com',
            'password': 'instructor123',
            'first_name': 'John',
            'last_name': 'Smith',
            'role': 'instructor'
        },
        {
            'username': 'instructor2',
            'email': 'instructor2@examtos.com',
            'password': 'instructor123',
            'first_name': 'Jane',
            'last_name': 'Doe',
            'role': 'instructor'
        }
    ]

    # Create students
    students = [
        {
            'username': 'student1',
            'email': 'student1@examtos.com',
            'password': 'student123',
            'first_name': 'Alice',
            'last_name': 'Johnson',
            'role': 'student'
        },
        {
            'username': 'student2',
            'email': 'student2@examtos.com',
            'password': 'student123',
            'first_name': 'Bob',
            'last_name': 'Wilson',
            'role': 'student'
        },
        {
            'username': 'student3',
            'email': 'student3@examtos.com',
            'password': 'student123',
            'first_name': 'Charlie',
            'last_name': 'Brown',
            'role': 'student'
        }
    ]

    try:
        with transaction.atomic():
            # Create instructor accounts
            for instructor_data in instructors:
                user = User.objects.create_user(
                    username=instructor_data['username'],
                    email=instructor_data['email'],
                    password=instructor_data['password'],
                    first_name=instructor_data['first_name'],
                    last_name=instructor_data['last_name'],
                    role=instructor_data['role']
                )
                print(f"Created instructor account: {user.username}")

            # Create student accounts
            for student_data in students:
                user = User.objects.create_user(
                    username=student_data['username'],
                    email=student_data['email'],
                    password=student_data['password'],
                    first_name=student_data['first_name'],
                    last_name=student_data['last_name'],
                    role=student_data['role']
                )
                print(f"Created student account: {user.username}")

        print("\nAccount credentials:")
        print("\nInstructors:")
        for instructor in instructors:
            print(f"Username: {instructor['username']}, Password: {instructor['password']}")
        
        print("\nStudents:")
        for student in students:
            print(f"Username: {student['username']}, Password: {student['password']}")

    except Exception as e:
        print(f"An error occurred: {str(e)}")

if __name__ == '__main__':
    create_sample_accounts()