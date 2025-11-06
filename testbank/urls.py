from django.urls import path
from . import views

app_name = 'testbank'

urlpatterns = [
    # Question URLs
    path('questions/', views.question_list, name='question_list'),
    path('questions/create/', views.create_question, name='create_question'),
    path('questions/<int:question_id>/', views.question_detail, name='question_detail'),
    path('questions/<int:question_id>/edit/', views.edit_question, name='edit_question'),
    path('questions/<int:question_id>/delete/', views.delete_question, name='delete_question'),
    
    # Import URLs
    path('import/', views.import_questions, name='import_questions'),
    path('import/list/', views.import_list, name='import_list'),
    path('import/<int:import_id>/', views.import_detail, name='import_detail'),
    path('import/template/', views.import_template, name='import_template'),
    path('import/download/<str:template_type>/', views.download_template, name='download_template'),

    # Topic URLs
    path('topics/', views.topic_list, name='topic_list'),
    path('topics/create/', views.create_topic, name='create_topic'),
    path('topics/<int:topic_id>/edit/', views.edit_topic, name='edit_topic'),
    path('topics/<int:topic_id>/delete/', views.delete_topic, name='delete_topic'),

    # Bloom Level URLs
    path('bloom-levels/', views.bloom_level_list, name='bloom_level_list'),
    path('bloom-levels/create/', views.create_bloom_level, name='create_bloom_level'),
    path('bloom-levels/<int:bloom_level_id>/edit/', views.edit_bloom_level, name='edit_bloom_level'),
    path('bloom-levels/<int:bloom_level_id>/delete/', views.delete_bloom_level, name='delete_bloom_level'),
]