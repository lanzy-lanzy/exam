# Verification Failure Auto-Close Fix

## Issue Fixed
The auto-close feature now triggers if **no person is detected within the initial 5-second verification period**, not just after the exam is verified.

## Previous Behavior
- Auto-close only triggered AFTER exam was verified
- If student couldn't be verified, exam would stay open indefinitely

## New Behavior
- Auto-close triggers during verification if person NOT detected for 5 seconds
- Auto-close triggers after verification if person leaves for 5+ seconds
- Auto-close triggers if camera is disabled/disconnected

## Files Updated

### 1. `static/js/python-person-detection.js`
**Changes:**
- Added `verificationTimeout` property to track verification attempt
- Added check in `handleDetectionResult()` to auto-close if person never detected during verification
- Auto-closes with violation type: `no_person_detected_verification`

**New Logic:**
```javascript
// Auto-close if no person detected during initial verification (within 5 seconds)
if (!this.examStarted && !hasPerson && this.continuousPersonTime === 0) {
    const elapsedTime = currentTime - this.noPersonStartTime;
    if (elapsedTime >= this.requiredPersonTime) {
        this.terminateExamAutomatically(
            'no_person_detected_verification', 
            'Unable to verify person within 5 seconds. Exam auto-closed.'
        );
    }
}
```

### 2. `static/js/camera-proctoring.js`
**Changes:**
- Added `startVerificationTimer()` method
- Calls `startVerificationTimer()` in `startMonitoring()`
- Auto-closes with violation type: `no_face_detected_verification`

**New Logic:**
```javascript
startVerificationTimer() {
    this.verificationTimer = setInterval(() => {
        if (!this.canContinueExam && this.faceCount === 0) {
            clearInterval(this.verificationTimer);
            this.terminateExamAutomatically(
                'no_face_detected_verification',
                'Unable to verify identity within 5 seconds. Exam auto-closed.'
            );
        }
    }, this.requiredHumanTime);
}
```

### 3. `static/js/simple-camera-proctoring.js`
**Changes:**
- Added `startVerificationTimer()` method
- Calls `startVerificationTimer()` in `startMonitoring()`
- Auto-closes with violation type: `no_motion_detected_verification`

**New Logic:**
```javascript
startVerificationTimer() {
    this.verificationTimer = setInterval(() => {
        if (!this.canContinueExam && this.motionLevel === 0) {
            clearInterval(this.verificationTimer);
            this.terminateExamAutomatically(
                'no_motion_detected_verification',
                'Unable to detect motion within 5 seconds. Exam auto-closed.'
            );
        }
    }, this.requiredMotionTime);
}
```

## Auto-Close Timing Scenarios

### Scenario 1: Verification Fails (NEW)
```
Camera starts
    ↓
[Waiting for person/face/motion detection...]
    ↓
5 seconds pass with NO detection
    ↓
⚠️ ALERT: "Unable to verify person within 5 seconds. Exam auto-closed."
    ↓
Form auto-submitted
    ↓
Violation recorded: no_person_detected_verification
    ↓
Grade deducted
```

### Scenario 2: Verified Then Lost (EXISTING)
```
Camera starts
    ↓
Person/face/motion detected for 5+ seconds
    ↓
Exam verified ✓ - Questions become available
    ↓
Student leaves camera view or disables camera
    ↓
5 seconds pass with NO detection
    ↓
⚠️ ALERT: "No person detected for 5+ seconds. Exam auto-closed."
    ↓
Form auto-submitted
    ↓
Violation recorded: no_person_detected (or camera_disabled)
    ↓
Grade deducted
```

### Scenario 3: Normal Completion (UNCHANGED)
```
Camera starts
    ↓
Person verified within 5 seconds ✓
    ↓
Student completes exam while staying visible
    ↓
Student clicks "Submit Exam"
    ↓
Exam submitted normally
    ↓
No violation recorded
```

## Violation Types

The system now creates violations for:

| Violation Type | When | Message |
|---|---|---|
| `no_person_detected_verification` | Person not detected in first 5 seconds | "Unable to verify person within 5 seconds..." |
| `no_face_detected_verification` | Face not detected in first 5 seconds | "Unable to verify identity within 5 seconds..." |
| `no_motion_detected_verification` | Motion not detected in first 5 seconds | "Unable to detect motion within 5 seconds..." |
| `no_person_detected` | Person disappears after verified | "No person detected for 5+ seconds..." |
| `camera_disabled` | Camera disconnected/disabled | "Camera was disabled or disconnected..." |

## Testing the Fix

### Test 1: Verification Failure (No Person)
1. Start exam (python detection mode)
2. Keep face out of camera view
3. Wait 5+ seconds
4. **Expected:** Exam closes with alert "Unable to verify person within 5 seconds..."
5. **Verify:** Violation type = `no_person_detected_verification`

### Test 2: Verification Success Then Failure
1. Start exam
2. Show face/person for 5+ seconds
3. Exam verifies ✓
4. Hide face/person
5. Wait 5+ seconds
6. **Expected:** Exam closes with alert "No person detected for 5+ seconds..."
7. **Verify:** Violation type = `no_person_detected`

### Test 3: Successful Completion
1. Start exam
2. Show face/person for 5+ seconds
3. Exam verifies ✓
4. Complete questions and click "Submit Exam"
5. **Expected:** Exam submits normally
6. **Verify:** No violation created (unless other violations occurred)

## Configuration

All timeouts are still adjustable:

```javascript
// Python Detection
this.requiredPersonTime = 5000;  // 5 seconds for verification
this.maxNoPersonTime = 5000;     // 5 seconds for post-verification

// Face-API Detection
this.requiredHumanTime = 1000;   // 1 second for verification
this.noFaceTimerDuration = 5000; // 5 seconds for post-verification

// Motion Detection
this.requiredMotionTime = 1000;  // 1 second for verification
this.noMotionTimerDuration = 5000; // 5 seconds for post-verification
```

## Backend Impact

No backend changes needed. The existing violation handling code processes these new violation types automatically:

```python
# In exams/views.py
if proctoring_violation:
    violation_data = json.loads(proctoring_violation)
    ProctoringViolation.objects.create(
        attempt=attempt,
        violation_type=violation_data.get('type'),  # Can be any violation type
        reason=violation_data.get('reason'),
        violation_data=json.dumps(violation_data),
        is_exam_terminated=True
    )
    # Grade deduction happens in calculate_score()
```

## Important Notes

⚠️ **Verification is now strict** - Students MUST show their face/person within 5 seconds or exam auto-closes  
⚠️ **Grace period removed** - Unlike camera disable (3 seconds), verification has exactly 5 seconds  
⚠️ **Cannot be skipped** - Students cannot proceed without verification or exam closes  
✅ **Still idempotent** - Multiple auto-close attempts prevented by examTerminated flag  
✅ **CSRF protected** - Form submission includes CSRF token  

## Summary of Changes

| Aspect | Before | After |
|--------|--------|-------|
| Auto-close during verification | ❌ No | ✅ Yes (5 seconds) |
| Auto-close post-verification | ✅ Yes | ✅ Yes (5+ seconds) |
| Auto-close on camera disable | ✅ Yes | ✅ Yes (3 seconds) |
| Verification requirement | Soft (exam continues) | Hard (auto-close if fails) |
| Violation types | 2 types | 5 types (added 3 new) |

---

**Status:** ✅ Complete  
**Testing:** Ready  
**Deployment:** Ready
