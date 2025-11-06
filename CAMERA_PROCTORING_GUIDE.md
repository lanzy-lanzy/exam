# Camera Motion Detection and Proctoring System

This system implements real-time camera motion detection for exam proctoring with the following specifications:

## Features Implemented

### 1. Camera Motion Detection
- **Human Presence Verification**: System detects human presence through motion analysis
- **5-Second Verification Rule**: Student must be detected for at least 5 seconds before exam access is granted
- **Multiple Face Detection**: System terminates exam if multiple faces are detected (advanced version with face-api.js)
- **No Human Detection**: Exam terminates if no human is detected for 5+ seconds

### 2. Exam Access Control
- **Disabled Exam Interface**: Exam questions are disabled until camera verification is complete
- **Visual Feedback**: Clear status indicators show verification progress
- **Real-time Monitoring**: Continuous monitoring throughout the exam duration

### 3. Violation Handling
- **Automatic Termination**: Exam automatically submits when violations occur
- **Violation Logging**: All violations are logged with timestamps and details
- **Admin Visibility**: Instructors can view violation reports in the admin panel

## System Components

### 1. JavaScript Modules

#### `camera-proctoring.js` (Advanced)
- Uses face-api.js for accurate face detection
- Detects multiple faces
- Provides detailed facial landmark analysis
- Requires model files to be downloaded

#### `simple-camera-proctoring.js` (Basic)
- Uses motion detection as fallback
- No external dependencies
- Basic presence detection through pixel movement analysis
- Lighter weight and more reliable

### 2. Backend Integration

#### `ProctoringViolation` Model
```python
class ProctoringViolation(models.Model):
    attempt = models.ForeignKey(ExamAttempt, on_delete=models.CASCADE)
    violation_type = models.CharField(max_length=20, choices=VIOLATION_TYPES)
    reason = models.TextField()
    violation_data = models.JSONField(default=dict)
    timestamp = models.DateTimeField(auto_now_add=True)
    is_exam_terminated = models.BooleanField(default=False)
```

#### Updated `take_exam` View
- Handles proctoring violation data from form submissions
- Creates violation records in database
- Adds violation notes to exam attempt items

### 3. User Interface

#### Camera Widget
- **Video Feed**: Live camera preview
- **Status Indicators**: Real-time proctoring status
- **Progress Bar**: Shows verification progress
- **Toggle Button**: Minimize/maximize camera view

#### Exam Interface
- **Disabled State**: Overlay prevents interaction until verified
- **Enhanced Navigation**: Proctoring checks before question navigation
- **Modified Submission**: Includes violation data in form submission

## Proctoring Rules

### 1. Verification Phase
- Student must be visible to camera for 5 consecutive seconds
- Progress bar shows verification status
- Exam interface remains disabled until verification complete

### 2. Monitoring Phase
- Continuous monitoring after initial verification
- Detection of presence/motion every 500ms (advanced) or 1000ms (basic)
- Automatic violation triggers based on conditions

### 3. Violation Types

#### `multiple_faces`
- **Trigger**: More than one face detected
- **Action**: Immediate exam termination
- **Only available in advanced mode**

#### `no_face` / `no_motion`
- **Trigger**: No human detected for 5+ seconds
- **Action**: Exam termination with warning

#### `no_face_timeout` / `no_motion_timeout`
- **Trigger**: Extended period without detection
- **Action**: Automatic exam submission

## Installation and Setup

### 1. Basic Setup (Motion Detection)
The system works out of the box with the simple motion detection:

```python
# Already included in the take_exam.html template
# No additional setup required
```

### 2. Advanced Setup (Face Detection)
For face detection capabilities:

1. Download face-api.js models:
   ```bash
   # Use the provided script
   python download_models.py
   # OR manually download to static/js/models/
   ```

2. Ensure face-api.js CDN is accessible:
   ```html
   <script src=\"https://cdn.jsdelivr.net/npm/face-api.js@0.22.2/dist/face-api.min.js\"></script>
   ```

### 3. Database Migration
```bash
python manage.py makemigrations exams
python manage.py migrate
```

## Configuration

### Camera Settings
```javascript
const proctoringConfig = {
    detectionInterval: 500,  // Check frequency (ms)
    noMotionTimerDuration: 5000,  // Violation threshold (ms)
    requiredMotionTime: 5000,  // Verification time (ms)
    motionThreshold: 50,  // Motion sensitivity (basic mode)
    confidenceThreshold: 0.5  // Face detection confidence (advanced)
};
```

### Exam Template
The proctoring interface is automatically included in `take_exam.html`:
- Camera widget in top-right corner
- Status indicators and progress tracking
- Exam interface overlay when not verified

## Testing

### 1. Camera Test Page
Use `camera_test.html` for standalone testing:
- Test camera access
- Verify motion detection
- Simulate violations
- Monitor status updates

### 2. Integration Testing
1. Create a test exam
2. Generate student token
3. Access exam with proctoring enabled
4. Test various scenarios:
   - Normal verification process
   - Multiple people in view (advanced mode)
   - Leaving camera view
   - Camera disconnection

## Admin Features

### Violation Reports
Instructors can view proctoring violations in Django Admin:
- Filter by violation type and date
- View detailed violation data
- Link to associated exam attempts
- Export violation reports

### Exam Attempt Review
Violations are automatically added to exam attempt notes:
- Visible during manual grading
- Includes violation type, reason, and timestamp
- Helps instructors make informed grading decisions

## Browser Compatibility

### Supported Browsers
- **Chrome**: Full support (recommended)
- **Firefox**: Full support
- **Safari**: Basic support
- **Edge**: Full support

### Required Permissions
- **Camera Access**: Required for all functionality
- **HTTPS**: Required for getUserMedia API in production

## Performance Considerations

### Basic Mode (Motion Detection)
- **CPU Usage**: Low
- **Memory Usage**: Minimal
- **Accuracy**: Good for presence detection
- **False Positives**: Moderate

### Advanced Mode (Face Detection)
- **CPU Usage**: Higher
- **Memory Usage**: ~50MB for models
- **Accuracy**: Excellent for face detection
- **False Positives**: Low

## Security and Privacy

### Data Handling
- **No Video Recording**: System only analyzes live feed
- **No Image Storage**: Video frames are processed in memory only
- **Violation Metadata**: Only violation type and timestamp stored
- **Student Consent**: Clear indication of proctoring active

### Privacy Features
- **Camera Indicator**: Visible camera status
- **Minimizable Widget**: Students can minimize camera view
- **Clear Messaging**: Transparent about monitoring purpose

## Troubleshooting

### Common Issues

#### Camera Access Denied
- **Solution**: Check browser permissions
- **Fallback**: Provide manual override for technical issues

#### Poor Detection Accuracy
- **Basic Mode**: Adjust motion threshold
- **Advanced Mode**: Check lighting conditions
- **General**: Ensure stable camera position

#### Performance Issues
- **Reduce Detection Frequency**: Increase detection interval
- **Use Basic Mode**: Switch to motion detection
- **Check Browser Resources**: Close unnecessary tabs

### Error Messages

#### \"Camera Access Required\"
- Browser camera permission denied
- Camera hardware not available
- HTTPS required in production

#### \"Face Detection Failed\"
- face-api.js models not loaded
- Insufficient lighting
- Network connectivity issues

## Future Enhancements

### Planned Features
- **Audio Monitoring**: Detect multiple voices
- **Screen Monitoring**: Tab switching detection
- **Eye Tracking**: Gaze direction analysis
- **Behavioral Analysis**: Pattern recognition for suspicious activity

### Technical Improvements
- **WebAssembly Models**: Faster face detection
- **Edge Computing**: Reduce server load
- **Mobile Optimization**: Better mobile device support
- **Accessibility**: Support for students with disabilities

## Conclusion

The camera motion detection and proctoring system provides a robust foundation for exam monitoring while balancing security, performance, and user experience. The dual-mode approach ensures functionality across different technical environments while maintaining strong proctoring capabilities.