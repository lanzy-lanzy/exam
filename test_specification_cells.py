#!/usr/bin/env python
"""
Test script to demonstrate adding specification cells to a test template.
This script shows how to programmatically add specification cells.
"""

import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
django.setup()

from testspecs.models import TestTemplate, SpecificationCell
from testbank.models import Topic, BloomLevel
from accounts.models import User

def test_specification_cells():
    print("=== Testing Specification Cell Creation ===")
    
    # Get or create a test user (instructor)
    instructor, created = User.objects.get_or_create(
        username='testinstructor',
        defaults={
            'email': 'testinstructor@example.com',
            'role': 'instructor',
            'first_name': 'Test',
            'last_name': 'Instructor'
        }
    )
    if created:
        instructor.set_password('testpass123')
        instructor.save()
        print(f"Created test instructor: {instructor.username}")
    else:
        print(f"Using existing instructor: {instructor.username}")
    
    # Create a test template
    template, created = TestTemplate.objects.get_or_create(
        name='Demo Test Template',
        defaults={
            'description': 'A demonstration template for testing specification cells',
            'created_by': instructor
        }
    )
    if created:
        print(f"Created test template: {template.name}")
    else:
        print(f"Using existing template: {template.name}")
    
    # Get some topics and bloom levels
    topics = Topic.objects.all()[:3]  # Get first 3 topics
    bloom_levels = BloomLevel.objects.all()[:3]  # Get first 3 bloom levels
    
    print(f"\nAvailable topics: {[t.name for t in topics]}")
    print(f"Available bloom levels: {[b.name for b in bloom_levels]}")
    
    # Add specification cells
    cells_created = 0
    for i, topic in enumerate(topics):
        for j, bloom_level in enumerate(bloom_levels):
            try:
                cell, created = SpecificationCell.objects.get_or_create(
                    template=template,
                    topic=topic,
                    bloom_level=bloom_level,
                    defaults={
                        'question_count': (i + j + 1),  # Vary question count
                        'points_per_question': 1.0 + (i * 0.5)  # Vary points
                    }
                )
                if created:
                    print(f"✓ Created cell: {topic.name} - {bloom_level.name} ({cell.question_count} questions, {cell.points_per_question} points each)")
                    cells_created += 1
                else:
                    print(f"- Cell already exists: {topic.name} - {bloom_level.name}")
            except Exception as e:
                print(f"✗ Error creating cell {topic.name} - {bloom_level.name}: {e}")
    
    print(f"\nCreated {cells_created} new specification cells")
    
    # Display template summary
    total_cells = template.specification_cells.count()
    total_questions = sum(cell.question_count for cell in template.specification_cells.all())
    total_points = sum(cell.total_points for cell in template.specification_cells.all())
    
    print(f"\n=== Template Summary ===")
    print(f"Template: {template.name}")
    print(f"Total specification cells: {total_cells}")
    print(f"Total questions: {total_questions}")
    print(f"Total points: {total_points}")
    
    print(f"\n=== Specification Matrix ===")
    print(f"{'Topic':<15} {'Bloom Level':<15} {'Questions':<10} {'Points Each':<12} {'Total Points':<12}")
    print("-" * 75)
    for cell in template.specification_cells.all():
        print(f"{cell.topic.name:<15} {cell.bloom_level.name:<15} {cell.question_count:<10} {cell.points_per_question:<12} {cell.total_points:<12}")
    
    print(f"\n=== Web Interface URLs ===")
    print(f"Template Detail: http://127.0.0.1:8000/testspecs/templates/{template.id}/")
    print(f"Edit Template: http://127.0.0.1:8000/testspecs/templates/{template.id}/edit/")
    print(f"Add Specification Cell: http://127.0.0.1:8000/testspecs/templates/{template.id}/add-cell/")
    
    return template

if __name__ == '__main__':
    template = test_specification_cells()
    print(f"\n✓ Test completed successfully! Template ID: {template.id}")
