from django.contrib import admin
from .models import Exam, ExamToken, ExamAttempt, AttemptItem, ProctoringViolation, Course, Enrollment

@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ('title', 'template', 'created_by', 'duration_minutes', 'violation_percentage', 'passing_score', 'is_active')
    list_filter = ('template', 'created_by', 'is_active', 'scheduled_at')
    search_fields = ('title', 'description')
    readonly_fields = ('created_at',)
    fieldsets = (
        ('Exam Details', {
            'fields': ('title', 'description', 'template', 'created_by', 'course', 'created_at')
        }),
        ('Exam Settings', {
            'fields': ('duration_minutes', 'passing_score', 'violation_percentage', 'scheduled_at', 'is_active')
        }),
        ('Answer Key', {
            'fields': ('answer_key',),
            'classes': ('collapse',)
        })
    )

@admin.register(ExamToken)
class ExamTokenAdmin(admin.ModelAdmin):
    list_display = ('exam', 'student', 'token', 'expires_at', 'is_used')
    list_filter = ('exam', 'student', 'is_used')
    search_fields = ('token',)
    readonly_fields = ('created_at',)

@admin.register(ExamAttempt)
class ExamAttemptAdmin(admin.ModelAdmin):
    list_display = ('exam', 'student', 'started_at', 'completed_at', 'score', 'is_submitted')
    list_filter = ('exam', 'student', 'is_submitted')
    readonly_fields = ('started_at',)

@admin.register(AttemptItem)
class AttemptItemAdmin(admin.ModelAdmin):
    list_display = ('attempt', 'question', 'is_correct', 'points_awarded')
    list_filter = ('attempt', 'is_correct')

@admin.register(ProctoringViolation)
class ProctoringViolationAdmin(admin.ModelAdmin):
    list_display = ('attempt', 'violation_type', 'reason', 'timestamp', 'is_exam_terminated', 'grade_deduction')
    list_filter = ('violation_type', 'timestamp', 'is_exam_terminated')
    search_fields = ('attempt__student__username', 'attempt__exam__title', 'reason')
    ordering = ('-timestamp',)
    readonly_fields = ('timestamp', 'violation_data')
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('attempt__student', 'attempt__exam')

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('title', 'instructor', 'class_code', 'class_code_expires')
    list_filter = ('instructor',)
    search_fields = ('title', 'class_code', 'instructor__username')
    readonly_fields = ('class_code',)

@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ('student', 'course', 'status', 'requested_at', 'approved_at', 'approved_by')
    list_filter = ('status', 'course', 'requested_at')
    search_fields = ('student__username', 'course__title')
    readonly_fields = ('requested_at',)