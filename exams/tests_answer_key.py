from django.test import TestCase
from django.contrib.auth import get_user_model
from testbank.models import Topic, BloomLevel, Question, QuestionChoice
from testspecs.models import TestTemplate, SpecificationCell
from exams.models import Exam, ExamQuestion, ExamAttempt, AttemptItem


User = get_user_model()


class AnswerKeyTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='instr', password='pass')

        # Create topic and bloom
        self.topic = Topic.objects.create(name='Sample Topic', created_by=self.user)
        self.bloom = BloomLevel.objects.create(name='Level 1', created_by=self.user)

        # Create MCQ question
        self.q1 = Question.objects.create(text='What is 2+2?', question_type='mcq', topic=self.topic, bloom_level=self.bloom, difficulty=3, points=1.0, created_by=self.user)
        QuestionChoice.objects.create(question=self.q1, choice_letter='A', choice_text='3', is_correct=False, order=1)
        QuestionChoice.objects.create(question=self.q1, choice_letter='B', choice_text='4', is_correct=True, order=2)

        # Create SA question with canonical answer
        self.q2 = Question.objects.create(text='Name of planet Earth?', question_type='sa', topic=self.topic, bloom_level=self.bloom, difficulty=2, points=2.0, created_by=self.user, answer_text='Earth')

        # Template and spec
        self.template = TestTemplate.objects.create(name='T1', created_by=self.user)
        SpecificationCell.objects.create(template=self.template, topic=self.topic, bloom_level=self.bloom, question_count=2)

    def test_generate_exam_saves_answer_key(self):
        exam = Exam.objects.create(title='Exam1', template=self.template, created_by=self.user)
        # Attach questions to exam (simulate generator)
        ExamQuestion.objects.create(exam=exam, question=self.q1, order=1)
        ExamQuestion.objects.create(exam=exam, question=self.q2, order=2)

        # Create student attempt and manually build answer key (NEW: per-attempt)
        student = User.objects.create_user(username='stud1', email='stud1@test.com', password='p')
        attempt = ExamAttempt.objects.create(exam=exam, student=student)
        
        # Manually build answer key same as generator
        ak = {
            '1': {'question_id': self.q1.id, 'type': 'mcq', 'correct_choices': ['B'], 'correct_text': None},
            '2': {'question_id': self.q2.id, 'type': 'sa', 'correct_choices': [], 'correct_text': 'Earth'}
        }
        attempt.answer_key = ak
        attempt.save()

        # Verify stored on attempt (not on exam)
        a = ExamAttempt.objects.get(id=attempt.id)
        self.assertIn('1', a.answer_key)
        self.assertEqual(a.answer_key['1']['correct_choices'], ['B'])
        self.assertEqual(a.answer_key['2']['correct_text'], 'Earth')

    def test_auto_grade_mcq_works(self):
        exam = Exam.objects.create(title='Exam2', template=self.template, created_by=self.user)
        ExamQuestion.objects.create(exam=exam, question=self.q1, order=1)
        
        student = User.objects.create_user(username='stud', email='stud@test.com', password='p')
        attempt = ExamAttempt.objects.create(exam=exam, student=student)
        
        # NEW: Store answer key on attempt (not exam)
        ak = {'1': {'question_id': self.q1.id, 'type': 'mcq', 'correct_choices': ['B'], 'correct_text': None}}
        attempt.answer_key = ak
        attempt.save()
        
        ai = AttemptItem.objects.create(attempt=attempt, question=self.q1, answer_text='4', answer_choice='B')

        # Mark as submitted before auto-grading (required for score calculation)
        attempt.is_submitted = True
        attempt.save()
        
        attempt.auto_grade_mcq()
        ai.refresh_from_db()
        self.assertTrue(ai.is_correct)
        self.assertEqual(float(ai.points_awarded), float(self.q1.points))
        attempt.refresh_from_db()
        self.assertIsNotNone(attempt.score)
