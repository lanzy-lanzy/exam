# Testing Randomized Exam Questions

## Setup Test Data

```bash
python manage.py shell
```

```python
from accounts.models import User
from testbank.models import Topic, BloomLevel, Question, QuestionChoice
from testspecs.models import TestTemplate, SpecificationCell
from exams.models import Exam, ExamToken
from django.utils import timezone
from datetime import timedelta

# Create or get instructor
instructor = User.objects.filter(role='instructor').first()
if not instructor:
    instructor = User.objects.create_user(
        username='instructor1',
        password='test123',
        role='instructor',
        email='instructor@test.com'
    )

# Create or get students
students = []
for i in range(3):
    student, _ = User.objects.get_or_create(
        username=f'student{i+1}',
        defaults={'password': 'test123', 'role': 'student', 'email': f'student{i+1}@test.com'}
    )
    students.append(student)

# Create topics
topic1, _ = Topic.objects.get_or_create(name='Topic 1', created_by=instructor)
topic2, _ = Topic.objects.get_or_create(name='Topic 2', created_by=instructor)

# Create Bloom levels
bl_knowledge, _ = BloomLevel.objects.get_or_create(name='Knowledge', order=1)
bl_comprehension, _ = BloomLevel.objects.get_or_create(name='Comprehension', order=2)

# Create 10 MCQ questions for Topic 1, Knowledge level
for i in range(1, 11):
    q, created = Question.objects.get_or_create(
        text=f'Topic 1 Knowledge Question {i}',
        topic=topic1,
        bloom_level=bl_knowledge,
        created_by=instructor,
        defaults={'question_type': 'mcq', 'points': 1}
    )
    if created:
        # Add choices
        for j, letter in enumerate(['A', 'B', 'C', 'D']):
            is_correct = (j == 0)  # First choice is correct
            QuestionChoice.objects.create(
                question=q,
                choice_letter=letter,
                choice_text=f'Option {letter}',
                is_correct=is_correct
            )

# Create 10 MCQ questions for Topic 2, Comprehension level
for i in range(1, 11):
    q, created = Question.objects.get_or_create(
        text=f'Topic 2 Comprehension Question {i}',
        topic=topic2,
        bloom_level=bl_comprehension,
        created_by=instructor,
        defaults={'question_type': 'mcq', 'points': 2}
    )
    if created:
        # Add choices
        for j, letter in enumerate(['A', 'B', 'C', 'D']):
            is_correct = (j == 1)  # Second choice is correct
            QuestionChoice.objects.create(
                question=q,
                choice_letter=letter,
                choice_text=f'Option {letter}',
                is_correct=is_correct
            )

# Create template
template = TestTemplate.objects.create(
    title='Test Template',
    created_by=instructor,
    description='Template for randomization testing'
)

# Add specification cells (5 questions from each topic)
SpecificationCell.objects.create(
    template=template,
    topic=topic1,
    bloom_level=bl_knowledge,
    question_count=5,
    order=1
)

SpecificationCell.objects.create(
    template=template,
    topic=topic2,
    bloom_level=bl_comprehension,
    question_count=5,
    order=2
)

# Create exam from template
exam = Exam.objects.create(
    title='Randomization Test Exam',
    description='Exam to test question randomization',
    template=template,
    created_by=instructor,
    passing_score=75.00
)

# Generate tokens for students
expires_at = timezone.now() + timedelta(hours=24)
for student in students:
    ExamToken.objects.create(
        exam=exam,
        student=student,
        token=f'token-{student.id}',
        expires_at=expires_at
    )

print("Test data created successfully!")
print(f"Exam ID: {exam.id}")
print(f"Template ID: {template.id}")
print(f"Students: {[s.username for s in students]}")
print(f"Questions created: {Question.objects.filter(created_by=instructor).count()}")
```

## Manual Testing Steps

### Step 1: Access the Exam as First Student

1. Login as `student1` / `test123`
2. Navigate to "Take Exam"
3. Enter the exam token: `token-<student1_id>`
4. Click "Start Exam"
5. Note down which questions appear (e.g., "Topic 1 Question #1, Topic 2 Question #3, ...")
6. Save/write this down: **Student 1 Questions: Q1, Q3, Q7, Q2, Q8**

### Step 2: Access the Exam as Second Student

1. Logout and login as `student2` / `test123`
2. Navigate to "Take Exam"
3. Enter the exam token: `token-<student2_id>`
4. Click "Start Exam"
5. Check which questions appear
6. **Verify these are DIFFERENT from Student 1**
7. Save: **Student 2 Questions: Q4, Q5, Q6, Q9, Q10**

### Step 3: Access the Exam as Third Student

1. Logout and login as `student3` / `test123`
2. Repeat the process
3. **Verify these are DIFFERENT from both Student 1 and Student 2**
4. Save: **Student 3 Questions: Q2, Q4, Q8, Q1, Q9**

### Step 4: Verify Each Student Can Complete Their Exam

1. As student1, answer all questions and submit
2. Verify score is calculated correctly
3. Repeat for student2 and student3

### Step 5: Check Answer Keys

1. Login as instructor
2. Go to "View Answer Key"
3. Verify the answer key shows the questions from the first student attempt
4. The order should match the questions student1 saw

### Step 6: Verify Analytics

1. As instructor, go to "Analytics Dashboard"
2. Check "Item Analysis"
3. Verify it shows all 10 unique questions (across all student attempts)
4. Each question should have attempt counts from the students who answered it

## Expected Results

✅ **Pass:** Each student sees different questions from the pool
✅ **Pass:** Questions change between student attempts
✅ **Pass:** All questions come from the same specification (Topic 1 Knowledge + Topic 2 Comprehension)
✅ **Pass:** Total of 10 questions per student (5 + 5)
✅ **Pass:** Answer keys are generated correctly
✅ **Pass:** Scores calculate correctly
✅ **Pass:** Item analysis works across all student attempts

## Troubleshooting

If a test fails:

1. **Same questions for different students:**
   - Check `ExamGenerationService.select_questions_for_exam()` is being called
   - Verify `random.sample()` is working
   - Check that `take_exam()` creates new `AttemptItem` records

2. **Answer key missing:**
   - Check that `attempt.exam.answer_key` is being populated
   - Verify the answer key generation logic in `take_exam()` view

3. **Item analysis doesn't show all questions:**
   - Check that `all_question_ids` set is collecting from all attempts
   - Verify question objects are being fetched correctly

4. **Scores are incorrect:**
   - Check `auto_grade_mcq()` is matching correct answers
   - Verify answer key has correct choice letters
