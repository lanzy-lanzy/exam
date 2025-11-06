from django.contrib import admin
from .models import TestTemplate, SpecificationCell

@admin.register(TestTemplate)
class TestTemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'created_by', 'created_at', 'is_active')
    list_filter = ('created_by', 'is_active', 'created_at')
    search_fields = ('name', 'description')
    readonly_fields = ('created_at', 'updated_at')

class SpecificationCellAdmin(admin.ModelAdmin):
    list_display = ('template', 'topic', 'bloom_level', 'question_count', 'points_per_question')
    list_filter = ('template', 'topic', 'bloom_level')

admin.site.register(SpecificationCell, SpecificationCellAdmin)