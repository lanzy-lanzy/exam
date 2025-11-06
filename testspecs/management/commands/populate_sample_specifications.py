from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from testbank.models import Topic, BloomLevel
from testspecs.models import TestTemplate, SpecificationCell
from testbank.models import Question

class Command(BaseCommand):
    help = 'Create sample exam templates with specification cells for various subjects'

    def add_arguments(self, parser):
        parser.add_argument(
            '--subject',
            type=str,
            help='Subject to create templates for (default: all)',
            default='all'
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing templates before creating new ones',
        )

    def handle(self, *args, **options):
        User = get_user_model()
        
        if options['clear']:
            self.stdout.write('Clearing existing templates...')
            TestTemplate.objects.all().delete()
            self.stdout.write(self.style.SUCCESS('Cleared existing templates'))
        
        # Get available topics and bloom levels
        topics = list(Topic.objects.all())
        bloom_levels = list(BloomLevel.objects.all())
        
        if not topics:
            self.stdout.write(
                self.style.ERROR('No topics found. Please populate topics first.')
            )
            return
            
        if not bloom_levels:
            self.stdout.write(
                self.style.ERROR('No bloom levels found. Please populate bloom levels first.')
            )
            return
        
        # Try to get an existing instructor, prefer prof_smith
        try:
            instructor = User.objects.get(username='prof_smith')
            self.stdout.write(f'Using existing instructor: {instructor.username}')
        except User.DoesNotExist:
            # If prof_smith doesn't exist, try to get any instructor
            instructors = User.objects.filter(role='instructor')
            if instructors.exists():
                instructor = instructors.first()
                self.stdout.write(f'Using existing instructor: {instructor.username}')
            else:
                # Create a default instructor if none exist
                instructor, created = User.objects.get_or_create(
                    username='template_admin',
                    defaults={
                        'email': 'admin@example.com',
                        'first_name': 'Template',
                        'last_name': 'Admin',
                        'is_staff': True,
                        'role': 'instructor'
                    }
                )
                
                if created:
                    instructor.set_password('admin123')
                    instructor.save()
                    self.stdout.write(f'Created default instructor: {instructor.username}')
        
        subject = options['subject'].lower()
        
        if subject == 'all' or subject == 'computer_science':
            self.create_computer_science_templates(instructor, topics, bloom_levels)
        
        if subject == 'all' or subject == 'mathematics':
            self.create_mathematics_templates(instructor, topics, bloom_levels)
            
        if subject == 'all' or subject == 'general':
            self.create_general_templates(instructor, topics, bloom_levels)
        
        self.validate_all_templates()
        
    def create_computer_science_templates(self, instructor, topics, bloom_levels):
        """Create Computer Science exam templates"""
        self.stdout.write('\nCreating Computer Science templates...')
        
        # Filter relevant topics for CS
        cs_topics = [t for t in topics if any(keyword in t.name.lower() for keyword in 
                    ['computer', 'programming', 'algorithm', 'data structure', 'software', 'database'])]
        
        if not cs_topics:
            # Use first few topics as fallback
            cs_topics = topics[:4]
            
        remember = self.get_bloom_level(bloom_levels, 'Remember')
        understand = self.get_bloom_level(bloom_levels, 'Understand')
        apply = self.get_bloom_level(bloom_levels, 'Apply')
        analyze = self.get_bloom_level(bloom_levels, 'Analyze')
        
        # Computer Science Midterm Template
        midterm_template, created = TestTemplate.objects.get_or_create(
            name='Computer Science Midterm Assessment',
            defaults={
                'description': 'Comprehensive midterm covering programming fundamentals, data structures, and algorithms',
                'created_by': instructor
            }
        )
        
        if created:
            self.stdout.write(f'Created template: {midterm_template.name}')
            
            # Create specification cells for first 3 CS topics
            for i, topic in enumerate(cs_topics[:3]):
                cells = [
                    {'topic': topic, 'bloom_level': remember, 'question_count': 2, 'points_per_question': 1.00},
                    {'topic': topic, 'bloom_level': understand, 'question_count': 2, 'points_per_question': 2.00},
                ]
                
                # Add apply level for first topic
                if i == 0:
                    cells.append({'topic': topic, 'bloom_level': apply, 'question_count': 1, 'points_per_question': 3.00})
                
                self.create_specification_cells(midterm_template, cells)
        
        # Computer Science Final Template
        final_template, created = TestTemplate.objects.get_or_create(
            name='Computer Science Final Assessment',
            defaults={
                'description': 'Comprehensive final exam covering all CS topics with emphasis on application and analysis',
                'created_by': instructor
            }
        )
        
        if created:
            self.stdout.write(f'Created template: {final_template.name}')
            
            # More comprehensive final exam
            for i, topic in enumerate(cs_topics[:4]):
                cells = [
                    {'topic': topic, 'bloom_level': remember, 'question_count': 1, 'points_per_question': 1.00},
                    {'topic': topic, 'bloom_level': understand, 'question_count': 2, 'points_per_question': 2.00},
                    {'topic': topic, 'bloom_level': apply, 'question_count': 1, 'points_per_question': 3.00},
                ]
                
                # Add analyze level for first two topics
                if i < 2:
                    cells.append({'topic': topic, 'bloom_level': analyze, 'question_count': 1, 'points_per_question': 4.00})
                
                self.create_specification_cells(final_template, cells)
    
    def create_mathematics_templates(self, instructor, topics, bloom_levels):
        """Create Mathematics exam templates"""
        self.stdout.write('\nCreating Mathematics templates...')
        
        # Filter relevant topics for Math
        math_topics = [t for t in topics if any(keyword in t.name.lower() for keyword in 
                      ['math', 'calculus', 'algebra', 'geometry', 'statistics', 'probability'])]
        
        if not math_topics:
            # Use next set of topics as fallback
            math_topics = topics[2:6] if len(topics) > 5 else topics
            
        remember = self.get_bloom_level(bloom_levels, 'Remember')
        understand = self.get_bloom_level(bloom_levels, 'Understand')
        apply = self.get_bloom_level(bloom_levels, 'Apply')
        analyze = self.get_bloom_level(bloom_levels, 'Analyze')
        
        # Mathematics Quiz Template
        quiz_template, created = TestTemplate.objects.get_or_create(
            name='Mathematics Weekly Quiz',
            defaults={
                'description': 'Short weekly quiz focusing on recent topics',
                'created_by': instructor
            }
        )
        
        if created:
            self.stdout.write(f'Created template: {quiz_template.name}')
            
            # Shorter quiz format
            for topic in math_topics[:2]:
                cells = [
                    {'topic': topic, 'bloom_level': remember, 'question_count': 3, 'points_per_question': 1.00},
                    {'topic': topic, 'bloom_level': apply, 'question_count': 2, 'points_per_question': 2.00},
                ]
                self.create_specification_cells(quiz_template, cells)
        
        # Mathematics Comprehensive Template
        comprehensive_template, created = TestTemplate.objects.get_or_create(
            name='Mathematics Comprehensive Exam',
            defaults={
                'description': 'Comprehensive exam covering multiple mathematical concepts with problem-solving focus',
                'created_by': instructor
            }
        )
        
        if created:
            self.stdout.write(f'Created template: {comprehensive_template.name}')
            
            for topic in math_topics[:3]:
                cells = [
                    {'topic': topic, 'bloom_level': remember, 'question_count': 2, 'points_per_question': 1.00},
                    {'topic': topic, 'bloom_level': understand, 'question_count': 2, 'points_per_question': 2.00},
                    {'topic': topic, 'bloom_level': apply, 'question_count': 2, 'points_per_question': 3.00},
                    {'topic': topic, 'bloom_level': analyze, 'question_count': 1, 'points_per_question': 4.00},
                ]
                self.create_specification_cells(comprehensive_template, cells)
    
    def create_general_templates(self, instructor, topics, bloom_levels):
        """Create general purpose exam templates"""
        self.stdout.write('\nCreating General templates...')
        
        remember = self.get_bloom_level(bloom_levels, 'Remember')
        understand = self.get_bloom_level(bloom_levels, 'Understand')
        apply = self.get_bloom_level(bloom_levels, 'Apply')
        
        # Balanced Assessment Template
        balanced_template, created = TestTemplate.objects.get_or_create(
            name='Balanced Assessment Template',
            defaults={
                'description': 'A balanced template suitable for various subjects with equal distribution across bloom levels',
                'created_by': instructor
            }
        )
        
        if created:
            self.stdout.write(f'Created template: {balanced_template.name}')
            
            # Use first 4 topics for balanced coverage
            for topic in topics[:4]:
                cells = [
                    {'topic': topic, 'bloom_level': remember, 'question_count': 2, 'points_per_question': 1.00},
                    {'topic': topic, 'bloom_level': understand, 'question_count': 2, 'points_per_question': 2.00},
                    {'topic': topic, 'bloom_level': apply, 'question_count': 1, 'points_per_question': 3.00},
                ]
                self.create_specification_cells(balanced_template, cells)
        
        # Quick Assessment Template
        quick_template, created = TestTemplate.objects.get_or_create(
            name='Quick Assessment Template',
            defaults={
                'description': 'Short template for quick assessments and pop quizzes',
                'created_by': instructor
            }
        )
        
        if created:
            self.stdout.write(f'Created template: {quick_template.name}')
            
            # Shorter template
            for topic in topics[:2]:
                cells = [
                    {'topic': topic, 'bloom_level': remember, 'question_count': 3, 'points_per_question': 1.00},
                    {'topic': topic, 'bloom_level': understand, 'question_count': 2, 'points_per_question': 1.50},
                ]
                self.create_specification_cells(quick_template, cells)
    
    def create_specification_cells(self, template, cells):
        """Helper method to create specification cells"""
        for cell_data in cells:
            cell, created = SpecificationCell.objects.get_or_create(
                template=template,
                topic=cell_data['topic'],
                bloom_level=cell_data['bloom_level'],
                defaults={
                    'question_count': cell_data['question_count'],
                    'points_per_question': cell_data['points_per_question']
                }
            )
            if created:
                self.stdout.write(
                    f'  Added: {cell_data["topic"].name} - {cell_data["bloom_level"].name} '
                    f'({cell_data["question_count"]} questions @ {cell_data["points_per_question"]} pts each)'
                )
    
    def get_bloom_level(self, bloom_levels, name):
        """Get bloom level by name, with fallback"""
        for level in bloom_levels:
            if level.name.lower() == name.lower():
                return level
        # Fallback to first available
        return bloom_levels[0] if bloom_levels else None
    
    def validate_all_templates(self):
        """Validate all created templates"""
        self.stdout.write('\n' + '='*50)
        self.stdout.write('TEMPLATE VALIDATION REPORT')
        self.stdout.write('='*50)
        
        templates = TestTemplate.objects.all()
        
        for template in templates:
            self.stdout.write(f'\nTemplate: {template.name}')
            self.stdout.write(f'Description: {template.description}')
            self.stdout.write(f'Created by: {template.created_by.username}')
            
            cells = template.specification_cells.all()
            if not cells:
                self.stdout.write(self.style.WARNING('  ⚠️  No specification cells found'))
                continue
            
            total_questions = 0
            total_points = 0
            
            self.stdout.write('\nSpecification Cells:')
            for cell in cells:
                total_questions += cell.question_count
                total_points += cell.total_points
                
                # Count available questions
                available_questions = Question.objects.filter(
                    topic=cell.topic,
                    bloom_level=cell.bloom_level
                ).count()
                
                status = "✅" if available_questions >= cell.question_count else "❌"
                self.stdout.write(
                    f'  {status} {cell.topic.name} ({cell.bloom_level.name}): '
                    f'{cell.question_count} questions × {cell.points_per_question} pts = {cell.total_points} pts '
                    f'[Available: {available_questions}]'
                )
            
            self.stdout.write(f'\nSummary:')
            self.stdout.write(f'  Total Questions: {total_questions}')
            self.stdout.write(f'  Total Points: {total_points}')
            self.stdout.write('-' * 50)
        
        self.stdout.write(
            self.style.SUCCESS(
                f'\n✅ Successfully created {templates.count()} exam templates with specification cells!\n'
                'You can now use these templates to generate exams.'
            )
        )