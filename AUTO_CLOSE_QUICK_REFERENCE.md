# Exam Auto-Close - Quick Reference

## One-Sentence Summary
Exams automatically close and submit when no person is detected for 5+ seconds or camera is disabled.

## Modified Files
```
static/js/python-person-detection.js      ✅
static/js/camera-proctoring.js             ✅
static/js/simple-camera-proctoring.js      ✅
```

## New Methods Added (All Three Files)

### `terminateExamAutomatically(violationType, reason)`
Safely closes exam, creates violation record, and auto-submits form.

**Parameters:**
- `violationType`: string - Type of violation ('no_person_detected', 'camera_disabled', etc.)
- `reason`: string - Human-readable reason for closure

**Example:**
```javascript
this.terminateExamAutomatically(
    'no_person_detected', 
    'No person detected for 5+ seconds. Exam auto-closed.'
);
```

### `handleCameraDisabled()`
Handles camera stream disconnection or disable events.

**Behavior:**
- Sets `cameraDisabled` flag
- Logs warning to console
- Updates UI status
- Triggers auto-close if exam is active

### `submitExamForm(violation)`
Submits the exam form with violation data.

**Parameters:**
- `violation`: object - Violation details to include

**Behavior:**
- Adds violation to hidden form field
- Disables form interaction
- Submits form
- Logs action to console

## Configuration Quick Edit

### Adjust Auto-Close Timeout

**File: `static/js/python-person-detection.js`**
```javascript
// Line 25 - Change auto-close delay (milliseconds)
this.maxNoPersonTime = 5000; // 5 seconds
```

**File: `static/js/camera-proctoring.js`**
```javascript
// Line 16 - Change auto-close delay (milliseconds)
this.noFaceTimerDuration = 5000; // 5 seconds
```

**File: `static/js/simple-camera-proctoring.js`**
```javascript
// Line 23 - Change auto-close delay (milliseconds)
this.noMotionTimerDuration = 5000; // 5 seconds
```

## Violation Data Structure

Auto-closed exams submit this violation data:

```json
{
    "type": "no_person_detected" | "camera_disabled",
    "reason": "Detailed explanation message",
    "timestamp": "2025-12-08T10:30:45.123Z",
    "auto_closed": true
}
```

Backend receives via `request.POST['proctoring_violation']` and creates:

```python
ProctoringViolation(
    attempt=exam_attempt,
    violation_type="no_person_detected",
    reason="No person detected for 5+ seconds. Exam auto-closed.",
    violation_data=json.dumps(violation_dict),
    is_exam_terminated=True,
    grade_deduction=exam.violation_percentage
)
```

## Flow Diagram

```
┌─────────────────────────┐
│ Exam Starts             │
└────────────┬────────────┘
             │
             ▼
┌─────────────────────────┐
│ Camera Permission       │
│ Requested               │
└────────────┬────────────┘
             │
             ▼
┌─────────────────────────┐
│ Person Detected &       │
│ Verified (5 sec)        │
└────────────┬────────────┘
             │
         ┌───┴────────────────────┐
         │                        │
         ▼                        ▼
   ┌──────────────┐         ┌──────────────┐
   │ Exam Active  │         │ No Person    │
   │              │         │ Detected     │
   └──────────────┘         └───────┬──────┘
         │                          │
    ┌────┴─────────────────────────┬┘
    │                              │
    ├─ 5+ seconds ────────┐       │ (or Camera Disabled)
    │                     │       │
    │                     ▼       ▼
    │              ┌──────────────────────┐
    │              │ terminateExamAuto... │
    │              │ Show Alert           │
    │              │ Auto-Submit Form     │
    │              └──────────┬───────────┘
    │                         │
    └─ Student Submits ──────┬┘
                             │
                             ▼
                    ┌──────────────────┐
                    │ Record Violation │
                    │ Apply Deduction  │
                    │ Show Results     │
                    └──────────────────┘
```

## Testing Commands

### Test Auto-Close (No Person)
1. Open exam page
2. Wait for verification (5 sec)
3. Leave camera view
4. Wait 5+ seconds
5. ✓ Exam should close with alert

### Test Camera Disconnect
1. Open exam page
2. Start exam
3. Disable camera in browser settings (Settings → Privacy → Camera)
4. Wait 3 seconds
5. ✓ Exam should close with alert

### Debug Mode
Open browser console and check for:
```
EXAM AUTO-CLOSED: {violationType: "...", reason: "..."}
```

## Common Issues & Solutions

| Issue | Solution |
|-------|----------|
| Exam not closing | Check `examStarted` flag is true, verify console errors |
| Camera not detecting disconnect | Ensure track event listeners attached |
| Violation not recorded | Check form submission succeeded, verify backend |
| Multiple alerts | Reload page, `examTerminated` flag prevents duplicates |
| Timeout too short/long | Edit millisecond values in configuration section above |

## Code Locations

| Feature | File | Line |
|---------|------|------|
| Python Detection | `python-person-detection.js` | 290-316 |
| Camera Proctoring | `camera-proctoring.js` | 214-231 |
| Simple Proctoring | `simple-camera-proctoring.js` | 255-266 |
| Auto-Close Logic | All files | See `terminateExamAutomatically()` |
| Camera Monitor | All files | In `startCamera()` method |
| Form Submit | All files | See `submitExamForm()` |

## Grade Impact

Auto-closed violations automatically trigger grade deduction:

```
Deduction = Exam.violation_percentage × Number of Violations
```

Example:
- Exam has `violation_percentage = 2%`
- Student gets 1 auto-close violation
- Grade deducted by 2%

## Disable Auto-Close (Emergency)

To temporarily disable auto-close in production:

**Python Detection:**
```javascript
this.maxNoPersonTime = 999999000; // ~31 years
```

**Camera Proctoring:**
```javascript
this.noFaceTimerDuration = 999999000;
```

**Simple Proctoring:**
```javascript
this.noMotionTimerDuration = 999999000;
```

## Git Rollback

To revert all changes:
```bash
git diff static/js/
git checkout -- static/js/python-person-detection.js
git checkout -- static/js/camera-proctoring.js
git checkout -- static/js/simple-camera-proctoring.js
```

## Important Notes

⚠️ **Idempotency**: Multiple closures prevented by `examTerminated` flag
⚠️ **Backend Handling**: No code changes needed - existing views handle violations
⚠️ **CSRF Protected**: Violation submission uses existing form CSRF token
⚠️ **Backward Compatible**: Exams without auto-close continue working normally

---

**Quick Links:**
- Full Docs: `EXAM_AUTO_CLOSE_IMPLEMENTATION.md`
- Summary: `EXAM_AUTO_CLOSE_SUMMARY.md`  
- This File: `AUTO_CLOSE_QUICK_REFERENCE.md`
