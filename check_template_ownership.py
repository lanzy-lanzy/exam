#!/usr/bin/env python
import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'examtos.settings')
django.setup()

from testspecs.models import TestTemplate
from accounts.models import User

print("=== TEMPLATE OWNERSHIP ANALYSIS ===")
print("Templates by user:")
for template in TestTemplate.objects.all():
    print(f"- {template.name} (created by: {template.created_by.username})")

print("\nAll users:")
for user in User.objects.all():
    print(f"- {user.username} ({user.role})")

print("\nTemplates visible to each user:")
for user in User.objects.filter(role='instructor'):
    user_templates = TestTemplate.objects.filter(created_by=user)
    print(f"{user.username}: {user_templates.count()} templates")
    for template in user_templates:
        print(f"  - {template.name}")