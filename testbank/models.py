from django.db import models
from accounts.models import User

class BloomLevel(models.Model):
    # Name is no longer globally unique — uniqueness is scoped to the creator
    name = models.CharField(max_length=50)
    description = models.TextField(blank=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name='bloom_levels')
    
    def __str__(self):
        return self.name
    
    class Meta:
        ordering = ['id']
        unique_together = ('name', 'created_by')

class Topic(models.Model):
    # Name is scoped to creator so different instructors can have same topic names
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='subtopics')
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name='topics')
    
    def __str__(self):
        return self.name
    
    class Meta:
        ordering = ['name']
        unique_together = ('name', 'created_by')

class Question(models.Model):
    QUESTION_TYPES = [
        ('mcq', 'Multiple Choice'),
        ('tf', 'True/False'),
        ('sa', 'Short Answer'),
        ('la', 'Long Answer'),
    ]
    
    text = models.TextField()
    question_type = models.CharField(max_length=10, choices=QUESTION_TYPES)
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name='questions')
    bloom_level = models.ForeignKey(BloomLevel, on_delete=models.CASCADE, related_name='questions')
    difficulty = models.IntegerField(choices=[(i, i) for i in range(1, 6)])  # 1-5 scale
    points = models.DecimalField(max_digits=5, decimal_places=2, default=1.00)
    tags = models.CharField(max_length=200, blank=True)
    # Optional canonical answer text for short/long answer questions
    answer_text = models.TextField(blank=True, null=True, help_text='Canonical answer or model answer for SA/LA questions')
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='questions')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.text[:50]}..." if len(self.text) > 50 else self.text

    class Meta:
        ordering = ['-created_at']

class QuestionChoice(models.Model):
    """Model for multiple choice question options"""
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='choices')
    choice_letter = models.CharField(max_length=1, help_text="A, B, C, D, etc.")
    choice_text = models.TextField(help_text="The text for this choice option")
    is_correct = models.BooleanField(default=False, help_text="Mark this as the correct answer")
    order = models.IntegerField(default=0, help_text="Order of this choice in the list")

    def __str__(self):
        return f"{self.choice_letter}. {self.choice_text[:30]}..."

    class Meta:
        ordering = ['order', 'choice_letter']
        unique_together = ('question', 'choice_letter')

class QuestionImport(models.Model):
    """Model to track question import sessions"""
    IMPORT_TYPES = [
        ('word', 'Word Document (.docx)'),
        ('pdf', 'PDF Document (.pdf)'),
        ('excel', 'Excel File (.xlsx)'),
        ('csv', 'CSV File (.csv)'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    file = models.FileField(upload_to='question_imports/%Y/%m/%d/')
    import_type = models.CharField(max_length=10, choices=IMPORT_TYPES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    default_topic = models.ForeignKey(Topic, on_delete=models.SET_NULL, null=True, blank=True)
    default_bloom_level = models.ForeignKey(BloomLevel, on_delete=models.SET_NULL, null=True, blank=True)
    default_difficulty = models.IntegerField(choices=[(i, i) for i in range(1, 6)], default=3)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='question_imports')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Import results
    total_questions_found = models.IntegerField(default=0)
    questions_imported = models.IntegerField(default=0)
    questions_failed = models.IntegerField(default=0)
    error_log = models.TextField(blank=True)
    
    def __str__(self):
        return f"{self.file.name} - {self.get_status_display()}"
    
    class Meta:
        ordering = ['-created_at']

# Create your models here.
