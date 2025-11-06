#!/usr/bin/env python
import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
django.setup()

from testspecs.models import TestTemplate
from testbank.models import Question
from accounts.models import User

def validate_template(template):
    print(f"\nValidating: {template.name}")
    print("-" * 50)
    
    validation_passed = True
    
    for cell in template.specification_cells.all():
        available_questions = Question.objects.filter(
            topic=cell.topic,
            bloom_level=cell.bloom_level,
            created_by=template.created_by
        ).count()
        
        required = cell.question_count
        status = "✅" if available_questions >= required else "❌"
        
        if available_questions < required:
            validation_passed = False
        
        print(f"{status} {cell.topic.name} - {cell.bloom_level.name}: Required {required}, Available {available_questions}")
    
    print(f"\nOverall Status: {'✅ PASSED' if validation_passed else '❌ FAILED'}")
    return validation_passed

def main():
    print("=== TEMPLATE VALIDATION REPORT ===")
    
    # Get prof_smith's templates
    instructor = User.objects.get(username='prof_smith')
    templates = TestTemplate.objects.filter(created_by=instructor)
    
    print(f"Found {templates.count()} templates for {instructor.username}")
    
    all_passed = True
    for template in templates:
        passed = validate_template(template)
        if not passed:
            all_passed = False
    
    print("\n" + "=" * 50)
    print(f"FINAL RESULT: {'🎉 ALL TEMPLATES VALID' if all_passed else '⚠️  SOME TEMPLATES NEED MORE QUESTIONS'}")

if __name__ == '__main__':
    main()