#!/usr/bin/env python
"""
Populate test data for token generation functionality
Creates courses, students with class codes, and enrollments
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
django.setup()

from accounts.models import User
from exams.models import Course, Enrollment
from django.utils import timezone

def populate_test_data():
    print("=" * 80)
    print("POPULATING TEST DATA FOR TOKEN GENERATION")
    print("=" * 80)
    
    # Get or create an instructor
    print("\n1. Creating/Getting Instructor...")
    instructor, created = User.objects.get_or_create(
        username='test_instructor',
        defaults={
            'email': 'instructor@test.com',
            'role': 'instructor',
            'first_name': 'Test',
            'last_name': 'Instructor',
            'is_approved': True
        }
    )
    if created:
        instructor.set_password('password123')
        instructor.save()
        print(f"   ✅ Created instructor: {instructor.username}")
    else:
        print(f"   ℹ️  Instructor already exists: {instructor.username}")
    
    # Create courses
    print("\n2. Creating Courses...")
    courses_data = [
        {'title': 'Introduction to Criminology', 'code': 'CRIM101'},
        {'title': 'Criminal Justice System', 'code': 'CRIM201'},
        {'title': 'Forensic Psychology', 'code': 'PSYCH301'},
    ]
    
    courses = []
    for course_data in courses_data:
        course, created = Course.objects.get_or_create(
            instructor=instructor,
            title=course_data['title'],
        )
        if created:
            print(f"   ✅ Created course: {course.title}")
        else:
            print(f"   ℹ️  Course already exists: {course.title}")
        courses.append(course)
    
    # Create students with class codes
    print("\n3. Creating Students with Class Codes...")
    students_data = [
        # CRIM101-A students
        {'username': 'student1', 'email': 'student1@test.com', 'first_name': 'Alice', 'last_name': 'Anderson', 'class_code': 'CRIM101-A', 'course': 'Criminology'},
        {'username': 'student2', 'email': 'student2@test.com', 'first_name': 'Bob', 'last_name': 'Brown', 'class_code': 'CRIM101-A', 'course': 'Criminology'},
        {'username': 'student3', 'email': 'student3@test.com', 'first_name': 'Charlie', 'last_name': 'Chen', 'class_code': 'CRIM101-A', 'course': 'Criminology'},
        
        # CRIM101-B students
        {'username': 'student4', 'email': 'student4@test.com', 'first_name': 'Diana', 'last_name': 'Davis', 'class_code': 'CRIM101-B', 'course': 'Criminology'},
        {'username': 'student5', 'email': 'student5@test.com', 'first_name': 'Edward', 'last_name': 'Evans', 'class_code': 'CRIM101-B', 'course': 'Criminology'},
        
        # CRIM201-A students
        {'username': 'student6', 'email': 'student6@test.com', 'first_name': 'Fiona', 'last_name': 'Foster', 'class_code': 'CRIM201-A', 'course': 'Criminal Justice'},
        {'username': 'student7', 'email': 'student7@test.com', 'first_name': 'George', 'last_name': 'Garcia', 'class_code': 'CRIM201-A', 'course': 'Criminal Justice'},
        
        # PSYCH301-A students
        {'username': 'student8', 'email': 'student8@test.com', 'first_name': 'Hannah', 'last_name': 'Harris', 'class_code': 'PSYCH301-A', 'course': 'Psychology'},
        {'username': 'student9', 'email': 'student9@test.com', 'first_name': 'Ian', 'last_name': 'Ivanov', 'class_code': 'PSYCH301-A', 'course': 'Psychology'},
        {'username': 'student10', 'email': 'student10@test.com', 'first_name': 'Julia', 'last_name': 'Johnson', 'class_code': 'PSYCH301-A', 'course': 'Psychology'},
    ]
    
    students = []
    for student_data in students_data:
        student, created = User.objects.get_or_create(
            username=student_data['username'],
            defaults={
                'email': student_data['email'],
                'role': 'student',
                'first_name': student_data['first_name'],
                'last_name': student_data['last_name'],
                'class_code': student_data['class_code'],
                'course': student_data['course'],
                'is_approved': True
            }
        )
        if created:
            student.set_password('password123')
            student.save()
            print(f"   ✅ Created student: {student.username} ({student.class_code})")
        else:
            # Update class code if student exists
            if not student.class_code:
                student.class_code = student_data['class_code']
                student.course = student_data['course']
                student.save()
                print(f"   ℹ️  Updated student: {student.username} with class code {student.class_code}")
            else:
                print(f"   ℹ️  Student already exists: {student.username} ({student.class_code})")
        students.append(student)
    
    # Create enrollments
    print("\n4. Creating Enrollments...")
    enrollment_mapping = {
        courses[0]: students[0:5],  # CRIM101 - students 1-5
        courses[1]: students[5:7],  # CRIM201 - students 6-7
        courses[2]: students[7:10], # PSYCH301 - students 8-10
    }
    
    for course, course_students in enrollment_mapping.items():
        for student in course_students:
            enrollment, created = Enrollment.objects.get_or_create(
                student=student,
                course=course,
                defaults={
                    'status': Enrollment.Status.APPROVED,
                    'approved_at': timezone.now(),
                    'approved_by': instructor
                }
            )
            if created:
                print(f"   ✅ Enrolled {student.username} in {course.title}")
            else:
                # Update to approved if pending
                if enrollment.status != Enrollment.Status.APPROVED:
                    enrollment.status = Enrollment.Status.APPROVED
                    enrollment.approved_at = timezone.now()
                    enrollment.approved_by = instructor
                    enrollment.save()
                    print(f"   ℹ️  Approved enrollment: {student.username} in {course.title}")
                else:
                    print(f"   ℹ️  Enrollment already exists: {student.username} in {course.title}")
    
    # Summary
    print("\n" + "=" * 80)
    print("TEST DATA POPULATION COMPLETE")
    print("=" * 80)
    print(f"\n✅ Instructor: {instructor.username} (password: password123)")
    print(f"✅ Courses: {len(courses)}")
    print(f"✅ Students: {len(students)}")
    print(f"✅ Unique class codes: {len(set(s.class_code for s in students))}")
    print(f"✅ Enrollments: {Enrollment.objects.filter(course__instructor=instructor).count()}")
    
    print("\n📝 You can now:")
    print("   1. Log in as 'test_instructor' with password 'password123'")
    print("   2. Navigate to Exams → Generate Tokens")
    print("   3. Test all three generation methods:")
    print("      - By Course (should show 3 courses)")
    print("      - By Class Code (should show 5 class codes)")
    print("      - Manual Selection (should show 10 students)")

if __name__ == '__main__':
    populate_test_data()

