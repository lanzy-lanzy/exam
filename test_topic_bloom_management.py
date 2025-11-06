#!/usr/bin/env python
"""
Test the topic and bloom level management functionality
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
django.setup()

from django.contrib.auth import get_user_model
from testbank.models import Topic, BloomLevel, Question

User = get_user_model()

def test_topic_bloom_management():
    print("Testing Topic and Bloom Level Management...")
    
    # Test Topic creation
    print("\n=== Testing Topic Management ===")
    
    # Create a main topic
    main_topic, created = Topic.objects.get_or_create(
        name="Test Main Topic",
        defaults={'description': 'A test main topic'}
    )
    print(f"Main topic: {main_topic.name} ({'created' if created else 'exists'})")
    
    # Create a subtopic
    subtopic, created = Topic.objects.get_or_create(
        name="Test Subtopic",
        defaults={
            'description': 'A test subtopic',
            'parent': main_topic
        }
    )
    print(f"Subtopic: {subtopic.name} ({'created' if created else 'exists'})")
    print(f"  Parent: {subtopic.parent.name if subtopic.parent else 'None'}")
    
    # Test Bloom Level functionality
    print("\n=== Testing Bloom Level Management ===")
    
    bloom_levels = BloomLevel.objects.all()
    print(f"Total Bloom levels: {bloom_levels.count()}")
    
    for level in bloom_levels:
        question_count = level.questions.count()
        print(f"  - {level.name}: {question_count} questions")
    
    # Test Topic hierarchy
    print("\n=== Testing Topic Hierarchy ===")
    
    main_topics = Topic.objects.filter(parent=None)
    print(f"Main topics: {main_topics.count()}")
    
    for topic in main_topics:
        print(f"  {topic.name}")
        subtopics = topic.subtopics.all()
        for subtopic in subtopics:
            print(f"    └─ {subtopic.name}")
    
    # Test question counts
    print("\n=== Testing Question Counts ===")
    
    all_topics = Topic.objects.all()
    for topic in all_topics:
        question_count = topic.questions.count()
        if question_count > 0:
            print(f"  {topic.name}: {question_count} questions")
    
    print("\n✓ Topic and Bloom Level management test completed!")

if __name__ == "__main__":
    test_topic_bloom_management()
