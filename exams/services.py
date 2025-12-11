import random
from django.db import transaction
from .models import Exam, ExamAttempt, AttemptItem, ExamQuestion
from testbank.models import Question
from testspecs.models import TestTemplate, SpecificationCell

class ExamGenerationService:
    @staticmethod
    def generate_exam_from_template(template_id, title, description="", created_by=None):
        """
        Generate an exam from a template specification.
        Selects a fixed set of questions that all students will use.
        """
        template = TestTemplate.objects.get(id=template_id)
        
        # Create the exam
        exam = Exam.objects.create(
            title=title,
            description=description,
            template=template,
            created_by=created_by
        )
        
        # Select and assign questions to the exam (same for all students)
        selected_questions = ExamGenerationService.select_questions_for_exam(
            template_id, 
            created_by=created_by
        )
        
        # Create ExamQuestion records to link questions to exam
        for order, question in enumerate(selected_questions, 1):
            ExamQuestion.objects.create(
                exam=exam,
                question=question,
                order=order
            )
        
        return exam
    
    @staticmethod
    def validate_template(template_id):
        """
        Validate that a template can be used to generate an exam
        """
        template = TestTemplate.objects.get(id=template_id)
        spec_cells = template.specification_cells.all()
        
        validation_results = []
        is_valid = True
        
        for cell in spec_cells:
            # Count available questions for this cell
            question_count = cell.topic.questions.filter(bloom_level=cell.bloom_level).count()
            
            if question_count < cell.question_count:
                is_valid = False
                validation_results.append({
                    'topic': cell.topic.name,
                    'bloom_level': cell.bloom_level.name,
                    'required': cell.question_count,
                    'available': question_count,
                    'status': 'insufficient'
                })
            else:
                validation_results.append({
                    'topic': cell.topic.name,
                    'bloom_level': cell.bloom_level.name,
                    'required': cell.question_count,
                    'available': question_count,
                    'status': 'sufficient'
                })
        
        return {
            'valid': is_valid,
            'template': template,
            'validation_results': validation_results
        }
    
    @staticmethod
    def select_questions_for_exam(template_id, created_by=None):
        """
        Select questions for an exam based on template specification.
        Questions are randomized and filtered by instructor if created_by is provided.
        """
        template = TestTemplate.objects.get(id=template_id)
        spec_cells = template.specification_cells.all()
        
        selected_questions = []
        
        for cell in spec_cells:
            # Get questions matching the topic and bloom level, filtered by creator if specified
            query = Question.objects.filter(
                topic=cell.topic,
                bloom_level=cell.bloom_level
            )
            
            if created_by:
                query = query.filter(created_by=created_by)
            
            questions = list(query)
            
            # Randomly select the required number of questions
            if len(questions) >= cell.question_count:
                selected = random.sample(questions, cell.question_count)
                selected_questions.extend(selected)
            else:
                # If not enough questions, select all available
                selected_questions.extend(questions)
        
        # Randomize the order of questions
        random.shuffle(selected_questions)
        
        return selected_questions

class ExamAttemptService:
    @staticmethod
    def start_exam_attempt(exam_id, student):
        """
        Start a new exam attempt for a student.
        Gets the fixed questions assigned to the exam and randomizes their order for this attempt.
        """
        exam = Exam.objects.get(id=exam_id)
        
        # Create the exam attempt
        attempt = ExamAttempt.objects.create(
            exam=exam,
            student=student
        )
        
        # Get the questions pre-assigned to this exam
        exam_questions = ExamQuestion.objects.filter(exam=exam).select_related('question').order_by('order')
        questions = [eq.question for eq in exam_questions]
        
        # Randomize the order of questions for this student's attempt
        randomized_questions = questions.copy()
        random.shuffle(randomized_questions)
        
        # Create attempt items for each question in randomized order
        for question in randomized_questions:
            AttemptItem.objects.create(
                attempt=attempt,
                question=question
            )
        
        return attempt
    
    @staticmethod
    def submit_exam_attempt(attempt_id):
        """
        Submit an exam attempt and calculate score
        """
        attempt = ExamAttempt.objects.get(id=attempt_id)
        
        # Calculate score
        total_points = 0
        earned_points = 0
        
        for item in attempt.items.all():
            total_points += float(item.question.points)
            if item.is_correct:
                earned_points += float(item.points_awarded or item.question.points)
        
        # Update attempt with score
        attempt.score = earned_points
        attempt.is_submitted = True
        attempt.save()
        
        return attempt