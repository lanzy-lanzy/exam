# Violation Penalty Percentage - Instructor User Guide

## Overview

The **Violation Penalty Percentage** feature allows you to set how much a student's grade is deducted for each proctoring violation during an exam. This gives you full control over how strictly violations are penalized.

## What Are Proctoring Violations?

Proctoring violations are detected when students:
- Switch tabs or applications during the exam
- Minimize or blur the exam window
- Disable the camera (if using camera proctoring)
- Look away from the camera for extended periods
- Multiple people appear in the camera view

## Setting the Violation Penalty

### Step 1: Create a New Exam

1. Log in as an instructor
2. Go to **"Generate New Exam"**
3. Fill in the exam details:
   - Select a template
   - Enter exam title
   - Enter description (optional)

### Step 2: Configure Violation Penalty

Look for the **"Violation Penalty Per Incident (%)"** section:

```
┌─────────────────────────────────────────────────────────────┐
│ ⚠️  Violation Penalty Per Incident (%)                    │
│     (Default: 2%)                                          │
├─────────────────────────────────────────────────────────────┤
│ Input field: [_______]  % per violation                     │
│                                                              │
│ Percentage deducted from final score for each proctoring   │
│ violation (tab switching, face detection issues, window    │
│ blur, etc.)                                                 │
└─────────────────────────────────────────────────────────────┘
```

### Step 3: Enter Your Desired Percentage

Enter a value between **0% and 100%**:

**Examples:**
- `2.00` = 2% per violation (default, lenient)
- `5.00` = 5% per violation (moderate)
- `10.00` = 10% per violation (strict)
- `0.00` = No penalty for violations (disabled)

### Step 4: Set Other Exam Settings

- **Passing Score**: Minimum grade to pass (default: 75%)
- **Duration**: Time limit for the exam

### Step 5: Create the Exam

Click **"Generate Exam"** to save your exam with the violation penalty setting.

## How It Works

### Score Calculation Formula

```
Final Score = Base Score - (Number of Violations × Violation Penalty %)

Example:
- Student's base score: 85%
- Number of violations: 2
- Violation penalty: 5% per violation
- Final score: 85% - (2 × 5%) = 85% - 10% = 75%
```

### Important Notes

- **Minimum Score**: Score cannot go below 0%
- **All Violations Count**: Each violation (tab switch, window blur, etc.) counts equally
- **Cumulative**: Multiple violations stack their penalties
- **Applied at Submission**: Penalties are calculated when the exam is submitted

## Recommended Penalty Percentages

### By Assessment Type

| Exam Type | Recommended % | Rationale |
|-----------|---------------|-----------|
| **Low-Stakes Quiz** | 0% - 1% | Minimal impact, focus on learning |
| **Classroom Exam** | 2% - 3% | Slight penalty for minor distractions |
| **Midterm/Final** | 5% - 7% | Moderate penalty for cheating prevention |
| **Certification** | 10% - 15% | Strict penalty for high-stakes exams |
| **Online Proctored** | 3% - 5% | Standard online exam proctoring |

### Scenario-Based Examples

**Scenario 1: Online Course**
- Many technical glitches expected
- Setting: 1% - 2% per violation
- Rationale: Students may accidently switch tabs

**Scenario 2: Controlled Testing Center**
- Tight supervision available
- Setting: 5% - 10% per violation
- Rationale: Can enforce stricter guidelines

**Scenario 3: High-Volume Assessment**
- Quick feedback needed
- Setting: 0% (violations disabled)
- Rationale: Focus on knowledge assessment

**Scenario 4: Certification Exam**
- High stakes and legal requirements
- Setting: 15% + per violation
- Rationale: Prevent academic dishonesty

## Viewing Student Scores

### Student Results Page

When students finish the exam, they can see:

```
┌─────────────────────────────────────────┐
│ Your Exam Results                       │
├─────────────────────────────────────────┤
│ Base Score:              82.50%         │
│ Violations Deducted:    -10.00% (2 × 5%)│
├─────────────────────────────────────────┤
│ FINAL SCORE:             72.50%         │
├─────────────────────────────────────────┤
│ Status: PASSED (≥ 75%)   ✓              │
│                                         │
│ Violations:                             │
│ • Tab switching (2 times)  = -5% each   │
│ • Window blur (0 times)                 │
└─────────────────────────────────────────┘
```

### Admin Dashboard

View exam violation statistics:
- Total violations per exam
- Average violations per student
- Violation types distribution
- Impact on grades

## Editing Exam Settings

### Can You Change It After Creation?

Currently, you can view and modify the violation penalty in the Django admin:

1. Go to **Admin Panel** → **Exams**
2. Click on the exam you want to edit
3. Update the "Violation Percentage" field
4. Click **Save**

**Note**: Changes apply only to future submissions. Past submissions keep their original penalty calculation.

## Best Practices

### ✓ DO:
- Set a clear, consistent violation penalty across similar exams
- Communicate the violation policy to students before the exam
- Document your violation penalty settings for compliance
- Test with a sample exam before high-stakes testing
- Review violation patterns to adjust penalties

### ✗ DON'T:
- Set extremely harsh penalties (>15%) without warning
- Change penalties mid-semester without notification
- Set to 0% if you want any proctoring enforcement
- Ignore violations - they indicate potential cheating

## Communicating with Students

### Sample Syllabus Language

> "Online exams are monitored for academic integrity. Proctoring violations (such as tab switching, window minimization, or other suspicious activity) will result in a **5% deduction from the final exam score per violation**. Multiple violations may accumulate. Egregious violations may result in disciplinary action."

### Sample Pre-Exam Announcement

> "For today's exam:
> - Keep the exam window in focus at all times
> - Do not switch tabs or applications
> - Keep your camera enabled (if applicable)
> - Violations will result in a 3% penalty each
> - Any questions? Contact your instructor before starting."

## Troubleshooting

### Question: Why does my student have so many violations?

**Possible Causes:**
- Technical issues (browser crashes, network issues)
- Multitasking (checking email, notes, etc.)
- Legitimate breaks that triggered window blur

**Solutions:**
- Review the violation logs for specific times
- Talk to the student about their experience
- Adjust your penalty percentage if you see patterns

### Question: How do I disable violations?

**Solution:**
- Set violation percentage to `0.00`
- Violations will still be recorded for compliance
- But no grade deduction will occur

### Question: Can I adjust scores manually?

**Yes:**
1. Go to exam submissions
2. Click on a student's submission
3. Manually adjust points awarded for questions
4. The system will recalculate the final score

## FAQ

**Q: Are violations detected automatically?**
A: Yes, the system uses JavaScript to detect tab switches, window blur, and camera issues. No instructor action is needed.

**Q: What if a student has a legitimate reason for violations?**
A: You can manually adjust their score in the submission grading interface.

**Q: Can different questions have different violation penalties?**
A: No, the penalty applies to the entire exam. All violations are weighted equally.

**Q: Do violations show on the student's transcript?**
A: Only the final score is recorded. Violation details are available to instructors only.

**Q: Can students see why points were deducted?**
A: Yes, they can see the violation details and deductions on their results page.

**Q: What's the maximum number of violations before the exam stops?**
A: There's no automatic stop. You must set the violation penalty appropriately to discourage repeated violations.

## Additional Resources

- [Proctoring Violations Documentation](CAMERA_PROCTORING_GUIDE.md)
- [Tab Restriction Guide](TAB_RESTRICTION_GUIDE.md)
- [Exam Results Export Guide](EXPORT_RESULTS_IMPLEMENTATION.md)

## Support

If you have questions about setting violation penalties:

1. Check this guide
2. Review the exam admin interface
3. Contact your system administrator
4. Check the technical documentation files

---

**Remember**: The goal is to maintain academic integrity while being fair to students. Choose a violation penalty that matches your course standards and student circumstances.
