from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db.models import Count
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.urls import reverse
import csv
from exams.models import ExamToken, Exam, ExamAttempt
from testbank.models import Question, Topic, BloomLevel, QuestionChoice
from testspecs.models import TestTemplate
from accounts.models import User
from accounts.forms import CustomUserCreationForm
from accounts.forms import RegistrationForm, InstructorRegistrationForm

def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.info(request, f"You are now logged in as {username}.")
                # Redirect based on user role
                if user.role == 'student':
                    return redirect('exams:student_dashboard')
                elif user.role == 'instructor':
                    return redirect('accounts:instructor_dashboard')
                elif user.role == 'admin':
                    return redirect('accounts:admin_dashboard')
                else:
                    return redirect('accounts:dashboard')
            else:
                messages.error(request, "Invalid username or password.")
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm()
    
    return render(request, 'accounts/login.html', {'form': form})

@login_required
def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect('home')

@login_required
def dashboard(request):
    """Generic dashboard that redirects to role-specific dashboard"""
    if request.user.role == 'student':
        return redirect('exams:student_dashboard')
    elif request.user.role == 'instructor':
        return redirect('accounts:instructor_dashboard')
    elif request.user.role == 'admin':
        return redirect('accounts:admin_dashboard')
    else:
        raise PermissionDenied("You don't have permission to access this page.")

@login_required
def instructor_dashboard(request):
    """Instructor-specific dashboard"""
    if request.user.role not in ['instructor', 'admin']:
        raise PermissionDenied("You don't have permission to access this page.")

    # Get statistics for the instructor dashboard
    questions_count = Question.objects.filter(created_by=request.user).count()
    templates_count = TestTemplate.objects.filter(created_by=request.user).count()
    exams_count = Exam.objects.filter(created_by=request.user).count()
    tokens_count = ExamToken.objects.filter(exam__created_by=request.user).count()

    return render(request, 'dashboard.html', {
        'questions_count': questions_count,
        'templates_count': templates_count,
        'exams_count': exams_count,
        'tokens_count': tokens_count
    })

@login_required
def admin_dashboard(request):
    """Admin-specific dashboard with system-wide statistics"""
    if request.user.role != 'admin':
        raise PermissionDenied("You don't have permission to access this page.")

    # Get system-wide statistics
    total_users = User.objects.count()
    total_instructors = User.objects.filter(role='instructor').count()
    total_students = User.objects.filter(role='student').count()
    total_questions = Question.objects.count()
    total_templates = TestTemplate.objects.count()
    total_exams = Exam.objects.count()
    total_attempts = ExamAttempt.objects.count()

    return render(request, 'admin_dashboard.html', {
        'total_users': total_users,
        'total_instructors': total_instructors,
        'total_students': total_students,
        'total_questions': total_questions,
        'total_templates': total_templates,
        'total_exams': total_exams,
        'total_attempts': total_attempts
    })

@login_required
def user_management(request):
    """User management overview for admin"""
    if request.user.role != 'admin':
        raise PermissionDenied("You don't have permission to access this page.")

    # Get system-wide statistics
    total_users = User.objects.count()
    total_instructors = User.objects.filter(role='instructor').count()
    total_students = User.objects.filter(role='student').count()
    
    # Get recent users
    recent_users = User.objects.order_by('-date_joined')[:10]

    return render(request, 'accounts/user_management.html', {
        'total_users': total_users,
        'total_instructors': total_instructors,
        'total_students': total_students,
        'recent_users': recent_users
    })

@login_required
def instructors_list(request):
    """List all instructors for admin"""
    if request.user.role != 'admin':
        raise PermissionDenied("You don't have permission to access this page.")

    # Get all instructors with pagination
    instructors_list = User.objects.filter(role='instructor').order_by('username')
    paginator = Paginator(instructors_list, 20)  # Show 20 instructors per page
    page_number = request.GET.get('page')
    instructors = paginator.get_page(page_number)

    return render(request, 'accounts/instructors_list.html', {
        'instructors': instructors
    })

@login_required
def students_list(request):
    """List all students for admin"""
    if request.user.role != 'admin':
        raise PermissionDenied("You don't have permission to access this page.")

    # Get all students with pagination
    students_list = User.objects.filter(role='student').order_by('username')
    paginator = Paginator(students_list, 20)  # Show 20 students per page
    page_number = request.GET.get('page')
    students = paginator.get_page(page_number)

    return render(request, 'accounts/students_list.html', {
        'students': students
    })

@login_required
def profile(request):
    context = {}

    # Calculate different stats based on user role
    if request.user.role in ['instructor', 'admin']:
        # For instructors and admins, show tokens they created
        context['tokens_count'] = ExamToken.objects.filter(exam__created_by=request.user).count()
        context['exams_count'] = Exam.objects.filter(created_by=request.user).count()
        context['questions_count'] = Question.objects.filter(created_by=request.user).count()
        context['templates_count'] = TestTemplate.objects.filter(created_by=request.user).count()
    elif request.user.role == 'student':
        # For students, show their exam attempts and tokens used
        context['attempts_count'] = ExamAttempt.objects.filter(student=request.user).count()
        context['tokens_used_count'] = ExamToken.objects.filter(student=request.user, is_used=True).count()
        context['available_tokens_count'] = ExamToken.objects.filter(student=request.user, is_used=False).count()

    # Choose the appropriate template based on user role
    if request.user.role == 'student':
        template_name = 'accounts/profile_student.html'
    elif request.user.role == 'admin':
        template_name = 'accounts/profile_admin.html'
    else:
        template_name = 'accounts/profile_instructor.html'

    return render(request, template_name, context)

@login_required
def settings(request):
    return render(request, 'accounts/settings.html')

@login_required
def add_user(request):
    """Add a new user"""
    if request.user.role != 'admin':
        raise PermissionDenied("You don't have permission to access this page.")
    
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, f'User {user.username} has been created successfully.')
            return redirect('accounts:user_management')
    else:
        form = CustomUserCreationForm()
    
    return render(request, 'accounts/add_user.html', {'form': form})

@login_required
def add_instructor(request):
    """Add a new instructor"""
    if request.user.role != 'admin':
        raise PermissionDenied("You don't have permission to access this page.")
    
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.role = 'instructor'
            user.save()
            messages.success(request, f'Instructor {user.username} has been created successfully.')
            return redirect('accounts:instructors')
    else:
        form = CustomUserCreationForm()
    
    return render(request, 'accounts/add_instructor.html', {'form': form})

@login_required
def add_student(request):
    """Add a new student"""
    if request.user.role != 'admin':
        raise PermissionDenied("You don't have permission to access this page.")
    
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.role = 'student'
            user.save()
            messages.success(request, f'Student {user.username} has been created successfully.')
            return redirect('accounts:students')
    else:
        form = CustomUserCreationForm()
    
    return render(request, 'accounts/add_student.html', {'form': form})


def register(request):
    """Public registration for students (auto-approved, course enrollment requires instructor approval)."""
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            # Auto-approve student accounts - they can log in immediately
            user.is_approved = True
            user.is_active = True
            user.save()
            messages.success(request, 'Registration successful! You can now log in. To access courses, you\'ll need to join them using class codes provided by your instructors.')
            return redirect('accounts:login')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = RegistrationForm()

    return render(request, 'accounts/register.html', {'form': form})


def instructor_register(request):
    """Public registration for instructors - auto-approved with immediate dashboard access."""
    if request.method == 'POST':
        form = InstructorRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Authenticate and login the user
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password1')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, 'Registration successful! Welcome to EXAMTOS.')
                return redirect('accounts:instructor_dashboard')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = InstructorRegistrationForm()

    return render(request, 'accounts/register_instructor.html', {'form': form})


@login_required
def pending_registrations(request):
    """List student registrations pending approval (instructor only)."""
    if request.user.role not in ['instructor', 'admin']:
        raise PermissionDenied("You don't have permission to access this page.")

    pending = User.objects.filter(role='student', is_approved=False).order_by('date_joined')
    paginator = Paginator(pending, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'accounts/pending_registrations.html', {'page_obj': page_obj})


@login_required
def approve_registration(request, user_id):
    if request.user.role not in ['instructor', 'admin']:
        raise PermissionDenied("You don't have permission to perform this action.")

    user = get_object_or_404(User, id=user_id, role='student')
    if request.method == 'POST':
        user.is_approved = True
        user.is_active = True
        user.save()
        messages.success(request, f'Student {user.username} ({user.get_full_name()}) has been approved and can now log in.')
        return redirect('accounts:pending_registrations')

    return render(request, 'accounts/confirm_action.html', {'object': user, 'action': 'approve'})


@login_required
def reject_registration(request, user_id):
    if request.user.role not in ['instructor', 'admin']:
        raise PermissionDenied("You don't have permission to perform this action.")

    user = get_object_or_404(User, id=user_id, role='student')
    if request.method == 'POST':
        username = user.username
        full_name = user.get_full_name()
        user.delete()
        messages.warning(request, f'Student {username} ({full_name}) registration has been rejected and removed.')
        return redirect('accounts:pending_registrations')

    return render(request, 'accounts/confirm_action.html', {'object': user, 'action': 'reject'})

@login_required
def edit_user(request, user_id):
    """Edit an existing user"""
    if request.user.role != 'admin':
        raise PermissionDenied("You don't have permission to access this page.")
    
    user = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        # For simplicity, we're just updating basic info
        user.first_name = request.POST.get('first_name', user.first_name)
        user.last_name = request.POST.get('last_name', user.last_name)
        user.email = request.POST.get('email', user.email)
        user.role = request.POST.get('role', user.role)
        user.save()
        messages.success(request, f'User {user.username} has been updated successfully.')
        return redirect('accounts:user_management')
    
    return render(request, 'accounts/edit_user.html', {'user': user})

@login_required
def delete_user(request, user_id):
    """Delete a user"""
    if request.user.role != 'admin':
        raise PermissionDenied("You don't have permission to access this page.")
    
    user = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        username = user.username
        user.delete()
        messages.success(request, f'User {username} has been deleted successfully.')
        return redirect('accounts:user_management')
    
    return render(request, 'accounts/delete_user.html', {'user': user})

@login_required
def export_users(request):
    """Export all users to CSV"""
    if request.user.role != 'admin':
        raise PermissionDenied("You don't have permission to access this page.")
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="users.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Username', 'First Name', 'Last Name', 'Email', 'Role', 'Date Joined'])
    
    users = User.objects.all()
    for user in users:
        writer.writerow([user.username, user.first_name, user.last_name, user.email, user.get_role_display(), user.date_joined])
    
    return response

@login_required
def export_instructors(request):
    """Export all instructors to CSV"""
    if request.user.role != 'admin':
        raise PermissionDenied("You don't have permission to access this page.")
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="instructors.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Username', 'First Name', 'Last Name', 'Email', 'Date Joined'])
    
    instructors = User.objects.filter(role='instructor')
    for instructor in instructors:
        writer.writerow([instructor.username, instructor.first_name, instructor.last_name, instructor.email, instructor.date_joined])
    
    return response

@login_required
def export_students(request):
    """Export all students to CSV"""
    if request.user.role != 'admin':
        raise PermissionDenied("You don't have permission to access this page.")
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="students.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Username', 'First Name', 'Last Name', 'Email', 'Date Joined'])
    
    students = User.objects.filter(role='student')
    for student in students:
        writer.writerow([student.username, student.first_name, student.last_name, student.email, student.date_joined])
    
    return response

@login_required
def content_overview(request):
    """Content management overview for admin"""
    if request.user.role != 'admin':
        raise PermissionDenied("You don't have permission to access this page.")

    # Get content statistics
    total_questions = Question.objects.count()
    total_templates = TestTemplate.objects.count()
    total_exams = Exam.objects.count()
    total_attempts = ExamAttempt.objects.count()
    
    # Get recent questions with related fields
    recent_questions = Question.objects.select_related('topic', 'created_by').order_by('-created_at')[:10]

    return render(request, 'accounts/content_overview.html', {
        'total_questions': total_questions,
        'total_templates': total_templates,
        'total_exams': total_exams,
        'total_attempts': total_attempts,
        'recent_questions': recent_questions
    })

@login_required
def questions_list(request):
    """List all questions for admin"""
    if request.user.role != 'admin':
        raise PermissionDenied("You don't have permission to access this page.")

    # Get all questions with pagination and related fields
    questions_list = Question.objects.select_related('topic', 'bloom_level', 'created_by').order_by('-created_at')
    paginator = Paginator(questions_list, 20)  # Show 20 questions per page
    page_number = request.GET.get('page')
    questions = paginator.get_page(page_number)

    return render(request, 'accounts/questions_list.html', {
        'questions': questions
    })

@login_required
def exams_list(request):
    """List all exams for admin"""
    if request.user.role != 'admin':
        raise PermissionDenied("You don't have permission to access this page.")

    # Get all exams with pagination
    exams_list = Exam.objects.select_related('created_by', 'template').prefetch_related('exam_questions').order_by('-created_at')
    paginator = Paginator(exams_list, 20)  # Show 20 exams per page
    page_number = request.GET.get('page')
    exams = paginator.get_page(page_number)

    return render(request, 'accounts/exams_list.html', {
        'exams': exams
    })

@login_required
def edit_question(request, question_id):
    """Edit an existing question"""
    if request.user.role != 'admin':
        raise PermissionDenied("You don't have permission to access this page.")
    
    question = get_object_or_404(Question, id=question_id)
    
    if request.method == 'POST':
        # Update basic question fields
        question.text = request.POST.get('text', question.text)
        question.question_type = request.POST.get('question_type', question.question_type)
        question.points = request.POST.get('points', question.points)
        question.difficulty = request.POST.get('difficulty', question.difficulty)
        question.tags = request.POST.get('tags', question.tags)
        
        # Update topic if provided
        topic_id = request.POST.get('topic')
        if topic_id:
            topic = get_object_or_404(Topic, id=topic_id)
            question.topic = topic
            
        # Update bloom level if provided
        bloom_level_id = request.POST.get('bloom_level')
        if bloom_level_id:
            bloom_level = get_object_or_404(BloomLevel, id=bloom_level_id)
            question.bloom_level = bloom_level
            
        question.save()
        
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
                return redirect('accounts:edit_question', question_id=question.id)

            if not correct_answer_index:
                messages.error(request, 'Please select the correct answer for the multiple choice question.')
                return redirect('accounts:edit_question', question_id=question.id)
        
        messages.success(request, f'Question has been updated successfully.')
        return redirect('accounts:questions')
    
    # Get existing choices for MCQ
    choices = None
    if question.question_type == 'mcq':
        choices = question.choices.all().order_by('order', 'choice_letter')
    
    # Get topics and bloom levels for the dropdown
    if request.user.role == 'admin':
        topics = Topic.objects.all()
        bloom_levels = BloomLevel.objects.all()
    else:
        topics = Topic.objects.filter(created_by=request.user)
        bloom_levels = BloomLevel.objects.filter(created_by=request.user)
    
    return render(request, 'accounts/edit_question.html', {
        'question': question,
        'topics': topics,
        'bloom_levels': bloom_levels,
        'choices': choices
    })

@login_required
def delete_question(request, question_id):
    """Delete a question"""
    if request.user.role != 'admin':
        raise PermissionDenied("You don't have permission to access this page.")
    
    question = get_object_or_404(Question, id=question_id)
    
    if request.method == 'POST':
        question.delete()
        messages.success(request, f'Question has been deleted successfully.')
        return redirect('accounts:questions')
    
    return render(request, 'accounts/delete_question.html', {'question': question})

@login_required
def create_exam(request):
    """Create a new exam"""
    if request.user.role != 'admin':
        raise PermissionDenied("You don't have permission to access this page.")

    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        template_id = request.POST.get('template')
        duration_minutes = request.POST.get('duration_minutes', 60)
        
        if not title:
            messages.error(request, 'Title is required.')
            return redirect('accounts:create_exam')
            
        if not template_id:
            messages.error(request, 'Template is required.')
            return redirect('accounts:create_exam')
            
        template = get_object_or_404(TestTemplate, id=template_id)
        
        # Create the exam
        exam = Exam.objects.create(
            title=title,
            description=description,
            template=template,
            created_by=request.user,
            duration_minutes=duration_minutes
        )
        
        messages.success(request, f'Exam "{exam.title}" has been created successfully.')
        return redirect('accounts:exams')
    
    # Get templates for the dropdown
    templates = TestTemplate.objects.all()
    
    return render(request, 'accounts/create_exam.html', {
        'templates': templates
    })

@login_required
def edit_exam(request, exam_id):
    """Edit an existing exam"""
    if request.user.role != 'admin':
        raise PermissionDenied("You don't have permission to access this page.")
    
    exam = get_object_or_404(Exam, id=exam_id)
    
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        template_id = request.POST.get('template')
        duration_minutes = request.POST.get('duration_minutes', exam.duration_minutes)
        is_active = request.POST.get('is_active') == 'on'
        
        if not title:
            messages.error(request, 'Title is required.')
            return redirect('accounts:edit_exam', exam_id=exam.id)
            
        if not template_id:
            messages.error(request, 'Template is required.')
            return redirect('accounts:edit_exam', exam_id=exam.id)
            
        template = get_object_or_404(TestTemplate, id=template_id)
        
        # Update the exam
        exam.title = title
        exam.description = description
        exam.template = template
        exam.duration_minutes = duration_minutes
        exam.is_active = is_active
        exam.save()
        
        messages.success(request, f'Exam "{exam.title}" has been updated successfully.')
        return redirect('accounts:exams')
    
    # Get templates for the dropdown
    templates = TestTemplate.objects.all()
    
    return render(request, 'accounts/edit_exam.html', {
        'exam': exam,
        'templates': templates
    })

@login_required
def delete_exam(request, exam_id):
    """Delete an exam"""
    if request.user.role != 'admin':
        raise PermissionDenied("You don't have permission to access this page.")
    
    exam = get_object_or_404(Exam, id=exam_id)
    
    if request.method == 'POST':
        exam_title = exam.title
        exam.delete()
        messages.success(request, f'Exam "{exam_title}" has been deleted successfully.')
        return redirect('accounts:exams')
    
    return render(request, 'accounts/delete_exam.html', {'exam': exam})

@login_required
def export_exams(request):
    """Export exams to CSV"""
    if request.user.role != 'admin':
        raise PermissionDenied("You don't have permission to access this page.")

    # Create the HttpResponse object with CSV header
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="exams_export.csv"'

    writer = csv.writer(response)
    writer.writerow(['ID', 'Title', 'Description', 'Template', 'Created By', 'Duration (minutes)', 'Is Active', 'Created At'])

    # Get all exams
    exams = Exam.objects.select_related('template', 'created_by').all()
    
    for exam in exams:
        writer.writerow([
            exam.id,
            exam.title,
            exam.description,
            exam.template.name,
            exam.created_by.username,
            exam.duration_minutes,
            exam.is_active,
            exam.created_at.strftime('%Y-%m-%d %H:%M:%S')
        ])

    return response
