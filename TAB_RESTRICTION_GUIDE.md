# Tab Restriction Proctoring System

This document describes the implementation of tab switching restrictions and monitoring during exam taking in the EXAMTOS system.

## Overview

The Tab Restriction Proctoring System prevents students from switching tabs, opening new windows, or losing focus from the exam interface during an active exam session. It monitors various user actions and applies penalties for violations.

## Features Implemented

### 1. Tab Switching Detection
- **Browser Tab Changes**: Detects when students switch to other browser tabs
- **Window Focus Loss**: Monitors when the exam window loses focus
- **New Tab/Window Prevention**: Blocks common keyboard shortcuts used to open new tabs
- **Developer Tools Blocking**: Prevents access to browser developer tools

### 2. Violation Management
- **Progressive Warnings**: Students receive warnings for violations before termination
- **Grade Deductions**: Each violation results in a percentage deduction from the final grade
- **Automatic Termination**: Exam is automatically submitted after maximum violations
- **Real-time Feedback**: Students see violation counts and remaining warnings

### 3. User Interface Integration
- **Proctoring Status Panel**: Shows tab monitoring status in the exam interface
- **Violation Counter**: Displays current violation count and warnings
- **Warning Overlays**: Full-screen warnings appear when violations occur
- **Floating Notifications**: Small notifications for minor violations

## Technical Implementation

### Backend Components

#### 1. Database Model Extensions
```python
# New violation types added to ProctoringViolation model
VIOLATION_TYPES = [
    ('multiple_faces', 'Multiple Faces Detected'),
    ('no_face', 'No Face Detected'),
    ('no_face_timeout', 'Extended No Face Detection'),
    ('camera_disabled', 'Camera Disabled'),
    ('tab_switch', 'Tab Switching Detected'),      # NEW
    ('window_blur', 'Window Focus Lost'),          # NEW
    ('other', 'Other Violation')
]
```

#### 2. View Enhancements
The `take_exam` view now processes tab violation data:
- Handles `tab_violations` POST parameter
- Creates violation records with grade deductions
- Supports forced termination scenarios
- Maintains compatibility with existing proctoring systems

### Frontend Components

#### 1. JavaScript Class: `TabRestrictionProctoring`
Located in: `static/js/tab-restriction-proctoring.js`

**Key Features:**
- Event-driven violation detection
- Configurable warning thresholds
- Grade deduction tracking
- Automatic exam termination
- Real-time UI updates

**Configuration Options:**
```javascript
const tabRestrictionProctoring = new TabRestrictionProctoring({
    enableWarnings: true,           // Show warning overlays
    enableForceSubmission: true,    // Auto-submit after max violations
    showViolationOverlay: true,     // Display full-screen warnings
    warningDuration: 5000,         // Warning display time (ms)
    gradeDeduction: 2,             // Percentage deduction per violation
    maxWarnings: 3                 // Maximum violations before termination
});
```

#### 2. Detection Methods

**Page Visibility API:**
```javascript
document.addEventListener('visibilitychange', () => {
    if (document.hidden) {
        recordViolation('tab_switch', 'Student switched to another tab or window');
    }
});
```

**Window Focus Monitoring:**
```javascript
window.addEventListener('blur', () => {
    recordViolation('window_blur', 'Browser window lost focus');
});
```

**Keyboard Shortcut Prevention:**
```javascript
// Prevents Ctrl+T, Ctrl+N, Ctrl+W, Alt+Tab, F11, F12, etc.
document.addEventListener('keydown', (e) => {
    if (isRestrictedKeyboardShortcut(e)) {
        e.preventDefault();
        showKeyboardWarning();
        return false;
    }
});
```

### Integration with Existing Systems

#### 1. Camera Proctoring Compatibility
The tab restriction system works alongside existing camera proctoring:
- Both systems can run simultaneously
- Violations are tracked separately
- UI displays status for both systems
- Combined grade deductions are calculated

#### 2. Exam Interface Updates
- Added tab monitoring status to proctoring panel
- Violation counter shows real-time updates
- Progressive color coding (green → yellow → red)
- Maintains existing exam navigation functionality

## User Experience

### 1. Student Workflow
1. **Exam Start**: Tab monitoring activates automatically when exam begins
2. **Active Monitoring**: System continuously monitors for violations
3. **Violation Warning**: Full-screen warning appears for each violation
4. **Progressive Penalties**: Grade deductions increase with violations
5. **Automatic Termination**: Exam submits after maximum violations reached

### 2. Warning System
- **First Violation**: Yellow warning with grade deduction notice
- **Subsequent Violations**: Orange warnings with escalating penalties
- **Final Warning**: Red warning indicating next violation will terminate exam
- **Termination**: Full-screen notification with auto-submission countdown

### 3. Visual Feedback
- **Status Indicators**: Green (active), Yellow (warning), Red (critical)
- **Violation Counter**: Updates in real-time in proctoring panel
- **Progress Feedback**: Shows remaining warnings before termination
- **Grade Impact**: Displays cumulative grade deductions

## Administrative Features

### 1. Violation Reporting
Instructors can view tab restriction violations in Django Admin:
- Filter by violation type (tab_switch, window_blur)
- View detailed violation timestamps
- See grade deduction amounts
- Export violation reports

### 2. Exam Attempt Review
Violations are automatically added to exam attempt notes:
- Visible during manual grading
- Includes violation type, reason, and timestamp
- Shows grade deduction amounts
- Links to detailed violation data

### 3. Analytics Dashboard
- Track violation patterns across exams
- Identify students with frequent violations
- Monitor system effectiveness
- Generate compliance reports

## Configuration Options

### 1. Violation Thresholds
```javascript
// Configurable in TabRestrictionProctoring constructor
maxWarnings: 3,              // Number of violations before termination
gradeDeduction: 2,           // Percentage deduction per violation
violationCooldown: 2000,     // Minimum time between violations (ms)
```

### 2. Warning Display
```javascript
warningDuration: 5000,       // How long warnings are displayed
showViolationOverlay: true,  // Enable full-screen warnings
enableWarnings: true,        // Enable warning system
```

### 3. Termination Behavior
```javascript
enableForceSubmission: true, // Auto-submit after max violations
terminationDelay: 3000,      // Delay before auto-submission (ms)
```

## Security Considerations

### 1. Client-Side Limitations
- JavaScript-based detection can be bypassed by technical users
- Relies on browser cooperation for event detection
- Cannot prevent all forms of academic dishonesty

### 2. Recommended Complementary Measures
- Use alongside camera proctoring for comprehensive monitoring
- Implement server-side time tracking for additional validation
- Consider randomized question pools to reduce cheating incentives
- Enable detailed logging for post-exam review

### 3. Browser Compatibility
- Requires modern browsers supporting Page Visibility API
- Tested on Chrome, Firefox, Safari, and Edge
- Mobile browsers have limited support for focus detection

## Installation and Setup

### 1. Files Added/Modified
- `static/js/tab-restriction-proctoring.js` (NEW)
- `templates/exams/take_exam.html` (MODIFIED)
- `exams/models.py` (MODIFIED - new violation types)
- `exams/views.py` (MODIFIED - tab violation processing)
- `exams/admin.py` (MODIFIED - violation display)

### 2. Database Migrations
```bash
python manage.py makemigrations exams
python manage.py migrate
```

### 3. Template Integration
The system is automatically integrated into the exam taking interface:
- JavaScript files are loaded automatically
- Monitoring starts when exam begins
- No additional configuration required

## Testing

### 1. Manual Testing
- Open exam in browser
- Attempt to switch tabs (Ctrl+Tab, clicking other tabs)
- Try opening new tabs (Ctrl+T, Ctrl+N)
- Test window focus loss (Alt+Tab)
- Verify warnings and grade deductions appear

### 2. Automated Testing
Run the test script:
```bash
python test_tab_restrictions.py
```

### 3. Validation Checklist
- [ ] Tab switching detected and recorded
- [ ] Grade deductions calculated correctly
- [ ] Violation warnings display properly
- [ ] Auto-termination works after max violations
- [ ] Admin panel shows violations correctly
- [ ] Exam submission includes violation data

## Future Enhancements

### 1. Advanced Detection
- Mouse movement outside browser window
- Copy/paste prevention
- Screen recording detection
- Virtual machine detection

### 2. Customizable Policies
- Different violation thresholds per exam
- Instructor-configurable penalty amounts
- Time-based violation forgiveness
- Subject-specific restriction levels

### 3. Enhanced Analytics
- Violation pattern analysis
- Predictive cheating detection
- Real-time monitoring dashboard
- Integration with learning management systems

## Troubleshooting

### 1. Common Issues
- **False Positives**: Adjust violation cooldown period
- **Browser Compatibility**: Test with different browsers
- **Performance**: Monitor JavaScript execution impact
- **User Experience**: Balance security with usability

### 2. Debug Mode
Enable console logging to troubleshoot issues:
```javascript
// Add to TabRestrictionProctoring constructor
debug: true  // Enables detailed console logging
```

### 3. Support Considerations
- Provide clear instructions to students about restrictions
- Offer technical support for browser-related issues
- Have backup exam procedures for technical failures
- Document violation review process for appeals