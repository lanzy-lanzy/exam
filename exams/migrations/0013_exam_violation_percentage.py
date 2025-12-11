# Generated migration for adding violation_percentage field to Exam model

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('exams', '0012_exam_passing_score'),
    ]

    operations = [
        migrations.AddField(
            model_name='exam',
            name='violation_percentage',
            field=models.DecimalField(
                decimal_places=2, 
                default=2.0, 
                help_text='Percentage deducted per violation (e.g., tab switch, face detection)', 
                max_digits=5
            ),
        ),
    ]
