# Same 10 Questions Randomized Implementation

## Overview
This implementation ensures that when an exam is created from a template with 300 questions in the test bank and the template specifies 10 questions:
- **Same 10 questions** are selected during exam creation
- **Only the order is randomized** for each student's attempt
- **All students see the same 10 questions** but in different random orders

## Flow

### Phase 1: Exam Creation (Instructor)
```
Instructor selects template → Exam is created → 10 specific questions are selected from 300 and assigned to exam
```

File: `exams/views.py` - `generate_exam_page()` (lines 64-73)
- Calls `ExamGenerationService.generate_exam_from_template()`
- This function now selects the 10 questions and creates `ExamQuestion` records linking them to the exam

### Phase 2: Student Starts Exam (First Access)
```
Student clicks "Take Exam" → System retrieves the 10 pre-assigned questions → Only their ORDER is randomized → Questions presented to student
```

File: `exams/views.py` - `take_exam()` (lines 890-933)
- Checks if attempt has no items yet (first access)
- Gets the pre-assigned questions from `ExamQuestion` model
- Shuffles only the order using `random.shuffle()`
- Creates `AttemptItem` records in randomized order
- Builds answer key based on randomized order

## Code Changes

### 1. `exams/services.py` - Updated `generate_exam_from_template()`
**Before:**
```python
def generate_exam_from_template(template_id, title, description="", created_by=None):
    template = TestTemplate.objects.get(id=template_id)
    exam = Exam.objects.create(
        title=title,
        description=description,
        template=template,
        created_by=created_by
    )
    return exam
```

**After:**
```python
def generate_exam_from_template(template_id, title, description="", created_by=None):
    template = TestTemplate.objects.get(id=template_id)
    exam = Exam.objects.create(
        title=title,
        description=description,
        template=template,
        created_by=created_by
    )
    
    # Select and assign questions to the exam (same for all students)
    selected_questions = ExamGenerationService.select_questions_for_exam(
        template_id, 
        created_by=created_by
    )
    
    # Create ExamQuestion records to link questions to exam
    for order, question in enumerate(selected_questions, 1):
        ExamQuestion.objects.create(
            exam=exam,
            question=question,
            order=order
        )
    
    return exam
```

### 2. `exams/services.py` - Updated `ExamAttemptService.start_exam_attempt()`
**Before:**
```python
def start_exam_attempt(exam_id, student):
    exam = Exam.objects.get(id=exam_id)
    attempt = ExamAttempt.objects.create(exam=exam, student=student)
    
    # Select questions for this attempt (NEW questions each time)
    questions = ExamGenerationService.select_questions_for_exam(exam.template.id)
    
    for question in questions:
        AttemptItem.objects.create(attempt=attempt, question=question)
    
    return attempt
```

**After:**
```python
def start_exam_attempt(exam_id, student):
    exam = Exam.objects.get(id=exam_id)
    attempt = ExamAttempt.objects.create(exam=exam, student=student)
    
    # Get the questions pre-assigned to this exam
    exam_questions = ExamQuestion.objects.filter(exam=exam).select_related('question').order_by('order')
    questions = [eq.question for eq in exam_questions]
    
    # Randomize the order of questions for this student's attempt
    randomized_questions = questions.copy()
    random.shuffle(randomized_questions)
    
    # Create attempt items for each question in randomized order
    for question in randomized_questions:
        AttemptItem.objects.create(attempt=attempt, question=question)
    
    return attempt
```

### 3. `exams/views.py` - Updated `generate_exam_page()`
Changed from direct `Exam.objects.create()` to:
```python
from .services import ExamGenerationService
exam = ExamGenerationService.generate_exam_from_template(
    template_id=template_id,
    title=title,
    description=description,
    created_by=request.user
)
exam.course = course
exam.passing_score = passing_score
exam.violation_percentage = violation_percentage
exam.save()
```

### 4. `exams/views.py` - Updated `take_exam()`
Changed from:
```python
selected_questions = ExamGenerationService.select_questions_for_exam(...)
```

To:
```python
from .models import ExamQuestion
exam_questions = ExamQuestion.objects.filter(exam=attempt.exam).select_related('question').order_by('order')
questions = [eq.question for eq in exam_questions]
randomized_questions = questions.copy()
random.shuffle(randomized_questions)
```

## Database Models Used

### ExamQuestion (Already Exists)
```python
class ExamQuestion(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='exam_questions')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    order = models.IntegerField(default=0)
```

This model stores the fixed relationship between an exam and its questions.

## Key Benefits

1. **Consistency**: All students taking the same exam see the same 10 questions
2. **Fairness**: Only question order varies per student, not the actual questions
3. **Simplicity**: Single random selection at exam creation (not repeated per student)
4. **Grading**: Answer keys are correct for each student's randomized order
5. **Performance**: No repeated random selection logic per student attempt

## Migration Required

No new database migrations needed - the `ExamQuestion` model already exists in your schema.

## Testing

```python
# Create exam from template
exam = ExamGenerationService.generate_exam_from_template(
    template_id=1,
    title="Test Exam",
    created_by=instructor
)

# Check that questions were assigned
exam_questions = ExamQuestion.objects.filter(exam=exam)
print(f"Exam has {exam_questions.count()} questions")  # Should be 10

# First student takes exam
attempt1 = ExamAttempt.objects.create(exam=exam, student=student1)
attempt1.items.count()  # Should be 10

# Second student takes exam
attempt2 = ExamAttempt.objects.create(exam=exam, student=student2)
attempt2.items.count()  # Should be 10

# Check that same questions but different order
attempt1_questions = [item.question.id for item in attempt1.items.all()]
attempt2_questions = [item.question.id for item in attempt2.items.all()]

print(sorted(attempt1_questions) == sorted(attempt2_questions))  # True - same questions
print(attempt1_questions == attempt2_questions)  # False - different order
```

## Files Modified

1. ✅ `exams/services.py` - Updated question selection logic
2. ✅ `exams/views.py` - Updated exam creation and take_exam views
3. ✅ No model changes needed (ExamQuestion already exists)

## Rollback

If you need to revert to the old behavior (different random questions per student):
- Revert the changes to `services.py` and `views.py`
- The `ExamQuestion` records can be left in the database (they won't cause issues)
