from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from testbank.models import Topic, BloomLevel, Question
from testspecs.models import TestTemplate, SpecificationCell
import random

User = get_user_model()

class Command(BaseCommand):
    help = 'Sync all templates with questions - create missing questions for all instructors'

    def handle(self, *args, **options):
        self.stdout.write('Syncing all templates with questions...')
        
        # Get all instructors
        instructors = User.objects.filter(role='instructor')
        
        for instructor in instructors:
            self.stdout.write(f'\n=== Processing {instructor.username} ===')
            
            templates = TestTemplate.objects.filter(created_by=instructor)
            if not templates.exists():
                self.stdout.write(f'  No templates found for {instructor.username}')
                continue
            
            for template in templates:
                self.stdout.write(f'  Processing template: {template.name}')
                
                spec_cells = template.specification_cells.all()
                if not spec_cells.exists():
                    self.stdout.write(f'    No specification cells found')
                    continue
                
                for cell in spec_cells:
                    # Check if questions exist for this cell
                    existing_questions = Question.objects.filter(
                        topic=cell.topic,
                        bloom_level=cell.bloom_level,
                        created_by=instructor
                    )
                    
                    needed = cell.question_count
                    available = existing_questions.count()
                    
                    if available < needed:
                        missing = needed - available
                        self.stdout.write(f'    Creating {missing} questions for {cell.topic.name} ({cell.bloom_level.name})')
                        
                        # Create missing questions
                        for i in range(missing):
                            question_text = self.generate_question_text(cell.topic, cell.bloom_level, i + available + 1)
                            
                            Question.objects.create(
                                text=question_text,
                                question_type=random.choice(['mcq', 'sa', 'la']),
                                topic=cell.topic,
                                bloom_level=cell.bloom_level,
                                difficulty=random.randint(1, 5),
                                points=cell.points_per_question,
                                tags=f'{cell.topic.name.lower()},{cell.bloom_level.name.lower()}',
                                created_by=instructor
                            )
                    else:
                        self.stdout.write(f'    ✓ {cell.topic.name} ({cell.bloom_level.name}): {available}/{needed}')
        
        self.stdout.write(self.style.SUCCESS('\nSuccessfully synced all templates with questions!'))

    def generate_question_text(self, topic, bloom_level, question_num):
        """Generate a sample question text based on topic and bloom level"""
        
        bloom_verbs = {
            'Remember': ['Define', 'List', 'Identify', 'Name', 'State'],
            'Understand': ['Explain', 'Describe', 'Summarize', 'Interpret', 'Compare'],
            'Apply': ['Apply', 'Demonstrate', 'Use', 'Implement', 'Solve'],
            'Analyze': ['Analyze', 'Examine', 'Compare', 'Contrast', 'Investigate'],
            'Evaluate': ['Evaluate', 'Assess', 'Judge', 'Critique', 'Justify'],
            'Create': ['Create', 'Design', 'Develop', 'Construct', 'Formulate']
        }
        
        verb = random.choice(bloom_verbs.get(bloom_level.name, ['Discuss']))
        
        return f"{verb} the key concepts related to {topic.name}. (Question {question_num})"
