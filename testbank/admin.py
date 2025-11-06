from django.contrib import admin
from .models import Question, Topic, BloomLevel, QuestionChoice, QuestionImport

@admin.register(BloomLevel)
class BloomLevelAdmin(admin.ModelAdmin):
    list_display = ('name', 'description')
    search_fields = ('name',)

@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ('name', 'parent')
    list_filter = ('parent',)
    search_fields = ('name',)

class QuestionChoiceInline(admin.TabularInline):
    model = QuestionChoice
    extra = 4  # Show 4 empty choice fields by default
    fields = ('choice_letter', 'choice_text', 'is_correct', 'order')
    ordering = ('order', 'choice_letter')

@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('text', 'question_type', 'topic', 'bloom_level', 'difficulty', 'points', 'created_by')
    list_filter = ('question_type', 'topic', 'bloom_level', 'difficulty', 'created_by')
    search_fields = ('text', 'tags')
    readonly_fields = ('created_at', 'updated_at')
    inlines = [QuestionChoiceInline]

    def get_inlines(self, request, obj):
        """Only show choices inline for MCQ questions"""
        if obj and obj.question_type == 'mcq':
            return [QuestionChoiceInline]
        return []

@admin.register(QuestionChoice)
class QuestionChoiceAdmin(admin.ModelAdmin):
    list_display = ('question', 'choice_letter', 'choice_text', 'is_correct')
    list_filter = ('is_correct', 'question__question_type')
    search_fields = ('choice_text', 'question__text')
    ordering = ('question', 'order', 'choice_letter')

@admin.register(QuestionImport)
class QuestionImportAdmin(admin.ModelAdmin):
    list_display = ('file', 'import_type', 'status', 'created_by', 'total_questions_found', 'questions_imported', 'questions_failed', 'created_at')
    list_filter = ('import_type', 'status', 'created_at')
    search_fields = ('file', 'created_by__username')
    readonly_fields = ('created_at', 'updated_at', 'total_questions_found', 'questions_imported', 'questions_failed', 'error_log')
    ordering = ('-created_at',)