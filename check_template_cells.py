#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
django.setup()

from testspecs.models import TestTemplate, SpecificationCell
from django.db.models import Sum

templates = TestTemplate.objects.all()
for template in templates:
    total = template.specification_cells.aggregate(total=Sum('question_count'))['total'] or 0
    print(f'{template.name}: {total} questions')
    for cell in template.specification_cells.all():
        print(f'  - {cell.topic.name} ({cell.bloom_level.name}): {cell.question_count}')
