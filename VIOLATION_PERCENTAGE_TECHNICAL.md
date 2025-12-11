# Technical Documentation: Dynamic Violation Percentage

## System Architecture

### Component Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                    Django Web Application                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────────┐    ┌──────────────────┐                 │
│  │  Exam Creation   │    │  Exam Taking     │                 │
│  │  (Template)      │    │  (Frontend JS)   │                 │
│  └────────┬─────────┘    └────────┬─────────┘                 │
│           │                       │                            │
│           ├──────────────┬────────┘                            │
│           │              │                                      │
│           v              v                                      │
│  ┌─────────────────────────────────┐                          │
│  │  violation_percentage field      │                          │
│  │  (stored in Exam model)          │                          │
│  └──────────────┬──────────────────┘                          │
│                 │                                              │
│                 v                                              │
│  ┌─────────────────────────────────┐                          │
│  │  Exam Submission Processing     │                          │
│  │  (views.py - take_exam)         │                          │
│  │  - Parse violations             │                          │
│  │  - Apply percentage deduction   │                          │
│  │  - Save ProctoringViolation     │                          │
│  └──────────────┬──────────────────┘                          │
│                 │                                              │
│                 v                                              │
│  ┌─────────────────────────────────┐                          │
│  │  Score Calculation              │                          │
│  │  Final = Base - (Count × %)     │                          │
│  └─────────────────────────────────┘                          │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

## Database Schema

### Exam Model Addition

```python
# models.py - Exam class
class Exam(models.Model):
    # ... existing fields ...
    violation_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=2.00,
        help_text="Percentage deducted per violation (e.g., tab switch, face detection)"
    )
```

### Database Table Structure

```
Table: exams_exam
┌────────────────────────────────────────┐
│ Column Name          │ Type      │ Key │
├────────────────────────────────────────┤
│ id                   │ INTEGER   │ PRI │
│ title                │ VARCHAR   │     │
│ description          │ TEXT      │     │
│ template_id          │ INTEGER   │ FK  │
│ created_by_id        │ INTEGER   │ FK  │
│ ...                  │ ...       │ ... │
│ passing_score        │ DECIMAL   │     │
│ violation_percentage │ DECIMAL   │ NEW │
│ is_active            │ BOOLEAN   │     │
└────────────────────────────────────────┘
```

### Related Tables

```
ProctoringViolation
┌──────────────────────────────┐
│ attempt_id (FK)              │
│ violation_type (VARCHAR)     │
│ grade_deduction (DECIMAL)    │ ← Uses exam.violation_percentage
│ timestamp (DATETIME)         │
│ is_exam_terminated (BOOLEAN) │
└──────────────────────────────┘
```

## API/View Implementation

### Form Handler: generate_exam_page

```python
@login_required
def generate_exam_page(request):
    if request.method == 'POST':
        # ... other fields ...
        violation_percentage = request.POST.get('violation_percentage', '2.00')
        
        # Validate
        try:
            violation_percentage = float(violation_percentage)
            if violation_percentage < 0 or violation_percentage > 100:
                messages.error(request, 'Violation percentage must be between 0 and 100.')
                return redirect('exams:generate_exam')
        except (ValueError, TypeError):
            violation_percentage = 2.00
        
        # Create exam with violation_percentage
        exam = Exam.objects.create(
            title=title,
            violation_percentage=violation_percentage,
            # ... other fields ...
        )
```

### Exam Submission Handler: take_exam

#### Processing Proctoring Violations

```python
# lines 972-1000
if proctoring_violations:
    import json
    try:
        violations_data = json.loads(proctoring_violations)
        violations_list = violations_data.get('violations', [])
        
        # KEY CHANGE: Use exam's configured percentage
        exam_violation_percentage = float(attempt.exam.violation_percentage)
        
        for violation in violations_list:
            violation_obj = ProctoringViolation.objects.create(
                attempt=attempt,
                violation_type=violation.get('type', 'multiple_persons'),
                reason=f"Multiple persons detected ({violation.get('personCount', 'unknown')} persons)",
                is_exam_terminated=False,
                grade_deduction=exam_violation_percentage  # ← Dynamic deduction
            )
            violation_obj.set_violation_data_dict(violation)
            violation_obj.save()
        
        # Recalculate total based on actual count
        total_violation_deduction = len(violations_list) * exam_violation_percentage
        
    except json.JSONDecodeError:
        print(f"Invalid violations data: {proctoring_violations}")
```

#### Processing Tab Violations

```python
# lines 1002-1028
if tab_violations:
    import json
    try:
        tab_violations_data = json.loads(tab_violations)
        violations_list = tab_violations_data.get('violations', [])
        
        # KEY CHANGE: Use exam's configured percentage
        exam_violation_percentage = float(attempt.exam.violation_percentage)
        
        for violation in violations_list:
            violation_obj = ProctoringViolation.objects.create(
                attempt=attempt,
                violation_type=violation.get('type', 'tab_switch'),
                reason=violation.get('reason', 'Tab switching detected'),
                is_exam_terminated=force_terminated,
                grade_deduction=exam_violation_percentage  # ← Dynamic deduction
            )
            violation_obj.set_violation_data_dict(violation)
            violation_obj.save()
        
        # Recalculate based on actual violation count
        tab_deduction = len(violations_list) * exam_violation_percentage
        total_violation_deduction += tab_deduction
        
    except json.JSONDecodeError:
        print(f"Invalid tab violations data: {tab_violations}")
```

## Score Calculation Flow

### Step 1: Calculate Base Score

```python
def calculate_score(self):
    """ExamAttempt.calculate_score()"""
    total_points = 0
    earned_points = 0
    
    for item in self.items.all():
        total_points += float(item.question.points)
        if item.points_awarded is not None:
            earned_points += float(item.points_awarded)
    
    base_score = (earned_points / total_points) * 100 if total_points > 0 else 0
    return base_score
```

### Step 2: Get Violation Deductions

```python
def get_total_violation_deduction(self):
    """ExamAttempt.get_total_violation_deduction()"""
    return sum(
        violation.grade_deduction 
        for violation in self.violations.all() 
        if violation.grade_deduction
    )
    
    # Example:
    # violation1.grade_deduction = 5.00  (exam.violation_percentage for first violation)
    # violation2.grade_deduction = 5.00  (exam.violation_percentage for second violation)
    # violation3.grade_deduction = 5.00  (exam.violation_percentage for third violation)
    # Total = 15.00
```

### Step 3: Apply Deductions

```python
def calculate_score(self):
    """Complete implementation"""
    base_score = ...  # Step 1
    
    # Step 2: Get violation deductions
    total_deduction = 0
    violations = self.violations.all()
    for violation in violations:
        if violation.grade_deduction:
            total_deduction += violation.grade_deduction
    
    # Step 3: Calculate final score
    final_score = max(0, base_score - total_deduction)
    return round(final_score, 2)
    
    # Example:
    # base_score = 85.00
    # total_deduction = 15.00 (3 violations × 5%)
    # final_score = max(0, 85.00 - 15.00) = 70.00
```

## Data Flow Diagram

### From Frontend to Database

```
┌────────────────────────────────────────────────────────────┐
│ Student takes exam and triggers violations                │
└────────────────────────┬─────────────────────────────────┘
                         │
                         v
┌────────────────────────────────────────────────────────────┐
│ JavaScript collects violations                            │
│ Example: [{type: "tab_switch", ...}, ...]                │
└────────────────────────┬─────────────────────────────────┘
                         │
                         v
┌────────────────────────────────────────────────────────────┐
│ Student submits exam via POST                            │
│ Data: tab_violations = JSON string                       │
└────────────────────────┬─────────────────────────────────┘
                         │
                         v
┌────────────────────────────────────────────────────────────┐
│ take_exam view processes submission                       │
│ 1. Parse JSON violations                                 │
│ 2. Get exam.violation_percentage                         │
│ 3. Create ProctoringViolation records                    │
└────────────────────────┬─────────────────────────────────┘
                         │
                         v
┌────────────────────────────────────────────────────────────┐
│ Database: ProctoringViolation table                       │
│ ├── violation_type: "tab_switch"                         │
│ ├── grade_deduction: 5.00  (from exam.violation_%)      │
│ └── timestamp: ...                                       │
└────────────────────────┬─────────────────────────────────┘
                         │
                         v
┌────────────────────────────────────────────────────────────┐
│ calculate_score() method                                 │
│ 1. Get base_score from graded answers                   │
│ 2. Sum all violation.grade_deduction values             │
│ 3. final_score = base - total_deduction                │
└────────────────────────────────────────────────────────────┘
                         │
                         v
┌────────────────────────────────────────────────────────────┐
│ Final score stored and displayed to student             │
└────────────────────────────────────────────────────────────┘
```

## Configuration Examples

### Example 1: Lenient Setting (2%)

```python
# Exam creation
exam = Exam.objects.create(
    title="Quiz 1",
    violation_percentage=2.00
)

# Violation processing
for i in range(3):  # 3 violations
    ProctoringViolation.objects.create(
        attempt=attempt,
        grade_deduction=2.00
    )

# Score calculation
base_score = 90.00
total_deduction = 3 * 2.00  # 6.00
final_score = 90.00 - 6.00  # 84.00
```

### Example 2: Moderate Setting (5%)

```python
exam = Exam.objects.create(
    title="Midterm",
    violation_percentage=5.00
)

# 2 violations
total_deduction = 2 * 5.00  # 10.00
final_score = 95.00 - 10.00  # 85.00
```

### Example 3: Strict Setting (10%)

```python
exam = Exam.objects.create(
    title="Final Exam",
    violation_percentage=10.00
)

# 2 violations
total_deduction = 2 * 10.00  # 20.00
final_score = 85.00 - 20.00  # 65.00
```

### Example 4: Disabled (0%)

```python
exam = Exam.objects.create(
    title="Practice Test",
    violation_percentage=0.00  # No penalty
)

# Violations recorded but no deduction
final_score = 85.00  # No change
```

## Admin Interface Integration

```python
# admin.py - ExamAdmin
@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = (
        'title', 
        'template', 
        'created_by', 
        'duration_minutes', 
        'violation_percentage',  # ← New column
        'passing_score', 
        'is_active'
    )
    
    fieldsets = (
        ('Exam Details', {
            'fields': ('title', 'description', 'template', 'created_by', 'course', 'created_at')
        }),
        ('Exam Settings', {
            'fields': ('duration_minutes', 'passing_score', 'violation_percentage', 'scheduled_at', 'is_active')
        }),
        ('Answer Key', {
            'fields': ('answer_key',),
            'classes': ('collapse',)
        })
    )
```

## Migration Details

### SQL Generated

```sql
ALTER TABLE exams_exam 
ADD COLUMN violation_percentage decimal(5, 2) NOT NULL DEFAULT 2.00;
```

### Migration File

```python
# migrations/0013_exam_violation_percentage.py
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [
        ('exams', '0012_exam_passing_score'),
    ]

    operations = [
        migrations.AddField(
            model_name='exam',
            name='violation_percentage',
            field=models.DecimalField(
                decimal_places=2, 
                default=2.0, 
                help_text='Percentage deducted per violation (e.g., tab switch, face detection)', 
                max_digits=5
            ),
        ),
    ]
```

## Query Examples

### Get All Exams with Custom Violation Penalty

```python
# Get exams with non-default violation percentage
exams = Exam.objects.exclude(violation_percentage=2.00)

# Get exams with high violation penalty (>=10%)
strict_exams = Exam.objects.filter(violation_percentage__gte=10)

# Get exams with disabled violations
no_violation_exams = Exam.objects.filter(violation_percentage=0)
```

### Calculate Average Violations Per Exam

```python
from django.db.models import Count, Avg

exams_with_stats = Exam.objects.annotate(
    total_violations=Count('attempts__violations'),
    avg_violations=Avg('attempts__violations__id')
)
```

### Get Student Scores with Violations

```python
attempts = ExamAttempt.objects.filter(
    exam__violation_percentage=5.00
).select_related('exam').prefetch_related('violations')

for attempt in attempts:
    base_score = attempt.calculate_score()  # Already includes deductions
    violation_count = attempt.violations.count()
    deduction = violation_count * attempt.exam.violation_percentage
```

## Performance Considerations

### Database Indexes

```python
# Recommended indexes for performance
class Meta:
    indexes = [
        models.Index(fields=['violation_percentage']),
        models.Index(fields=['created_by', 'violation_percentage']),
    ]
```

### Query Optimization

```python
# Avoid N+1 queries
attempts = ExamAttempt.objects.select_related(
    'exam',
    'student'
).prefetch_related(
    'violations'
).all()
```

## Testing

### Unit Test Example

```python
def test_violation_percentage_calculation(self):
    exam = Exam.objects.create(
        title="Test Exam",
        violation_percentage=5.00
    )
    
    attempt = ExamAttempt.objects.create(
        exam=exam,
        student=self.student
    )
    
    # Create violations
    for i in range(3):
        ProctoringViolation.objects.create(
            attempt=attempt,
            violation_type='tab_switch',
            grade_deduction=5.00
        )
    
    # Calculate and verify
    total_deduction = attempt.get_total_violation_deduction()
    self.assertEqual(total_deduction, 15.00)  # 3 × 5%
```

## Debugging Tips

### View Violation Details

```python
# Django shell
from exams.models import ExamAttempt

attempt = ExamAttempt.objects.get(id=1)
print(f"Exam violation %: {attempt.exam.violation_percentage}")
print(f"Total violations: {attempt.violations.count()}")

for v in attempt.violations.all():
    print(f"  {v.violation_type}: {v.grade_deduction}%")

print(f"Total deduction: {attempt.get_total_violation_deduction()}%")
print(f"Final score: {attempt.calculate_score()}%")
```

### Check Admin Interface

1. Go to Django admin
2. Navigate to Exams
3. Open an exam
4. Check "Violation Percentage" field value
5. View related violations in ProctoringViolation list

## Common Issues & Solutions

| Issue | Cause | Solution |
|-------|-------|----------|
| Deductions too high | Percentage set too high | Reduce violation_percentage |
| No deductions applying | violation_percentage = 0 | Set to value > 0 |
| Inconsistent scores | Different exams different % | Verify exam.violation_percentage |
| Migration not applying | Not run migrate command | Run `python manage.py migrate` |
