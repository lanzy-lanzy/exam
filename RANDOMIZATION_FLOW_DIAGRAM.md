# Randomization Flow Diagram

## Comparison: Before vs After

### BEFORE (Different Random Questions Per Student)
```
Test Bank: 300 Questions
                 ↓
[Exam Created] → No questions assigned yet
                 ↓
[Student 1 Takes Exam] → Randomly selects 10 from 300 → Question Set A (Q1, Q5, Q23, ...)
                 ↓
[Student 2 Takes Exam] → Randomly selects 10 from 300 → Question Set B (Q2, Q7, Q99, ...)
                 ↓
[Student 3 Takes Exam] → Randomly selects 10 from 300 → Question Set C (Q3, Q11, Q45, ...)

Problem: Different students answer different questions!
```

### AFTER (Same Questions, Randomized Order)
```
Test Bank: 300 Questions
                 ↓
[Exam Created] → Randomly selects 10 from 300 → Exam Questions: Q1, Q5, Q23, Q7, Q45, Q2, Q89, Q12, Q56, Q34
                 ↓
                 Stored in ExamQuestion table
                 ↓
[Student 1 Takes Exam] → Shuffles order → Display: Q23, Q1, Q45, Q5, ... (SAME questions)
                 ↓
[Student 2 Takes Exam] → Shuffles order → Display: Q7, Q34, Q1, Q23, ... (SAME questions)
                 ↓
[Student 3 Takes Exam] → Shuffles order → Display: Q45, Q2, Q5, Q89, ... (SAME questions)

Benefit: All students answer the same questions, just in different order!
```

## Detailed Timeline

### Exam Creation (Instructor)
```
┌─────────────────────────────────────┐
│ Instructor Generates Exam from      │
│ Template (10 questions needed)      │
└────────────┬────────────────────────┘
             │
             ↓
┌─────────────────────────────────────┐
│ System: filter 300 questions by:    │
│ - Topic 1: 3 questions              │
│ - Topic 2: 3 questions              │
│ - Topic 3: 4 questions              │
└────────────┬────────────────────────┘
             │
             ↓
┌─────────────────────────────────────┐
│ System: random.sample() to select   │
│ 10 specific questions from 300      │
│ Example: [Q1, Q5, Q23, Q7, ...]     │
└────────────┬────────────────────────┘
             │
             ↓
┌─────────────────────────────────────┐
│ System: Create ExamQuestion records │
│ Links these 10 to the exam          │
│ EXAM NOW HAS FIXED QUESTIONS        │
└─────────────────────────────────────┘
```

### Student Takes Exam (First Time)
```
┌──────────────────────────────────────┐
│ Student Enters Token & Starts Exam   │
└────────────┬─────────────────────────┘
             │
             ↓
┌──────────────────────────────────────┐
│ System: Get fixed questions from     │
│ ExamQuestion table (10 Q's)          │
│ Example: [Q1, Q5, Q23, Q7, ...]      │
└────────────┬─────────────────────────┘
             │
             ↓
┌──────────────────────────────────────┐
│ System: Shuffle order ONLY           │
│ random.shuffle() on the 10           │
│ Result: [Q23, Q1, Q7, Q5, ...]       │
└────────────┬─────────────────────────┘
             │
             ↓
┌──────────────────────────────────────┐
│ System: Create AttemptItem records   │
│ in shuffled order                    │
│ Build answer_key based on order      │
└────────────┬─────────────────────────┘
             │
             ↓
┌──────────────────────────────────────┐
│ Display exam to student with         │
│ 10 questions in RANDOMIZED order     │
│ [Q23] [Q1] [Q7] [Q5] ...            │
└──────────────────────────────────────┘
```

## Code Execution Flow

### When Exam is Created
```
generate_exam_page() [POST]
    ↓
ExamGenerationService.generate_exam_from_template()
    ├─ Create Exam object
    ├─ Call select_questions_for_exam()
    │   ├─ Query Question table (300 questions)
    │   ├─ Filter by topic + bloom_level
    │   ├─ random.sample() - SELECT 10
    │   └─ Return selected_questions
    └─ For each selected question:
        └─ Create ExamQuestion(exam=exam, question=q, order=i)
```

### When Student Takes Exam
```
take_exam() [GET - First Load]
    ↓
Check: attempt.items.exists() == False
    ↓
Get ExamQuestion records (10 questions)
    ↓
questions = [q1, q5, q23, q7, ...]
    ↓
randomized_questions = questions.copy()
    ↓
random.shuffle(randomized_questions)  ← ONLY SHUFFLES ORDER
    ↓
randomized_questions = [q23, q1, q7, q5, ...]
    ↓
For each question in randomized_questions:
    └─ Create AttemptItem(attempt=attempt, question=q)
    ↓
Build attempt.answer_key based on randomized order
    ↓
Display questions to student
```

## Database Changes

### New Records Created

#### When Exam is Created
```
ExamQuestion Table:
┌────┬────────┬───────────┬───────┐
│ id │ exam   │ question  │ order │
├────┼────────┼───────────┼───────┤
│ 1  │ Exam 1 │ Q1        │ 1     │
│ 2  │ Exam 1 │ Q5        │ 2     │
│ 3  │ Exam 1 │ Q23       │ 3     │
│ 4  │ Exam 1 │ Q7        │ 4     │
│ ... (10 total)                  │
└────┴────────┴───────────┴───────┘
```

#### When Student 1 Takes Exam
```
AttemptItem Table (Student 1):
┌────┬──────────┬────────────┐
│ id │ attempt  │ question   │
├────┼──────────┼────────────┤
│ 1  │ Attempt1 │ Q23        │ ← Randomized order
│ 2  │ Attempt1 │ Q1         │
│ 3  │ Attempt1 │ Q7         │
│ 4  │ Attempt1 │ Q5         │
│ ... (10 total)            │
└────┴──────────┴────────────┘
```

#### When Student 2 Takes Exam
```
AttemptItem Table (Student 2):
┌────┬──────────┬────────────┐
│ id │ attempt  │ question   │
├────┼──────────┼────────────┤
│ 11 │ Attempt2 │ Q7         │ ← Different randomized order
│ 12 │ Attempt2 │ Q23        │
│ 13 │ Attempt2 │ Q5         │
│ 14 │ Attempt2 │ Q1         │
│ ... (10 total)            │
└────┴──────────┴────────────┘
```

**Key Point:** Both students have the SAME questions (Q1, Q5, Q7, Q23, ...) but in DIFFERENT orders.

## Performance Impact

### Before
```
Creating Exam:      O(1) - Just create Exam record
Each Student:       O(n) - Query, filter, random.sample()
Total for 100 students: 100 × query time
```

### After
```
Creating Exam:      O(n) - Query + create ExamQuestion records (once)
Each Student:       O(n log n) - Load + shuffle only
Total for 100 students: 1 × query time + 100 × shuffle time
Savings: Avoid 99 redundant database queries
```

## Backward Compatibility

Old exams created before this change:
- Will have NO ExamQuestion records
- Will still work (system can handle both cases)
- New exams will use the new logic

To migrate old exams:
```python
# Create ExamQuestion records for old exams
for exam in Exam.objects.filter(exam_questions__isnull=True):
    selected_questions = ExamGenerationService.select_questions_for_exam(
        exam.template.id,
        created_by=exam.created_by
    )
    for order, question in enumerate(selected_questions, 1):
        ExamQuestion.objects.get_or_create(
            exam=exam,
            question=question,
            defaults={'order': order}
        )
```

## Summary

| Aspect | Before | After |
|--------|--------|-------|
| Questions per exam | Different per student | Fixed for all students |
| Order per student | Fixed (as selected) | Randomized per attempt |
| Total selections | N (per student) | 1 (at exam creation) |
| Fairness | Question pools differ | Questions identical, order differs |
| Database calls | Higher | Lower |
| Grading | Per-student answer key | Per-student answer key |
| Implementation | Random select + shuffle | Shuffle only |

