from django import forms
from .models import TestTemplate, SpecificationCell

class TestTemplateForm(forms.ModelForm):
    class Meta:
        model = TestTemplate
        fields = ['name', 'description']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'w-full p-2 border border-gray-300 rounded', 'placeholder': 'Enter template name'}),
            'description': forms.Textarea(attrs={'rows': 3, 'class': 'w-full p-2 border border-gray-300 rounded', 'placeholder': 'Describe this template'}),
        }

class SpecificationCellForm(forms.ModelForm):
    class Meta:
        model = SpecificationCell
        fields = ['topic', 'bloom_level', 'question_count', 'points_per_question']
        widgets = {
            'topic': forms.Select(attrs={'class': 'w-full p-1 border border-gray-300 rounded'}),
            'bloom_level': forms.Select(attrs={'class': 'w-full p-1 border border-gray-300 rounded'}),
            'question_count': forms.NumberInput(attrs={'class': 'w-20 p-1 border border-gray-300 rounded', 'min': '1'}),
            'points_per_question': forms.NumberInput(attrs={'class': 'w-20 p-1 border border-gray-300 rounded', 'min': '0.25', 'step': '0.25'}),
        }
    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user and user.role != 'admin':
            from testbank.models import Topic, BloomLevel
            self.fields['topic'].queryset = Topic.objects.filter(created_by=user)
            self.fields['bloom_level'].queryset = BloomLevel.objects.filter(created_by=user)