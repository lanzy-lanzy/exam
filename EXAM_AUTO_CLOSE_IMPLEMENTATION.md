# Exam Auto-Close Implementation Guide

## Overview

This document outlines the implementation of the **Exam Auto-Close** feature, which automatically closes and submits an exam when:
1. **No person is detected** for 5+ seconds during an active exam
2. **Camera is disabled** or disconnected during an active exam

## Features Implemented

### 1. No Person Detection Auto-Close
- **Trigger**: No person detected for 5+ seconds after exam has been started
- **Action**: Exam automatically submits with a violation record
- **Applies to**: 
  - `python-person-detection.js` (Python backend detection)
  - `camera-proctoring.js` (Face-api.js detection)
  - `simple-camera-proctoring.js` (Motion detection)

### 2. Camera Disabled Auto-Close
- **Trigger**: Camera stream ends or is disabled
- **Action**: Exam automatically submits after 3 seconds warning
- **Applies to**: All detection methods

### 3. User Notification
- Alert dialog shows the reason for exam closure
- UI updates show "Exam Terminated" status
- Form is disabled to prevent further interactions
- Violation record is created with auto_closed flag

## Modified Files

### JavaScript Files

#### 1. `static/js/python-person-detection.js`
**Changes:**
- Added `examTerminated` flag to prevent multiple closures
- Added `cameraDisabled` flag to track camera status
- Modified `handleDetectionResult()` to trigger auto-close when no person detected for 5+ seconds
- Added `terminateExamAutomatically()` method
- Added `handleCameraDisabled()` method
- Added `submitExamForm()` method to auto-submit with violation data
- Added camera track 'ended' event listener

**Key Methods:**
```javascript
terminateExamAutomatically(violationType, reason)
// Safely terminates exam and submits with violation record

handleCameraDisabled()
// Handles camera disconnection

submitExamForm(violation)
// Submits exam form with violation data and disables UI
```

#### 2. `static/js/camera-proctoring.js`
**Changes:**
- Enabled auto-termination (changed `noFaceTimerDuration` from 999999000 to 5000)
- Modified `handleNoFaceDetected()` to call auto-close method
- Added camera track event listener for disconnection
- Added `terminateExamAutomatically()` method
- Added `handleCameraDisabled()` method
- Added `submitExamForm()` method

**Key Changes:**
```javascript
// Before (disabled)
this.noFaceTimerDuration = 999999000; // Effectively disabled

// After (enabled with 5 seconds)
this.noFaceTimerDuration = 5000; // 5 seconds - will trigger auto-close
```

#### 3. `static/js/simple-camera-proctoring.js`
**Changes:**
- Enabled auto-termination (changed `noMotionTimerDuration` from 999999000 to 5000)
- Modified `handleNoMotionDetected()` to call auto-close method
- Added camera track event listener for disconnection
- Added `terminateExamAutomatically()` method
- Added `handleCameraDisabled()` method
- Added `submitExamForm()` method

## Implementation Timeline

### Sequence of Events

#### No Person Detection Scenario
1. Person leaves camera view
2. No person detected for 5 seconds
3. `terminateExamAutomatically('no_person_detected', reason)` is called
4. Violation record is created with `auto_closed: true`
5. Alert shows: "Your exam has been automatically closed due to: No person detected for 5+ seconds. Exam auto-closed."
6. Exam form is auto-submitted with violation data
7. Backend processes submission and records violation

#### Camera Disabled Scenario
1. User disables camera or camera is unplugged
2. Stream track ends, `handleCameraDisabled()` is triggered
3. After 500ms timeout, `terminateExamAutomatically('camera_disabled', reason)` is called
4. Alert shows: "Your exam has been automatically closed due to: Camera was disabled or disconnected. Exam auto-closed."
5. Same submission process as above

### Violation Record Structure

```json
{
  "type": "no_person_detected" | "camera_disabled",
  "reason": "Detailed reason message",
  "timestamp": "ISO 8601 timestamp",
  "auto_closed": true
}
```

## Backend Handling

The existing `take_exam` view in `exams/views.py` already handles proctoring violations:

```python
# Line 961-981 in views.py
if proctoring_violation:
    try:
        violation_data = json.loads(proctoring_violation)
        violation_instance = ProctoringViolation.objects.create(
            attempt=attempt,
            violation_type=violation_data.get('type'),
            reason=violation_data.get('reason'),
            violation_data=json.dumps(violation_data),
            is_exam_terminated=True  # Set for auto-closed exams
        )
        print(f"Proctoring violation recorded: {violation_data}")
    except json.JSONDecodeError:
        print(f"Invalid violation data: {proctoring_violation}")
```

Auto-closed violations will be automatically:
- Recorded in the `ProctoringViolation` model
- Marked with `is_exam_terminated=True`
- Associated with the exam attempt
- Grade deduction applied based on exam's `violation_percentage`

## Configuration

### Timing Constants

These can be adjusted in the JavaScript files:

#### Python Person Detection
```javascript
this.maxNoPersonTime = 5000;        // 5 seconds before auto-close
this.cameraDisabledDuration = 3000; // 3 seconds before auto-close for camera disconnect
```

#### Camera Proctoring
```javascript
this.noFaceTimerDuration = 5000; // 5 seconds before auto-close
```

#### Simple Camera Proctoring
```javascript
this.noMotionTimerDuration = 5000; // 5 seconds before auto-close
```

## User Experience Flow

### Normal Exam Flow
```
Start Exam
  ↓
[Camera Permission Requested]
  ↓
[Person Detection Verification - 5 seconds]
  ↓
Exam Unlocked
  ↓
Student Takes Exam
  ↓
[Continuous Monitoring]
  ↓
Student Submits OR Time Expires
  ↓
Exam Completed
```

### Auto-Close Flow
```
Start Exam
  ↓
[Person Detected & Verified]
  ↓
Exam Unlocked
  ↓
[No Person for 5+ seconds OR Camera Disabled]
  ↓
"Exam has been automatically closed"
  ↓
[Form Auto-Submits]
  ↓
Exam Submitted with Violation
  ↓
Grade Deduction Applied
```

## Testing Scenarios

### Test 1: No Person Detection Auto-Close
1. Start an exam
2. Wait for person verification (5 seconds)
3. Leave camera view for 5+ seconds
4. Expected: Exam closes with alert, violation recorded

### Test 2: Camera Disconnection Auto-Close
1. Start an exam
2. During exam, unplug camera or deny camera access
3. Expected: After 3 seconds, exam closes with alert, violation recorded

### Test 3: Manual Submission (No Auto-Close)
1. Start an exam
2. Verify person detection
3. Complete all questions
4. Click "Submit Exam" button
5. Expected: Exam submits normally without violation

### Test 4: Tab Switching Still Works
1. Start an exam
2. Switch tabs/windows
3. Expected: Tab restriction violation recorded (separate feature)
4. Continue exam or close based on violation count

## Logging and Debugging

### Console Messages

Auto-close events log detailed information:

```javascript
console.error('EXAM AUTO-CLOSED:', { violationType, reason });
console.log('Auto-submitting exam...');
```

### Browser DevTools Inspection

To debug auto-close behavior:
1. Open DevTools Console (F12)
2. Look for messages prefixed with "EXAM AUTO-CLOSED"
3. Check Network tab for form submission
4. Verify violation data in request payload

## Security Considerations

1. **CSRF Protection**: Violation data is submitted within the existing form with CSRF token
2. **Form Submission**: Form is disabled after violation to prevent tampering
3. **Idempotency**: Multiple `terminateExamAutomatically()` calls are prevented with `examTerminated` flag
4. **Backend Validation**: Server-side validation ensures violation is properly recorded

## Backward Compatibility

- Existing exams without auto-close continue to work
- Legacy proctoring violations still recorded normally
- No database schema changes required
- Works with existing violation percentage feature

## Future Enhancements

1. **Configurable Timeouts**: Add settings per exam for auto-close timing
2. **Warning Countdown**: Show visual countdown before auto-close (e.g., "5...4...3...")
3. **Instructor Notifications**: Notify instructor of auto-closed exams in real-time
4. **Recovery Option**: Allow student brief opportunity to re-verify camera
5. **Mobile Detection**: Improve auto-close for mobile camera permissions

## Troubleshooting

### Issue: Exam not auto-closing when person not detected
**Solution**: Check browser console for errors, verify `examStarted` flag is true

### Issue: Camera disconnection not triggering auto-close
**Solution**: Ensure stream track event listeners are attached, check camera hardware

### Issue: Violation data not being recorded
**Solution**: Verify form submission is successful, check backend logs for errors

### Issue: Multiple alerts showing
**Solution**: The `examTerminated` flag should prevent this; reload page if stuck

## Summary

The auto-close feature provides robust proctoring security by:
- Automatically closing exams when students are not visible
- Handling camera disconnections gracefully
- Maintaining audit trail with violation records
- Integrating seamlessly with existing grading system
- Providing clear user feedback

This ensures exam integrity while respecting student privacy and providing transparent communication about proctoring requirements.
