from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from testbank.models import Topic, BloomLevel
from testspecs.models import TestTemplate, SpecificationCell
from testbank.models import Question

class Command(BaseCommand):
    help = 'Create Criminology exam templates'

    def handle(self, *args, **options):
        User = get_user_model()
        
        # Get the criminology instructor
        try:
            instructor = User.objects.get(username='criminology_prof')
        except User.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(
                    'Criminology instructor not found. Please run "populate_criminology" command first.'
                )
            )
            return
        
        # Get topics
        try:
            classical_criminology = Topic.objects.get(name='Classical Criminology')
            criminal_law = Topic.objects.get(name='Criminal Law')
            criminal_procedure = Topic.objects.get(name='Criminal Procedure')
            crime_prevention = Topic.objects.get(name='Crime Prevention')
            juvenile_justice = Topic.objects.get(name='Juvenile Justice')
            forensic_science = Topic.objects.get(name='Forensic Science')
        except Topic.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(
                    'Criminology topics not found. Please run "populate_criminology" command first.'
                )
            )
            return
        
        # Get Bloom levels
        try:
            remember = BloomLevel.objects.get(name='Remember')
            understand = BloomLevel.objects.get(name='Understand')
            apply = BloomLevel.objects.get(name='Apply')
            analyze = BloomLevel.objects.get(name='Analyze')
        except BloomLevel.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(
                    'Bloom levels not found. Please run "populate_criminology" command first.'
                )
            )
            return
        
        # Create Criminology Midterm Template
        midterm_template, created = TestTemplate.objects.get_or_create(
            name='Criminology Midterm Exam Template',
            defaults={
                'description': 'Template for a comprehensive midterm exam covering classical criminology, criminal law, and criminal procedure',
                'created_by': instructor
            }
        )
        
        if created:
            self.stdout.write(f'Created template: {midterm_template.name}')
            
            # Add specification cells for midterm
            specification_cells = [
                # Classical Criminology
                {'topic': classical_criminology, 'bloom_level': remember, 'question_count': 3, 'points_per_question': 1.00},
                {'topic': classical_criminology, 'bloom_level': understand, 'question_count': 2, 'points_per_question': 2.00},
                
                # Criminal Law
                {'topic': criminal_law, 'bloom_level': remember, 'question_count': 2, 'points_per_question': 1.00},
                {'topic': criminal_law, 'bloom_level': understand, 'question_count': 2, 'points_per_question': 2.00},
                {'topic': criminal_law, 'bloom_level': analyze, 'question_count': 1, 'points_per_question': 3.00},
                
                # Criminal Procedure
                {'topic': criminal_procedure, 'bloom_level': remember, 'question_count': 2, 'points_per_question': 1.00},
                {'topic': criminal_procedure, 'bloom_level': understand, 'question_count': 1, 'points_per_question': 2.00},
            ]
            
            for cell_data in specification_cells:
                SpecificationCell.objects.create(
                    template=midterm_template,
                    **cell_data
                )
                self.stdout.write(f'  Added specification cell: {cell_data["topic"].name} - {cell_data["bloom_level"].name}')
        else:
            self.stdout.write(f'Template already exists: {midterm_template.name}')
        
        # Create Criminology Final Template
        final_template, created = TestTemplate.objects.get_or_create(
            name='Criminology Final Exam Template',
            defaults={
                'description': 'Template for a comprehensive final exam covering all course topics',
                'created_by': instructor
            }
        )
        
        if created:
            self.stdout.write(f'Created template: {final_template.name}')
            
            # Add specification cells for final
            specification_cells = [
                # Classical Criminology
                {'topic': classical_criminology, 'bloom_level': remember, 'question_count': 2, 'points_per_question': 1.00},
                {'topic': classical_criminology, 'bloom_level': understand, 'question_count': 2, 'points_per_question': 2.00},
                {'topic': classical_criminology, 'bloom_level': apply, 'question_count': 1, 'points_per_question': 3.00},
                
                # Criminal Law
                {'topic': criminal_law, 'bloom_level': remember, 'question_count': 2, 'points_per_question': 1.00},
                {'topic': criminal_law, 'bloom_level': understand, 'question_count': 2, 'points_per_question': 2.00},
                {'topic': criminal_law, 'bloom_level': analyze, 'question_count': 1, 'points_per_question': 3.00},
                
                # Criminal Procedure
                {'topic': criminal_procedure, 'bloom_level': remember, 'question_count': 2, 'points_per_question': 1.00},
                {'topic': criminal_procedure, 'bloom_level': understand, 'question_count': 1, 'points_per_question': 2.00},
                {'topic': criminal_procedure, 'bloom_level': apply, 'question_count': 1, 'points_per_question': 3.00},
                
                # Crime Prevention
                {'topic': crime_prevention, 'bloom_level': understand, 'question_count': 1, 'points_per_question': 2.00},
                {'topic': crime_prevention, 'bloom_level': analyze, 'question_count': 1, 'points_per_question': 3.00},
                
                # Juvenile Justice
                {'topic': juvenile_justice, 'bloom_level': remember, 'question_count': 1, 'points_per_question': 1.00},
                {'topic': juvenile_justice, 'bloom_level': understand, 'question_count': 1, 'points_per_question': 2.00},
                
                # Forensic Science
                {'topic': forensic_science, 'bloom_level': remember, 'question_count': 1, 'points_per_question': 1.00},
                {'topic': forensic_science, 'bloom_level': understand, 'question_count': 1, 'points_per_question': 2.00},
            ]
            
            for cell_data in specification_cells:
                SpecificationCell.objects.create(
                    template=final_template,
                    **cell_data
                )
                self.stdout.write(f'  Added specification cell: {cell_data["topic"].name} - {cell_data["bloom_level"].name}')
        else:
            self.stdout.write(f'Template already exists: {final_template.name}')
        
        # Validate templates by checking if we have enough questions
        self.stdout.write('\nValidating templates...')
        
        templates = [midterm_template, final_template]
        for template in templates:
            self.stdout.write(f'\nTemplate: {template.name}')
            total_questions_needed = 0
            
            for cell in template.specification_cells.all():
                total_questions_needed += cell.question_count
                # Count available questions for this cell
                available_questions = Question.objects.filter(
                    topic=cell.topic,
                    bloom_level=cell.bloom_level
                ).count()
                
                status = "✓" if available_questions >= cell.question_count else "✗"
                self.stdout.write(
                    f'  {status} {cell.topic.name} ({cell.bloom_level.name}): '
                    f'Need {cell.question_count}, Available {available_questions}'
                )
            
            self.stdout.write(f'  Total questions needed: {total_questions_needed}')
        
        self.stdout.write(
            self.style.SUCCESS(
                '\nSuccessfully created Criminology exam templates!\n'
                'You can now generate exams using these templates.'
            )
        )