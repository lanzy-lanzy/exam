# Sample Specification Cells Population Guide

This document explains how to use the new Django management command `populate_sample_specifications` to create exam templates with pre-configured specification cells.

## Overview

The `populate_sample_specifications` command creates sample exam templates with specification cells for different subjects and assessment types. This is useful for:

- **Setting up test data** for development and testing
- **Creating template examples** for different subjects
- **Demonstrating the exam specification system** to users
- **Providing starting points** for creating custom templates

## Command Usage

### Basic Usage

```bash
# Create all sample templates (default)
python manage.py populate_sample_specifications

# Create templates for specific subject
python manage.py populate_sample_specifications --subject=computer_science
python manage.py populate_sample_specifications --subject=mathematics
python manage.py populate_sample_specifications --subject=general

# Clear existing templates before creating new ones
python manage.py populate_sample_specifications --clear

# Combine options
python manage.py populate_sample_specifications --subject=computer_science --clear
```

### Available Subjects

1. **computer_science** - Creates CS-focused templates
   - Computer Science Midterm Assessment
   - Computer Science Final Assessment

2. **mathematics** - Creates math-focused templates
   - Mathematics Weekly Quiz
   - Mathematics Comprehensive Exam

3. **general** - Creates subject-neutral templates
   - Balanced Assessment Template
   - Quick Assessment Template

4. **all** (default) - Creates templates for all subjects

## Sample Templates Created

### Computer Science Templates

#### Computer Science Midterm Assessment
- **Purpose**: Comprehensive midterm covering programming fundamentals
- **Topics**: Algorithms, Computer Networks, Computer Science Fundamentals
- **Total Questions**: 13
- **Total Points**: 21.00
- **Bloom Levels**: Remember (1-2 pts), Understand (2 pts), Apply (3 pts)

#### Computer Science Final Assessment
- **Purpose**: Comprehensive final with emphasis on application and analysis
- **Topics**: Algorithms, Computer Networks, Computer Science Fundamentals, Data Structures
- **Total Questions**: 18
- **Total Points**: 40.00
- **Bloom Levels**: Remember (1 pt), Understand (2 pts), Apply (3 pts), Analyze (4 pts)

### Mathematics Templates

#### Mathematics Weekly Quiz
- **Purpose**: Short weekly quiz for recent topics
- **Total Questions**: 10
- **Total Points**: 14.00
- **Format**: Mix of Remember (1 pt) and Apply (2 pts) questions

#### Mathematics Comprehensive Exam
- **Purpose**: Full coverage with problem-solving focus
- **Total Questions**: 21
- **Total Points**: 48.00
- **Bloom Levels**: All levels from Remember (1 pt) to Analyze (4 pts)

### General Templates

#### Balanced Assessment Template
- **Purpose**: Equal distribution across bloom levels
- **Total Questions**: 20
- **Total Points**: 36.00
- **Distribution**: 2 Remember, 2 Understand, 1 Apply per topic

#### Quick Assessment Template
- **Purpose**: Short assessments and pop quizzes
- **Total Questions**: 10
- **Total Points**: 12.00
- **Distribution**: 3 Remember (1 pt), 2 Understand (1.5 pts) per topic

## Specification Cell Structure

Each specification cell defines:
- **Topic**: Subject area (e.g., Algorithms, Computer Networks)
- **Bloom Level**: Cognitive level (Remember, Understand, Apply, Analyze)
- **Question Count**: Number of questions needed
- **Points Per Question**: Point value for each question
- **Total Points**: Calculated automatically (count × points)

## Validation Report

The command automatically validates each template by:
- ✅ Checking if sufficient questions exist in the question bank
- ❌ Highlighting specification cells that need more questions
- 📊 Providing summary statistics (total questions, total points)

## Prerequisites

Before running this command, ensure you have:

1. **Topics** populated in your question bank
2. **Bloom Levels** set up (Remember, Understand, Apply, Analyze)
3. **Questions** in your question bank (optional, but recommended for validation)

You can populate these using:
```bash
python manage.py populate_default_bloom_levels
python manage.py populate_criminology  # or your subject-specific command
```

## Integration with Existing Workflows

### After Running the Command

1. **View Templates**: Navigate to the Test Templates section in your admin interface
2. **Examine Specification Cells**: Click "View" on any template to see its specification cells
3. **Generate Exams**: Use these templates to generate actual exams
4. **Customize Further**: Edit templates or add more specification cells as needed

### Question Bank Preparation

The validation report shows which specification cells need more questions:
- ❌ Red X = Insufficient questions available
- ✅ Green checkmark = Sufficient questions available

To address insufficient questions:
1. Create more questions for specific Topic + Bloom Level combinations
2. Adjust specification cell requirements
3. Use the import functionality to bulk add questions

## Example Workflow

```bash
# 1. Set up basic data
python manage.py populate_default_bloom_levels
python manage.py populate_criminology

# 2. Create sample templates
python manage.py populate_sample_specifications

# 3. Check what was created
python manage.py shell -c "
from testspecs.models import TestTemplate
print('Templates created:')
for t in TestTemplate.objects.all():
    print(f'- {t.name} ({t.specification_cells.count()} cells)')
"

# 4. Create subject-specific templates if needed
python manage.py populate_sample_specifications --subject=computer_science --clear
```

## Customization

You can extend this command by:

1. **Adding New Subjects**: Modify the command to include more subject categories
2. **Adjusting Specification Cells**: Change question counts, point values, or bloom level distributions
3. **Creating Domain-Specific Templates**: Add templates for specific courses or assessment types

## Benefits

- **Quick Setup**: Get sample templates immediately without manual creation
- **Best Practice Examples**: Templates demonstrate good assessment design principles
- **Validation Included**: Immediate feedback on question bank readiness
- **Flexible Options**: Choose specific subjects or create comprehensive sets
- **Development Ready**: Perfect for testing and demonstration purposes

## Next Steps

After populating sample specification cells:

1. Review the created templates in your admin interface
2. Customize templates for your specific needs
3. Add more questions to your question bank for complete coverage
4. Generate sample exams using these templates
5. Train users on the exam creation workflow using these examples

This command provides a solid foundation for understanding and using the exam specification system effectively.