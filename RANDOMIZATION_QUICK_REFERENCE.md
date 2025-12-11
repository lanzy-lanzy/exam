# Randomization Implementation - Quick Reference Card

## The Change in 30 Seconds

**Before:**
```
Each student randomly selects 10 from 300 questions
Student A gets: Q1, Q5, Q23, ...
Student B gets: Q2, Q7, Q99, ...  ← Different questions!
```

**After:**
```
Exam selects 10 from 300 questions ONCE
All students get: Q1, Q5, Q23, ...
Student A sees order: Q23, Q1, Q5, ...
Student B sees order: Q5, Q23, Q1, ...  ← Same questions, different order!
```

---

## Modified Code Locations

### 1. `exams/services.py`

#### Function: `generate_exam_from_template()`
- **Lines 9-38**
- **What changed:** Now selects and assigns questions to exam during creation
- **Key addition:** Creates `ExamQuestion` records

#### Function: `ExamAttemptService.start_exam_attempt()`
- **Lines 115-144**
- **What changed:** Now uses pre-assigned questions and only shuffles order
- **Removed:** Call to `select_questions_for_exam()`
- **Added:** Load from `ExamQuestion` + `random.shuffle()`

---

### 2. `exams/views.py`

#### Function: `generate_exam_page()`
- **Lines 64-77**
- **What changed:** Uses `ExamGenerationService.generate_exam_from_template()` instead of direct `Exam.objects.create()`

#### Function: `take_exam()`
- **Lines 890-933**
- **What changed:** Gets questions from `ExamQuestion` instead of calling `select_questions_for_exam()`
- **Key operation:** `random.shuffle()` on pre-selected questions

---

## Database Changes

### New Records Created During Exam Generation

When instructor generates exam with 10 questions:

```
ExamQuestion Table:
exam_id | question_id | order
--------|-------------|-------
   1    |     25      |   1
   1    |     47      |   2
   1    |     83      |   3
   ...  |     ...     |  ...
   1    |     156     |   10
```

### When Student Takes Exam

These 10 questions are shuffled and stored in:

```
AttemptItem Table:
attempt_id | question_id
-----------|-------------
    1      |    83   ← Randomized order
    1      |    25
    1      |    156
    ...    |    ...
    1      |    47
```

Student sees questions in this shuffled order.

---

## Testing in 5 Minutes

```bash
# 1. Create exam with template (10 questions)
# 2. In admin: Check ExamQuestion has 10 records
# 3. Generate tokens for 2 students
# 4. Have Student A take exam, note question order
# 5. Have Student B take exam, note question order
# 6. Verify same question IDs but different order

# SQL verification:
SELECT 
    ea.student_id,
    array_agg(ai.question_id) as question_order
FROM exams_examattempt ea
JOIN exams_attemptitem ai ON ea.id = ai.attempt_id
WHERE ea.exam_id = [YOUR_EXAM_ID]
GROUP BY ea.student_id;

# All rows should have SAME question IDs, DIFFERENT order
```

---

## Code Flow Diagram

```
EXAM CREATION (Instructor)
├─ Instructor generates exam from template
├─ ExamGenerationService.generate_exam_from_template() called
├─ select_questions_for_exam() → returns 10 questions
├─ For each question: ExamQuestion.objects.create()
└─ ✅ Exam has fixed questions in ExamQuestion table

STUDENT TAKES EXAM (First Time)
├─ Student clicks "Take Exam"
├─ take_exam() view executes
├─ Check: attempt.items.exists() → NO (first time)
├─ ExamQuestion.objects.filter(exam=exam) → get 10 questions
├─ random.shuffle() → randomize order
├─ For each question: AttemptItem.objects.create()
└─ ✅ Student sees 10 questions in randomized order

ANOTHER STUDENT TAKES SAME EXAM
├─ Student clicks "Take Exam"
├─ take_exam() view executes
├─ Check: attempt.items.exists() → NO (first time)
├─ ExamQuestion.objects.filter(exam=exam) → get SAME 10 questions
├─ random.shuffle() → randomize DIFFERENT order
├─ For each question: AttemptItem.objects.create()
└─ ✅ Student sees SAME 10 questions in DIFFERENT order
```

---

## Common Questions

**Q: Do all students see the same 10 questions?**
A: Yes. The 10 questions are selected when the exam is created and stored in ExamQuestion.

**Q: Is the order randomized for each student?**
A: Yes. When each student takes the exam, `random.shuffle()` randomizes the order of the 10 questions.

**Q: What if two students accidentally get the same order?**
A: Unlikely but possible (random chance). The implementation doesn't prevent this, but it's rare with Python's random.shuffle().

**Q: How are answer keys handled?**
A: Each student gets a per-attempt answer key that matches their randomized question order.

**Q: What about old exams?**
A: They won't have ExamQuestion records. The system gracefully handles both cases, but they'll use the old logic. See migration guide below.

**Q: Do I need to migrate old exams?**
A: Not required, but recommended for consistency. See RANDOMIZATION_IMPLEMENTATION.md for migration script.

---

## Key Files

| File | Lines | Purpose |
|------|-------|---------|
| `exams/services.py` | 9-38 | Exam generation with question selection |
| `exams/services.py` | 115-144 | Student attempt with shuffle-only |
| `exams/views.py` | 64-77 | Use new exam generation service |
| `exams/views.py` | 890-933 | Load pre-selected questions and shuffle |

---

## Imports Added

```python
# exams/services.py
from .models import Exam, ExamAttempt, AttemptItem, ExamQuestion  # Added ExamQuestion

# exams/views.py (in take_exam function)
from .models import ExamQuestion  # Added import
import random  # Added import
```

---

## No New Migrations Needed

The `ExamQuestion` model already exists in your schema:

```python
class ExamQuestion(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='exam_questions')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    order = models.IntegerField(default=0)
```

Just use it for storing exam-question assignments.

---

## Verify Implementation Success

Run this in Django shell:

```python
from exams.models import Exam, ExamQuestion, ExamAttempt
from exams.services import ExamGenerationService

# Check exam has ExamQuestion records
exam = Exam.objects.latest('id')
eq_count = ExamQuestion.objects.filter(exam=exam).count()
print(f"Exam {exam.id} has {eq_count} pre-assigned questions")  # Should be 10

# Check student attempts have shuffled order
attempts = ExamAttempt.objects.filter(exam=exam)
for attempt in attempts:
    questions = list(attempt.items.values_list('question_id', flat=True))
    print(f"Student {attempt.student}: {questions}")

# Compare orders
orders = [list(a.items.values_list('question_id', flat=True)) for a in attempts]
print(f"All orders same: {all(o == orders[0] for o in orders)}")  # Should be False
print(f"All have same questions: {all(sorted(o) == sorted(orders[0]) for o in orders)}")  # Should be True
```

**Expected output:**
```
Exam 1 has 10 pre-assigned questions
Student StudentA: [83, 25, 156, 47, ...]
Student StudentB: [47, 156, 25, 83, ...]
Student StudentC: [25, 47, 83, 156, ...]
All orders same: False ✓
All have same questions: True ✓
```

---

## One-Line Summary

✅ **10 questions selected at exam creation, shuffled per student = same questions, different order**

