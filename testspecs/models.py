from django.db import models
from accounts.models import User
from testbank.models import Topic, BloomLevel

class TestTemplate(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='templates')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return self.name
    
    class Meta:
        ordering = ['-created_at']

class SpecificationCell(models.Model):
    template = models.ForeignKey(TestTemplate, on_delete=models.CASCADE, related_name='specification_cells')
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE)
    bloom_level = models.ForeignKey(BloomLevel, on_delete=models.CASCADE)
    question_count = models.IntegerField(default=1)
    points_per_question = models.DecimalField(max_digits=5, decimal_places=2, default=1.00)

    def __str__(self):
        return f"{self.template.name} - {self.topic.name} - {self.bloom_level.name}"

    @property
    def total_points(self):
        """Calculate total points for this specification cell"""
        return self.question_count * self.points_per_question

    class Meta:
        unique_together = ('template', 'topic', 'bloom_level')

# Create your models here.
