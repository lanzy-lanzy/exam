#!/usr/bin/env python
"""
Test the enhanced question bank functionality
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
django.setup()

from django.contrib.auth import get_user_model
from testbank.models import Question, Topic, BloomLevel

User = get_user_model()

def test_enhanced_question_bank():
    print("Testing Enhanced Question Bank...")
    
    # Get an instructor
    instructor = User.objects.filter(role='instructor').first()
    if not instructor:
        print("❌ No instructor found")
        return
    
    print(f"✓ Using instructor: {instructor.username}")
    
    # Get questions for this instructor
    questions = Question.objects.filter(created_by=instructor)
    print(f"✓ Found {questions.count()} questions for instructor")
    
    # Test question distribution by type
    print("\n=== Question Distribution by Type ===")
    question_types = Question.QUESTION_TYPES
    for type_code, type_name in question_types:
        count = questions.filter(question_type=type_code).count()
        print(f"  {type_name}: {count} questions")
    
    # Test question distribution by difficulty
    print("\n=== Question Distribution by Difficulty ===")
    for difficulty in range(1, 6):
        count = questions.filter(difficulty=difficulty).count()
        stars = "★" * difficulty + "☆" * (5 - difficulty)
        print(f"  Level {difficulty} {stars}: {count} questions")
    
    # Test topic distribution
    print("\n=== Question Distribution by Topic ===")
    topics = Topic.objects.all()
    for topic in topics:
        count = questions.filter(topic=topic).count()
        if count > 0:
            print(f"  {topic.name}: {count} questions")
    
    # Test bloom level distribution
    print("\n=== Question Distribution by Bloom Level ===")
    bloom_levels = BloomLevel.objects.all()
    for bloom in bloom_levels:
        count = questions.filter(bloom_level=bloom).count()
        if count > 0:
            print(f"  {bloom.name}: {count} questions")
    
    # Test search functionality
    print("\n=== Testing Search Functionality ===")
    search_terms = ['algorithm', 'crime', 'database', 'network']
    
    for term in search_terms:
        from django.db.models import Q
        matching_questions = questions.filter(
            Q(text__icontains=term) | Q(tags__icontains=term)
        )
        print(f"Search '{term}': {matching_questions.count()} matches")
    
    # Test filtering combinations
    print("\n=== Testing Filter Combinations ===")
    
    # MCQ questions with difficulty 3+
    mcq_hard = questions.filter(question_type='mcq', difficulty__gte=3)
    print(f"MCQ questions (difficulty 3+): {mcq_hard.count()}")
    
    # Questions with tags
    tagged_questions = questions.exclude(tags='')
    print(f"Questions with tags: {tagged_questions.count()}")
    
    # Recent questions (last 30 days)
    from datetime import datetime, timedelta
    recent_date = datetime.now() - timedelta(days=30)
    recent_questions = questions.filter(created_at__gte=recent_date)
    print(f"Recent questions (30 days): {recent_questions.count()}")
    
    # Test question details
    print("\n=== Sample Question Details ===")
    sample_questions = questions[:3]
    for i, question in enumerate(sample_questions, 1):
        print(f"\nQuestion {i}:")
        print(f"  Text: {question.text[:100]}...")
        print(f"  Type: {question.get_question_type_display()}")
        print(f"  Topic: {question.topic.name}")
        print(f"  Bloom Level: {question.bloom_level.name}")
        print(f"  Difficulty: {question.difficulty}/5")
        print(f"  Points: {question.points}")
        print(f"  Tags: {question.tags or 'None'}")
        print(f"  Created: {question.created_at.strftime('%Y-%m-%d %H:%M')}")
    
    print("\n✓ Enhanced question bank test completed!")

if __name__ == "__main__":
    test_enhanced_question_bank()
