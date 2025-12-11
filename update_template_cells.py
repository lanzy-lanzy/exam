#!/usr/bin/env python
"""
Script to update specification cell question counts
Run: python update_template_cells.py
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
django.setup()

from testspecs.models import TestTemplate, SpecificationCell
from django.db.models import Sum

# Example: Update all templates to have 20 total questions
# Change the multiplier value below to control total questions per template

TARGET_QUESTIONS_PER_TEMPLATE = 20

templates = TestTemplate.objects.all()

for template in templates:
    cells = template.specification_cells.all()
    cell_count = cells.count()
    
    if cell_count == 0:
        print(f"✗ {template.name}: No specification cells to update")
        continue
    
    # Divide target questions evenly among cells
    questions_per_cell = TARGET_QUESTIONS_PER_TEMPLATE // cell_count
    remainder = TARGET_QUESTIONS_PER_TEMPLATE % cell_count
    
    print(f"\n{template.name}")
    for i, cell in enumerate(cells):
        # Add remainder to first cell if there's any leftover
        new_count = questions_per_cell + (1 if i == 0 and remainder > 0 else 0)
        old_count = cell.question_count
        cell.question_count = new_count
        cell.save()
        print(f"  {cell.topic.name} ({cell.bloom_level.name}): {old_count} → {new_count}")
    
    new_total = cells.aggregate(total=Sum('question_count'))['total'] or 0
    print(f"  TOTAL: {new_total} questions")

print("\n✓ Update complete!")
