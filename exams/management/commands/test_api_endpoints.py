from django.core.management.base import BaseCommand
from django.test import Client
from django.contrib.auth import get_user_model
from testspecs.models import TestTemplate, SpecificationCell
from testbank.models import Topic, BloomLevel
import json

User = get_user_model()

class Command(BaseCommand):
    help = 'Test API endpoints for exam generation, validation, and token management'

    def add_arguments(self, parser):
        parser.add_argument('--test-generation', action='store_true', help='Test exam generation endpoint')
        parser.add_argument('--test-validation', action='store_true', help='Test template validation endpoint')
        parser.add_argument('--test-tokens', action='store_true', help='Test token generation endpoint')

    def handle(self, *args, **options):
        # Create test data if it doesn't exist
        self.create_test_data()
        
        client = Client()
        
        if options['test_generation']:
            self.test_exam_generation(client)
        
        if options['test_validation']:
            self.test_template_validation(client)
            
        if options['test_tokens']:
            self.test_token_generation(client)
            
        if not any([options['test_generation'], options['test_validation'], options['test_tokens']]):
            # Run all tests if no specific test is requested
            self.test_exam_generation(client)
            self.test_template_validation(client)
            self.test_token_generation(client)

    def create_test_data(self):
        # Create test user
        user, created = User.objects.get_or_create(
            username='testuser',
            defaults={
                'email': 'test@example.com',
                'role': 'instructor'
            }
        )
        if created:
            user.set_password('testpass123')
            user.save()
            self.stdout.write(self.style.SUCCESS('Created test user: testuser'))
        
        # Create test topics
        topic, created = Topic.objects.get_or_create(
            name='Database Systems',
            defaults={'description': 'Database design and management'}
        )
        if created:
            self.stdout.write(self.style.SUCCESS('Created test topic: Database Systems'))
        
        # Create test bloom levels
        bloom_level, created = BloomLevel.objects.get_or_create(
            name='Application',
            defaults={'description': 'Applying knowledge to solve problems'}
        )
        if created:
            self.stdout.write(self.style.SUCCESS('Created test bloom level: Application'))
        
        # Create test template
        template, created = TestTemplate.objects.get_or_create(
            name='Test Template',
            defaults={
                'description': 'Template for testing',
                'created_by': user
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS('Created test template: Test Template'))
        
        # Create specification cell
        spec_cell, created = SpecificationCell.objects.get_or_create(
            template=template,
            topic=topic,
            bloom_level=bloom_level,
            defaults={
                'question_count': 2,
                'points_per_question': 5.00
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS('Created test specification cell'))

    def test_exam_generation(self, client):
        self.stdout.write('\nTesting Exam Generation Endpoint...')
        
        # Get test template and user
        template = TestTemplate.objects.first()
        user = User.objects.first()
        
        # Login the user
        client.force_login(user)
        
        # Test data
        data = {
            'template_id': str(template.id),
            'title': 'Generated Test Exam',
            'description': 'This exam was generated via API'
        }
        
        # Make request
        response = client.post(
            '/exams/generate/',
            data=json.dumps(data),
            content_type='application/json'
        )
        
        if response.status_code == 201:
            self.stdout.write(self.style.SUCCESS('✓ Exam generation successful'))
            response_data = response.json()
            self.stdout.write(f"  Created exam: {response_data.get('title')}")
        else:
            self.stdout.write(self.style.ERROR(f"✗ Exam generation failed with status {response.status_code}"))
            self.stdout.write(f"  Response: {response.content}")

    def test_template_validation(self, client):
        self.stdout.write('\nTesting Template Validation Endpoint...')
        
        # Get test template and user
        template = TestTemplate.objects.first()
        user = User.objects.first()
        
        # Login the user
        client.force_login(user)
        
        # Test data
        data = {
            'template_id': str(template.id)
        }
        
        # Make request
        response = client.post(
            '/exams/validate-template/',
            data=json.dumps(data),
            content_type='application/json'
        )
        
        if response.status_code == 200:
            self.stdout.write(self.style.SUCCESS('✓ Template validation successful'))
            response_data = response.json()
            self.stdout.write(f"  Template valid: {response_data.get('valid')}")
        else:
            self.stdout.write(self.style.ERROR(f"✗ Template validation failed with status {response.status_code}"))
            self.stdout.write(f"  Response: {response.content}")

    def test_token_generation(self, client):
        self.stdout.write('\nTesting Token Generation Endpoint...')
        
        # Get test exam and user
        template = TestTemplate.objects.first()
        user = User.objects.first()
        
        # Login the user
        client.force_login(user)
        
        # Create a test exam first
        from exams.models import Exam
        exam, created = Exam.objects.get_or_create(
            title='Token Test Exam',
            template=template,
            created_by=user
        )
        
        # Test data
        data = {
            'exam_id': str(exam.id),
            'students': [
                {
                    'id': str(user.id),
                    'email': user.email,
                    'name': user.username
                }
            ],
            'expires_in_hours': 24
        }
        
        # Make request
        response = client.post(
            '/exams/generate-tokens/',
            data=json.dumps(data),
            content_type='application/json'
        )
        
        if response.status_code == 201:
            self.stdout.write(self.style.SUCCESS('✓ Token generation successful'))
            response_data = response.json()
            self.stdout.write(f"  Generated {len(response_data.get('tokens', []))} tokens")
        else:
            self.stdout.write(self.style.ERROR(f"✗ Token generation failed with status {response.status_code}"))
            self.stdout.write(f"  Response: {response.content}")