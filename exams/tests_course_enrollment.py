"""
Tests for course enrollment functionality
"""
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta
from accounts.models import User
from testbank.models import Topic, BloomLevel
from testspecs.models import TestTemplate
from .models import Course, Enrollment, Exam, ExamToken
from .enrollment_helpers import generate_class_code, validate_class_code, check_enrollment_for_exam


class CourseModelTest(TestCase):
    """Test Course model methods"""
    
    def setUp(self):
        self.instructor = User.objects.create_user(
            username='instructor1',
            email='instructor@test.com',
            password='testpass123',
            role='instructor'
        )
        self.course = Course.objects.create(
            instructor=self.instructor,
            title='Test Course'
        )
    
    def test_generate_class_code_no_expiry(self):
        """Test generating a class code without expiry"""
        code = self.course.generate_class_code(ttl_minutes=0)
        self.assertEqual(len(code), 8)
        self.assertTrue(code.isupper())
        self.assertIsNone(self.course.class_code_expires)
    
    def test_generate_class_code_with_expiry(self):
        """Test generating a class code with TTL"""
        code = self.course.generate_class_code(ttl_minutes=60)
        self.assertEqual(len(code), 8)
        self.assertIsNotNone(self.course.class_code_expires)
        # Check expiry is approximately 60 minutes from now
        time_diff = (self.course.class_code_expires - timezone.now()).total_seconds()
        self.assertAlmostEqual(time_diff, 3600, delta=10)
    
    def test_unique_class_codes(self):
        """Test that generated class codes are unique"""
        course2 = Course.objects.create(
            instructor=self.instructor,
            title='Test Course 2'
        )
        code1 = self.course.generate_class_code()
        code2 = course2.generate_class_code()
        self.assertNotEqual(code1, code2)


class EnrollmentModelTest(TestCase):
    """Test Enrollment model"""
    
    def setUp(self):
        self.instructor = User.objects.create_user(
            username='instructor1',
            email='instructor@test.com',
            password='testpass123',
            role='instructor'
        )
        self.student = User.objects.create_user(
            username='student1',
            email='student@test.com',
            password='testpass123',
            role='student'
        )
        self.course = Course.objects.create(
            instructor=self.instructor,
            title='Test Course'
        )
    
    def test_create_enrollment(self):
        """Test creating an enrollment"""
        enrollment = Enrollment.objects.create(
            student=self.student,
            course=self.course,
            status=Enrollment.Status.PENDING
        )
        self.assertEqual(enrollment.status, Enrollment.Status.PENDING)
        self.assertIsNotNone(enrollment.requested_at)
        self.assertIsNone(enrollment.approved_at)
    
    def test_unique_enrollment(self):
        """Test that student can only enroll once per course"""
        Enrollment.objects.create(
            student=self.student,
            course=self.course
        )
        with self.assertRaises(Exception):
            Enrollment.objects.create(
                student=self.student,
                course=self.course
            )


class EnrollmentHelpersTest(TestCase):
    """Test enrollment helper functions"""
    
    def setUp(self):
        self.instructor = User.objects.create_user(
            username='instructor1',
            email='instructor@test.com',
            password='testpass123',
            role='instructor'
        )
        self.student = User.objects.create_user(
            username='student1',
            email='student@test.com',
            password='testpass123',
            role='student'
        )
        self.course = Course.objects.create(
            instructor=self.instructor,
            title='Test Course'
        )
    
    def test_generate_class_code_helper(self):
        """Test class code generation helper"""
        code = generate_class_code()
        self.assertEqual(len(code), 8)
        self.assertTrue(code.isupper())
        self.assertTrue(code.isalnum())
    
    def test_validate_class_code_valid(self):
        """Test validating a valid class code"""
        self.course.generate_class_code()
        course, error = validate_class_code(self.course.class_code)
        self.assertIsNone(error)
        self.assertEqual(course, self.course)
    
    def test_validate_class_code_invalid(self):
        """Test validating an invalid class code"""
        course, error = validate_class_code('INVALID1')
        self.assertIsNone(course)
        self.assertEqual(error, "Invalid class code")
    
    def test_validate_class_code_expired(self):
        """Test validating an expired class code"""
        self.course.class_code = 'TESTCODE'
        self.course.class_code_expires = timezone.now() - timedelta(hours=1)
        self.course.save()
        
        course, error = validate_class_code('TESTCODE')
        self.assertIsNone(course)
        self.assertEqual(error, "This class code has expired")
    
    def test_check_enrollment_approved(self):
        """Test checking enrollment for approved student"""
        # Create exam with course
        topic = Topic.objects.create(name='Test Topic', created_by=self.instructor)
        bloom = BloomLevel.objects.create(name='Remember', level=1, created_by=self.instructor)
        template = TestTemplate.objects.create(
            name='Test Template',
            created_by=self.instructor
        )
        exam = Exam.objects.create(
            title='Test Exam',
            template=template,
            created_by=self.instructor,
            course=self.course
        )
        
        # Create approved enrollment
        Enrollment.objects.create(
            student=self.student,
            course=self.course,
            status=Enrollment.Status.APPROVED
        )
        
        is_approved, error = check_enrollment_for_exam(self.student, exam)
        self.assertTrue(is_approved)
        self.assertIsNone(error)
    
    def test_check_enrollment_pending(self):
        """Test checking enrollment for pending student"""
        topic = Topic.objects.create(name='Test Topic', created_by=self.instructor)
        bloom = BloomLevel.objects.create(name='Remember', level=1, created_by=self.instructor)
        template = TestTemplate.objects.create(
            name='Test Template',
            created_by=self.instructor
        )
        exam = Exam.objects.create(
            title='Test Exam',
            template=template,
            created_by=self.instructor,
            course=self.course
        )
        
        Enrollment.objects.create(
            student=self.student,
            course=self.course,
            status=Enrollment.Status.PENDING
        )
        
        is_approved, error = check_enrollment_for_exam(self.student, exam)
        self.assertFalse(is_approved)
        self.assertEqual(error, "Your enrollment is pending instructor approval")
    
    def test_check_enrollment_not_enrolled(self):
        """Test checking enrollment for non-enrolled student"""
        topic = Topic.objects.create(name='Test Topic', created_by=self.instructor)
        bloom = BloomLevel.objects.create(name='Remember', level=1, created_by=self.instructor)
        template = TestTemplate.objects.create(
            name='Test Template',
            created_by=self.instructor
        )
        exam = Exam.objects.create(
            title='Test Exam',
            template=template,
            created_by=self.instructor,
            course=self.course
        )
        
        is_approved, error = check_enrollment_for_exam(self.student, exam)
        self.assertFalse(is_approved)
        self.assertEqual(error, "You must be enrolled in this course to access this exam")


class InstructorCourseViewsTest(TestCase):
    """Test instructor course management views"""
    
    def setUp(self):
        self.client = Client()
        self.instructor = User.objects.create_user(
            username='instructor1',
            email='instructor@test.com',
            password='testpass123',
            role='instructor'
        )
        self.student = User.objects.create_user(
            username='student1',
            email='student@test.com',
            password='testpass123',
            role='student'
        )
        self.client.login(username='instructor1', password='testpass123')
    
    def test_instructor_courses_view(self):
        """Test instructor courses list view"""
        response = self.client.get(reverse('exams:instructor_courses'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'exams/instructor_courses.html')
    
    def test_create_course(self):
        """Test creating a course"""
        response = self.client.post(reverse('exams:create_course'), {
            'title': 'New Course'
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Course.objects.filter(title='New Course').exists())
    
    def test_generate_class_code(self):
        """Test generating a class code"""
        course = Course.objects.create(
            instructor=self.instructor,
            title='Test Course'
        )
        response = self.client.post(
            reverse('exams:generate_class_code', args=[course.id]),
            {'ttl_minutes': 0}
        )
        self.assertEqual(response.status_code, 302)
        course.refresh_from_db()
        self.assertIsNotNone(course.class_code)
    
    def test_approve_enrollment(self):
        """Test approving an enrollment"""
        course = Course.objects.create(
            instructor=self.instructor,
            title='Test Course'
        )
        enrollment = Enrollment.objects.create(
            student=self.student,
            course=course,
            status=Enrollment.Status.PENDING
        )
        
        response = self.client.post(
            reverse('exams:approve_enrollment', args=[enrollment.id])
        )
        self.assertEqual(response.status_code, 302)
        enrollment.refresh_from_db()
        self.assertEqual(enrollment.status, Enrollment.Status.APPROVED)
        self.assertIsNotNone(enrollment.approved_at)
        self.assertEqual(enrollment.approved_by, self.instructor)
    
    def test_reject_enrollment(self):
        """Test rejecting an enrollment"""
        course = Course.objects.create(
            instructor=self.instructor,
            title='Test Course'
        )
        enrollment = Enrollment.objects.create(
            student=self.student,
            course=course,
            status=Enrollment.Status.PENDING
        )
        
        response = self.client.post(
            reverse('exams:reject_enrollment', args=[enrollment.id])
        )
        self.assertEqual(response.status_code, 302)
        enrollment.refresh_from_db()
        self.assertEqual(enrollment.status, Enrollment.Status.REJECTED)


class StudentEnrollmentViewsTest(TestCase):
    """Test student enrollment views"""
    
    def setUp(self):
        self.client = Client()
        self.instructor = User.objects.create_user(
            username='instructor1',
            email='instructor@test.com',
            password='testpass123',
            role='instructor'
        )
        self.student = User.objects.create_user(
            username='student1',
            email='student@test.com',
            password='testpass123',
            role='student'
        )
        self.course = Course.objects.create(
            instructor=self.instructor,
            title='Test Course'
        )
        self.course.generate_class_code()
        self.client.login(username='student1', password='testpass123')
    
    def test_join_course_view(self):
        """Test join course view"""
        response = self.client.get(reverse('exams:join_course'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'exams/join_course.html')
    
    def test_join_course_with_valid_code(self):
        """Test joining a course with valid code"""
        response = self.client.post(reverse('exams:join_course'), {
            'class_code': self.course.class_code
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Enrollment.objects.filter(
                student=self.student,
                course=self.course
            ).exists()
        )
    
    def test_join_course_with_invalid_code(self):
        """Test joining a course with invalid code"""
        response = self.client.post(reverse('exams:join_course'), {
            'class_code': 'INVALID1'
        })
        self.assertEqual(response.status_code, 302)
        self.assertFalse(
            Enrollment.objects.filter(
                student=self.student,
                course=self.course
            ).exists()
        )
    
    def test_student_enrollments_view(self):
        """Test student enrollments view"""
        response = self.client.get(reverse('exams:student_enrollments'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'exams/student_enrollments.html')


class IntegrationTest(TestCase):
    """Integration test for complete enrollment flow"""
    
    def setUp(self):
        self.client = Client()
        self.instructor = User.objects.create_user(
            username='instructor1',
            email='instructor@test.com',
            password='testpass123',
            role='instructor'
        )
        self.student = User.objects.create_user(
            username='student1',
            email='student@test.com',
            password='testpass123',
            role='student'
        )
    
    def test_complete_enrollment_flow(self):
        """Test complete flow: create course -> generate code -> student joins -> approve -> access exam"""
        # Instructor creates course
        self.client.login(username='instructor1', password='testpass123')
        self.client.post(reverse('exams:create_course'), {
            'title': 'Integration Test Course'
        })
        course = Course.objects.get(title='Integration Test Course')
        
        # Instructor generates class code
        self.client.post(
            reverse('exams:generate_class_code', args=[course.id]),
            {'ttl_minutes': 0}
        )
        course.refresh_from_db()
        class_code = course.class_code
        
        # Student joins course
        self.client.logout()
        self.client.login(username='student1', password='testpass123')
        self.client.post(reverse('exams:join_course'), {
            'class_code': class_code
        })
        
        # Verify enrollment is pending
        enrollment = Enrollment.objects.get(student=self.student, course=course)
        self.assertEqual(enrollment.status, Enrollment.Status.PENDING)
        
        # Instructor approves enrollment
        self.client.logout()
        self.client.login(username='instructor1', password='testpass123')
        self.client.post(
            reverse('exams:approve_enrollment', args=[enrollment.id])
        )
        
        # Verify enrollment is approved
        enrollment.refresh_from_db()
        self.assertEqual(enrollment.status, Enrollment.Status.APPROVED)
        
        # Create exam with course
        topic = Topic.objects.create(name='Test Topic', created_by=self.instructor)
        bloom = BloomLevel.objects.create(name='Remember', level=1, created_by=self.instructor)
        template = TestTemplate.objects.create(
            name='Test Template',
            created_by=self.instructor
        )
        exam = Exam.objects.create(
            title='Test Exam',
            template=template,
            created_by=self.instructor,
            course=course
        )
        
        # Create exam token for student
        token = ExamToken.objects.create(
            exam=exam,
            student=self.student,
            token='test-token-123',
            expires_at=timezone.now() + timedelta(hours=24)
        )
        
        # Student should be able to access exam
        self.client.logout()
        self.client.login(username='student1', password='testpass123')
        response = self.client.get(reverse('exams:access_exam', args=[token.token]))
        self.assertEqual(response.status_code, 200)
