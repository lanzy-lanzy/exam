from django import forms
from django.forms import formset_factory
from .models import Question, Topic, BloomLevel, QuestionChoice, QuestionImport

class QuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = ['text', 'question_type', 'topic', 'bloom_level', 'difficulty', 'points', 'tags']
        widgets = {
            'text': forms.Textarea(attrs={'rows': 4, 'class': 'w-full p-3 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500', 'placeholder': 'Enter your question text here...'}),
            'question_type': forms.Select(attrs={'class': 'w-full p-3 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500', 'id': 'question-type-select'}),
            'topic': forms.Select(attrs={'class': 'w-full p-3 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500'}),
            'bloom_level': forms.Select(attrs={'class': 'w-full p-3 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500'}),
            'difficulty': forms.Select(attrs={'class': 'w-full p-3 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500'}),
            'points': forms.NumberInput(attrs={'class': 'w-full p-3 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500', 'step': '0.25', 'min': '0.25'}),
            'tags': forms.TextInput(attrs={'class': 'w-full p-3 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500', 'placeholder': 'e.g., algebra, equations, quadratic (comma-separated)'}),
        }
    def __init__(self, *args, **kwargs):
        # Accept optional user kwarg to scope topic/bloom choices
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user and user.role != 'admin':
            self.fields['topic'].queryset = Topic.objects.filter(created_by=user)
            self.fields['bloom_level'].queryset = BloomLevel.objects.filter(created_by=user)
        else:
            self.fields['topic'].queryset = Topic.objects.all()
            self.fields['bloom_level'].queryset = BloomLevel.objects.all()

class QuestionChoiceForm(forms.ModelForm):
    class Meta:
        model = QuestionChoice
        fields = ['choice_letter', 'choice_text', 'is_correct']
        widgets = {
            'choice_letter': forms.TextInput(attrs={
                'class': 'w-16 p-2 border border-gray-300 rounded-md text-center font-bold focus:outline-none focus:ring-2 focus:ring-blue-500',
                'maxlength': '1',
                'placeholder': 'A'
            }),
            'choice_text': forms.Textarea(attrs={
                'rows': 2,
                'class': 'flex-1 p-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500',
                'placeholder': 'Enter choice text...'
            }),
            'is_correct': forms.CheckboxInput(attrs={
                'class': 'w-5 h-5 text-blue-600 border-gray-300 rounded focus:ring-blue-500'
            })
        }

# Create a formset for multiple choice options
QuestionChoiceFormSet = formset_factory(
    QuestionChoiceForm,
    extra=4,  # Show 4 choice fields by default (A, B, C, D)
    max_num=6,  # Maximum 6 choices (A, B, C, D, E, F)
    can_delete=True
)

class TopicForm(forms.ModelForm):
    class Meta:
        model = Topic
        fields = ['name', 'description', 'parent']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'w-full p-2 border border-gray-300 rounded', 'placeholder': 'Enter topic name'}),
            'description': forms.Textarea(attrs={'rows': 3, 'class': 'w-full p-2 border border-gray-300 rounded', 'placeholder': 'Enter topic description (optional)'}),
            'parent': forms.Select(attrs={'class': 'w-full p-2 border border-gray-300 rounded'}),
        }

    def __init__(self, *args, **kwargs):
        # Accept optional `user` kwarg to scope parent queryset
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user and user.role != 'admin':
            self.fields['parent'].queryset = Topic.objects.filter(created_by=user)
        else:
            self.fields['parent'].queryset = Topic.objects.all()
        self.fields['parent'].empty_label = "No parent (Main topic)"
        self.fields['description'].required = False

class BloomLevelForm(forms.ModelForm):
    class Meta:
        model = BloomLevel
        fields = ['name', 'description']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'w-full p-2 border border-gray-300 rounded', 'placeholder': 'Enter bloom level name'}),
            'description': forms.Textarea(attrs={'rows': 3, 'class': 'w-full p-2 border border-gray-300 rounded', 'placeholder': 'Enter bloom level description (optional)'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['description'].required = False

class QuestionImportForm(forms.ModelForm):
    """Form for importing questions from files"""
    class Meta:
        model = QuestionImport
        fields = ['file', 'default_topic', 'default_bloom_level', 'default_difficulty']
        widgets = {
            'file': forms.FileInput(attrs={
                'class': 'w-full p-3 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500',
                'accept': '.docx,.pdf,.xlsx,.csv'
            }),
            'default_topic': forms.Select(attrs={
                'class': 'w-full p-3 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500'
            }),
            'default_bloom_level': forms.Select(attrs={
                'class': 'w-full p-3 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500'
            }),
            'default_difficulty': forms.Select(attrs={
                'class': 'w-full p-3 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500'
            }),
        }
        labels = {
            'file': 'Question File',
            'default_topic': 'Default Topic (for questions without specified topic)',
            'default_bloom_level': 'Default Bloom Level (for questions without specified level)',
            'default_difficulty': 'Default Difficulty (for questions without specified difficulty)'
        }
        help_texts = {
            'file': 'Supported formats: Word (.docx), PDF (.pdf), Excel (.xlsx), CSV (.csv)',
            'default_topic': 'This topic will be assigned to questions that don\'t specify a topic',
            'default_bloom_level': 'This bloom level will be assigned to questions that don\'t specify a level',
            'default_difficulty': 'This difficulty level will be assigned to questions that don\'t specify difficulty'
        }
    
    def __init__(self, *args, **kwargs):
        # Accept optional `user` kwarg to scope default topic/bloom selections
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user and user.role != 'admin':
            self.fields['default_topic'].queryset = Topic.objects.filter(created_by=user)
            self.fields['default_bloom_level'].queryset = BloomLevel.objects.filter(created_by=user)
        else:
            self.fields['default_topic'].queryset = Topic.objects.all()
            self.fields['default_bloom_level'].queryset = BloomLevel.objects.all()
        
        # Make default fields required
        self.fields['default_topic'].required = True
        self.fields['default_bloom_level'].required = True
        self.fields['default_difficulty'].required = True
    
    def clean_file(self):
        file = self.cleaned_data.get('file')
        if file:
            # Check file size (max 10MB)
            if file.size > 10 * 1024 * 1024:
                raise forms.ValidationError('File size cannot exceed 10MB.')
            
            # Check file extension
            allowed_extensions = ['.docx', '.pdf', '.xlsx', '.csv']
            file_name = file.name.lower()
            if not any(file_name.endswith(ext) for ext in allowed_extensions):
                raise forms.ValidationError('Unsupported file format. Please upload .docx, .pdf, .xlsx, or .csv files.')
        
        return file