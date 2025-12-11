# Key Code Changes for Question Randomization

## Core Logic Change

### Before (Old Approach)
```python
# exams/views.py - generate_exam_page()
# Questions were pre-selected and stored
for cell in spec_cells:
    questions = Question.objects.filter(...)[:cell.question_count]
    for question in questions:
        ExamQuestion.objects.create(exam=exam, question=question, order=order)
```

### After (New Approach)
```python
# exams/views.py - take_exam()
# Questions generated on first student access
if not attempt.items.exists():
    # Generate randomized questions
    selected_questions = ExamGenerationService.select_questions_for_exam(
        attempt.exam.template.id,
        created_by=attempt.exam.created_by
    )
    
    # Create attempt items
    for question in selected_questions:
        AttemptItem.objects.create(attempt=attempt, question=question)
```

## Main Implementation Points

### 1. Exam Creation (No Change Needed)
```python
# Exam is created from template
exam = Exam.objects.create(
    title=title,
    description=description,
    template=template,
    created_by=request.user,
    passing_score=passing_score
)
# That's it! No question assignment happens here.
```

### 2. Exam Attempt Start (KEY CHANGE)
```python
# When student accesses exam for first time:
if not attempt.items.exists():
    # RANDOMIZATION HAPPENS HERE
    from .services import ExamGenerationService
    selected_questions = ExamGenerationService.select_questions_for_exam(
        attempt.exam.template.id,
        created_by=attempt.exam.created_by
    )
    
    # Create AttemptItem for each question
    for question in selected_questions:
        AttemptItem.objects.create(attempt=attempt, question=question)
    
    # Generate answer key if not present
    if not attempt.exam.answer_key:
        answer_key = {}
        for order, question in enumerate(selected_questions, 1):
            # ... build answer key ...
            answer_key[str(order)] = entry
        
        attempt.exam.answer_key = answer_key
        attempt.exam.save()
```

### 3. Question Retrieval (CHANGED)
```python
# OLD: Get from pre-assigned exam questions
exam_questions = attempt.exam.exam_questions.all()
questions = [eq.question for eq in exam_questions]

# NEW: Get from student's attempt items
attempt_items = attempt.items.all()
questions = [item.question for item in attempt_items]
```

### 4. Randomization Service (ENHANCED)
```python
# exams/services.py
@staticmethod
def select_questions_for_exam(template_id, created_by=None):
    template = TestTemplate.objects.get(id=template_id)
    spec_cells = template.specification_cells.all()
    
    selected_questions = []
    
    for cell in spec_cells:
        # Filter by instructor if specified
        query = Question.objects.filter(
            topic=cell.topic,
            bloom_level=cell.bloom_level
        )
        if created_by:
            query = query.filter(created_by=created_by)
        
        questions = list(query)
        
        # Randomly select required count
        if len(questions) >= cell.question_count:
            selected = random.sample(questions, cell.question_count)
        else:
            selected = questions
        
        selected_questions.extend(selected)
    
    # Shuffle order
    random.shuffle(selected_questions)
    
    return selected_questions
```

## Data Flow Diagrams

### Question Assignment Flow (NEW)
```
Exam Created
    ↓
Template Spec Defined (5 from Topic A, 5 from Topic B)
    ↓
Student 1 Starts Exam
    ↓
take_exam() → attempt.items.exists() = False
    ↓
select_questions_for_exam() runs
    ↓
Random.sample() selects 5 from Topic A, 5 from Topic B
    ↓
Random.shuffle() randomizes order
    ↓
AttemptItem records created for Student 1
    ↓
Student 1 sees: Q2, Q5, Q1, Q8, Q3, Q7, Q9, Q4, Q6, Q10

Student 2 Starts Same Exam
    ↓
take_exam() → attempt.items.exists() = False
    ↓
select_questions_for_exam() runs (fresh random)
    ↓
Different random selection occurs
    ↓
AttemptItem records created for Student 2
    ↓
Student 2 sees: Q4, Q1, Q7, Q10, Q2, Q6, Q9, Q5, Q3, Q8
```

### Score Calculation (CHANGED)
```
OLD:
Exam.total_points = sum(exam.exam_questions.points)
Score = (earned / exam.total_points) * 100

NEW:
Attempt.total_points = sum(attempt.items.question.points)
Score = (earned / attempt.total_points) * 100
# Each student's total can vary!
```

## Critical Code Locations

### 1. Randomization Trigger
- **File:** `exams/views.py`
- **Function:** `take_exam()`
- **Line:** ~915
- **Check:** `if not attempt.items.exists():`

### 2. Question Selection
- **File:** `exams/services.py`
- **Function:** `ExamGenerationService.select_questions_for_exam()`
- **Lines:** 65-95
- **Key:** `random.sample()` and `random.shuffle()`

### 3. Answer Key Generation
- **File:** `exams/views.py`
- **Function:** `take_exam()`
- **Lines:** ~932-947
- **When:** First student's attempt

### 4. Score Calculation Updates
- **File:** `exams/views.py`
- **Functions:** `exam_results()`, `student_performance()`
- **Changed from:** `exam.exam_questions`
- **Changed to:** `attempt.items`

## Backward Compatibility Checks

### Still Works
- ✓ Existing exams with pre-assigned questions
- ✓ ExamQuestion model (not deleted)
- ✓ Answer keys from stored data
- ✓ Student submissions
- ✓ Grading system

### What Changed
- ✗ No new exams get pre-assigned questions
- ✗ Each student gets random questions
- ✗ Answer key only after first student

## Testing Points

### Verify These Work:
1. `AttemptItem.objects.filter(attempt=attempt).count()` == num_questions
2. `list(attempt.items.values_list('question_id'))` varies per student
3. `attempt.exam.answer_key` is populated after first attempt
4. Score calculation uses `attempt.items` not `exam.exam_questions`

### Debugging:
```python
# Check if randomization is happening
attempt = ExamAttempt.objects.get(id=1)
print(attempt.items.count())  # Should be > 0

# Check if different students get different questions
s1_qs = ExamAttempt.objects.filter(exam=exam, student=s1).first().items.values_list('question_id')
s2_qs = ExamAttempt.objects.filter(exam=exam, student=s2).first().items.values_list('question_id')
print(set(s1_qs) != set(s2_qs))  # Should be True

# Check answer key
print(exam.answer_key)  # Should be populated
```

## Performance Implications

### Positive
- ✓ Faster exam creation (no loop through questions)
- ✓ No database queries during exam creation
- ✓ Lazy loading (randomization only when needed)

### Minimal Overhead
- Random selection only happens once per student
- Uses Python's efficient `random.sample()`
- Negligible impact on system performance

## Migration Path

If reverting becomes necessary:
1. No database schema changes needed
2. Old ExamQuestion records remain intact
3. Can switch `take_exam()` logic with a flag
4. No data loss occurs

## Summary

The implementation is **minimal, focused, and effective**:
- Core change: Move randomization from exam creation to student attempt
- Service layer: Reusable `select_questions_for_exam()` function
- Views: Updated to use attempt items instead of pre-assigned questions
- Safety: Backward compatible, no migrations required
