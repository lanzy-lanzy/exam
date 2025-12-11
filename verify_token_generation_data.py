#!/usr/bin/env python
"""
Verify that the database has the necessary data for token generation
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
django.setup()

from accounts.models import User
from exams.models import Course, Enrollment

def verify_data():
    print("=" * 80)
    print("VERIFYING TOKEN GENERATION DATA")
    print("=" * 80)
    
    # Check instructors
    print("\n1. INSTRUCTORS:")
    instructors = User.objects.filter(role='instructor')
    print(f"   Total instructors: {instructors.count()}")
    for instructor in instructors:
        print(f"   - {instructor.username} ({instructor.email})")
    
    # Check courses
    print("\n2. COURSES:")
    courses = Course.objects.all()
    print(f"   Total courses: {courses.count()}")
    for course in courses:
        print(f"   - {course.title} (Instructor: {course.instructor.username})")
        
        # Check enrollments for this course
        enrollments = Enrollment.objects.filter(course=course)
        approved = enrollments.filter(status=Enrollment.Status.APPROVED).count()
        pending = enrollments.filter(status=Enrollment.Status.PENDING).count()
        rejected = enrollments.filter(status=Enrollment.Status.REJECTED).count()
        print(f"     Enrollments: {enrollments.count()} total ({approved} approved, {pending} pending, {rejected} rejected)")
    
    # Check students with class codes
    print("\n3. STUDENTS WITH CLASS CODES:")
    students_with_class_codes = User.objects.filter(
        role='student',
        is_approved=True,
        class_code__isnull=False
    ).exclude(class_code='')
    
    print(f"   Total approved students with class codes: {students_with_class_codes.count()}")
    
    # Get unique class codes
    class_codes = students_with_class_codes.values_list('class_code', flat=True).distinct().order_by('class_code')
    print(f"   Unique class codes: {list(class_codes)}")
    
    # Show breakdown by class code
    for code in class_codes:
        count = students_with_class_codes.filter(class_code=code).count()
        print(f"   - {code}: {count} students")
    
    # Check all students
    print("\n4. ALL STUDENTS:")
    all_students = User.objects.filter(role='student', is_approved=True)
    print(f"   Total approved students: {all_students.count()}")
    
    students_without_class_code = all_students.filter(
        Q(class_code__isnull=True) | Q(class_code='')
    )
    print(f"   Students without class code: {students_without_class_code.count()}")
    
    # Sample students
    print("\n5. SAMPLE STUDENTS (first 10):")
    for student in all_students[:10]:
        course_info = f"Course: {student.course}" if student.course else "No course"
        class_code_info = f"Class: {student.class_code}" if student.class_code else "No class code"
        print(f"   - {student.username} ({student.email}) | {course_info} | {class_code_info}")
    
    # Check for specific instructor's data
    print("\n6. INSTRUCTOR-SPECIFIC DATA:")
    for instructor in instructors:
        print(f"\n   Instructor: {instructor.username}")
        
        # Courses taught
        instructor_courses = Course.objects.filter(instructor=instructor)
        print(f"   - Courses taught: {instructor_courses.count()}")
        for course in instructor_courses:
            print(f"     * {course.title}")
        
        # Approved enrollments
        approved_enrollments = Enrollment.objects.filter(
            course__instructor=instructor,
            status=Enrollment.Status.APPROVED
        )
        print(f"   - Approved enrollments: {approved_enrollments.count()}")
    
    print("\n" + "=" * 80)
    print("VERIFICATION COMPLETE")
    print("=" * 80)
    
    # Recommendations
    print("\nRECOMMENDATIONS:")
    if courses.count() == 0:
        print("⚠️  No courses found. Create courses using the instructor interface.")
    if students_with_class_codes.count() == 0:
        print("⚠️  No students with class codes. Assign class codes to students.")
    if all_students.count() == 0:
        print("⚠️  No approved students found. Create and approve student accounts.")
    
    if courses.count() > 0 and students_with_class_codes.count() > 0:
        print("✅ Data looks good! Token generation should work properly.")

if __name__ == '__main__':
    from django.db.models import Q
    verify_data()

