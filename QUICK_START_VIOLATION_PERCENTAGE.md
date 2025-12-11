# Quick Start: Dynamic Violation Percentage

## 🚀 Get Started in 3 Steps

### Step 1: Apply Migration
```bash
python manage.py migrate
```

### Step 2: Create Exam with Custom Violation Penalty
1. Log in as instructor
2. Go to **"Generate New Exam"**
3. Fill in exam details
4. **Set "Violation Penalty Per Incident (%)"** → e.g., `5`
5. Click **"Generate Exam"**

### Step 3: Verify in Admin
1. Go to **Django Admin** → **Exams**
2. Click on your exam
3. See **"Violation Percentage"** field

---

## 📊 Examples

| Scenario | Setting | Effect |
|----------|---------|--------|
| Lenient | 2% | 3 violations = -6% |
| Moderate | 5% | 3 violations = -15% |
| Strict | 10% | 3 violations = -30% |
| Disabled | 0% | No deduction |

---

## 💡 What Gets Deducted?

When students:
- Switch tabs ❌
- Minimize window ❌  
- Disable camera ❌
- Look away (extended) ❌
- Multiple people appear ❌

Each = **Your configured %** deduction

---

## 📝 Form Field

**Location**: Exam generation form
**Default**: 2%
**Range**: 0-100%
**Format**: Decimal (e.g., 2.50, 5.00)

---

## 🔍 View Results

**Instructor Admin**:
- Django Admin → Exams → List view (shows violation_percentage)

**Student Results**:
- Shows violations and deductions after submission

---

## ⚡ Key Points

✓ Set once per exam
✓ Applied automatically to all violations
✓ Shown to students in results
✓ Editable in admin anytime
✓ Backward compatible

---

## 🆘 Troubleshooting

**Migration fails?**
```bash
python manage.py migrate --fake exams 0013_exam_violation_percentage
python manage.py migrate
```

**Field not showing in form?**
- Clear browser cache
- Refresh page
- Check permissions

**Deductions not applying?**
- Verify violation_percentage > 0
- Check violation records in admin
- Review calculate_score() in exam attempt

---

## 📖 Full Documentation

- [User Guide](VIOLATION_PERCENTAGE_USER_GUIDE.md)
- [Technical Details](VIOLATION_PERCENTAGE_TECHNICAL.md)
- [Feature Overview](VIOLATION_PERCENTAGE_FEATURE.md)

---

## File Changes Summary

```
exams/
├── models.py (added violation_percentage field)
├── views.py (updated exam creation and violation processing)
├── admin.py (updated admin interface)
└── migrations/
    └── 0013_exam_violation_percentage.py (new)

templates/
└── exams/
    └── generate_exam.html (added form section)
```
