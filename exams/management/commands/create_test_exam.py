from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from exams.models import Exam
from testspecs.models import TestTemplate, SpecificationCell
from testbank.models import Question, Topic, BloomLevel
import random

User = get_user_model()

class Command(BaseCommand):
    help = 'Create a test exam with questions'

    def add_arguments(self, parser):
        parser.add_argument('--create', action='store_true', help='Create a test exam')
        parser.add_argument('--title', type=str, default='Test Exam', help='Title of the exam')
        parser.add_argument('--questions', type=int, default=10, help='Number of questions to generate')

    def handle(self, *args, **options):
        if options['create']:
            self.create_test_exam(options['title'], options['questions'])
        else:
            self.stdout.write(self.style.WARNING('Please specify --create to create a test exam'))

    def create_test_exam(self, title, num_questions):
        self.stdout.write(f'Creating test exam: {title} with {num_questions} questions...')
        
        # Create or get instructor
        instructor, created = User.objects.get_or_create(
            username='exam_creator',
            defaults={
                'email': 'creator@example.com',
                'role': 'instructor'
            }
        )
        if created:
            instructor.set_password('testpass123')
            instructor.save()
            self.stdout.write(self.style.SUCCESS('Created instructor: exam_creator'))
        
        # Create topics
        topics_data = [
            {'name': 'Database Systems', 'description': 'Database design and management'},
            {'name': 'Algorithms', 'description': 'Algorithm design and analysis'},
            {'name': 'Networking', 'description': 'Computer networks and communication'},
            {'name': 'Security', 'description': 'Information security principles'}
        ]
        
        topics = []
        for topic_data in topics_data:
            topic, created = Topic.objects.get_or_create(
                name=topic_data['name'],
                defaults=topic_data
            )
            topics.append(topic)
        
        # Create bloom levels
        bloom_levels_data = [
            {'name': 'Knowledge', 'description': 'Remembering information'},
            {'name': 'Comprehension', 'description': 'Understanding meaning'},
            {'name': 'Application', 'description': 'Applying knowledge'},
            {'name': 'Analysis', 'description': 'Breaking down information'},
            {'name': 'Synthesis', 'description': 'Creating something new'},
            {'name': 'Evaluation', 'description': 'Making judgments'}
        ]
        
        bloom_levels = []
        for bloom_data in bloom_levels_data:
            bloom_level, created = BloomLevel.objects.get_or_create(
                name=bloom_data['name'],
                defaults=bloom_data
            )
            bloom_levels.append(bloom_level)
        
        # Create questions
        question_types = ['mcq', 'tf', 'sa', 'la']
        
        for i in range(num_questions * 2):  # Create more questions than needed
            question_data = {
                'text': f'Test question {i+1}: What is the concept of {random.choice(topics).name} in {random.choice(bloom_levels).name}?',
                'question_type': random.choice(question_types),
                'topic': random.choice(topics),
                'bloom_level': random.choice(bloom_levels),
                'difficulty': random.randint(1, 5),
                'points': random.choice([1.00, 2.00, 3.00, 5.00]),
                'created_by': instructor
            }
            
            question, created = Question.objects.get_or_create(
                text=question_data['text'],
                defaults=question_data
            )
            if created:
                self.stdout.write(f'  Created question: {question.text[:50]}...')
        
        # Create template
        template, created = TestTemplate.objects.get_or_create(
            name=f'{title} Template',
            defaults={
                'description': f'Template for {title}',
                'created_by': instructor
            }
        )
        
        # Create specification cells
        for topic in topics[:2]:  # Use first 2 topics
            for bloom_level in bloom_levels[:3]:  # Use first 3 bloom levels
                spec_cell, created = SpecificationCell.objects.get_or_create(
                    template=template,
                    topic=topic,
                    bloom_level=bloom_level,
                    defaults={
                        'question_count': random.randint(1, 3),
                        'points_per_question': random.choice([1.00, 2.00, 3.00, 5.00])
                    }
                )
        
        self.stdout.write(self.style.SUCCESS(f'Created/updated template: {template.name}'))
        
        # Create exam
        exam, created = Exam.objects.get_or_create(
            title=title,
            defaults={
                'template': template,
                'created_by': instructor,
                'duration_minutes': 60
            }
        )
        
        if created:
            self.stdout.write(self.style.SUCCESS(f'Created exam: {exam.title}'))
        else:
            self.stdout.write(self.style.SUCCESS(f'Found existing exam: {exam.title}'))
        
        # Show exam details
        self.stdout.write('\nExam Details:')
        self.stdout.write(f'  Title: {exam.title}')
        self.stdout.write(f'  Template: {exam.template.name}')
        self.stdout.write(f'  Duration: {exam.duration_minutes} minutes')
        self.stdout.write(f'  Questions in template: {exam.template.specification_cells.count()} cells')
        
        # Count available questions
        total_questions = 0
        for cell in exam.template.specification_cells.all():
            question_count = cell.topic.questions.filter(bloom_level=cell.bloom_level).count()
            total_questions += min(cell.question_count, question_count)
            self.stdout.write(f'    {cell.topic.name} - {cell.bloom_level.name}: {min(cell.question_count, question_count)} questions')
        
        self.stdout.write(f'  Total available questions: {total_questions}')
        self.stdout.write(self.style.SUCCESS('\nTest exam creation completed successfully!'))