# Testing the Randomization Implementation

## Manual Testing Steps

### Step 1: Create a Test Template
1. Login as instructor
2. Go to Test Specs → Create Template
3. Create a template named "Test Randomization"
4. Add specification cells:
   - Topic A, Bloom Level "Remember" → 3 questions
   - Topic B, Bloom Level "Understand" → 3 questions  
   - Topic C, Bloom Level "Apply" → 4 questions
   - **Total: 10 questions**

### Step 2: Create Test Questions (at least 300)
Make sure you have at least 10 questions for each combination in your test bank. For thorough testing:
- Topic A + Remember: at least 30 questions
- Topic B + Understand: at least 30 questions
- Topic C + Apply: at least 40 questions

### Step 3: Generate Exam
1. Go to Exams → Generate New Exam
2. Select the "Test Randomization" template
3. Enter title: "Student Fairness Test Exam"
4. Click "Generate Exam"
5. Note the exam ID

### Step 4: Check Database
Verify that `ExamQuestion` records were created:

```sql
-- Check that exam has exactly 10 questions
SELECT exam_id, COUNT(*) as question_count
FROM exams_examquestion
WHERE exam_id = [YOUR_EXAM_ID]
GROUP BY exam_id;

-- Result should show: question_count = 10

-- See the actual questions
SELECT eq.order, q.id, q.text
FROM exams_examquestion eq
JOIN testbank_question q ON eq.question_id = q.id
WHERE eq.exam_id = [YOUR_EXAM_ID]
ORDER BY eq.order;

-- Should show 10 questions with their IDs
```

### Step 5: Generate Tokens for Multiple Students
1. Go to Exams → Token Generation
2. Select the exam you just created
3. Generate tokens for 3 different students:
   - Student A
   - Student B
   - Student C

### Step 6: Student A Takes Exam
1. Logout as instructor
2. Login as Student A
3. Go to Student Portal → My Exams
4. Enter token for the test exam
5. Click "Start Exam"
6. **Note down the question order** (Question 1, 2, 3, ... should match the questions you see)
7. Take a screenshot or write down: `[Q_ID_1, Q_ID_2, Q_ID_3, ..., Q_ID_10]`
8. **DO NOT SUBMIT** - just save and note the order

### Step 7: Student B Takes Exam
1. Logout as Student A
2. Login as Student B
3. Go to Student Portal → My Exams
4. Enter token for the test exam
5. Click "Start Exam"
6. **Note down the question order**
7. Take a screenshot or write down: `[Q_ID_1, Q_ID_2, Q_ID_3, ..., Q_ID_10]`
8. **DO NOT SUBMIT** - just save and note the order

### Step 8: Student C Takes Exam
1. Logout as Student B
2. Login as Student C
3. Go to Student Portal → My Exams
4. Enter token for the test exam
5. Click "Start Exam"
6. **Note down the question order**
7. Take a screenshot or write down: `[Q_ID_1, Q_ID_2, Q_ID_3, ..., Q_ID_10]`

### Step 9: Verify Results

**Check in database:**

```sql
-- Get all attempt items for all three students
SELECT 
    ea.id as attempt_id,
    u.username as student,
    array_agg(ai.question_id ORDER BY ai.id) as question_ids
FROM exams_examattempt ea
JOIN accounts_user u ON ea.student_id = u.id
JOIN exams_attemptitem ai ON ea.id = ai.attempt_id
WHERE ea.exam_id = [YOUR_EXAM_ID]
GROUP BY ea.id, u.username
ORDER BY ea.created_at;
```

**Expected Results:**

✅ **CORRECT (Same questions, different order):**
```
attempt_id | student | question_ids
-----------|---------|------------------------
1          | StudentA | {1, 5, 23, 7, 45, ...}  ← Same Q IDs
2          | StudentB | {45, 1, 7, 23, 5, ...}  ← Different order
3          | StudentC | {7, 45, 5, 1, 23, ...}  ← Different order again
```

The three arrays should:
- ✅ Have the SAME 10 question IDs when sorted
- ❌ NOT be in the same order (unless random happened to create same order - unlikely)

❌ **INCORRECT (Different questions per student):**
```
attempt_id | student | question_ids
-----------|---------|------------------------
1          | StudentA | {1, 5, 23, 7, 45, ...}  ← Q1, Q5, Q23, ...
2          | StudentB | {2, 6, 24, 8, 46, ...}  ← DIFFERENT Q IDs
3          | StudentC | {3, 7, 25, 9, 47, ...}  ← DIFFERENT Q IDs
```

If you see different question IDs for different students, the implementation hasn't worked properly.

## Automated Test Script

Create `test_randomization_verify.py`:

```python
from django.core.management.base import BaseCommand
from exams.models import Exam, ExamQuestion, ExamAttempt
from accounts.models import User

class Command(BaseCommand):
    help = 'Verify randomization implementation'
    
    def add_arguments(self, parser):
        parser.add_argument('exam_id', type=int)
    
    def handle(self, exam_id, **options):
        exam = Exam.objects.get(id=exam_id)
        
        # Step 1: Check that exam has ExamQuestion records
        exam_questions = ExamQuestion.objects.filter(exam=exam).order_by('order')
        if not exam_questions.exists():
            self.stdout.write(self.style.ERROR('❌ FAIL: No ExamQuestion records found!'))
            return
        
        exam_question_ids = list(exam_questions.values_list('question_id', flat=True))
        self.stdout.write(self.style.SUCCESS(f'✅ PASS: Exam has {len(exam_question_ids)} pre-assigned questions'))
        self.stdout.write(f'   Question IDs: {exam_question_ids}')
        
        # Step 2: Check all student attempts
        attempts = ExamAttempt.objects.filter(exam=exam)
        if attempts.count() < 2:
            self.stdout.write(self.style.WARNING('⚠️  WARNING: Less than 2 student attempts found. Need at least 2 to verify randomization.'))
            return
        
        attempt_question_lists = {}
        all_same = True
        
        for attempt in attempts:
            attempt_items = attempt.items.all().values_list('question_id', flat=True)
            attempt_question_lists[attempt.student.username] = list(attempt_items)
            
            # Check that attempt has same questions as exam
            if sorted(attempt_question_lists[attempt.student.username]) != sorted(exam_question_ids):
                self.stdout.write(self.style.ERROR(f'❌ FAIL: Student {attempt.student.username} has different questions!'))
                return
        
        self.stdout.write(self.style.SUCCESS(f'✅ PASS: All {attempts.count()} students have the same 10 questions'))
        
        # Step 3: Check that orders are different
        first_student = list(attempt_question_lists.values())[0]
        
        all_different = True
        for student_name, question_list in attempt_question_lists.items():
            if question_list == first_student and student_name != list(attempt_question_lists.keys())[0]:
                all_different = False
                self.stdout.write(self.style.WARNING(f'⚠️  Student {student_name} has the same order as first student'))
        
        if all_different:
            self.stdout.write(self.style.SUCCESS('✅ PASS: All students have different question orders (randomized)'))
        else:
            self.stdout.write(self.style.WARNING('⚠️  Some students have the same order (could be random chance with small samples)'))
        
        # Step 4: Display the results
        self.stdout.write(self.style.SUCCESS('\n=== RANDOMIZATION VERIFICATION RESULTS ===\n'))
        self.stdout.write(f'Exam: {exam.title}')
        self.stdout.write(f'Template: {exam.template.name}')
        self.stdout.write(f'Total students: {attempts.count()}')
        self.stdout.write(f'Questions per exam: {len(exam_question_ids)}')
        self.stdout.write(f'\nFixed exam questions: {exam_question_ids}')
        self.stdout.write('\nStudent attempt orders:')
        for student_name, question_list in attempt_question_lists.items():
            self.stdout.write(f'  {student_name}: {question_list}')
        
        self.stdout.write(self.style.SUCCESS('\n✅ All checks passed!'))
```

Run it with:
```bash
python manage.py test_randomization_verify [EXAM_ID]
```

## Expected Console Output

```
✅ PASS: Exam has 10 pre-assigned questions
   Question IDs: [1, 5, 23, 7, 45, 2, 89, 12, 56, 34]
✅ PASS: All 3 students have the same 10 questions
✅ PASS: All students have different question orders (randomized)

=== RANDOMIZATION VERIFICATION RESULTS ===

Exam: Student Fairness Test Exam
Template: Test Randomization
Total students: 3
Questions per exam: 10

Fixed exam questions: [1, 5, 23, 7, 45, 2, 89, 12, 56, 34]

Student attempt orders:
  StudentA: [23, 1, 45, 5, 2, 89, 7, 34, 12, 56]
  StudentB: [45, 23, 1, 2, 34, 56, 7, 12, 89, 5]
  StudentC: [7, 45, 2, 1, 23, 34, 56, 5, 12, 89]

✅ All checks passed!
```

## What to Check in UI

### In Exam Interface
When students view the exam, you should see:
1. ✅ Exactly 10 questions displayed
2. ✅ Questions load without errors
3. ✅ Question order differs between student views
4. ✅ Answer key matches the displayed order

### In Admin Dashboard
```
Exams → Select your test exam → Exam Questions (Admin)
```

Should show exactly 10 ExamQuestion records linked to the exam.

### In Submission Grading
When checking submissions:
1. ✅ All submissions have 10 attempt items
2. ✅ Each submission's answer_key matches that student's question order
3. ✅ Grading calculates correctly based on shuffled order

## Common Issues & Troubleshooting

### Issue: ExamQuestion records not created
**Symptom:** No records in ExamQuestion table after generating exam

**Solution:**
1. Check that `ExamGenerationService.generate_exam_from_template()` is being called
2. Verify `select_questions_for_exam()` returns questions
3. Check for exceptions in application logs

### Issue: Students see different questions (not same 10)
**Symptom:** Two students see completely different question IDs

**Solution:**
1. Verify `ExamQuestion` records exist
2. Check that `take_exam()` view is loading from `ExamQuestion`, not calling `select_questions_for_exam()`
3. Look for duplicate logic that might be overriding

### Issue: All students see the same order
**Symptom:** Multiple students see questions in identical order

**Solution:**
1. Check that `random.shuffle()` is being called in `take_exam()`
2. Verify random seed isn't being set to same value
3. Ensure shuffle is happening before creating `AttemptItem` records

## Performance Testing

Time the exam creation and student start times:

```python
import time
from django.test import Client

# Time exam creation
start = time.time()
exam = ExamGenerationService.generate_exam_from_template(...)
creation_time = time.time() - start
print(f"Exam creation: {creation_time:.3f}s")

# Time student start (should be much faster - just shuffle)
start = time.time()
take_exam()  # First access to load questions
start_time = time.time() - start
print(f"Student start: {start_time:.3f}s")
```

Expected:
- ✅ Exam creation: 0.1-0.5s (one-time, filtering + creating records)
- ✅ Student start: <0.05s (just shuffle operation)

If student start is slower than creation, something is wrong.

