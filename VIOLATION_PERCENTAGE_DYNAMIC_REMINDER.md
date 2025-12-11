# Dynamic Violation Percentage in Exam Reminder

## Update Summary

The exam access/reminder page now **dynamically displays the violation percentage** configured for each exam, instead of hardcoding "-5%".

### What Changed

**File**: `templates/exams/access_exam.html`

### Before (Hardcoded)
```html
<!-- Line 98: Proctoring reminder -->
<li><strong>Single person only:</strong> Multiple faces detected will result in <strong>-5% penalty per violation</strong></li>

<!-- Line 115: Tab restriction reminder -->
<li><strong>Stay on exam tab:</strong> Switching tabs or windows will result in <strong>-5% penalty per violation</strong></li>
```

### After (Dynamic)
```html
<!-- Line 98: Proctoring reminder -->
<li><strong>Single person only:</strong> Multiple faces detected will result in <strong>-{{ exam.violation_percentage }}% penalty per violation</strong></li>

<!-- Line 115: Tab restriction reminder -->
<li><strong>Stay on exam tab:</strong> Switching tabs or windows will result in <strong>-{{ exam.violation_percentage }}% penalty per violation</strong></li>
```

---

## How It Works

### Flow
1. **Exam Creation**: Instructor sets `violation_percentage` (e.g., 7%)
2. **Exam Access**: Student navigates to exam
3. **Reminder Display**: System shows configured percentage dynamically
   - "Single person only: Multiple faces detected will result in **-7% penalty per violation**"
   - "Stay on exam tab: Switching tabs or windows will result in **-7% penalty per violation**"

### Django Template Variable
```django
{{ exam.violation_percentage }}
```

This pulls the value directly from the `Exam` model's `violation_percentage` field.

---

## Benefits

✅ **Transparent**: Students see the actual penalty for their exam  
✅ **Accurate**: Matches the configured setting, no confusion  
✅ **Dynamic**: Different exams show different penalties  
✅ **Professional**: Shows that the system is carefully configured  

---

## Examples

### Example 1: Lenient Exam
```
Exam: "Weekly Quiz"
Violation %: 2%

Student sees:
• "Multiple faces detected will result in -2% penalty per violation"
• "Switching tabs will result in -2% penalty per violation"
```

### Example 2: Strict Exam
```
Exam: "Final Certification Exam"
Violation %: 10%

Student sees:
• "Multiple faces detected will result in -10% penalty per violation"
• "Switching tabs will result in -10% penalty per violation"
```

### Example 3: Disabled Violations
```
Exam: "Practice Test"
Violation %: 0%

Student sees:
• "Multiple faces detected will result in -0% penalty per violation"
• "Switching tabs will result in -0% penalty per violation"
```

---

## Technical Details

### Template Variables Available
```django
{{ exam.violation_percentage }}  ← The configured percentage
{{ exam.passing_score }}        ← Already used in template
{{ exam.title }}                ← Already used in template
{{ exam.duration_minutes }}     ← Already used in template
```

### Database Connection
```
ExamAttempt → access_exam.html uses {{ exam.violation_percentage }}
  ↓
Exam Model → violation_percentage field
  ↓
Database → exams_exam table, violation_percentage column
```

### View Function Requirements
The view that renders `access_exam.html` must pass the `exam` object:

```python
context = {
    'exam': exam,  # ← Required for dynamic percentage
    'token': token,
    'existing_attempt': existing_attempt,
}
```

---

## File Details

### Modified File
**Path**: `templates/exams/access_exam.html`

**Lines Changed**:
- Line 98: Proctoring penalty updated
- Line 115: Tab restriction penalty updated

**Format**: Django template variable `{{ exam.violation_percentage }}`

### Context Requirements
The template expects:
- `exam` object with `violation_percentage` field
- `exam.title`
- `exam.description`
- `exam.duration_minutes`
- `exam.passing_score`
- All already provided by the view

---

## Integration Points

### Views Using This Template
The following Django views render `access_exam.html`:
```python
# exams/views.py
def access_exam(request, token):
    # Gets exam object
    # Renders access_exam.html with exam context
```

### Student Workflow
```
1. Student clicks "Take Exam"
   ↓
2. access_exam view processes
   ↓
3. Template renders with {{ exam.violation_percentage }}
   ↓
4. Student sees dynamic penalty percentage
   ↓
5. Student acknowledges and starts exam
```

---

## Testing Checklist

- [ ] Create exam with 2% violation percentage
  - [ ] Verify reminder shows "-2% penalty per violation"
  
- [ ] Create exam with 5% violation percentage
  - [ ] Verify reminder shows "-5% penalty per violation"
  
- [ ] Create exam with 10% violation percentage
  - [ ] Verify reminder shows "-10% penalty per violation"
  
- [ ] Create exam with 0% violation percentage
  - [ ] Verify reminder shows "-0% penalty per violation"
  
- [ ] Create exam with 3.5% violation percentage
  - [ ] Verify reminder shows "-3.5% penalty per violation"

---

## Browser Display

### What Student Sees (Example: 5% violation percentage)

```
┌─────────────────────────────────────────────────────┐
│ 🎥 Proctoring & Monitoring                         │
│                                                     │
│ • Camera access required: Your webcam will monitor  │
│   you during the exam                               │
│                                                     │
│ • Single person only: Multiple faces detected       │
│   will result in -5% penalty per violation         │
│                                                     │
│ • Stay visible: Keep your face clearly visible      │
│   throughout the exam                               │
│                                                     │
│ • No assistance: Having another person present      │
│   is considered cheating                            │
└─────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────┐
│ 🖥️ Tab & Window Restrictions                       │
│                                                     │
│ • Stay on exam tab: Switching tabs or windows       │
│   will result in -5% penalty per violation         │
│                                                     │
│ • No external resources: Do not open other          │
│   websites, documents, or applications              │
│                                                     │
│ • Fullscreen recommended: Minimize distractions     │
│   by using fullscreen mode                          │
│                                                     │
│ • All violations are logged: Your instructor        │
│   will be notified of any suspicious activity       │
└─────────────────────────────────────────────────────┘
```

---

## Consistency with Exam Details

### Data Integrity
The reminder now shows the **exact same percentage** that:
1. Instructor set when creating exam
2. System uses to calculate scores
3. Student sees in results

This ensures **complete consistency** throughout the student's exam experience.

---

## Migration & Deployment

### No Additional Migration Needed
- Template change only
- Database already has `violation_percentage` field
- No code changes required in views

### Deployment Steps
1. Update `templates/exams/access_exam.html`
2. Restart Django application
3. Test with exams having different violation percentages
4. No database migration needed

---

## Documentation

### For Instructors
- Explain that students will see the configured percentage
- Example: "Your exam is set to 7% per violation"

### For Students
- The reminder shows the exact penalty they can incur
- Transparent and fair system
- Clear expectations before starting

### For System Admin
- Template now uses exam's configured percentage
- Automated display matching database value
- No manual updates needed

---

## Verification

### How to Verify Implementation

1. **Create Test Exam**
   ```
   Title: "Dynamic Test"
   Violation Percentage: 7.5%
   ```

2. **Generate Token**
   ```
   Generate token for student
   ```

3. **Access Exam as Student**
   ```
   Click "Take Exam"
   ```

4. **Check Reminder**
   ```
   Verify it shows:
   "-7.5% penalty per violation"
   (NOT "-5%" or other hardcoded value)
   ```

5. **Try Different Percentages**
   ```
   Create multiple exams with different %
   Verify each shows correct percentage
   ```

---

## Summary

✅ **Dynamic**: Violation percentage now displays from database
✅ **Accurate**: Shows exact configured value
✅ **Simple**: Only template variable change
✅ **Transparent**: Students see true penalty before starting
✅ **Consistent**: Matches what system actually applies

The exam reminder page now perfectly reflects the violation penalty configured for each exam!

---

## Files Modified

- `templates/exams/access_exam.html` (2 lines updated)

## Total Changes
- Lines modified: 2
- Lines added: 0
- Lines deleted: 0
- Impact: High (Student-facing information now accurate)

---

**Implementation Date**: November 24, 2025  
**Related Feature**: Dynamic Violation Percentage  
**Status**: Complete and Ready  
