from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.utils.safestring import mark_safe
from django.db.models import Avg, Count, Sum, Q, Case, When, IntegerField
from django.core.paginator import Paginator
from django.shortcuts import render, redirect, get_object_or_404
import json
import csv
from collections import defaultdict
from .models import Exam, ExamToken, ExamAttempt, AttemptItem, ProctoringViolation, Course, Enrollment
from testspecs.models import TestTemplate, SpecificationCell
from accounts.models import User
from testbank.models import Question, Topic, BloomLevel, QuestionChoice

@login_required
def generate_exam_page(request):
    """Handle both GET and POST requests for exam generation"""
    if request.method == 'POST':
        try:
            template_id = request.POST.get('template_id')
            title = request.POST.get('title')
            description = request.POST.get('description', '')

            if not template_id or not title:
                messages.error(request, 'Please select a template and enter a title.')
                return redirect('exams:generate_exam')

            # Get the template
            template = get_object_or_404(TestTemplate, id=template_id, created_by=request.user)

            # Get optional course selection
            course_id = request.POST.get('course_id')
            course = None
            if course_id:
                try:
                    course = Course.objects.get(id=course_id, instructor=request.user)
                except Course.DoesNotExist:
                    pass

            # Create the exam
            exam = Exam.objects.create(
                title=title,
                description=description,
                template=template,
                created_by=request.user,
                course=course
            )

            # Prepare answer key dict to be filled as we add questions
            answer_key = {}

            # Generate questions for the exam based on template specification
            spec_cells = template.specification_cells.all()
            question_order = 1
            total_questions_added = 0

            for cell in spec_cells:
                # Get required number of questions for this cell
                questions = Question.objects.filter(
                    topic=cell.topic,
                    bloom_level=cell.bloom_level,
                    created_by=request.user
                )[:cell.question_count]

                # Add questions to exam
                for question in questions:
                    from .models import ExamQuestion
                    ExamQuestion.objects.create(
                        exam=exam,
                        question=question,
                        order=question_order
                    )

                    # Build answer key entry for this question
                    try:
                        qtype = question.question_type
                        entry = {
                            'question_id': question.id,
                            'type': qtype,
                            'correct_choices': [],
                            'correct_text': None
                        }

                        if qtype in ['mcq', 'tf']:
                            # collect correct choice letters (could be multiple)
                            correct_letters = list(question.choices.filter(is_correct=True).values_list('choice_letter', flat=True))
                            entry['correct_choices'] = list(correct_letters)
                        else:
                            # For short/long answer include canonical answer if available on the Question
                            entry['correct_text'] = getattr(question, 'answer_text', None)

                        answer_key[str(question_order)] = entry
                    except Exception:
                        # Don't break generation if answer key collection fails; continue
                        pass
                    question_order += 1
                    total_questions_added += 1

            if total_questions_added == 0:
                messages.warning(request, f'Exam "{exam.title}" was created but no questions were added. Please ensure you have questions matching the template specification.')
            else:
                messages.success(request, f'Exam "{exam.title}" generated successfully with {total_questions_added} questions!')

            # Save answer key to exam (if any entries were collected)
            try:
                if answer_key:
                    exam.answer_key = answer_key
                    exam.save()
            except Exception:
                # non-fatal: continue even if answer key couldn't be saved
                pass

            return redirect('exams:generate_exam')

        except Exception as e:
            messages.error(request, f'Error generating exam: {str(e)}')
            return redirect('exams:generate_exam')

    # For GET requests, show the form
    templates = TestTemplate.objects.filter(created_by=request.user)
    recent_exams = Exam.objects.filter(created_by=request.user).order_by('-created_at')[:5]  # Last 5 exams
    
    # Add topic percentage information to recent exams
    for exam in recent_exams:
        # Get the template specification cells
        spec_cells = exam.template.specification_cells.all()
        
        # Calculate topic percentages
        topic_stats = {}
        total_questions_required = 0
        
        # First pass: calculate totals per topic
        for cell in spec_cells:
            topic_name = cell.topic.name
            if topic_name not in topic_stats:
                topic_stats[topic_name] = {
                    'required': 0,
                    'percentage': 0
                }
            topic_stats[topic_name]['required'] += cell.question_count
            total_questions_required += cell.question_count
        
        # Calculate percentages for each topic
        for topic_name, stats in topic_stats.items():
            if total_questions_required > 0:
                stats['percentage'] = round((stats['required'] / total_questions_required) * 100, 1)
            else:
                stats['percentage'] = 0
        
        # Attach topic stats to exam object
        exam.topic_stats = topic_stats
    
    # Get instructor's courses for optional linking
    courses = Course.objects.filter(instructor=request.user).order_by('title')
    
    return render(request, 'exams/generate_exam.html', {
        'templates': templates,
        'recent_exams': recent_exams,
        'courses': courses
    })

@login_required
def generate_exam(request):
    """Legacy view - redirect to generate_exam_page"""
    return redirect('exams:generate_exam')

@login_required
def delete_exam(request, exam_id):
    """Delete an exam and all related data"""
    if request.method == 'POST':
        try:
            # Get the exam and verify it belongs to the current user
            exam = get_object_or_404(Exam, id=exam_id, created_by=request.user)
            
            # Check if there are any attempts for this exam
            attempts_count = exam.attempts.count()
            
            # Check if force delete is requested
            force_delete = request.POST.get('force_delete', 'false').lower() == 'true'
            
            if attempts_count > 0 and not force_delete:
                # Show detailed error with option to force delete
                attempts = exam.attempts.select_related('student').all()
                student_names = [attempt.student.get_full_name() or attempt.student.username for attempt in attempts]
                
                error_message = f'Cannot delete "{exam.title}" - it has {attempts_count} student attempt(s) from: {", ".join(student_names)}. '
                error_message += f'<a href="/exams/submissions/{exam.id}/all/" class="text-blue-600 hover:text-blue-800 underline">View the attempts first</a> '
                error_message += f'or <button onclick="confirmForceDeleteExam({exam.id}, \'{exam.title}\')" class="text-red-600 hover:text-red-800 underline bg-transparent border-none cursor-pointer font-medium">force delete this exam and all attempts</button>.'
                
                messages.error(request, mark_safe(error_message))
                return redirect('exams:generate_exam')
            
            # Store exam title for success message
            exam_title = exam.title
            
            # If force delete, remove attempts first
            if force_delete and attempts_count > 0:
                attempts_deleted = attempts_count
                exam.attempts.all().delete()
            else:
                attempts_deleted = 0
            
            # Delete related data first
            # Delete exam tokens
            tokens_deleted = exam.tokens.count()
            exam.tokens.all().delete()
            
            # Delete exam questions (relationship entries)
            exam_questions_deleted = exam.exam_questions.count()
            exam.exam_questions.all().delete()
            
            # Finally delete the exam itself
            exam.delete()
            
            # Prepare success message
            delete_summary = [f'Exam "{exam_title}" deleted successfully']
            if attempts_deleted > 0:
                delete_summary.append(f'{attempts_deleted} student attempt(s) deleted')
            if tokens_deleted > 0:
                delete_summary.append(f'{tokens_deleted} token(s) deleted')
            if exam_questions_deleted > 0:
                delete_summary.append(f'{exam_questions_deleted} exam question(s) deleted')
                
            messages.success(request, '. '.join(delete_summary) + '.')
            
        except Exception as e:
            error_message = f'Error deleting exam: {str(e)}'
            messages.error(request, error_message)
    
    # Always redirect back to exam generation page
    return redirect('exams:generate_exam')

@login_required
def validate_template_for_generation(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            template_id = data.get('template_id')
            
            # Get the template
            template = get_object_or_404(TestTemplate, id=template_id, created_by=request.user)
            
            # Check if template has specification cells
            spec_cells = template.specification_cells.all()
            if not spec_cells.exists():
                return JsonResponse({'valid': False, 'error': 'Template has no specification cells'}, status=200)
            
            # Validate that there are enough questions for each cell
            validation_results = []
            is_valid = True
            
            for cell in spec_cells:
                # Count available questions for this cell (belonging to the user)
                question_count = cell.topic.questions.filter(
                    bloom_level=cell.bloom_level,
                    created_by=request.user
                ).count()
                
                if question_count < cell.question_count:
                    is_valid = False
                    validation_results.append({
                        'topic': cell.topic.name,
                        'bloom_level': cell.bloom_level.name,
                        'required': cell.question_count,
                        'available': question_count,
                        'status': 'insufficient'
                    })
                else:
                    validation_results.append({
                        'topic': cell.topic.name,
                        'bloom_level': cell.bloom_level.name,
                        'required': cell.question_count,
                        'available': question_count,
                        'status': 'sufficient'
                    })
            
            return JsonResponse({
                'valid': is_valid,
                'template_id': template_id,
                'validation_results': validation_results
            }, status=200)
            
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)

@csrf_exempt
def generate_tokens(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            exam_id = data.get('exam_id')
            students_data = data.get('students', [])
            expires_in_hours = data.get('expires_in_hours', 24)
            
            # Enforce authentication and ownership: only admins or the exam creator can generate tokens
            if not request.user.is_authenticated:
                return JsonResponse({'error': 'Authentication required'}, status=403)

            if request.user.role == 'admin':
                exam = get_object_or_404(Exam, id=exam_id)
            else:
                exam = get_object_or_404(Exam, id=exam_id, created_by=request.user)
            
            # Generate tokens for each student
            tokens = []
            import uuid
            from datetime import timedelta
            
            for student_data in students_data:
                student_id = student_data.get('id')
                try:
                    student = User.objects.get(id=student_id)
                except User.DoesNotExist:
                    continue  # Skip if student not found

                # Check if token already exists for this exam-student combination
                existing_token = ExamToken.objects.filter(
                    exam=exam,
                    student=student
                ).first()

                if existing_token:
                    # Update existing token with new expiration time
                    existing_token.expires_at = timezone.now() + timedelta(hours=expires_in_hours)
                    existing_token.is_used = False  # Reset used status
                    existing_token.save()

                    tokens.append({
                        'token': existing_token.token,
                        'student_id': student.id,
                        'expires_at': existing_token.expires_at.isoformat(),
                        'status': 'updated'
                    })
                else:
                    # Generate unique token
                    token_str = str(uuid.uuid4())

                    # Calculate expiration time
                    expires_at = timezone.now() + timedelta(hours=expires_in_hours)

                    # Create new token
                    token = ExamToken.objects.create(
                        exam=exam,
                        student=student,
                        token=token_str,
                        expires_at=expires_at
                    )

                    tokens.append({
                        'token': token.token,
                        'student_id': student.id,
                        'expires_at': token.expires_at.isoformat(),
                        'status': 'created'
                    })
            
            return JsonResponse({
                'exam_id': exam_id,
                'tokens': tokens
            }, status=201)
            
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)

@csrf_exempt
def validate_template_api(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            template_id = data.get('template_id')
            
            # Get the template
            try:
                template = TestTemplate.objects.get(id=template_id)
            except TestTemplate.DoesNotExist:
                return JsonResponse({'valid': False, 'error': 'Template not found'}, status=404)
            
            # Check if template has specification cells
            spec_cells = template.specification_cells.all()
            if not spec_cells.exists():
                return JsonResponse({'valid': False, 'error': 'Template has no specification cells'}, status=200)
            
            # Validate that there are enough questions for each cell
            validation_results = []
            is_valid = True
            
            for cell in spec_cells:
                # Count available questions for this cell (belonging to the template creator)
                question_count = cell.topic.questions.filter(
                    bloom_level=cell.bloom_level,
                    created_by=template.created_by
                ).count()
                
                if question_count < cell.question_count:
                    is_valid = False
                    validation_results.append({
                        'topic': cell.topic.name,
                        'bloom_level': cell.bloom_level.name,
                        'required': cell.question_count,
                        'available': question_count,
                        'status': 'insufficient'
                    })
                else:
                    validation_results.append({
                        'topic': cell.topic.name,
                        'bloom_level': cell.bloom_level.name,
                        'required': cell.question_count,
                        'available': question_count,
                        'status': 'sufficient'
                    })
            
            return JsonResponse({
                'valid': is_valid,
                'template_id': template_id,
                'validation_results': validation_results
            }, status=200)
            
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)

@login_required
def generate_tokens_page(request):
    """Render the token generation page with enhanced student data"""
    exams = Exam.objects.filter(created_by=request.user).order_by('-created_at')

    # Pre-select exam if specified in URL
    selected_exam_id = request.GET.get('exam_id')
    
    # Filter students based on selected exam's course enrollment
    if selected_exam_id:
        try:
            selected_exam = Exam.objects.get(id=selected_exam_id, created_by=request.user)
            
            # If exam is linked to a course, only show enrolled students
            if selected_exam.course:
                # Get students with approved enrollment in this course
                enrolled_student_ids = Enrollment.objects.filter(
                    course=selected_exam.course,
                    status=Enrollment.Status.APPROVED
                ).values_list('student_id', flat=True)
                
                students = User.objects.filter(
                    id__in=enrolled_student_ids,
                    role='student'
                ).select_related().order_by('last_name', 'first_name', 'username')
            else:
                # Exam not linked to course, show all students
                students = User.objects.filter(role='student').select_related().order_by('last_name', 'first_name', 'username')
        except Exam.DoesNotExist:
            # If exam not found, show all students
            students = User.objects.filter(role='student').select_related().order_by('last_name', 'first_name', 'username')
    else:
        # No exam selected, show all students
        students = User.objects.filter(role='student').select_related().order_by('last_name', 'first_name', 'username')

    # Get student statistics for better UX
    total_students = students.count()

    context = {
        'exams': exams,
        'students': students,
        'selected_exam_id': selected_exam_id,
        'total_students': total_students,
    }

    return render(request, 'exams/generate_tokens.html', context)

@login_required
def generate_exam_tokens(request):
    """Generate tokens for students to access an exam"""
    if request.method == 'POST':
        try:
            exam_id = request.POST.get('exam_id')
            student_ids = request.POST.getlist('student_ids')
            expires_in_hours = int(request.POST.get('expires_in_hours', 24))
            
            # Enforce ownership: admin may act on any exam, otherwise exam must belong to the current user
            if request.user.role == 'admin':
                exam = get_object_or_404(Exam, id=exam_id)
            else:
                exam = get_object_or_404(Exam, id=exam_id, created_by=request.user)
            
            # Generate tokens for each student
            tokens = []
            import uuid
            from datetime import timedelta
            
            for student_id in student_ids:
                try:
                    student = User.objects.get(id=student_id)
                except User.DoesNotExist:
                    continue  # Skip if student not found

                # Check if token already exists for this exam-student combination
                existing_token = ExamToken.objects.filter(
                    exam=exam,
                    student=student
                ).first()

                if existing_token:
                    # Update existing token with new expiration time
                    existing_token.expires_at = timezone.now() + timedelta(hours=expires_in_hours)
                    existing_token.is_used = False  # Reset used status
                    existing_token.save()

                    tokens.append({
                        'token': existing_token.token,
                        'student_id': student.id,
                        'expires_at': existing_token.expires_at.isoformat(),
                        'status': 'updated'
                    })
                else:
                    # Generate unique token
                    token_str = str(uuid.uuid4())

                    # Calculate expiration time
                    expires_at = timezone.now() + timedelta(hours=expires_in_hours)

                    # Create new token
                    token = ExamToken.objects.create(
                        exam=exam,
                        student=student,
                        token=token_str,
                        expires_at=expires_at
                    )

                    tokens.append({
                        'token': token.token,
                        'student_id': student.id,
                        'expires_at': token.expires_at.isoformat(),
                        'status': 'created'
                    })
            
            return JsonResponse({
                'exam_id': exam_id,
                'tokens': tokens
            }, status=201)
            
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)

@login_required
def validate_template_for_generation(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            template_id = data.get('template_id')
            
            # Get the template
            template = get_object_or_404(TestTemplate, id=template_id, created_by=request.user)
            
            # Check if template has specification cells
            spec_cells = template.specification_cells.all()
            if not spec_cells.exists():
                return JsonResponse({'valid': False, 'error': 'Template has no specification cells'}, status=200)
            
            # Group cells by topic to calculate percentages
            topic_stats = {}
            total_questions_required = 0
            
            # First pass: calculate totals per topic
            for cell in spec_cells:
                topic_name = cell.topic.name
                if topic_name not in topic_stats:
                    topic_stats[topic_name] = {
                        'required': 0,
                        'available': 0,
                        'cells': []
                    }
                topic_stats[topic_name]['required'] += cell.question_count
                total_questions_required += cell.question_count
                
                # Count available questions for this cell
                available_for_cell = cell.topic.questions.filter(
                    bloom_level=cell.bloom_level,
                    created_by=request.user
                ).count()
                
                topic_stats[topic_name]['available'] += available_for_cell
                
                # Store cell details
                topic_stats[topic_name]['cells'].append({
                    'bloom_level': cell.bloom_level.name,
                    'required': cell.question_count,
                    'available': available_for_cell
                })
            
            # Calculate percentages for each topic
            for topic_name, stats in topic_stats.items():
                if total_questions_required > 0:
                    stats['percentage'] = round((stats['required'] / total_questions_required) * 100, 1)
                else:
                    stats['percentage'] = 0
            
            # Validate that there are enough questions for each cell
            validation_results = []
            is_valid = True
            
            for cell in spec_cells:
                # Count available questions for this cell (belonging to the user)
                question_count = cell.topic.questions.filter(
                    bloom_level=cell.bloom_level,
                    created_by=request.user
                ).count()
                
                if question_count < cell.question_count:
                    is_valid = False
                    validation_results.append({
                        'topic': cell.topic.name,
                        'bloom_level': cell.bloom_level.name,
                        'required': cell.question_count,
                        'available': question_count,
                        'status': 'insufficient'
                    })
                else:
                    validation_results.append({
                        'topic': cell.topic.name,
                        'bloom_level': cell.bloom_level.name,
                        'required': cell.question_count,
                        'available': question_count,
                        'status': 'sufficient'
                    })
            
            return JsonResponse({
                'valid': is_valid,
                'template_id': template_id,
                'validation_results': validation_results,
                'topic_stats': topic_stats,
                'total_questions_required': total_questions_required
            }, status=200)
            
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)


@login_required
def generate_exam_tokens(request):
    """Generate tokens for students to access an exam"""
    if request.method == 'POST':
        try:
            exam_id = request.POST.get('exam_id')
            student_ids = request.POST.getlist('student_ids')
            expires_in_hours = int(request.POST.get('expires_in_hours', 24))

            # Validate input
            if not exam_id:
                messages.error(request, 'Please select an exam.')
                return redirect('exams:generate_tokens_page')

            if not student_ids:
                messages.error(request, 'Please select at least one student.')
                return redirect('exams:generate_tokens_page')

            # Get the exam
            exam = get_object_or_404(Exam, id=exam_id, created_by=request.user)
            
            # Generate tokens for each student
            tokens = []
            import uuid
            from datetime import datetime, timedelta
            
            for student_id in student_ids:
                try:
                    student = User.objects.get(id=student_id, role='student')
                except User.DoesNotExist:
                    continue  # Skip if student not found

                # Check if token already exists for this exam-student combination
                existing_token = ExamToken.objects.filter(
                    exam=exam,
                    student=student
                ).first()

                if existing_token:
                    # Update existing token with new expiration time
                    existing_token.expires_at = timezone.now() + timedelta(hours=expires_in_hours)
                    existing_token.is_used = False  # Reset used status
                    existing_token.save()

                    tokens.append({
                        'token': existing_token.token,
                        'student_name': student.get_full_name() or student.username,
                        'expires_at': existing_token.expires_at,
                        'status': 'updated'
                    })
                else:
                    # Generate unique token
                    token_str = str(uuid.uuid4())

                    # Calculate expiration time
                    expires_at = timezone.now() + timedelta(hours=expires_in_hours)

                    # Create new token
                    token = ExamToken.objects.create(
                        exam=exam,
                        student=student,
                        token=token_str,
                        expires_at=expires_at
                    )

                    tokens.append({
                        'token': token.token,
                        'student_name': student.get_full_name() or student.username,
                        'expires_at': token.expires_at,
                        'status': 'created'
                    })
            
            # Count created vs updated tokens
            created_count = sum(1 for t in tokens if t.get('status') == 'created')
            updated_count = sum(1 for t in tokens if t.get('status') == 'updated')

            if created_count > 0 and updated_count > 0:
                messages.success(request, f'Successfully processed {len(tokens)} tokens for {exam.title}: {created_count} created, {updated_count} updated')
            elif created_count > 0:
                messages.success(request, f'Successfully created {created_count} new tokens for {exam.title}')
            elif updated_count > 0:
                messages.success(request, f'Successfully updated {updated_count} existing tokens for {exam.title}')
            else:
                messages.info(request, f'No tokens were processed for {exam.title}')

            # Redirect to the token list page instead of rendering a separate template
            return redirect('exams:list_exam_tokens')
            
        except Exception as e:
            messages.error(request, f'Error generating tokens: {str(e)}')
            return redirect('exams:generate_tokens_page')
    
    # For GET requests, show the form
    exams = Exam.objects.filter(created_by=request.user)
    students = User.objects.filter(role='student')
    return render(request, 'exams/generate_tokens.html', {
        'exams': exams,
        'students': students
    })

@login_required
def enter_token(request):
    """Page for students to enter an exam token"""
    if request.method == 'POST':
        token = request.POST.get('token')
        if token:
            return redirect('exams:access_exam', token=token)
        else:
            messages.error(request, 'Please enter a valid token.')
    
    return render(request, 'exams/enter_token.html')

def access_exam(request, token):
    """Allow students to access an exam using a token"""
    try:
        # Get the exam token
        exam_token = get_object_or_404(ExamToken, token=token)
        
        # Check if token is expired
        if exam_token.expires_at < timezone.now():
            messages.error(request, 'This exam token has expired.')
            return render(request, 'exams/token_expired.html')
        
        # Check enrollment if exam has a course
        from .enrollment_helpers import check_enrollment_for_exam
        is_enrolled, enrollment_error = check_enrollment_for_exam(request.user, exam_token.exam)
        if not is_enrolled:
            messages.error(request, enrollment_error)
            return render(request, 'exams/unauthorized.html', {'error_message': enrollment_error})
        
        # Check if token is already used
        if exam_token.is_used:
            # Check if this student already has an attempt for this exam
            existing_attempt = ExamAttempt.objects.filter(
                exam=exam_token.exam,
                student=request.user
            ).first()
            
            if existing_attempt:
                if existing_attempt.is_submitted:
                    messages.info(request, 'You have already completed this exam.')
                    return redirect('exams:exam_results', attempt_id=existing_attempt.id)
                else:
                    messages.info(request, 'Continuing your existing exam attempt.')
                    return redirect('exams:take_exam', attempt_id=existing_attempt.id)
            else:
                messages.error(request, 'This exam token has already been used.')
                return render(request, 'exams/token_used.html')
        
        # Check if user is authorized to use this token
        if request.user != exam_token.student:
            messages.error(request, 'You are not authorized to use this exam token.')
            return render(request, 'exams/unauthorized.html')
        
        # If this is a GET request, show the exam confirmation page
        if request.method == 'GET':
            # Check if student already has an attempt for this exam
            existing_attempt = ExamAttempt.objects.filter(
                exam=exam_token.exam,
                student=request.user
            ).first()
            
            return render(request, 'exams/access_exam.html', {
                'exam': exam_token.exam,
                'token': exam_token,
                'existing_attempt': existing_attempt
            })
        
        # If this is a POST request, start the exam
        elif request.method == 'POST':
            # Check if student already has an attempt for this exam
            existing_attempt = ExamAttempt.objects.filter(
                exam=exam_token.exam,
                student=request.user
            ).first()
            
            if existing_attempt:
                # If attempt exists and is not submitted, continue with existing attempt
                if not existing_attempt.is_submitted:
                    # Mark token as used if not already
                    if not exam_token.is_used:
                        exam_token.is_used = True
                        exam_token.save()
                    
                    # Redirect to existing exam attempt
                    return redirect('exams:take_exam', attempt_id=existing_attempt.id)
                else:
                    # If attempt is already submitted, show error
                    messages.error(request, 'You have already completed this exam.')
                    return redirect('exams:exam_results', attempt_id=existing_attempt.id)
            else:
                # Create new exam attempt
                attempt = ExamAttempt.objects.create(
                    exam=exam_token.exam,
                    student=request.user
                )
                
                # Mark token as used
                exam_token.is_used = True
                exam_token.save()
                
                # Redirect to exam interface
                return redirect('exams:take_exam', attempt_id=attempt.id)
            
    except ExamToken.DoesNotExist:
        messages.error(request, 'Invalid exam token.')
        return render(request, 'exams/invalid_token.html')

@login_required
def take_exam(request, attempt_id):
    """Display the exam interface for a student to take the exam"""
    attempt = get_object_or_404(ExamAttempt, id=attempt_id, student=request.user)
    
    # Check if exam is already submitted
    if attempt.is_submitted:
        messages.error(request, 'This exam has already been submitted.')
        return render(request, 'exams/exam_submitted.html')
    
    # Get questions for this exam from the exam_questions relationship
    exam_questions = attempt.exam.exam_questions.select_related('question__topic', 'question__bloom_level').prefetch_related('question__choices').order_by('order')
    questions = [eq.question for eq in exam_questions]
    
    # If no questions found
    if not questions:
        messages.error(request, 'No questions available for this exam.')
        return render(request, 'exams/no_questions.html')
    
    # Handle form submission
    if request.method == 'POST':
        # Check for proctoring violations
        proctoring_violation = request.POST.get('proctoring_violation')
        proctoring_violations = request.POST.get('proctoring_violations')  # New: Multiple violations
        tab_violations = request.POST.get('tab_violations')  # New: Tab switching violations
        force_terminated = request.POST.get('force_terminated', 'false').lower() == 'true'
        
        violation_instance = None
        total_violation_deduction = 0
        
        # Process single violation (legacy support)
        if proctoring_violation:
            import json
            try:
                violation_data = json.loads(proctoring_violation)
                
                violation_instance = ProctoringViolation.objects.create(
                    attempt=attempt,
                    violation_type=violation_data.get('type', 'other'),
                    reason=violation_data.get('reason', 'Unknown violation'),
                    is_exam_terminated=force_terminated
                )
                violation_instance.set_violation_data_dict(violation_data)
                violation_instance.save()
                
                print(f"Proctoring violation recorded: {violation_data}")
            except json.JSONDecodeError:
                print(f"Invalid violation data: {proctoring_violation}")
        
        # Process multiple violations with grade deduction
        if proctoring_violations:
            import json
            try:
                violations_data = json.loads(proctoring_violations)
                violations_list = violations_data.get('violations', [])
                total_violation_deduction = violations_data.get('total_deduction', 0)
                
                # Create violation records
                for violation in violations_list:
                    violation_obj = ProctoringViolation.objects.create(
                        attempt=attempt,
                        violation_type=violation.get('type', 'multiple_persons'),
                        reason=f"Multiple persons detected ({violation.get('personCount', 'unknown')} persons)",
                        is_exam_terminated=False,
                        grade_deduction=violation.get('deduction', 5)
                    )
                    violation_obj.set_violation_data_dict(violation)
                    violation_obj.save()
                
                print(f"Multiple violations recorded: {len(violations_list)} violations, {total_violation_deduction}% total deduction")
                
            except json.JSONDecodeError:
                print(f"Invalid violations data: {proctoring_violations}")
        
        # Process tab switching violations
        if tab_violations:
            import json
            try:
                tab_violations_data = json.loads(tab_violations)
                violations_list = tab_violations_data.get('violations', [])
                tab_deduction = tab_violations_data.get('total_deduction', 0)
                total_violation_deduction += tab_deduction
                
                # Create violation records for tab switching
                for violation in violations_list:
                    violation_obj = ProctoringViolation.objects.create(
                        attempt=attempt,
                        violation_type=violation.get('type', 'tab_switch'),
                        reason=violation.get('reason', 'Tab switching detected'),
                        is_exam_terminated=force_terminated,
                        grade_deduction=violation.get('deduction', 2)
                    )
                    violation_obj.set_violation_data_dict(violation)
                    violation_obj.save()
                
                print(f"Tab violations recorded: {len(violations_list)} violations, {tab_deduction}% deduction")
                
            except json.JSONDecodeError:
                print(f"Invalid tab violations data: {tab_violations}")
        
        # Process answers and store submitted values on AttemptItem
        for question in questions:
            answer_key = f'question_{question.id}'
            if answer_key in request.POST:
                submitted = request.POST[answer_key]

                # Create or update attempt item
                attempt_item, created = AttemptItem.objects.get_or_create(
                    attempt=attempt,
                    question=question,
                    defaults={'answer_text': submitted}
                )
                if not created:
                    attempt_item.answer_text = submitted

                # For MCQ/T&F try to set answer_choice if submitted value is a letter or maps to a choice
                if question.question_type in ['mcq', 'tf']:
                    # normalize
                    s = (submitted or '').strip()
                    chosen_letter = ''
                    # if it looks like a letter (A,B,C) use that
                    if len(s) <= 3 and s.upper().isalpha():
                        chosen_letter = s.upper()
                    else:
                        # try to map text to a choice letter
                        for ch in question.choices.all():
                            if (ch.choice_text or '').strip().lower() == s.lower() or (ch.choice_letter or '').strip().lower() == s.lower():
                                chosen_letter = ch.choice_letter
                                break

                    if chosen_letter:
                        attempt_item.answer_choice = chosen_letter

                # For SA/LA we store answer_text; instructor will review
                attempt_item.save()

        # After storing submitted answers, attempt to auto-grade using stored exam.answer_key
        try:
            attempt.auto_grade_mcq()
        except Exception as e:
            # Non-fatal - log or attach note
            print(f"Auto-grading failed: {e}")
        
        # Mark as submitted
        attempt.is_submitted = True
        attempt.completed_at = timezone.now()
        
        # Calculate preliminary score for auto-graded questions
        # Check if all questions are auto-gradable (MCQ/T&F)
        all_questions_auto_gradable = all(
            q.question_type in ['mcq', 'tf'] for q in questions
        )

        # Compute total and earned points for auto-gradable questions
        total_auto_points = 0.0
        earned_auto_points = 0.0
        for q in questions:
            if q.question_type in ['mcq', 'tf']:
                # question.points should be numeric; coerce to float
                try:
                    total_auto_points += float(q.points)
                except Exception:
                    # fallback if points missing or non-numeric
                    total_auto_points += 0.0

                # Find the corresponding AttemptItem (if any) and add awarded points
                try:
                    item = attempt.items.filter(question=q).first()
                    if item and item.points_awarded is not None:
                        earned_auto_points += float(item.points_awarded)
                except Exception:
                    # ignore missing items
                    pass
        
        if all_questions_auto_gradable and total_auto_points > 0:
            # All questions are auto-gradable, set final score
            preliminary_score = (earned_auto_points / total_auto_points) * 100
            
            # Apply violation deductions
            final_score = max(0, preliminary_score - total_violation_deduction)
            attempt.score = round(final_score, 2)
            attempt.is_graded = True  # Mark as fully graded since all questions are auto-gradable
        elif total_auto_points > 0:
            # Partial auto-grading - some questions need instructor review
            # Set preliminary score for auto-graded portion
            auto_score_percentage = (earned_auto_points / total_auto_points) * 100 if total_auto_points > 0 else 0
            attempt.score = None  # Will be calculated after instructor grades remaining questions
            attempt.is_graded = False  # Still needs instructor review
        else:
            # No auto-gradable questions - all need instructor review
            attempt.score = None
            attempt.is_graded = False
        
        # Add proctoring violation info to attempt if present
        if violation_instance:
            # Add violation summary to the first attempt item's instructor notes
            first_item = attempt.items.first()
            if first_item:
                violation_note = f"⚠️ PROCTORING VIOLATION: {violation_instance.get_violation_type_display()}\nReason: {violation_instance.reason}\nTimestamp: {violation_instance.timestamp}\nTerminated: {'Yes' if violation_instance.is_exam_terminated else 'No'}"
                if first_item.instructor_notes:
                    first_item.instructor_notes += f"\n\n{violation_note}"
                else:
                    first_item.instructor_notes = violation_note
                first_item.save()
        
        # Try to auto-grade if possible (for now, we'll just save without scoring)
        # In a real implementation, this would auto-grade MCQs
        attempt.save()
        
        if force_terminated:
            messages.warning(request, 'Exam was terminated due to proctoring violation and has been automatically submitted.')
        else:
            if all_questions_auto_gradable:
                messages.success(request, f'Exam submitted successfully! Your score: {attempt.score}%')
            elif total_auto_points > 0:
                auto_graded_count = sum(1 for q in questions if q.question_type in ['mcq', 'tf'])
                review_count = len(questions) - auto_graded_count
                messages.success(request, f'Exam submitted successfully! {auto_graded_count} questions auto-graded, {review_count} questions under instructor review.')
            else:
                messages.success(request, 'Exam submitted successfully! All answers are under instructor review.')
        
        return redirect('exams:exam_results', attempt_id=attempt.id)
    
    return render(request, 'exams/take_exam.html', {
        'attempt': attempt,
        'questions': questions,
        'duration': attempt.exam.duration_minutes
    })

@login_required
def exam_results(request, attempt_id):
    """Display exam results to the student"""
    attempt = get_object_or_404(ExamAttempt, id=attempt_id, student=request.user)
    
    # Check if exam is submitted
    if not attempt.is_submitted:
        messages.error(request, 'This exam has not been submitted yet.')
        return redirect('exams:take_exam', attempt_id=attempt_id)
    
    # Calculate score if not already set and attempt is graded
    if attempt.is_graded and attempt.score is None:
        attempt.score = attempt.calculate_score()
        attempt.save()
    
    # Get attempt items
    attempt_items = attempt.items.all()
    
    return render(request, 'exams/exam_results.html', {
        'attempt': attempt,
        'attempt_items': attempt_items
    })

@login_required
def student_dashboard(request):
    """Display the student dashboard"""
    # Get exams where the student has unused tokens
    available_exams_count = Exam.objects.filter(
        tokens__student=request.user,
        tokens__is_used=False,
        tokens__expires_at__gt=timezone.now()
    ).distinct().count()
    
    # Get exams where the student has attempts
    completed_exams_count = Exam.objects.filter(
        attempts__student=request.user
    ).distinct().count()
    
    # Calculate average score
    attempts = ExamAttempt.objects.filter(student=request.user, score__isnull=False)
    avg_score = 0
    if attempts.exists():
        avg_score = attempts.aggregate(Avg('score'))['score__avg']
    
    # Get recent attempts
    recent_attempts = ExamAttempt.objects.filter(
        student=request.user
    ).select_related('exam').order_by('-completed_at')[:5]
    
    return render(request, 'accounts/student_dashboard.html', {
        'available_exams_count': available_exams_count,
        'completed_exams_count': completed_exams_count,
        'avg_score': avg_score,
        'recent_attempts': recent_attempts
    })

@login_required
def student_exams(request):
    """Display list of exams available to the student"""
    # Get exams where the student has unused tokens
    available_exams = Exam.objects.filter(
        tokens__student=request.user,
        tokens__is_used=False,
        tokens__expires_at__gt=timezone.now()
    ).distinct()
    
    # Get exams where the student has attempts
    attempted_exams = Exam.objects.filter(
        attempts__student=request.user
    ).distinct()
    
    # Prepare attempted exams with their attempts
    attempted_exams_with_attempts = []
    for exam in attempted_exams:
        attempts = exam.attempts.filter(student=request.user)
        attempted_exams_with_attempts.append({
            'exam': exam,
            'attempts': attempts
        })
    
    return render(request, 'exams/student_exams.html', {
        'available_exams': available_exams,
        'attempted_exams_with_attempts': attempted_exams_with_attempts
    })

@login_required
def student_performance(request):
    """Display student performance analytics and statistics"""
    if request.user.role != 'student':
        messages.error(request, 'Access denied. This page is for students only.')
        return redirect('home')

    # Get all attempts for this student
    attempts = ExamAttempt.objects.filter(
        student=request.user,
        is_submitted=True
    ).select_related('exam').order_by('-completed_at')

    # Calculate performance statistics
    total_attempts = attempts.count()
    graded_attempts = attempts.filter(is_graded=True)
    graded_count = graded_attempts.count()

    # Calculate average score
    if graded_count > 0:
        scores = [attempt.score for attempt in graded_attempts if attempt.score is not None]
        average_score = sum(scores) / len(scores) if scores else 0
        highest_score = max(scores) if scores else 0
        lowest_score = min(scores) if scores else 0
    else:
        average_score = 0
        highest_score = 0
        lowest_score = 0

    # Get recent performance (last 5 attempts)
    recent_attempts = attempts[:5]

    # Performance by subject/topic (if available)
    from collections import defaultdict
    topic_performance = defaultdict(list)

    for attempt in graded_attempts:
        if attempt.score is not None:
            # Get topics from exam questions
            exam_questions = attempt.exam.exam_questions.select_related('question__topic').all()
            topics = set(eq.question.topic.name for eq in exam_questions if eq.question.topic)
            for topic in topics:
                topic_performance[topic].append(attempt.score)

    # Calculate average by topic
    topic_averages = {}
    for topic, scores in topic_performance.items():
        topic_averages[topic] = sum(scores) / len(scores) if scores else 0

    context = {
        'total_attempts': total_attempts,
        'graded_count': graded_count,
        'pending_count': total_attempts - graded_count,
        'average_score': round(average_score, 1),
        'highest_score': highest_score,
        'lowest_score': lowest_score,
        'recent_attempts': recent_attempts,
        'topic_averages': dict(sorted(topic_averages.items(), key=lambda x: x[1], reverse=True)),
        'attempts': attempts[:10]  # Show last 10 attempts
    }

    return render(request, 'exams/student_performance.html', context)

@login_required
def student_history(request):
    """Display complete exam history for the student"""
    if request.user.role != 'student':
        messages.error(request, 'Access denied. This page is for students only.')
        return redirect('home')

    # Get all attempts for this student with pagination
    attempts = ExamAttempt.objects.filter(
        student=request.user,
        is_submitted=True
    ).select_related('exam').order_by('-completed_at')

    # Get all tokens (used and unused)
    tokens = ExamToken.objects.filter(
        student=request.user
    ).select_related('exam').order_by('-created_at')

    # Separate used and unused tokens
    used_tokens = tokens.filter(is_used=True)
    unused_tokens = tokens.filter(is_used=False)

    # Get monthly statistics
    from django.db.models import Count
    from django.db.models.functions import TruncMonth

    monthly_stats = attempts.annotate(
        month=TruncMonth('completed_at')
    ).values('month').annotate(
        count=Count('id')
    ).order_by('-month')[:12]  # Last 12 months

    context = {
        'attempts': attempts,
        'used_tokens': used_tokens,
        'unused_tokens': unused_tokens,
        'monthly_stats': monthly_stats,
        'total_attempts': attempts.count(),
        'total_tokens': tokens.count(),
    }

    return render(request, 'exams/student_history.html', context)

@login_required
def list_exam_tokens(request):
    """Display list of exam tokens generated by the instructor, grouped by exam"""
    from django.utils import timezone
    from collections import defaultdict

    # Get tokens generated by the instructor for their exams
    tokens = ExamToken.objects.filter(
        exam__created_by=request.user
    ).select_related('exam', 'student').order_by('exam__title', '-created_at')

    # Group tokens by exam
    grouped_tokens = defaultdict(list)
    for token in tokens:
        grouped_tokens[token.exam].append(token)

    # Sort each group's tokens by created_at descending (most recent first)
    # and convert to list of tuples for template
    exam_tokens = []
    for exam, tokens_list in grouped_tokens.items():
        # Sort tokens within each exam group by creation date (newest first)
        sorted_tokens = sorted(tokens_list, key=lambda t: t.created_at, reverse=True)
        exam_tokens.append((exam, sorted_tokens))

    # Sort exam groups by exam creation date (newest exams first)
    exam_tokens.sort(key=lambda x: x[0].created_at, reverse=True)

    return render(request, 'exams/token_list.html', {
        'exam_tokens': exam_tokens,
        'now': timezone.now()
    })

@login_required
def student_my_tokens(request):
    """Display list of exam tokens for the current student"""
    from django.utils import timezone
    from collections import defaultdict

    # Ensure only students can access this view
    if request.user.role != 'student':
        messages.error(request, 'Access denied. This page is for students only.')
        return redirect('accounts:dashboard')

    # Get tokens for the current student
    tokens = ExamToken.objects.filter(
        student=request.user
    ).select_related('exam', 'exam__created_by').order_by('exam__title', '-created_at')

    # Group tokens by exam
    grouped_tokens = defaultdict(list)
    for token in tokens:
        grouped_tokens[token.exam].append(token)

    # Sort each group's tokens by created_at descending (most recent first)
    # and convert to list of tuples for template
    exam_tokens = []
    for exam, tokens_list in grouped_tokens.items():
        # Sort tokens within each exam group by creation date (newest first)
        sorted_tokens = sorted(tokens_list, key=lambda t: t.created_at, reverse=True)
        exam_tokens.append((exam, sorted_tokens))

    # Sort exam groups by exam creation date (newest exams first)
    exam_tokens.sort(key=lambda x: x[0].created_at, reverse=True)

    return render(request, 'exams/student_my_tokens.html', {
        'exam_tokens': exam_tokens,
        'now': timezone.now()
    })

@login_required
def delete_exam_token(request, token_id):
    """Delete a specific exam token"""
    if request.method == 'POST':
        try:
            # Get the token and verify it belongs to the current user's exam
            token = get_object_or_404(ExamToken, id=token_id, exam__created_by=request.user)

            # Check if token has been used
            if token.is_used:
                messages.error(request, f'Cannot delete token for {token.student.get_full_name() or token.student.username} - token has already been used.')
            else:
                student_name = token.student.get_full_name() or token.student.username
                exam_title = token.exam.title
                token.delete()
                messages.success(request, f'Successfully deleted token for {student_name} in {exam_title}.')

        except Exception as e:
            messages.error(request, f'Error deleting token: {str(e)}')

    return redirect('exams:list_exam_tokens')

@login_required
def bulk_delete_exam_tokens(request):
    """Delete multiple exam tokens at once"""
    if request.method == 'POST':
        try:
            # Get the list of token IDs from the form
            token_ids = request.POST.getlist('token_ids')

            if not token_ids:
                messages.error(request, 'No tokens selected for deletion.')
                return redirect('exams:list_exam_tokens')

            # Get tokens that belong to the current user's exams
            tokens = ExamToken.objects.filter(
                id__in=token_ids,
                exam__created_by=request.user
            ).select_related('student', 'exam')

            if not tokens.exists():
                messages.error(request, 'No valid tokens found for deletion.')
                return redirect('exams:list_exam_tokens')

            # Separate used and unused tokens
            used_tokens = []
            unused_tokens = []

            for token in tokens:
                if token.is_used:
                    used_tokens.append(token)
                else:
                    unused_tokens.append(token)

            # Delete unused tokens
            deleted_count = 0
            if unused_tokens:
                for token in unused_tokens:
                    token.delete()
                    deleted_count += 1

            # Prepare success/error messages
            if deleted_count > 0:
                messages.success(request, f'Successfully deleted {deleted_count} token{"s" if deleted_count != 1 else ""}.')

            if used_tokens:
                used_count = len(used_tokens)
                messages.warning(request, f'{used_count} token{"s" if used_count != 1 else ""} could not be deleted because {"they have" if used_count != 1 else "it has"} already been used.')

            if deleted_count == 0 and not used_tokens:
                messages.error(request, 'No tokens were deleted.')

        except Exception as e:
            messages.error(request, f'Error during bulk deletion: {str(e)}')

    return redirect('exams:list_exam_tokens')

@login_required
def check_existing_tokens(request, exam_id):
    """API endpoint to check existing tokens for an exam"""
    if request.headers.get('X-Requested-With') != 'XMLHttpRequest':
        return JsonResponse({'error': 'Invalid request'}, status=400)

    try:
        # Verify the exam belongs to the current user
        exam = get_object_or_404(Exam, id=exam_id, created_by=request.user)

        # Get existing tokens for this exam
        existing_tokens = ExamToken.objects.filter(exam=exam).select_related('student')

        tokens_data = []
        for token in existing_tokens:
            tokens_data.append({
                'student_id': token.student.id,
                'student_name': token.student.get_full_name() or token.student.username,
                'token': token.token,
                'created_at': token.created_at.isoformat(),
                'expires_at': token.expires_at.isoformat(),
                'is_used': token.is_used,
                'is_expired': token.expires_at < timezone.now()
            })

        return JsonResponse({
            'exam_id': exam_id,
            'exam_title': exam.title,
            'existing_tokens': tokens_data,
            'count': len(tokens_data)
        })

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@login_required
def exam_submissions_list(request):
    """Display list of all exam submissions for instructor's exams"""
    # Get all exam attempts for exams created by this instructor
    submissions = ExamAttempt.objects.filter(
        exam__created_by=request.user
    ).select_related('exam', 'student').order_by('-completed_at')
    
    paginator = Paginator(submissions, 10)  # Show 10 submissions per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'exams/submissions_list.html', {
        'page_obj': page_obj
    })

@login_required
def all_exam_submissions(request, exam_id):
    """Display all submissions for a specific exam"""
    # Get the exam and verify it belongs to this instructor
    exam = get_object_or_404(Exam, id=exam_id, created_by=request.user)
    
    # Get all attempts for this exam
    attempts = ExamAttempt.objects.filter(
        exam=exam
    ).select_related('student').order_by('-completed_at')
    
    paginator = Paginator(attempts, 10)  # Show 10 attempts per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'exams/all_exam_submissions.html', {
        'exam': exam,
        'page_obj': page_obj
    })

@login_required
def view_submission(request, attempt_id):
    """Display a specific exam submission with answers and scores"""
    # Get the attempt and verify the exam belongs to this instructor
    attempt = get_object_or_404(
        ExamAttempt, 
        id=attempt_id,
        exam__created_by=request.user
    )
    
    # Get all attempt items (questions and answers)
    attempt_items = attempt.items.select_related('question').all()
    
    if request.method == 'POST':
        # Handle grading submission
        total_points = 0
        earned_points = 0
        
        for item in attempt_items:
            points_awarded = request.POST.get(f'points_awarded_{item.id}')
            instructor_notes = request.POST.get(f'instructor_notes_{item.id}', '')
            
            if points_awarded is not None and points_awarded != '':
                try:
                    points_awarded = float(points_awarded)
                    # Ensure points don't exceed question value
                    max_points = float(item.question.points)
                    points_awarded = min(points_awarded, max_points)
                    
                    item.points_awarded = points_awarded
                    item.instructor_notes = instructor_notes
                    item.save()
                    
                    total_points += max_points
                    earned_points += points_awarded
                except ValueError:
                    # Invalid points value, skip
                    pass
            else:
                # Reset points if empty
                item.points_awarded = None
                item.instructor_notes = instructor_notes
                item.save()
        
        # Calculate and save overall score
        if total_points > 0:
            attempt.score = round((earned_points / total_points) * 100, 2)
        else:
            attempt.score = 0
            
        attempt.is_graded = True
        attempt.save()
        
        messages.success(request, 'Exam graded successfully!')
        return redirect('exams:view_submission', attempt_id=attempt_id)
    
    return render(request, 'exams/view_submission.html', {
        'attempt': attempt,
        'attempt_items': attempt_items
    })

@login_required
def analytics_dashboard(request):
    """Display analytics dashboard for instructors"""
    # Get instructor's exams
    instructor_exams = Exam.objects.filter(created_by=request.user)
    
    # Overall statistics
    total_exams = instructor_exams.count()
    total_tokens = ExamToken.objects.filter(exam__created_by=request.user).count()
    total_submissions = ExamAttempt.objects.filter(exam__created_by=request.user).count()
    
    # Average scores
    avg_score = ExamAttempt.objects.filter(
        exam__created_by=request.user, 
        is_submitted=True, 
        score__isnull=False
    ).aggregate(Avg('score'))['score__avg']
    
    # Recent submissions
    recent_submissions = ExamAttempt.objects.filter(
        exam__created_by=request.user
    ).select_related('exam', 'student').order_by('-completed_at')[:5]
    
    # Exam performance data
    exam_performance = []
    for exam in instructor_exams:
        attempts = exam.attempts.filter(is_submitted=True, score__isnull=False)
        if attempts.exists():
            avg_exam_score = attempts.aggregate(Avg('score'))['score__avg']
            exam_performance.append({
                'exam': exam,
                'avg_score': round(avg_exam_score, 2) if avg_exam_score else 0,
                'submission_count': attempts.count()
            })
    
    # Student performance
    student_performance = ExamAttempt.objects.filter(
        exam__created_by=request.user,
        is_submitted=True,
        score__isnull=False
    ).values('student__username', 'student__first_name', 'student__last_name').annotate(
        avg_score=Avg('score'),
        exam_count=Count('exam')
    ).order_by('-avg_score')[:10]
    
    context = {
        'total_exams': total_exams,
        'total_tokens': total_tokens,
        'total_submissions': total_submissions,
        'avg_score': round(avg_score, 2) if avg_score else 0,
        'recent_submissions': recent_submissions,
        'exam_performance': exam_performance,
        'student_performance': student_performance,
    }
    
    return render(request, 'exams/analytics_dashboard.html', context)

@login_required
def generate_report(request):
    """Generate a report based on selected parameters"""
    if request.method == 'POST':
        report_type = request.POST.get('report_type')
        exam_id = request.POST.get('exam_id')
        format_type = request.POST.get('format_type', 'pdf')
        
        # Redirect to download endpoint
        return redirect('exams:download_report', report_type=report_type)
    
    # GET request - show report generation form
    instructor_exams = Exam.objects.filter(created_by=request.user)
    return render(request, 'exams/generate_report.html', {
        'exams': instructor_exams
    })

@login_required
def download_report(request, report_type):
    """Generate and download a PDF report"""
    # Import ReportLab components
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib import colors
    from reportlab.pdfgen import canvas
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    from io import BytesIO
    import matplotlib
    matplotlib.use('Agg')  # Use non-interactive backend
    import matplotlib.pyplot as plt
    import numpy as np
    
    # Create a BytesIO buffer to receive PDF data
    buffer = BytesIO()
    
    # Create the PDF object
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []
    
    # Title
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        spaceAfter=30,
        alignment=TA_CENTER,
        textColor=colors.blue
    )
    
    title = Paragraph("EXAMTOS Analytics Report", title_style)
    story.append(title)
    story.append(Spacer(1, 12))
    
    # Report generation time
    time_style = ParagraphStyle(
        'ReportTime',
        parent=styles['Normal'],
        fontSize=12,
        spaceAfter=30,
        alignment=TA_CENTER,
        textColor=colors.gray
    )
    
    report_time = Paragraph(f"Generated on: {timezone.now().strftime('%B %d, %Y at %I:%M %p')}", time_style)
    story.append(report_time)
    story.append(Spacer(1, 24))
    
    # Instructor information
    instructor_info = Paragraph(f"Instructor: {request.user.get_full_name() or request.user.username}", styles['Normal'])
    story.append(instructor_info)
    story.append(Spacer(1, 24))
    
    # Get data based on report type
    if report_type == 'overview':
        # Overall statistics
        instructor_exams = Exam.objects.filter(created_by=request.user)
        total_exams = instructor_exams.count()
        total_tokens = ExamToken.objects.filter(exam__created_by=request.user).count()
        total_submissions = ExamAttempt.objects.filter(exam__created_by=request.user).count()
        
        avg_score = ExamAttempt.objects.filter(
            exam__created_by=request.user, 
            is_submitted=True, 
            score__isnull=False
        ).aggregate(Avg('score'))['score__avg']
        
        # Statistics table
        stats_data = [
            ['Metric', 'Value'],
            ['Total Exams', str(total_exams)],
            ['Total Tokens Generated', str(total_tokens)],
            ['Total Submissions', str(total_submissions)],
            ['Average Score', f"{round(avg_score, 2) if avg_score else 0}%"]
        ]
        
        stats_table = Table(stats_data)
        stats_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 14),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(Paragraph("Overview Statistics", styles['Heading2']))
        story.append(Spacer(1, 12))
        story.append(stats_table)
        story.append(Spacer(1, 24))
        
        # Exam performance chart
        exam_performance = []
        exam_names = []
        avg_scores = []
        
        for exam in instructor_exams:
            attempts = exam.attempts.filter(is_submitted=True, score__isnull=False)
            if attempts.exists():
                avg_exam_score = attempts.aggregate(Avg('score'))['score__avg']
                exam_performance.append({
                    'name': exam.title,
                    'avg_score': round(avg_exam_score, 2) if avg_exam_score else 0
                })
                exam_names.append(exam.title[:20] + '...' if len(exam.title) > 20 else exam.title)
                avg_scores.append(round(avg_exam_score, 2) if avg_exam_score else 0)
        
        if exam_performance:
            # Create bar chart
            fig, ax = plt.subplots(figsize=(8, 4))
            y_pos = np.arange(len(exam_names))
            bars = ax.barh(y_pos, avg_scores, color='skyblue')
            ax.set_yticks(y_pos)
            ax.set_yticklabels(exam_names)
            ax.set_xlabel('Average Score (%)')
            ax.set_title('Average Scores by Exam')
            
            # Add value labels on bars
            for i, (bar, score) in enumerate(zip(bars, avg_scores)):
                ax.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height()/2, 
                       f'{score}%', ha='left', va='center')
            
            plt.tight_layout()
            
            # Save chart to buffer
            chart_buffer = BytesIO()
            plt.savefig(chart_buffer, format='png', dpi=300, bbox_inches='tight')
            chart_buffer.seek(0)
            
            # Add chart to PDF
            story.append(Paragraph("Exam Performance", styles['Heading2']))
            story.append(Spacer(1, 12))
            story.append(Image(chart_buffer, width=6*inch, height=3*inch))
            story.append(Spacer(1, 24))
            
            plt.close()
        
        # Student performance table
        student_performance = ExamAttempt.objects.filter(
            exam__created_by=request.user,
            is_submitted=True,
            score__isnull=False
        ).values('student__username', 'student__first_name', 'student__last_name').annotate(
            avg_score=Avg('score'),
            exam_count=Count('exam')
        ).order_by('-avg_score')[:10]
        
        if student_performance:
            student_data = [['Student', 'Average Score', 'Exams Taken']]
            for student in student_performance:
                name = f"{student['student__first_name']} {student['student__last_name']}".strip() or student['student__username']
                student_data.append([
                    name,
                    f"{round(student['avg_score'], 2)}%",
                    str(student['exam_count'])
                ])
            
            student_table = Table(student_data)
            student_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(Paragraph("Top Performing Students", styles['Heading2']))
            story.append(Spacer(1, 12))
            story.append(student_table)
    
    # Build PDF
    doc.build(story)
    
    # Get the value of the BytesIO buffer and write it to the response
    pdf = buffer.getvalue()
    buffer.close()
    
    # Create response
    response = HttpResponse(pdf, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="examtos_report_{report_type}_{timezone.now().strftime("%Y%m%d_%H%M%S")}.pdf"'
    
    return response

@login_required
def print_exam_pdf(request, exam_id):
    """Generate a printable PDF questionnaire for an exam"""
    # Get the exam and verify it belongs to this instructor
    exam = get_object_or_404(Exam, id=exam_id, created_by=request.user)
    
    # Import ReportLab components
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
    from io import BytesIO
    
    # Create a BytesIO buffer to receive PDF data
    buffer = BytesIO()
    
    # Create the PDF object with margins
    doc = SimpleDocTemplate(
        buffer, 
        pagesize=letter,
        rightMargin=72, leftMargin=72,
        topMargin=72, bottomMargin=18
    )
    styles = getSampleStyleSheet()
    story = []
    
    # Custom styles
    title_style = ParagraphStyle(
        'ExamTitle',
        parent=styles['Heading1'],
        fontSize=18,
        spaceAfter=20,
        alignment=TA_CENTER,
        textColor=colors.black,
        fontName='Helvetica-Bold'
    )
    
    subtitle_style = ParagraphStyle(
        'ExamSubtitle',
        parent=styles['Normal'],
        fontSize=12,
        spaceAfter=15,
        alignment=TA_CENTER,
        textColor=colors.grey
    )
    
    question_style = ParagraphStyle(
        'QuestionStyle',
        parent=styles['Normal'],
        fontSize=11,
        spaceAfter=10,
        spaceBefore=15,
        leftIndent=0,
        fontName='Helvetica-Bold'
    )
    
    question_text_style = ParagraphStyle(
        'QuestionTextStyle',
        parent=styles['Normal'],
        fontSize=10,
        spaceAfter=15,
        leftIndent=0,
        alignment=TA_JUSTIFY
    )
    
    choice_style = ParagraphStyle(
        'ChoiceStyle',
        parent=styles['Normal'],
        fontSize=10,
        spaceAfter=5,
        leftIndent=20
    )
    
    # Header Section
    story.append(Paragraph(exam.title.upper(), title_style))
    
    if exam.description:
        story.append(Paragraph(exam.description, subtitle_style))
    
    # Exam Information Table
    exam_info_data = [
        ['Course:', exam.template.name if exam.template else 'N/A'],
        ['Duration:', f"{exam.duration_minutes} minutes"],
        ['Date:', '_' * 20],
        ['Student Name:', '_' * 30],
        ['Student ID:', '_' * 20]
    ]
    
    exam_info_table = Table(exam_info_data, colWidths=[1.5*inch, 4*inch])
    exam_info_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
        ('ALIGN', (1, 0), (1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('RIGHTPADDING', (0, 0), (0, -1), 10),
        ('LEFTPADDING', (1, 0), (1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    
    story.append(exam_info_table)
    story.append(Spacer(1, 24))
    
    # Instructions Section
    instructions_style = ParagraphStyle(
        'Instructions',
        parent=styles['Normal'],
        fontSize=10,
        spaceAfter=20,
        leftIndent=0,
        alignment=TA_JUSTIFY
    )
    
    instructions_text = '''
    <b>INSTRUCTIONS:</b><br/>
    1. Read each question carefully before answering.<br/>
    2. For multiple choice questions, select the best answer.<br/>
    3. Write your answers clearly and legibly.<br/>
    4. Use the space provided for each answer.<br/>
    5. If you need more space, use the back of the page and indicate clearly.<br/>
    6. Check your answers before submitting.<br/>
    '''
    
    story.append(Paragraph(instructions_text, instructions_style))
    story.append(Spacer(1, 12))
    
    # Divider line
    line_style = ParagraphStyle(
        'LineStyle',
        parent=styles['Normal'],
        fontSize=10,
        spaceAfter=15,
        alignment=TA_CENTER
    )
    story.append(Paragraph('_' * 80, line_style))
    
    # Get questions for this exam
    exam_questions = exam.exam_questions.select_related('question').order_by('order')
    
    if not exam_questions.exists():
        story.append(Paragraph("No questions available for this exam.", styles['Normal']))
    else:
        for idx, exam_question in enumerate(exam_questions, 1):
            question = exam_question.question
            
            # Question header with number and points
            question_header = f"Question {idx}: ({question.points} point{'s' if question.points != 1 else ''})"
            story.append(Paragraph(question_header, question_style))
            
            # Question text
            story.append(Paragraph(question.text, question_text_style))
            
            # Handle different question types
            if question.question_type == 'mcq':
                # Multiple choice options
                choices = question.choices.all()
                if choices:
                    for choice in choices:
                        choice_text = f"({choice.choice_letter}) {choice.choice_text}"
                        story.append(Paragraph(choice_text, choice_style))
                
                # Answer space for MCQ
                story.append(Spacer(1, 10))
                answer_text = "<b>Answer:</b> ___________"
                story.append(Paragraph(answer_text, choice_style))
                
            elif question.question_type == 'tf':
                # True/False options
                story.append(Paragraph("(A) True", choice_style))
                story.append(Paragraph("(B) False", choice_style))
                story.append(Spacer(1, 10))
                answer_text = "<b>Answer:</b> ___________"
                story.append(Paragraph(answer_text, choice_style))
                
            elif question.question_type in ['sa', 'la']:
                # Short Answer or Long Answer - provide answer space
                story.append(Spacer(1, 10))
                story.append(Paragraph("<b>Answer:</b>", choice_style))
                
                # Add answer lines based on question type
                lines_count = 3 if question.question_type == 'sa' else 8
                for i in range(lines_count):
                    story.append(Spacer(1, 8))
                    story.append(Paragraph('_' * 70, choice_style))
            
            # Add spacing between questions
            story.append(Spacer(1, 20))
            
            # Add page break after every 3-4 questions (depending on length)
            if idx % 4 == 0 and idx < len(exam_questions):
                story.append(PageBreak())
    
    # Build PDF
    doc.build(story)
    
    # Get the value of the BytesIO buffer and write it to the response
    pdf = buffer.getvalue()
    buffer.close()
    
    # Create response
    response = HttpResponse(pdf, content_type='application/pdf')
    
    # Sanitize filename
    safe_title = "".join(c for c in exam.title if c.isalnum() or c in (' ', '-', '_')).rstrip()
    safe_title = safe_title.replace(' ', '_')
    
    response['Content-Disposition'] = f'attachment; filename="{safe_title}_Questionnaire_{timezone.now().strftime("%Y%m%d")}.pdf"'
    
    return response


@login_required
def print_answer_key_pdf(request, exam_id):
    """Generate a printable PDF answer key for an exam"""
    exam = get_object_or_404(Exam, id=exam_id, created_by=request.user)

    # If answer_key is empty, try to build it on the fly
    answer_key = exam.answer_key or {}
    if not answer_key:
        # Build from exam questions (ensure sequential numbering)
        for idx, eq in enumerate(exam.exam_questions.select_related('question').order_by('order'), start=1):
            q = eq.question
            qtype = q.question_type
            entry = {
                'question_id': q.id,
                'type': qtype,
                'correct_choices': [],
                'correct_text': None
            }
            if qtype in ['mcq', 'tf']:
                correct_letters = list(q.choices.filter(is_correct=True).values_list('choice_letter', flat=True))
                entry['correct_choices'] = list(correct_letters)
            else:
                # include canonical SA/LA answer if present
                entry['correct_text'] = getattr(q, 'answer_text', None)

            # store by sequential question number to avoid gaps
            answer_key[str(idx)] = entry

    # Generate a simple PDF listing question numbers and answers
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.pagesizes import letter
    from reportlab.lib import colors
    from io import BytesIO

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=18)
    styles = getSampleStyleSheet()
    story = []

    title_style = ParagraphStyle('Title', parent=styles['Heading1'], alignment=1, fontSize=16)
    normal_style = ParagraphStyle('Normal', parent=styles['Normal'], fontSize=11)
    bold_style = ParagraphStyle('Bold', parent=styles['Normal'], fontSize=11)

    story.append(Paragraph(f"Answer Key - {exam.title}", title_style))
    story.append(Spacer(1, 12))

    # list answers ordered by question order
    orders = sorted((int(k) for k in answer_key.keys())) if answer_key else []
    if not orders:
        story.append(Paragraph("No answer key available for this exam.", normal_style))
    else:
        for idx in orders:
            entry = answer_key.get(str(idx), {})
            qid = entry.get('question_id')
            qtype = entry.get('type')
            if qtype in ['mcq', 'tf']:
                choices = entry.get('correct_choices') or []
                answer_text = ', '.join(choices) if choices else 'N/A'
            else:
                # For SA/LA we don't have stored text
                answer_text = entry.get('correct_text') or 'N/A'

            story.append(Paragraph(f"Question {idx}: <b>{answer_text}</b>", normal_style))
            story.append(Spacer(1, 6))

    doc.build(story)
    pdf = buffer.getvalue()
    buffer.close()

    response = HttpResponse(pdf, content_type='application/pdf')
    safe_title = "".join(c for c in exam.title if c.isalnum() or c in (' ', '-', '_')).rstrip().replace(' ', '_')
    response['Content-Disposition'] = f'attachment; filename="{safe_title}_AnswerKey_{timezone.now().strftime("%Y%m%d")}.pdf"'
    return response


@login_required
def view_answer_key(request, exam_id):
    """Render an inline instructor view of the answer key"""
    exam = get_object_or_404(Exam, id=exam_id, created_by=request.user)
    answer_key = exam.answer_key or {}

    key_items = []

    # If stored key exists, prefer using question_id mapping so we can enumerate sequentially
    # Build mapping question_id -> entry
    qmap = {}
    if isinstance(answer_key, dict):
        for k, v in answer_key.items():
            try:
                qmap[int(v.get('question_id'))] = v
            except Exception:
                continue

    # Iterate exam questions in order and prepare display items
    for idx, eq in enumerate(exam.exam_questions.select_related('question').order_by('order'), start=1):
        q = eq.question
        entry = qmap.get(q.id) if qmap else answer_key.get(str(idx))
        display = ''
        qtype = None
        if entry:
            qtype = entry.get('type')
            if qtype in ['mcq', 'tf']:
                choices = entry.get('correct_choices') or []
                display = ', '.join(choices) if choices else 'N/A'
            else:
                display = entry.get('correct_text') or getattr(q, 'answer_text', 'N/A')
        else:
            # Fallback: try to infer from question model
            qtype = q.question_type
            if qtype in ['mcq', 'tf']:
                correct = q.choices.filter(is_correct=True).values_list('choice_letter', flat=True)
                display = ', '.join(list(correct)) if correct else 'N/A'
            else:
                display = getattr(q, 'answer_text', 'N/A')

        key_items.append({
            'number': idx,
            'type': qtype,
            'correct_display': display
        })

    return render(request, 'exams/answer_key.html', {
        'exam': exam,
        'key_items': key_items
    })


@login_required
def item_analysis(request, exam_id):
    """Display detailed item analysis for an exam"""
    exam = get_object_or_404(Exam, id=exam_id, created_by=request.user)
    
    # Get view mode from query parameters, default to 'cards'
    view_mode = request.GET.get('view', 'cards')
    
    # Get all completed attempts for this exam
    attempts = ExamAttempt.objects.filter(
        exam=exam, 
        is_submitted=True
    ).select_related('student').prefetch_related(
        'items__question__choices'
    )
    
    if not attempts.exists():
        messages.info(request, 'No completed attempts found for this exam.')
        return redirect('exams:all_exam_submissions', exam_id=exam.id)
    
    # Get all questions in the exam
    exam_questions = exam.exam_questions.select_related(
        'question__topic', 
        'question__bloom_level'
    ).prefetch_related('question__choices').order_by('order')
    
    analysis_data = []
    total_attempts = attempts.count()
    
    for exam_question in exam_questions:
        question = exam_question.question
        
        # Get all attempt items for this question
        question_attempts = AttemptItem.objects.filter(
            attempt__in=attempts,
            question=question
        ).select_related('attempt__student')
        
        # Count correct and incorrect responses
        correct_count = question_attempts.filter(is_correct=True).count()
        incorrect_count = question_attempts.filter(is_correct=False).count()
        unanswered_count = total_attempts - question_attempts.count()
        
        # Calculate difficulty index (percentage who got it correct)
        difficulty_index = (correct_count / total_attempts * 100) if total_attempts > 0 else 0
        
        # Determine difficulty level
        if difficulty_index >= 80:
            difficulty_level = 'Easy'
            difficulty_class = 'text-green-600'
        elif difficulty_index >= 60:
            difficulty_level = 'Moderate'
            difficulty_class = 'text-yellow-600'
        else:
            difficulty_level = 'Difficult'
            difficulty_class = 'text-red-600'
        
        # Analysis for MCQ questions
        choice_analysis = []
        if question.question_type == 'mcq':
            choices = question.choices.all().order_by('choice_letter')
            for choice in choices:
                choice_count = question_attempts.filter(answer_choice=choice.choice_letter).count()
                choice_percentage = (choice_count / total_attempts * 100) if total_attempts > 0 else 0
                
                choice_analysis.append({
                    'letter': choice.choice_letter,
                    'text': choice.choice_text,
                    'is_correct': choice.is_correct,
                    'count': choice_count,
                    'percentage': round(choice_percentage, 1)
                })
        
        # Get students who answered correctly/incorrectly
        correct_students = []
        incorrect_students = []
        
        for attempt_item in question_attempts:
            student_info = {
                'name': attempt_item.attempt.student.get_full_name() or attempt_item.attempt.student.username,
                'username': attempt_item.attempt.student.username,
                'answer': attempt_item.answer_choice if question.question_type == 'mcq' else attempt_item.answer_text[:50] + '...' if len(attempt_item.answer_text) > 50 else attempt_item.answer_text,
                'points_awarded': attempt_item.points_awarded
            }
            
            if attempt_item.is_correct:
                correct_students.append(student_info)
            else:
                incorrect_students.append(student_info)
        
        # Calculate discrimination index (if we have enough data)
        discrimination_index = None
        if total_attempts >= 10:  # Need reasonable sample size
            # Get top and bottom 27% of performers
            sorted_attempts = attempts.order_by('-score')
            top_27_percent = int(total_attempts * 0.27)
            bottom_27_percent = int(total_attempts * 0.27)
            
            if top_27_percent > 0 and bottom_27_percent > 0:
                top_performers = sorted_attempts[:top_27_percent]
                bottom_performers = sorted_attempts.reverse()[:bottom_27_percent]
                
                top_correct = AttemptItem.objects.filter(
                    attempt__in=top_performers,
                    question=question,
                    is_correct=True
                ).count()
                
                bottom_correct = AttemptItem.objects.filter(
                    attempt__in=bottom_performers,
                    question=question,
                    is_correct=True
                ).count()
                
                # Discrimination index = (Top correct % - Bottom correct %)
                top_percentage = (top_correct / top_27_percent * 100) if top_27_percent > 0 else 0
                bottom_percentage = (bottom_correct / bottom_27_percent * 100) if bottom_27_percent > 0 else 0
                discrimination_index = round(top_percentage - bottom_percentage, 1)
        
        analysis_data.append({
            'question': question,
            'order': exam_question.order,
            'total_attempts': total_attempts,
            'correct_count': correct_count,
            'incorrect_count': incorrect_count,
            'unanswered_count': unanswered_count,
            'difficulty_index': round(difficulty_index, 1),
            'difficulty_level': difficulty_level,
            'difficulty_class': difficulty_class,
            'discrimination_index': discrimination_index,
            'choice_analysis': choice_analysis,
            'correct_students': correct_students,
            'incorrect_students': incorrect_students,
        })
    
    context = {
        'exam': exam,
        'analysis_data': analysis_data,
        'total_attempts': total_attempts,
        'exam_questions_count': exam_questions.count(),
        'view_mode': view_mode,
    }
    
    return render(request, 'exams/item_analysis.html', context)


@login_required
def export_item_analysis(request, exam_id):
    """Export item analysis data as CSV or JSON"""
    exam = get_object_or_404(Exam, id=exam_id, created_by=request.user)
    
    # Get export format from query parameters, default to 'csv'
    export_format = request.GET.get('format', 'csv')
    
    # Get all completed attempts for this exam
    attempts = ExamAttempt.objects.filter(
        exam=exam, 
        is_submitted=True
    ).select_related('student').prefetch_related(
        'items__question__choices'
    )
    
    if not attempts.exists():
        messages.error(request, 'No completed attempts found for this exam.')
        return redirect('exams:item_analysis', exam_id=exam.id)
    
    # Get all questions in the exam
    exam_questions = exam.exam_questions.select_related(
        'question__topic', 
        'question__bloom_level'
    ).prefetch_related('question__choices').order_by('order')
    
    total_attempts = attempts.count()
    
    # Prepare export data
    export_data = []
    
    for exam_question in exam_questions:
        question = exam_question.question
        
        # Get all attempt items for this question
        question_attempts = AttemptItem.objects.filter(
            attempt__in=attempts,
            question=question
        ).select_related('attempt__student')
        
        # Count correct and incorrect responses
        correct_count = question_attempts.filter(is_correct=True).count()
        incorrect_count = question_attempts.filter(is_correct=False).count()
        unanswered_count = total_attempts - question_attempts.count()
        
        # Calculate difficulty index
        difficulty_index = (correct_count / total_attempts * 100) if total_attempts > 0 else 0
        
        # Determine difficulty level
        if difficulty_index >= 80:
            difficulty_level = 'Easy'
        elif difficulty_index >= 60:
            difficulty_level = 'Moderate'
        else:
            difficulty_level = 'Difficult'
        
        # Calculate discrimination index if enough data
        discrimination_index = None
        if total_attempts >= 10:
            sorted_attempts = attempts.order_by('-score')
            top_27_percent = int(total_attempts * 0.27)
            bottom_27_percent = int(total_attempts * 0.27)
            
            if top_27_percent > 0 and bottom_27_percent > 0:
                top_performers = sorted_attempts[:top_27_percent]
                bottom_performers = sorted_attempts.reverse()[:bottom_27_percent]
                
                top_correct = AttemptItem.objects.filter(
                    attempt__in=top_performers,
                    question=question,
                    is_correct=True
                ).count()
                
                bottom_correct = AttemptItem.objects.filter(
                    attempt__in=bottom_performers,
                    question=question,
                    is_correct=True
                ).count()
                
                top_percentage = (top_correct / top_27_percent * 100) if top_27_percent > 0 else 0
                bottom_percentage = (bottom_correct / bottom_27_percent * 100) if bottom_27_percent > 0 else 0
                discrimination_index = round(top_percentage - bottom_percentage, 1)
        
        # Choice analysis for MCQ
        choice_distribution = {}
        if question.question_type == 'mcq':
            choices = question.choices.all().order_by('choice_letter')
            for choice in choices:
                choice_count = question_attempts.filter(answer_choice=choice.choice_letter).count()
                choice_percentage = (choice_count / total_attempts * 100) if total_attempts > 0 else 0
                choice_distribution[choice.choice_letter] = {
                    'text': choice.choice_text,
                    'count': choice_count,
                    'percentage': round(choice_percentage, 1),
                    'is_correct': choice.is_correct
                }
        
        export_data.append({
            'question_order': exam_question.order,
            'question_text': question.text,
            'topic': question.topic.name,
            'bloom_level': question.bloom_level.name,
            'question_type': question.question_type,
            'total_attempts': total_attempts,
            'correct_count': correct_count,
            'incorrect_count': incorrect_count,
            'unanswered_count': unanswered_count,
            'difficulty_index': round(difficulty_index, 1),
            'difficulty_level': difficulty_level,
            'discrimination_index': discrimination_index,
            'choice_distribution': choice_distribution
        })
    
    # Generate filename
    safe_title = "".join(c for c in exam.title if c.isalnum() or c in (' ', '-', '_')).rstrip()
    safe_title = safe_title.replace(' ', '_')
    timestamp = timezone.now().strftime("%Y%m%d_%H%M%S")
    
    if export_format.lower() == 'json':
        # Export as JSON
        response = HttpResponse(content_type='application/json')
        response['Content-Disposition'] = f'attachment; filename="{safe_title}_ItemAnalysis_{timestamp}.json"'
        
        export_json = {
            'exam_title': exam.title,
            'export_date': timezone.now().isoformat(),
            'total_attempts': total_attempts,
            'total_questions': len(export_data),
            'analysis_data': export_data
        }
        
        json.dump(export_json, response, indent=2)
        return response
    
    else:
        # Export as CSV (default)
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{safe_title}_ItemAnalysis_{timestamp}.csv"'
        
        writer = csv.writer(response)
        
        # Write header row
        header = [
            'Question Order', 'Question Text', 'Topic', 'Bloom Level', 'Question Type',
            'Total Attempts', 'Correct Count', 'Incorrect Count', 'Unanswered Count',
            'Difficulty Index (%)', 'Difficulty Level', 'Discrimination Index (%)'
        ]
        
        # Add choice columns for MCQ questions
        max_choices = max([len(item['choice_distribution']) for item in export_data if item['choice_distribution']], default=0)
        for i in range(max_choices):
            choice_letter = chr(65 + i)  # A, B, C, D...
            header.extend([f'Choice {choice_letter} Text', f'Choice {choice_letter} Count', f'Choice {choice_letter} %', f'Choice {choice_letter} Correct'])
        
        writer.writerow(header)
        
        # Write data rows
        for item in export_data:
            row = [
                item['question_order'],
                item['question_text'][:100] + '...' if len(item['question_text']) > 100 else item['question_text'],
                item['topic'],
                item['bloom_level'],
                item['question_type'],
                item['total_attempts'],
                item['correct_count'],
                item['incorrect_count'],
                item['unanswered_count'],
                item['difficulty_index'],
                item['difficulty_level'],
                item['discrimination_index'] if item['discrimination_index'] is not None else 'N/A'
            ]
            
            # Add choice data
            choices = item['choice_distribution']
            for i in range(max_choices):
                choice_letter = chr(65 + i)
                if choice_letter in choices:
                    choice = choices[choice_letter]
                    row.extend([
                        choice['text'][:50] + '...' if len(choice['text']) > 50 else choice['text'],
                        choice['count'],
                        choice['percentage'],
                        'Yes' if choice['is_correct'] else 'No'
                    ])
                else:
                    row.extend(['', '', '', ''])
            
            writer.writerow(row)
        
        return response


@login_required
def export_item_analysis_pdf(request, exam_id):
    """Export item analysis as a professional PDF report"""
    exam = get_object_or_404(Exam, id=exam_id, created_by=request.user)
    
    # Import ReportLab components
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
    from io import BytesIO
    import matplotlib
    matplotlib.use('Agg')  # Use non-interactive backend
    import matplotlib.pyplot as plt
    import numpy as np
    
    # Get all completed attempts for this exam
    attempts = ExamAttempt.objects.filter(
        exam=exam, 
        is_submitted=True
    ).select_related('student').prefetch_related(
        'items__question__choices'
    )
    
    if not attempts.exists():
        messages.error(request, 'No completed attempts found for this exam.')
        return redirect('exams:item_analysis', exam_id=exam.id)
    
    # Get all questions in the exam
    exam_questions = exam.exam_questions.select_related(
        'question__topic', 
        'question__bloom_level'
    ).prefetch_related('question__choices').order_by('order')
    
    total_attempts = attempts.count()
    
    # Create a BytesIO buffer to receive PDF data
    buffer = BytesIO()
    
    # Create the PDF object with margins
    doc = SimpleDocTemplate(
        buffer, 
        pagesize=A4,
        rightMargin=50, leftMargin=50,
        topMargin=50, bottomMargin=50
    )
    styles = getSampleStyleSheet()
    story = []
    
    # Custom styles
    title_style = ParagraphStyle(
        'ItemAnalysisTitle',
        parent=styles['Heading1'],
        fontSize=20,
        spaceAfter=20,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#4A5568'),
        fontName='Helvetica-Bold'
    )
    
    subtitle_style = ParagraphStyle(
        'ItemAnalysisSubtitle',
        parent=styles['Normal'],
        fontSize=14,
        spaceAfter=15,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#718096')
    )
    
    header_style = ParagraphStyle(
        'SectionHeader',
        parent=styles['Heading2'],
        fontSize=16,
        spaceAfter=10,
        spaceBefore=20,
        textColor=colors.HexColor('#2D3748'),
        fontName='Helvetica-Bold'
    )
    
    question_header_style = ParagraphStyle(
        'QuestionHeader',
        parent=styles['Heading3'],
        fontSize=12,
        spaceAfter=8,
        spaceBefore=15,
        textColor=colors.HexColor('#4A5568'),
        fontName='Helvetica-Bold'
    )
    
    # Title page
    story.append(Paragraph("Item Analysis Report", title_style))
    story.append(Paragraph(f"Exam: {exam.title}", subtitle_style))
    story.append(Spacer(1, 20))
    
    # Report info table
    report_info_data = [
        ['Report Generated:', timezone.now().strftime('%B %d, %Y at %I:%M %p')],
        ['Instructor:', request.user.get_full_name() or request.user.username],
        ['Total Attempts:', str(total_attempts)],
        ['Total Questions:', str(exam_questions.count())],
        ['Exam Description:', exam.description or 'No description provided']
    ]
    
    report_info_table = Table(report_info_data, colWidths=[2.5*inch, 4*inch])
    report_info_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('ROWBACKGROUNDS', (0, 0), (-1, -1), [colors.white, colors.HexColor('#F7FAFC')]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0'))
    ]))
    
    story.append(report_info_table)
    story.append(Spacer(1, 30))
    
    # Generate analysis data and create charts
    analysis_data = []
    difficulty_data = []
    discrimination_data = []
    
    for exam_question in exam_questions:
        question = exam_question.question
        
        # Get all attempt items for this question
        question_attempts = AttemptItem.objects.filter(
            attempt__in=attempts,
            question=question
        ).select_related('attempt__student')
        
        # Count correct and incorrect responses
        correct_count = question_attempts.filter(is_correct=True).count()
        incorrect_count = question_attempts.filter(is_correct=False).count()
        unanswered_count = total_attempts - question_attempts.count()
        
        # Calculate difficulty index
        difficulty_index = (correct_count / total_attempts * 100) if total_attempts > 0 else 0
        
        # Determine difficulty level
        if difficulty_index >= 80:
            difficulty_level = 'Easy'
        elif difficulty_index >= 60:
            difficulty_level = 'Moderate'
        else:
            difficulty_level = 'Difficult'
        
        # Calculate discrimination index if enough data
        discrimination_index = None
        if total_attempts >= 10:
            sorted_attempts = attempts.order_by('-score')
            top_27_percent = int(total_attempts * 0.27)
            bottom_27_percent = int(total_attempts * 0.27)
            
            if top_27_percent > 0 and bottom_27_percent > 0:
                top_performers = sorted_attempts[:top_27_percent]
                bottom_performers = sorted_attempts.reverse()[:bottom_27_percent]
                
                top_correct = AttemptItem.objects.filter(
                    attempt__in=top_performers,
                    question=question,
                    is_correct=True
                ).count()
                
                bottom_correct = AttemptItem.objects.filter(
                    attempt__in=bottom_performers,
                    question=question,
                    is_correct=True
                ).count()
                
                top_percentage = (top_correct / top_27_percent * 100) if top_27_percent > 0 else 0
                bottom_percentage = (bottom_correct / bottom_27_percent * 100) if bottom_27_percent > 0 else 0
                discrimination_index = round(top_percentage - bottom_percentage, 1)
        
        # Choice analysis for MCQ
        choice_distribution = {}
        if question.question_type == 'mcq':
            choices = question.choices.all().order_by('choice_letter')
            for choice in choices:
                choice_count = question_attempts.filter(answer_choice=choice.choice_letter).count()
                choice_percentage = (choice_count / total_attempts * 100) if total_attempts > 0 else 0
                choice_distribution[choice.choice_letter] = {
                    'text': choice.choice_text,
                    'count': choice_count,
                    'percentage': round(choice_percentage, 1),
                    'is_correct': choice.is_correct
                }
        
        analysis_item = {
            'question_order': exam_question.order,
            'question': question,
            'total_attempts': total_attempts,
            'correct_count': correct_count,
            'incorrect_count': incorrect_count,
            'unanswered_count': unanswered_count,
            'difficulty_index': round(difficulty_index, 1),
            'difficulty_level': difficulty_level,
            'discrimination_index': discrimination_index,
            'choice_distribution': choice_distribution
        }
        
        analysis_data.append(analysis_item)
        difficulty_data.append(difficulty_index)
        if discrimination_index is not None:
            discrimination_data.append(discrimination_index)
    
    # Create summary statistics chart
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(12, 10))
    fig.suptitle('Item Analysis Summary', fontsize=16, fontweight='bold')
    
    # Difficulty distribution
    difficulty_levels = ['Easy (≥80%)', 'Moderate (60-79%)', 'Difficult (<60%)']
    difficulty_counts = [
        sum(1 for d in difficulty_data if d >= 80),
        sum(1 for d in difficulty_data if 60 <= d < 80),
        sum(1 for d in difficulty_data if d < 60)
    ]
    colors_pie = ['#48BB78', '#ED8936', '#F56565']
    ax1.pie(difficulty_counts, labels=difficulty_levels, colors=colors_pie, autopct='%1.1f%%')
    ax1.set_title('Question Difficulty Distribution')
    
    # Difficulty histogram
    ax2.hist(difficulty_data, bins=10, color='#4299E1', alpha=0.7, edgecolor='black')
    ax2.set_xlabel('Difficulty Index (%)')
    ax2.set_ylabel('Number of Questions')
    ax2.set_title('Difficulty Index Distribution')
    ax2.axvline(x=80, color='red', linestyle='--', alpha=0.7, label='Easy Threshold')
    ax2.axvline(x=60, color='orange', linestyle='--', alpha=0.7, label='Moderate Threshold')
    ax2.legend()
    
    # Discrimination scatter plot
    if discrimination_data:
        question_numbers = [i+1 for i, item in enumerate(analysis_data) if item['discrimination_index'] is not None]
        ax3.scatter(question_numbers, discrimination_data, color='#9F7AEA', alpha=0.7)
        ax3.set_xlabel('Question Number')
        ax3.set_ylabel('Discrimination Index (%)')
        ax3.set_title('Question Discrimination Indices')
        ax3.axhline(y=30, color='green', linestyle='--', alpha=0.7, label='Excellent (≥30%)')
        ax3.axhline(y=20, color='orange', linestyle='--', alpha=0.7, label='Good (≥20%)')
        ax3.axhline(y=10, color='red', linestyle='--', alpha=0.7, label='Fair (≥10%)')
        ax3.legend()
    else:
        ax3.text(0.5, 0.5, 'Insufficient data\nfor discrimination\nanalysis', 
                ha='center', va='center', transform=ax3.transAxes, fontsize=12)
        ax3.set_title('Question Discrimination Indices')
    
    # Response rate chart
    avg_correct = np.mean([item['correct_count'] for item in analysis_data])
    avg_incorrect = np.mean([item['incorrect_count'] for item in analysis_data])
    avg_unanswered = np.mean([item['unanswered_count'] for item in analysis_data])
    
    response_labels = ['Correct', 'Incorrect', 'Unanswered']
    response_values = [avg_correct, avg_incorrect, avg_unanswered]
    response_colors = ['#48BB78', '#F56565', '#A0AEC0']
    
    ax4.bar(response_labels, response_values, color=response_colors)
    ax4.set_ylabel('Average Count')
    ax4.set_title('Average Response Distribution')
    
    plt.tight_layout()
    
    # Save chart to buffer
    chart_buffer = BytesIO()
    plt.savefig(chart_buffer, format='png', dpi=300, bbox_inches='tight')
    chart_buffer.seek(0)
    plt.close()
    
    # Add chart to PDF
    story.append(Paragraph("Statistical Overview", header_style))
    chart_image = Image(chart_buffer, width=7*inch, height=5.8*inch)
    story.append(chart_image)
    story.append(PageBreak())
    
    # Summary statistics table
    story.append(Paragraph("Summary Statistics", header_style))
    
    summary_data = [
        ['Metric', 'Value', 'Interpretation'],
        ['Total Questions', str(len(analysis_data)), 'Number of questions analyzed'],
        ['Average Difficulty', f"{np.mean(difficulty_data):.1f}%", 'Overall question difficulty'],
        ['Easiest Question', f"Q{difficulty_data.index(max(difficulty_data)) + 1} ({max(difficulty_data):.1f}%)", 'Highest success rate'],
        ['Hardest Question', f"Q{difficulty_data.index(min(difficulty_data)) + 1} ({min(difficulty_data):.1f}%)", 'Lowest success rate'],
    ]
    
    if discrimination_data:
        summary_data.extend([
            ['Average Discrimination', f"{np.mean(discrimination_data):.1f}%", 'Overall question discrimination'],
            ['Best Discriminator', f"Q{[i+1 for i, item in enumerate(analysis_data) if item['discrimination_index'] == max(discrimination_data)][0]} ({max(discrimination_data):.1f}%)", 'Best at distinguishing high/low performers']
        ])
    
    summary_table = Table(summary_data, colWidths=[2*inch, 1.5*inch, 3*inch])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4A5568')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F7FAFC')]),
        ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#E2E8F0'))
    ]))
    
    story.append(summary_table)
    story.append(Spacer(1, 20))
    
    # Question-by-question analysis
    story.append(PageBreak())
    story.append(Paragraph("Detailed Question Analysis", header_style))
    
    for item in analysis_data:
        question = item['question']
        
        # Question header
        story.append(Paragraph(f"Question {item['question_order']}: {question.topic.name} - {question.bloom_level.name}", question_header_style))
        
        # Question text
        question_text = question.text[:200] + "..." if len(question.text) > 200 else question.text
        story.append(Paragraph(f"<b>Question:</b> {question_text}", styles['Normal']))
        story.append(Spacer(1, 8))
        
        # Statistics table
        question_stats = [
            ['Statistic', 'Value', 'Percentage'],
            ['Correct Responses', str(item['correct_count']), f"{item['difficulty_index']}%"],
            ['Incorrect Responses', str(item['incorrect_count']), f"{(item['incorrect_count']/item['total_attempts']*100):.1f}%"],
            ['Unanswered', str(item['unanswered_count']), f"{(item['unanswered_count']/item['total_attempts']*100):.1f}%"],
            ['Difficulty Level', item['difficulty_level'], '-'],
        ]
        
        if item['discrimination_index'] is not None:
            question_stats.append(['Discrimination Index', f"{item['discrimination_index']}%", '-'])
        
        stats_table = Table(question_stats, colWidths=[2*inch, 1.5*inch, 1.5*inch])
        stats_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#EDF2F7')),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E0'))
        ]))
        
        story.append(stats_table)
        
        # Choice analysis for MCQ questions
        if item['choice_distribution']:
            story.append(Spacer(1, 10))
            story.append(Paragraph("<b>Choice Distribution:</b>", styles['Normal']))
            
            choice_data = [['Choice', 'Text', 'Count', 'Percentage', 'Correct']]
            for letter, choice in item['choice_distribution'].items():
                choice_data.append([
                    letter,
                    choice['text'][:40] + "..." if len(choice['text']) > 40 else choice['text'],
                    str(choice['count']),
                    f"{choice['percentage']}%",
                    "✓" if choice['is_correct'] else "✗"
                ])
            
            choice_table = Table(choice_data, colWidths=[0.6*inch, 2.5*inch, 0.8*inch, 0.8*inch, 0.6*inch])
            choice_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#EDF2F7')),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('ALIGN', (2, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 8),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E0'))
            ]))
            
            story.append(choice_table)
        
        story.append(Spacer(1, 20))
    
    # Recommendations section
    story.append(PageBreak())
    story.append(Paragraph("Recommendations", header_style))
    
    recommendations = []
    
    # Analyze difficulty distribution
    easy_questions = sum(1 for d in difficulty_data if d >= 80)
    difficult_questions = sum(1 for d in difficulty_data if d < 60)
    
    if easy_questions > len(difficulty_data) * 0.5:
        recommendations.append("Consider increasing the difficulty of some questions as over 50% are classified as 'Easy'.")
    
    if difficult_questions > len(difficulty_data) * 0.3:
        recommendations.append("Review difficult questions (difficulty < 60%) as they may be too challenging or poorly worded.")
    
    # Analyze discrimination
    if discrimination_data:
        poor_discrimination = sum(1 for d in discrimination_data if d < 10)
        if poor_discrimination > 0:
            recommendations.append(f"{poor_discrimination} question(s) have poor discrimination (< 10%). Consider revising these questions.")
    
    # Overall assessment quality
    avg_difficulty = np.mean(difficulty_data)
    if avg_difficulty > 85:
        recommendations.append("The overall exam appears to be quite easy. Consider adding more challenging questions.")
    elif avg_difficulty < 50:
        recommendations.append("The overall exam appears to be very difficult. Consider reviewing question clarity and content coverage.")
    
    if not recommendations:
        recommendations.append("The exam demonstrates good balance in difficulty and discrimination. Continue monitoring future performance.")
    
    for i, rec in enumerate(recommendations, 1):
        story.append(Paragraph(f"{i}. {rec}", styles['Normal']))
        story.append(Spacer(1, 10))
    
    # Build PDF
    doc.build(story)
    
    # Get the value of the BytesIO buffer and write it to the response
    pdf = buffer.getvalue()
    buffer.close()
    
    # Generate filename
    safe_title = "".join(c for c in exam.title if c.isalnum() or c in (' ', '-', '_')).rstrip()
    safe_title = safe_title.replace(' ', '_')
    timestamp = timezone.now().strftime("%Y%m%d_%H%M%S")
    
    # Create response
    response = HttpResponse(pdf, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{safe_title}_ItemAnalysis_Report_{timestamp}.pdf"'
    
    return response


@login_required
def export_exam_results(request, exam_id):
    """Export exam results/submissions in various formats"""
    exam = get_object_or_404(Exam, id=exam_id, created_by=request.user)
    
    # Helper function for duration calculation
    def calculate_duration_minutes(attempt):
        """Calculate duration in minutes from started_at and completed_at"""
        if attempt.started_at and attempt.completed_at:
            duration = attempt.completed_at - attempt.started_at
            return round(duration.total_seconds() / 60, 1)
        return None
    
    def format_duration_display(attempt):
        """Format duration for display in reports"""
        duration_minutes = calculate_duration_minutes(attempt)
        if duration_minutes:
            if duration_minutes >= 60:
                hours = int(duration_minutes // 60)
                minutes = int(duration_minutes % 60)
                return f"{hours}h {minutes}m"
            else:
                return f"{duration_minutes:.0f} min"
        return 'N/A'
    
    # Get export format from query parameters, default to 'csv'
    export_format = request.GET.get('format', 'csv')
    
    # Get all attempts for this exam
    attempts = ExamAttempt.objects.filter(
        exam=exam
    ).select_related('student').prefetch_related(
        'items__question__topic',
        'items__question__bloom_level'
    ).order_by('-completed_at')
    
    if not attempts.exists():
        messages.error(request, 'No submissions found for this exam.')
        return redirect('exams:all_exam_submissions', exam_id=exam.id)
    
    # Generate filename
    safe_title = "".join(c for c in exam.title if c.isalnum() or c in (' ', '-', '_')).rstrip()
    safe_title = safe_title.replace(' ', '_')
    timestamp = timezone.now().strftime("%Y%m%d_%H%M%S")
    
    if export_format.lower() == 'json':
        # Export as JSON
        response = HttpResponse(content_type='application/json')
        response['Content-Disposition'] = f'attachment; filename="{safe_title}_Results_{timestamp}.json"'
        
        export_data = {
            'exam_info': {
                'title': exam.title,
                'description': exam.description,
                'created_at': exam.created_at.isoformat(),
                'instructor': request.user.get_full_name() or request.user.username,
                'total_questions': exam.exam_questions.count()
            },
            'export_info': {
                'export_date': timezone.now().isoformat(),
                'total_submissions': attempts.count(),
                'format': 'json'
            },
            'submissions': []
        }
        
        for attempt in attempts:
            # Get detailed answers for this attempt
            attempt_items = attempt.items.select_related('question').all()
            
            answers_data = []
            for item in attempt_items:
                exam_question = item.question.exam_questions.filter(exam=exam).first()
                answers_data.append({
                    'question_order': exam_question.order if exam_question else 0,
                    'question_text': item.question.text,
                    'question_type': item.question.question_type,
                    'topic': item.question.topic.name if item.question.topic else None,
                    'bloom_level': item.question.bloom_level.name if item.question.bloom_level else None,
                    'student_answer': item.answer_choice if item.question.question_type == 'mcq' else item.answer_text,
                    'is_correct': item.is_correct,
                    'points_awarded': float(item.points_awarded) if item.points_awarded else 0,
                    'instructor_notes': item.instructor_notes
                })
            
            submission_data = {
                'student_info': {
                    'username': attempt.student.username,
                    'full_name': attempt.student.get_full_name(),
                    'email': attempt.student.email
                },
                'submission_info': {
                    'submitted_at': attempt.completed_at.isoformat() if attempt.completed_at else None,
                    'started_at': attempt.started_at.isoformat() if attempt.started_at else None,
                    'duration_minutes': calculate_duration_minutes(attempt),
                    'score': float(attempt.score) if attempt.score else None,
                    'is_submitted': attempt.is_submitted,
                    'is_graded': bool(attempt.score)
                },
                'answers': answers_data
            }
            
            export_data['submissions'].append(submission_data)
        
        json.dump(export_data, response, indent=2)
        return response
        
    elif export_format.lower() == 'pdf':
        # Export as PDF Report
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.lib.pagesizes import letter, A4
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
        from django.db.models import Avg, Max, Min
        from io import BytesIO
        
        # Create a BytesIO buffer to receive PDF data
        buffer = BytesIO()
        
        # Create the PDF object with margins
        doc = SimpleDocTemplate(
            buffer, 
            pagesize=A4,
            rightMargin=50, leftMargin=50,
            topMargin=50, bottomMargin=50
        )
        styles = getSampleStyleSheet()
        story = []
        
        # Custom styles
        title_style = ParagraphStyle(
            'ResultsTitle',
            parent=styles['Heading1'],
            fontSize=20,
            spaceAfter=20,
            alignment=TA_CENTER,
            textColor=colors.HexColor('#4A5568'),
            fontName='Helvetica-Bold'
        )
        
        subtitle_style = ParagraphStyle(
            'ResultsSubtitle',
            parent=styles['Normal'],
            fontSize=14,
            spaceAfter=15,
            alignment=TA_CENTER,
            textColor=colors.HexColor('#718096')
        )
        
        # Title page
        story.append(Paragraph("Exam Results Report", title_style))
        story.append(Paragraph(f"Exam: {exam.title}", subtitle_style))
        story.append(Spacer(1, 20))
        
        # Report info table
        report_info_data = [
            ['Report Generated:', timezone.now().strftime('%B %d, %Y at %I:%M %p')],
            ['Instructor:', request.user.get_full_name() or request.user.username],
            ['Total Submissions:', str(attempts.count())],
            ['Exam Created:', exam.created_at.strftime('%B %d, %Y')],
            ['Exam Description:', exam.description or 'No description provided']
        ]
        
        report_info_table = Table(report_info_data, colWidths=[2.5*inch, 4*inch])
        report_info_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ROWBACKGROUNDS', (0, 0), (-1, -1), [colors.white, colors.HexColor('#F7FAFC')]),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0'))
        ]))
        
        story.append(report_info_table)
        story.append(Spacer(1, 30))
        
        # Summary statistics
        submitted_attempts = attempts.filter(is_submitted=True)
        graded_attempts = submitted_attempts.filter(score__isnull=False)
        
        if graded_attempts.exists():
            avg_score = graded_attempts.aggregate(Avg('score'))['score__avg']
            highest_score = graded_attempts.aggregate(Max('score'))['score__max']
            lowest_score = graded_attempts.aggregate(Min('score'))['score__min']
            
            summary_data = [
                ['Metric', 'Value'],
                ['Total Submissions', str(submitted_attempts.count())],
                ['Graded Submissions', str(graded_attempts.count())],
                ['Average Score', f"{avg_score:.1f}%" if avg_score else 'N/A'],
                ['Highest Score', f"{highest_score:.1f}%" if highest_score else 'N/A'],
                ['Lowest Score', f"{lowest_score:.1f}%" if lowest_score else 'N/A'],
                ['Completion Rate', f"{(submitted_attempts.count() / attempts.count() * 100):.1f}%"]
            ]
            
            summary_table = Table(summary_data, colWidths=[2.5*inch, 2*inch])
            summary_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4A5568')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F7FAFC')]),
                ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#E2E8F0'))
            ]))
            
            story.append(Paragraph("Summary Statistics", styles['Heading2']))
            story.append(summary_table)
            story.append(Spacer(1, 20))
        
        # Student results table
        story.append(PageBreak())
        story.append(Paragraph("Student Results", styles['Heading2']))
        
        results_data = [['Student Name', 'Username', 'Score', 'Submitted At', 'Duration', 'Status']]
        
        for attempt in attempts:
            status = 'Graded' if attempt.score else ('Submitted' if attempt.is_submitted else 'In Progress')
            score_display = f"{attempt.score:.1f}%" if attempt.score else 'Not graded'
            duration_display = format_duration_display(attempt)
            submitted_display = attempt.completed_at.strftime('%m/%d/%Y %H:%M') if attempt.completed_at else 'Not submitted'
            
            results_data.append([
                attempt.student.get_full_name() or attempt.student.username,
                attempt.student.username,
                score_display,
                submitted_display,
                duration_display,
                status
            ])
        
        results_table = Table(results_data, colWidths=[1.5*inch, 1.2*inch, 0.8*inch, 1.3*inch, 0.8*inch, 1*inch])
        results_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4A5568')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F7FAFC')]),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0'))
        ]))
        
        story.append(results_table)
        
        # Build PDF
        doc.build(story)
        
        # Get the value of the BytesIO buffer and write it to the response
        pdf = buffer.getvalue()
        buffer.close()
        
        # Create response
        response = HttpResponse(pdf, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{safe_title}_Results_Report_{timestamp}.pdf"'
        
        return response
    
    else:
        # Export as CSV (default)
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{safe_title}_Results_{timestamp}.csv"'
        
        writer = csv.writer(response)
        
        # Write header row
        header = [
            'Student Name', 'Username', 'Email', 'Score (%)', 'Submitted At', 
            'Started At', 'Duration (minutes)', 'Status', 'Is Graded'
        ]
        
        # Add question columns
        exam_questions = exam.exam_questions.select_related('question').order_by('order')
        for eq in exam_questions:
            header.extend([
                f'Q{eq.order}: Answer',
                f'Q{eq.order}: Correct',
                f'Q{eq.order}: Points'
            ])
        
        writer.writerow(header)
        
        # Write data rows
        for attempt in attempts:
            # Get attempt items for this submission
            attempt_items = {item.question.id: item for item in attempt.items.all()}
            
            status = 'Graded' if attempt.score else ('Submitted' if attempt.is_submitted else 'In Progress')
            
            row = [
                attempt.student.get_full_name() or attempt.student.username,
                attempt.student.username,
                attempt.student.email,
                attempt.score if attempt.score else '',
                attempt.completed_at.strftime('%Y-%m-%d %H:%M:%S') if attempt.completed_at else '',
                attempt.started_at.strftime('%Y-%m-%d %H:%M:%S') if attempt.started_at else '',
                calculate_duration_minutes(attempt) or '',
                status,
                'Yes' if attempt.score else 'No'
            ]
            
            # Add question answers
            for eq in exam_questions:
                item = attempt_items.get(eq.question.id)
                if item:
                    answer = item.answer_choice if eq.question.question_type == 'mcq' else item.answer_text[:100]
                    row.extend([
                        answer,
                        'Yes' if item.is_correct else 'No',
                        item.points_awarded if item.points_awarded else ''
                    ])
                else:
                    row.extend(['Not answered', 'No', ''])
            
            writer.writerow(row)
        
        return response


# ============================================================================
# COURSE ENROLLMENT VIEWS
# ============================================================================

@login_required
def instructor_courses(request):
    """List all courses taught by the instructor"""
    if request.user.role != 'instructor':
        messages.error(request, 'Only instructors can access this page.')
        return redirect('core:dashboard')
    
    courses = Course.objects.filter(instructor=request.user).order_by('-id')
    
    # Add enrollment counts to each course
    for course in courses:
        course.pending_count = course.enrollments.filter(status=Enrollment.Status.PENDING).count()
        course.approved_count = course.enrollments.filter(status=Enrollment.Status.APPROVED).count()
        course.total_count = course.enrollments.count()
    
    context = {
        'courses': courses
    }
    return render(request, 'exams/instructor_courses.html', context)


@login_required
def create_course(request):
    """Create a new course"""
    if request.user.role != 'instructor':
        messages.error(request, 'Only instructors can create courses.')
        return redirect('core:dashboard')
    
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        
        if not title:
            messages.error(request, 'Course title is required.')
            return redirect('exams:instructor_courses')
        
        course = Course.objects.create(
            instructor=request.user,
            title=title
        )
        
        messages.success(request, f'Course "{course.title}" created successfully.')
        return redirect('exams:instructor_courses')
    
    return redirect('exams:instructor_courses')


@login_required
def generate_class_code_view(request, course_id):
    """Generate or regenerate a class code for a course"""
    if request.user.role != 'instructor':
        messages.error(request, 'Only instructors can generate class codes.')
        return redirect('core:dashboard')
    
    course = get_object_or_404(Course, id=course_id, instructor=request.user)
    
    if request.method == 'POST':
        ttl_minutes = int(request.POST.get('ttl_minutes', 0))
        code = course.generate_class_code(ttl_minutes=ttl_minutes)
        
        if ttl_minutes > 0:
            messages.success(request, f'Class code "{code}" generated. Expires in {ttl_minutes} minutes.')
        else:
            messages.success(request, f'Class code "{code}" generated (no expiration).')
        
        return redirect('exams:instructor_courses')
    
    return redirect('exams:instructor_courses')


@login_required
def view_pending_enrollments(request, course_id):
    """View pending enrollments for a course"""
    if request.user.role != 'instructor':
        messages.error(request, 'Only instructors can view enrollments.')
        return redirect('core:dashboard')
    
    course = get_object_or_404(Course, id=course_id, instructor=request.user)
    
    pending_enrollments = course.enrollments.filter(
        status=Enrollment.Status.PENDING
    ).select_related('student').order_by('-requested_at')
    
    approved_enrollments = course.enrollments.filter(
        status=Enrollment.Status.APPROVED
    ).select_related('student', 'approved_by').order_by('-approved_at')
    
    rejected_enrollments = course.enrollments.filter(
        status=Enrollment.Status.REJECTED
    ).select_related('student', 'approved_by').order_by('-approved_at')
    
    context = {
        'course': course,
        'pending_enrollments': pending_enrollments,
        'approved_enrollments': approved_enrollments,
        'rejected_enrollments': rejected_enrollments,
    }
    return render(request, 'exams/course_enrollments.html', context)


@login_required
def approve_enrollment(request, enrollment_id):
    """Approve a pending enrollment"""
    if request.user.role != 'instructor':
        messages.error(request, 'Only instructors can approve enrollments.')
        return redirect('core:dashboard')
    
    enrollment = get_object_or_404(
        Enrollment,
        id=enrollment_id,
        course__instructor=request.user,
        status=Enrollment.Status.PENDING
    )
    
    if request.method == 'POST':
        enrollment.status = Enrollment.Status.APPROVED
        enrollment.approved_at = timezone.now()
        enrollment.approved_by = request.user
        enrollment.save()
        
        messages.success(
            request,
            f'Approved enrollment for {enrollment.student.get_full_name() or enrollment.student.username}'
        )
        
        return redirect('exams:view_pending_enrollments', course_id=enrollment.course.id)
    
    return redirect('exams:view_pending_enrollments', course_id=enrollment.course.id)


@login_required
def reject_enrollment(request, enrollment_id):
    """Reject a pending enrollment"""
    if request.user.role != 'instructor':
        messages.error(request, 'Only instructors can reject enrollments.')
        return redirect('core:dashboard')
    
    enrollment = get_object_or_404(
        Enrollment,
        id=enrollment_id,
        course__instructor=request.user,
        status=Enrollment.Status.PENDING
    )
    
    if request.method == 'POST':
        enrollment.status = Enrollment.Status.REJECTED
        enrollment.approved_at = timezone.now()
        enrollment.approved_by = request.user
        enrollment.save()
        
        messages.warning(
            request,
            f'Rejected enrollment for {enrollment.student.get_full_name() or enrollment.student.username}'
        )
        
        return redirect('exams:view_pending_enrollments', course_id=enrollment.course.id)
    
    return redirect('exams:view_pending_enrollments', course_id=enrollment.course.id)


@login_required
def join_course_by_code(request):
    """Student view to join a course using a class code"""
    if request.user.role != 'student':
        messages.error(request, 'Only students can join courses.')
        return redirect('core:dashboard')
    
    if request.method == 'POST':
        from .enrollment_helpers import validate_class_code
        
        code = request.POST.get('class_code', '').strip().upper()
        
        course, error = validate_class_code(code)
        
        if error:
            messages.error(request, error)
            return redirect('exams:join_course')
        
        # Check if already enrolled
        existing_enrollment = Enrollment.objects.filter(
            student=request.user,
            course=course
        ).first()
        
        if existing_enrollment:
            if existing_enrollment.status == Enrollment.Status.APPROVED:
                messages.info(request, f'You are already enrolled in "{course.title}".')
            elif existing_enrollment.status == Enrollment.Status.PENDING:
                messages.info(request, f'Your enrollment request for "{course.title}" is pending approval.')
            else:
                messages.warning(request, f'Your previous enrollment request for "{course.title}" was rejected.')
            return redirect('exams:join_course')
        
        # Create new enrollment request
        enrollment = Enrollment.objects.create(
            student=request.user,
            course=course,
            status=Enrollment.Status.PENDING
        )
        
        messages.success(
            request,
            f'Enrollment request submitted for "{course.title}". Waiting for instructor approval.'
        )
        return redirect('exams:student_enrollments')
    
    return render(request, 'exams/join_course.html')


@login_required
def student_enrollments(request):
    """View student's enrollments"""
    if request.user.role != 'student':
        messages.error(request, 'Only students can view enrollments.')
        return redirect('core:dashboard')
    
    enrollments = Enrollment.objects.filter(
        student=request.user
    ).select_related('course', 'course__instructor').order_by('-requested_at')
    
    context = {
        'enrollments': enrollments
    }
    return render(request, 'exams/student_enrollments.html', context)
