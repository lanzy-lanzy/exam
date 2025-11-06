from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from django.urls import reverse
from .models import Question, Topic, BloomLevel, QuestionChoice, QuestionImport
from .forms import QuestionForm, TopicForm, BloomLevelForm, QuestionImportForm
from .services import process_import
from django.core.exceptions import PermissionDenied

@login_required
def question_list(request):
    """Enhanced question list with filtering and search capabilities"""
    questions = Question.objects.filter(created_by=request.user).select_related('topic', 'bloom_level').order_by('-created_at')

    # Get filter parameters
    search_query = request.GET.get('search', '')
    question_type = request.GET.get('type', '')
    topic_id = request.GET.get('topic', '')
    bloom_id = request.GET.get('bloom', '')
    difficulty = request.GET.get('difficulty', '')

    # Apply filters
    if search_query:
        from django.db.models import Q
        questions = questions.filter(
            Q(text__icontains=search_query) |
            Q(tags__icontains=search_query)
        )

    if question_type:
        questions = questions.filter(question_type=question_type)

    if topic_id:
        questions = questions.filter(topic_id=topic_id)

    if bloom_id:
        questions = questions.filter(bloom_level_id=bloom_id)

    if difficulty:
        questions = questions.filter(difficulty=difficulty)

    # Pagination
    paginator = Paginator(questions, 12)  # Show 12 questions per page for better card layout
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Get topics and bloom levels for filter dropdowns (scope to owner unless admin)
    if request.user.role == 'admin':
        topics = Topic.objects.all().order_by('name')
        bloom_levels = BloomLevel.objects.all().order_by('id')
    else:
        topics = Topic.objects.filter(created_by=request.user).order_by('name')
        bloom_levels = BloomLevel.objects.filter(created_by=request.user).order_by('id')

    # Get total question count for the user
    total_questions = Question.objects.filter(created_by=request.user).count()

    context = {
        'page_obj': page_obj,
        'topics': topics,
        'bloom_levels': bloom_levels,
        'total_questions': total_questions,
        'current_filters': {
            'search': search_query,
            'type': question_type,
            'topic': topic_id,
            'bloom': bloom_id,
            'difficulty': difficulty,
        }
    }

    return render(request, 'testbank/question_list.html', context)

@login_required
def create_question(request):
    if request.method == 'POST':
        form = QuestionForm(request.POST, user=request.user)
        if form.is_valid():
            question = form.save(commit=False)
            question.created_by = request.user
            question.save()

            # Handle multiple choice options if question type is MCQ
            if question.question_type == 'mcq':
                # Get choice data from POST
                choice_count = 0
                correct_answer_index = request.POST.get('correct_answer')

                # Process each choice
                for key in request.POST.keys():
                    if key.startswith('choice_text_'):
                        index = key.split('_')[-1]
                        choice_text = request.POST.get(key, '').strip()
                        choice_letter = request.POST.get(f'choice_letter_{index}', '')

                        if choice_text and choice_letter:  # Only save non-empty choices
                            is_correct = (correct_answer_index == index)
                            QuestionChoice.objects.create(
                                question=question,
                                choice_letter=choice_letter,
                                choice_text=choice_text,
                                is_correct=is_correct,
                                order=int(index)
                            )
                            choice_count += 1

                # Validate that MCQ has at least 2 choices and one correct answer
                if choice_count < 2:
                    question.delete()  # Remove the question if invalid
                    messages.error(request, 'Multiple choice questions must have at least 2 choices.')
                    form = QuestionForm(request.POST, user=request.user)
                    # scope topics/bloom to owner unless admin
                    if request.user.role == 'admin':
                        topics = Topic.objects.all()
                        bloom_levels = BloomLevel.objects.all()
                    else:
                        topics = Topic.objects.filter(created_by=request.user)
                        bloom_levels = BloomLevel.objects.filter(created_by=request.user)
                    return render(request, 'testbank/create_question.html', {
                        'form': form,
                        'topics': topics,
                        'bloom_levels': bloom_levels
                    })

                if not correct_answer_index:
                    question.delete()  # Remove the question if invalid
                    messages.error(request, 'Please select the correct answer for the multiple choice question.')
                    form = QuestionForm(request.POST, user=request.user)
                    if request.user.role == 'admin':
                        topics = Topic.objects.all()
                        bloom_levels = BloomLevel.objects.all()
                    else:
                        topics = Topic.objects.filter(created_by=request.user)
                        bloom_levels = BloomLevel.objects.filter(created_by=request.user)
                    return render(request, 'testbank/create_question.html', {
                        'form': form,
                        'topics': topics,
                        'bloom_levels': bloom_levels
                    })

            messages.success(request, 'Question created successfully!')
            return redirect('testbank:question_list')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = QuestionForm(user=request.user)

    # Pass scoped topic/bloom lists to the form/template
    if request.user.role == 'admin':
        topics = Topic.objects.all()
        bloom_levels = BloomLevel.objects.all()
    else:
        topics = Topic.objects.filter(created_by=request.user)
        bloom_levels = BloomLevel.objects.filter(created_by=request.user)
    return render(request, 'testbank/create_question.html', {
        'form': form,
        'topics': topics,
        'bloom_levels': bloom_levels
    })

@login_required
def question_detail(request, question_id):
    question = get_object_or_404(Question, id=question_id, created_by=request.user)
    choices = None
    if question.question_type == 'mcq':
        choices = question.choices.all().order_by('order', 'choice_letter')

    return render(request, 'testbank/question_detail.html', {
        'question': question,
        'choices': choices
    })

@login_required
def edit_question(request, question_id):
    question = get_object_or_404(Question, id=question_id, created_by=request.user)
    
    if request.method == 'POST':
        form = QuestionForm(request.POST, instance=question, user=request.user)
        if form.is_valid():
            form.save()
            
            # Handle multiple choice options if question type is MCQ
            if question.question_type == 'mcq':
                # Delete existing choices
                question.choices.all().delete()
                
                # Get choice data from POST
                choice_count = 0
                correct_answer_index = request.POST.get('correct_answer')

                # Process each choice
                for key in request.POST.keys():
                    if key.startswith('choice_text_'):
                        index = key.split('_')[-1]
                        choice_text = request.POST.get(key, '').strip()
                        choice_letter = request.POST.get(f'choice_letter_{index}', '')

                        if choice_text and choice_letter:  # Only save non-empty choices
                            is_correct = (correct_answer_index == index)
                            QuestionChoice.objects.create(
                                question=question,
                                choice_letter=choice_letter,
                                choice_text=choice_text,
                                is_correct=is_correct,
                                order=int(index)
                            )
                            choice_count += 1

                # Validate that MCQ has at least 2 choices and one correct answer
                if choice_count < 2:
                    messages.error(request, 'Multiple choice questions must have at least 2 choices.')
                    return redirect('testbank:edit_question', question_id=question.id)

                if not correct_answer_index:
                    messages.error(request, 'Please select the correct answer for the multiple choice question.')
                    return redirect('testbank:edit_question', question_id=question.id)
            
            messages.success(request, 'Question updated successfully!')
            return redirect('testbank:question_detail', question_id=question.id)
    else:
        form = QuestionForm(instance=question, user=request.user)
    
    # Get existing choices for MCQ
    choices = None
    if question.question_type == 'mcq':
        choices = question.choices.all().order_by('order', 'choice_letter')
    
    # Scope topics/bloom to owner unless admin
    if request.user.role == 'admin':
        topics = Topic.objects.all()
        bloom_levels = BloomLevel.objects.all()
    else:
        topics = Topic.objects.filter(created_by=request.user)
        bloom_levels = BloomLevel.objects.filter(created_by=request.user)
    return render(request, 'testbank/edit_question.html', {
        'form': form,
        'question': question,
        'topics': topics,
        'bloom_levels': bloom_levels,
        'choices': choices
    })


@login_required
@require_http_methods(["POST"])
def delete_question(request, question_id):
    """Delete a question via POST (AJAX-friendly)."""
    question = get_object_or_404(Question, id=question_id)

    # Permission: allow owner or admin/instructor
    user = request.user
    if question.created_by != user and user.role not in ('admin', 'instructor'):
        raise PermissionDenied("You don't have permission to delete this question.")

    question.delete()

    # If AJAX/Fetch, return JSON
    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.content_type == 'application/json':
        return JsonResponse({'success': True, 'message': 'Question deleted'})

    messages.success(request, 'Question has been deleted successfully.')
    return redirect('testbank:question_list')

@login_required
def topic_list(request):
    # Show only topics created by the instructor, admins see all
    if request.user.role == 'admin':
        topics = Topic.objects.all().order_by('name')
    else:
        topics = Topic.objects.filter(created_by=request.user).order_by('name')
    paginator = Paginator(topics, 10)  # Show 10 topics per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'testbank/topic_list.html', {'page_obj': page_obj})

@login_required
def create_topic(request):
    if request.method == 'POST':
        form = TopicForm(request.POST, user=request.user)
        # Ensure uniqueness validation is scoped to the current user by setting instance.created_by
        form.instance.created_by = request.user
        if form.is_valid():
            topic = form.save(commit=False)
            topic.created_by = request.user
            topic.save()
            messages.success(request, 'Topic created successfully!')
            return redirect('testbank:topic_list')
    else:
        form = TopicForm(user=request.user)

    return render(request, 'testbank/create_topic.html', {'form': form})

@login_required
def edit_topic(request, topic_id):
    topic = get_object_or_404(Topic, id=topic_id)

    # Permission: only owner or admin can edit
    if topic.created_by != request.user and request.user.role != 'admin':
        raise PermissionDenied("You don't have permission to edit this topic.")

    if request.method == 'POST':
        form = TopicForm(request.POST, instance=topic, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Topic updated successfully!')
            return redirect('testbank:topic_list')
    else:
        form = TopicForm(instance=topic, user=request.user)

    return render(request, 'testbank/edit_topic.html', {'form': form, 'topic': topic})

@login_required
def delete_topic(request, topic_id):
    topic = get_object_or_404(Topic, id=topic_id)
    if topic.created_by != request.user and request.user.role != 'admin':
        raise PermissionDenied("You don't have permission to delete this topic.")

    if request.method == 'POST':
        # Check if topic has questions
        if topic.questions.exists():
            messages.error(request, f'Cannot delete topic "{topic.name}" because it has associated questions.')
        else:
            topic_name = topic.name
            topic.delete()
            messages.success(request, f'Topic "{topic_name}" deleted successfully!')
        return redirect('testbank:topic_list')

    return render(request, 'testbank/delete_topic.html', {'topic': topic})

@login_required
def bloom_level_list(request):
    if request.user.role == 'admin':
        bloom_levels = BloomLevel.objects.all().order_by('id')
    else:
        bloom_levels = BloomLevel.objects.filter(created_by=request.user).order_by('id')
    paginator = Paginator(bloom_levels, 10)  # Show 10 bloom levels per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'testbank/bloom_level_list.html', {'page_obj': page_obj})

@login_required
def create_bloom_level(request):
    if request.method == 'POST':
        form = BloomLevelForm(request.POST)
        # Set created_by on the form instance so unique_together validation includes the owner
        form.instance.created_by = request.user
        if form.is_valid():
            bloom = form.save(commit=False)
            bloom.created_by = request.user
            bloom.save()
            messages.success(request, 'Bloom level created successfully!')
            return redirect('testbank:bloom_level_list')
    else:
        form = BloomLevelForm()

    return render(request, 'testbank/create_bloom_level.html', {'form': form})

@login_required
def edit_bloom_level(request, bloom_level_id):
    bloom_level = get_object_or_404(BloomLevel, id=bloom_level_id)

    # Permission: only owner or admin can edit
    if bloom_level.created_by != request.user and request.user.role != 'admin':
        raise PermissionDenied("You don't have permission to edit this bloom level.")

    if request.method == 'POST':
        form = BloomLevelForm(request.POST, instance=bloom_level)
        if form.is_valid():
            form.save()
            messages.success(request, 'Bloom level updated successfully!')
            return redirect('testbank:bloom_level_list')
    else:
        form = BloomLevelForm(instance=bloom_level)

    return render(request, 'testbank/edit_bloom_level.html', {'form': form, 'bloom_level': bloom_level})

@login_required
def delete_bloom_level(request, bloom_level_id):
    bloom_level = get_object_or_404(BloomLevel, id=bloom_level_id)
    if bloom_level.created_by != request.user and request.user.role != 'admin':
        raise PermissionDenied("You don't have permission to delete this bloom level.")

    if request.method == 'POST':
        # Check if bloom level has questions
        if bloom_level.questions.exists():
            messages.error(request, f'Cannot delete bloom level "{bloom_level.name}" because it has associated questions.')
        else:
            bloom_level_name = bloom_level.name
            bloom_level.delete()
            messages.success(request, f'Bloom level "{bloom_level_name}" deleted successfully!')
        return redirect('testbank:bloom_level_list')

    return render(request, 'testbank/delete_bloom_level.html', {'bloom_level': bloom_level})

@login_required
def import_questions(request):
    """Import questions from file"""
    if request.method == 'POST':
        form = QuestionImportForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            import_session = form.save(commit=False)
            import_session.created_by = request.user
            
            # Determine import type based on file extension
            file_name = import_session.file.name.lower()
            if file_name.endswith('.docx'):
                import_session.import_type = 'word'
            elif file_name.endswith('.pdf'):
                import_session.import_type = 'pdf'
            elif file_name.endswith('.xlsx'):
                import_session.import_type = 'excel'
            elif file_name.endswith('.csv'):
                import_session.import_type = 'csv'
            
            import_session.save()
            
            # Process the import
            try:
                imported_count, failed_count = process_import(import_session)
                
                if imported_count > 0:
                    messages.success(request, f'Successfully imported {imported_count} questions!')
                    if failed_count > 0:
                        messages.warning(request, f'{failed_count} questions failed to import. Check the import details for more information.')
                else:
                    messages.error(request, 'No questions were imported. Please check your file format and try again.')
                    
            except Exception as e:
                messages.error(request, f'Import failed: {str(e)}')
            
            return redirect('testbank:import_detail', import_id=import_session.id)
    else:
        form = QuestionImportForm(user=request.user)
    
    return render(request, 'testbank/import_questions.html', {'form': form})

@login_required
def import_list(request):
    """List all import sessions for the current user"""
    imports = QuestionImport.objects.filter(created_by=request.user).order_by('-created_at')
    
    # Pagination
    paginator = Paginator(imports, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'testbank/import_list.html', {'page_obj': page_obj})

@login_required
def import_detail(request, import_id):
    """View details of a specific import session"""
    import_session = get_object_or_404(QuestionImport, id=import_id, created_by=request.user)
    
    # Get questions that were imported in this session
    imported_questions = Question.objects.filter(
        created_by=request.user,
        created_at__gte=import_session.created_at
    ).order_by('-created_at')[:import_session.questions_imported]
    
    return render(request, 'testbank/import_detail.html', {
        'import_session': import_session,
        'imported_questions': imported_questions
    })

@login_required
def import_template(request):
    """Download template files for import"""
    template_type = request.GET.get('type', 'excel')
    
    if template_type == 'excel':
        return render(request, 'testbank/import_template.html', {
            'template_type': 'excel',
            'download_url': '/static/templates/question_import_template.csv'  # Using CSV for now
        })
    elif template_type == 'csv':
        return render(request, 'testbank/import_template.html', {
            'template_type': 'csv',
            'download_url': '/static/templates/question_import_template.csv'
        })
    else:
        return render(request, 'testbank/import_template.html', {
            'template_type': 'word',
            'instructions': True
        })

@login_required
def download_template(request, template_type):
    """Download specific template file"""
    if template_type == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="question_import_template.csv"'
        
        # Create CSV content
        import csv
        writer = csv.writer(response)
        
        # Write headers
        headers = [
            'question', 'type', 'topic', 'bloom_level', 'difficulty', 
            'points', 'choice_a', 'choice_b', 'choice_c', 'choice_d', 
            'correct_answer', 'tags'
        ]
        writer.writerow(headers)
        
        # Write example rows
        examples = [
            ['What is 2 + 2?', 'mcq', 'Mathematics', 'Remember', '1', '1.0', '3', '4', '5', '6', 'B', 'arithmetic,basic'],
            ['Paris is the capital of France', 'tf', 'Geography', 'Remember', '1', '1.0', '', '', '', '', '', 'geography,capitals'],
            ['Explain the process of photosynthesis', 'sa', 'Biology', 'Understand', '3', '2.0', '', '', '', '', '', 'biology,plants'],
            ['Calculate the area of a circle with radius 5cm', 'la', 'Mathematics', 'Apply', '4', '3.0', '', '', '', '', '', 'geometry,calculation'],
            ['Which programming language is known for its simplicity?', 'mcq', 'Computer Science', 'Remember', '2', '1.0', 'Java', 'Python', 'C++', 'JavaScript', 'B', 'programming,languages']
        ]
        
        for example in examples:
            writer.writerow(example)
        
        return response
    
    elif template_type == 'excel':
        # For now, return CSV with Excel content type
        response = HttpResponse(content_type='application/vnd.ms-excel')
        response['Content-Disposition'] = 'attachment; filename="question_import_template.xlsx"'
        
        # Create CSV content (can be opened by Excel)
        import csv
        import io
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write headers and examples (same as CSV)
        headers = [
            'question', 'type', 'topic', 'bloom_level', 'difficulty', 
            'points', 'choice_a', 'choice_b', 'choice_c', 'choice_d', 
            'correct_answer', 'tags'
        ]
        writer.writerow(headers)
        
        examples = [
            ['What is 2 + 2?', 'mcq', 'Mathematics', 'Remember', '1', '1.0', '3', '4', '5', '6', 'B', 'arithmetic,basic'],
            ['Paris is the capital of France', 'tf', 'Geography', 'Remember', '1', '1.0', '', '', '', '', '', 'geography,capitals'],
            ['Explain the process of photosynthesis', 'sa', 'Biology', 'Understand', '3', '2.0', '', '', '', '', '', 'biology,plants'],
            ['Calculate the area of a circle with radius 5cm', 'la', 'Mathematics', 'Apply', '4', '3.0', '', '', '', '', '', 'geometry,calculation'],
            ['Which programming language is known for its simplicity?', 'mcq', 'Computer Science', 'Remember', '2', '1.0', 'Java', 'Python', 'C++', 'JavaScript', 'B', 'programming,languages']
        ]
        
        for example in examples:
            writer.writerow(example)
        
        response.write(output.getvalue())
        return response
    elif template_type == 'word':
        # Return Word format template as text file
        response = HttpResponse(content_type='text/plain')
        response['Content-Disposition'] = 'attachment; filename="question_import_template_word.txt"'
        
        word_template = """
EXAMTOS Question Import Template - Word Document Format

Instructions:
- Number your questions clearly (1., 2., 3., etc.)
- For multiple choice, use A., B., C., D., etc.
- Mark correct answers with * or ✓
- Keep formatting simple and consistent

Sample Questions:

1. What is the capital of France?
A. London
B. Paris ✓
C. Berlin
D. Madrid

2. Calculate 2 + 2.
A. 3
B. 4 *
C. 5
D. 6

3. True or False: The sun is a star.

4. Explain the process of photosynthesis in your own words.

5. Which programming language is known for its simplicity and readability?
A. C++
B. Assembly
C. Python ✓
D. Machine Code

6. The Earth is flat. (True/False)

7. Describe three advantages of renewable energy sources.

8. What is 5 × 7?
A. 30
B. 32
C. 35 *
D. 40

Instructions for formatting:
- Questions should be numbered consecutively
- Multiple choice options should use letters (A, B, C, D, etc.)
- Mark correct answers with asterisk (*) or checkmark (✓)
- True/False questions should include "True/False" or "(T/F)" in the text
- Short answer and long answer questions don't need answer choices
- Keep each question on a separate line or paragraph
"""
        
        response.write(word_template)
        return response
    
    else:
        return HttpResponse('Template not found', status=404)