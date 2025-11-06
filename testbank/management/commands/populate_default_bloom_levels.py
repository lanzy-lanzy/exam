from django.core.management.base import BaseCommand
from testbank.models import BloomLevel

class Command(BaseCommand):
    help = 'Populate default Bloom\'s Taxonomy levels'

    def handle(self, *args, **options):
        self.stdout.write('Creating default Bloom\'s Taxonomy levels...')
        
        bloom_levels = [
            {
                'name': 'Remember',
                'description': 'Recall facts, basic concepts, and answers. Keywords: define, list, recall, recognize, state, identify, name, describe, retrieve.'
            },
            {
                'name': 'Understand',
                'description': 'Explain ideas or concepts. Keywords: explain, describe, paraphrase, summarize, interpret, compare, contrast, exemplify, classify.'
            },
            {
                'name': 'Apply',
                'description': 'Use information in new situations. Keywords: apply, demonstrate, solve, use, implement, execute, carry out, employ.'
            },
            {
                'name': 'Analyze',
                'description': 'Draw connections among ideas. Keywords: analyze, examine, compare, contrast, investigate, categorize, differentiate, organize.'
            },
            {
                'name': 'Evaluate',
                'description': 'Justify a stand or decision. Keywords: evaluate, assess, judge, critique, justify, argue, defend, support, appraise.'
            },
            {
                'name': 'Create',
                'description': 'Produce new or original work. Keywords: create, design, develop, produce, construct, formulate, generate, compose, plan.'
            }
        ]
        
        created_count = 0
        for level_data in bloom_levels:
            bloom_level, created = BloomLevel.objects.get_or_create(
                name=level_data['name'],
                defaults={'description': level_data['description']}
            )
            
            if created:
                created_count += 1
                self.stdout.write(f'  ✓ Created: {bloom_level.name}')
            else:
                self.stdout.write(f'  - Already exists: {bloom_level.name}')
        
        if created_count > 0:
            self.stdout.write(
                self.style.SUCCESS(
                    f'\nSuccessfully created {created_count} new Bloom levels!'
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    '\nAll default Bloom levels already exist.'
                )
            )
