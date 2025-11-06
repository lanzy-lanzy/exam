class PythonPersonDetection {
    constructor() {
        this.video = null;
        this.canvas = null;
        this.ctx = null;
        this.overlayCanvas = null;  // New: Canvas for drawing detection frames
        this.overlayCtx = null;
        this.isDetecting = false;
        this.personCount = 0;
        this.detectionHistory = [];
        this.lastDetectionTime = 0;
        this.noPersonStartTime = 0;
        this.continuousPersonTime = 0;
        this.examStarted = false;
        
        // Violation tracking
        this.violations = [];
        this.violationCount = 0;
        this.lastViolationTime = 0;
        this.violationCooldown = 3000; // 3 seconds between violations
        
        // Settings
        this.detectionInterval = 2000; // Check every 2 seconds
        this.requiredPersonTime = 5000; // 5 seconds
        this.maxNoPersonTime = 5000; // 5 seconds
        
        // Status elements
        this.statusElement = null;
        this.personCountElement = null;
        this.timerElement = null;
        
        this.init();
    }
    
    async init() {
        try {
            await this.setupCamera();
            this.setupCanvas();
            this.setupUI();
            this.startDetection();
        } catch (error) {
            console.error('Failed to initialize person detection:', error);
            this.showError('Camera initialization failed: ' + error.message);
        }
    }
    
    async setupCamera() {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({
                video: {
                    width: { ideal: 640 },
                    height: { ideal: 480 },
                    facingMode: 'user'
                }
            });
            
            this.video = document.createElement('video');
            this.video.srcObject = stream;
            this.video.autoplay = true;
            this.video.muted = true;
            
            // Add video to the container with enhanced styling
            const videoContainer = document.getElementById('camera-container');
            if (videoContainer) {
                // Clear any existing content
                const existingVideo = videoContainer.querySelector('video');
                if (existingVideo) {
                    existingVideo.remove();
                }
                
                this.video.style.cssText = `
                    width: 100%;
                    height: 140px;
                    object-fit: cover;
                    background: #1f2937;
                    border-radius: 12px 12px 0 0;
                `;
                
                videoContainer.appendChild(this.video);
            } else {
                // Fallback to body if container not found
                this.video.style.cssText = `
                    position: fixed;
                    top: 20px;
                    left: 20px;
                    width: 240px;
                    height: 140px;
                    border: 2px solid #ddd;
                    border-radius: 8px;
                    z-index: 999;
                `;
                document.body.appendChild(this.video);
            }
            
            return new Promise((resolve) => {
                this.video.onloadedmetadata = () => {
                    resolve();
                };
            });
        } catch (error) {
            throw new Error('Camera access denied or not available');
        }
    }
    
    setupCanvas() {
        this.canvas = document.createElement('canvas');
        this.canvas.width = 320;
        this.canvas.height = 240;
        this.ctx = this.canvas.getContext('2d');
        
        // Hide canvas (used only for frame capture)
        this.canvas.style.display = 'none';
        document.body.appendChild(this.canvas);
        
        // Create overlay canvas for drawing detection frames
        this.overlayCanvas = document.createElement('canvas');
        this.overlayCanvas.width = 240;  // Match video container width
        this.overlayCanvas.height = 140; // Match video container height
        this.overlayCtx = this.overlayCanvas.getContext('2d');
        
        // Style overlay canvas
        this.overlayCanvas.style.cssText = `
            position: absolute;
            top: 0;
            left: 0;
            pointer-events: none;
            z-index: 10;
            border-radius: 12px 12px 0 0;
        `;
        
        // Add overlay canvas to video container
        const videoContainer = document.getElementById('camera-container');
        if (videoContainer) {
            videoContainer.appendChild(this.overlayCanvas);
        }
    }
    
    setupUI() {
        // Use existing UI elements from the enhanced template
        this.statusElement = document.getElementById('proctoring-message');
        this.personCountElement = document.getElementById('face-count');
        this.examStatusElement = document.getElementById('exam-status');
        this.overlayStatusElement = document.getElementById('overlay-status');
        this.personCountOverlayElement = document.getElementById('person-count-overlay');
        this.statusDotElement = document.getElementById('status-dot');
        
        // Update initial status
        this.updateStatus('Initializing Python Detection', '#3498db');
    }
    
    captureFrame() {
        if (!this.video || !this.canvas) return null;
        
        // Draw video frame to canvas
        this.ctx.drawImage(this.video, 0, 0, this.canvas.width, this.canvas.height);
        
        // Convert to base64
        return this.canvas.toDataURL('image/jpeg', 0.8);
    }
    
    async detectPerson() {
        if (this.isDetecting) return;
        
        this.isDetecting = true;
        
        try {
            const frameData = this.captureFrame();
            if (!frameData) {
                this.isDetecting = false;
                return;
            }
            
            // Send to Python backend
            const response = await fetch('/exams/api/detect-person/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    image: frameData
                })
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.handleDetectionResult(result.detection);
            } else {
                console.error('Detection error:', result.error);
                this.updateStatus('Detection Error', '#e74c3c');
            }
            
        } catch (error) {
            console.error('Detection request failed:', error);
            this.updateStatus('Connection Error', '#e74c3c');
        } finally {
            this.isDetecting = false;
        }
    }
    
    handleDetectionResult(detection) {
        const currentTime = Date.now();
        const hasPerson = detection.has_person;
        const multiplePersons = detection.multiple_persons;
        const personCount = detection.persons_detected;
        const detectionBoxes = detection.detection_boxes || [];
        
        this.personCount = personCount;
        
        // Clear overlay canvas
        if (this.overlayCtx) {
            this.overlayCtx.clearRect(0, 0, this.overlayCanvas.width, this.overlayCanvas.height);
        }
        
        // Draw detection frames
        this.drawDetectionFrames(detectionBoxes, detection.frame_width, detection.frame_height);
        
        // Track violations for multiple persons
        if (multiplePersons && currentTime - this.lastViolationTime > this.violationCooldown) {
            this.recordViolation('multiple_persons', personCount, currentTime);
            this.lastViolationTime = currentTime;
        }
        
        // Update UI elements
        if (this.personCountElement) this.personCountElement.textContent = personCount;
        if (this.personCountOverlayElement) this.personCountOverlayElement.textContent = personCount;
        
        // Update detection history
        this.detectionHistory.push({
            time: currentTime,
            hasPerson: hasPerson,
            personCount: personCount,
            multiplePersons: multiplePersons
        });
        
        // Keep only last 10 detections
        if (this.detectionHistory.length > 10) {
            this.detectionHistory.shift();
        }
        
        // Update status dot
        if (this.statusDotElement) {
            if (multiplePersons) {
                this.statusDotElement.className = 'status-dot error';
            } else if (hasPerson) {
                this.statusDotElement.className = 'status-dot active';
            } else {
                this.statusDotElement.className = 'status-dot detecting';
            }
        }
        
        // Handle multiple persons
        if (multiplePersons) {
            this.updateStatus(`VIOLATION: ${personCount} Persons Detected!`, '#e74c3c');
            if (this.overlayStatusElement) this.overlayStatusElement.textContent = `VIOLATION: ${personCount} Persons!`;
            return;
        }
        
        // Handle person detection logic (rest of the original logic)
        if (hasPerson) {
            if (this.noPersonStartTime > 0) {
                this.noPersonStartTime = 0;
            }
            
            if (this.continuousPersonTime === 0) {
                this.continuousPersonTime = currentTime;
            }
            
            const personDetectedDuration = currentTime - this.continuousPersonTime;
            
            if (!this.examStarted && personDetectedDuration >= this.requiredPersonTime) {
                this.examStarted = true;
                this.updateStatus('Person Verified - Exam Ready', '#27ae60');
                if (this.overlayStatusElement) this.overlayStatusElement.textContent = 'Verified ✓';
            } else if (this.examStarted) {
                this.updateStatus('Person Detected', '#27ae60');
                if (this.overlayStatusElement) this.overlayStatusElement.textContent = 'Person Detected';
            } else {
                const remaining = Math.ceil((this.requiredPersonTime - personDetectedDuration) / 1000);
                this.updateStatus(`Verifying Person (${remaining}s)`, '#f39c12');
                if (this.overlayStatusElement) this.overlayStatusElement.textContent = `Verifying ${remaining}s`;
            }
            
        } else {
            // No person detected
            this.continuousPersonTime = 0;
            
            if (this.noPersonStartTime === 0) {
                this.noPersonStartTime = currentTime;
            }
            
            const noPersonDuration = currentTime - this.noPersonStartTime;
            
            if (this.examStarted && noPersonDuration >= this.maxNoPersonTime) {
                this.updateStatus('No Person - Exam Terminated!', '#e74c3c');
                if (this.overlayStatusElement) this.overlayStatusElement.textContent = 'No Person!';
            } else if (noPersonDuration > 0) {
                const remaining = Math.ceil((this.maxNoPersonTime - noPersonDuration) / 1000);
                this.updateStatus(`No Person Detected (${remaining}s)`, '#e67e22');
                if (this.overlayStatusElement) this.overlayStatusElement.textContent = `No Person ${remaining}s`;
            } else {
                this.updateStatus('No Person Detected', '#e67e22');
                if (this.overlayStatusElement) this.overlayStatusElement.textContent = 'No Person';
            }
        }
    }
    
    updateStatus(text, color) {
        if (this.statusElement) {
            this.statusElement.textContent = text;
            this.statusElement.style.color = color;
        }
        
        // Also update exam status element
        if (this.examStatusElement && text.includes('Python')) {
            this.examStatusElement.textContent = 'Python';
            this.examStatusElement.style.color = color;
        }
    }
    
    startDetection() {
        this.updateStatus('Detection Active', '#3498db');
        
        // Start detection loop
        setInterval(() => {
            this.detectPerson();
        }, this.detectionInterval);
        
        console.log('Python-based person detection started');
    }
    
    showError(message) {
        const errorDiv = document.createElement('div');
        errorDiv.style.cssText = `
            position: fixed;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            background: #e74c3c;
            color: white;
            padding: 20px;
            border-radius: 8px;
            z-index: 10000;
            text-align: center;
            max-width: 400px;
        `;
        errorDiv.innerHTML = `
            <h3>Detection Error</h3>
            <p>${message}</p>
            <button onclick="location.reload()" style="
                background: white;
                color: #e74c3c;
                border: none;
                padding: 10px 20px;
                border-radius: 4px;
                cursor: pointer;
                margin-top: 10px;
            ">Reload Page</button>
        `;
        document.body.appendChild(errorDiv);
    }
    
    drawDetectionFrames(detectionBoxes, frameWidth, frameHeight) {
        if (!this.overlayCtx || !detectionBoxes.length) return;
        
        const scaleX = this.overlayCanvas.width / frameWidth;
        const scaleY = this.overlayCanvas.height / frameHeight;
        
        detectionBoxes.forEach((box, index) => {
            const x = box.x * scaleX;
            const y = box.y * scaleY;
            const width = box.width * scaleX;
            const height = box.height * scaleY;
            
            // Choose color based on number of detections
            let frameColor = '#00ff00'; // Green for single person
            let lineWidth = 2;
            
            if (detectionBoxes.length > 1) {
                frameColor = '#ff0000'; // Red for multiple persons (violation)
                lineWidth = 3;
            }
            
            // Draw detection frame
            this.overlayCtx.strokeStyle = frameColor;
            this.overlayCtx.lineWidth = lineWidth;
            this.overlayCtx.strokeRect(x, y, width, height);
            
            // Draw person label
            this.overlayCtx.fillStyle = frameColor;
            this.overlayCtx.font = '12px Arial';
            this.overlayCtx.fillText(`Person ${index + 1}`, x, y - 5);
            
            // Draw confidence if available
            if (box.confidence) {
                this.overlayCtx.fillText(`${Math.round(box.confidence * 100)}%`, x, y + height + 15);
            }
        });
        
        // Draw violation warning if multiple persons
        if (detectionBoxes.length > 1) {
            this.overlayCtx.fillStyle = '#ff0000';
            this.overlayCtx.font = 'bold 14px Arial';
            this.overlayCtx.fillText('VIOLATION: Multiple Persons', 10, 25);
            this.overlayCtx.fillText(`Count: ${detectionBoxes.length}`, 10, 45);
        }
    }
    
    recordViolation(type, personCount, timestamp) {
        this.violationCount++;
        
        const violation = {
            id: this.violationCount,
            type: type,
            personCount: personCount,
            timestamp: new Date(timestamp).toISOString(),
            deduction: 5 // 5% deduction per violation
        };
        
        this.violations.push(violation);
        
        console.warn('PROCTORING VIOLATION RECORDED:', violation);
        
        // Show violation notification
        this.showViolationNotification(violation);
        
        // Store violations in form for submission
        this.updateExamViolations();
    }
    
    showViolationNotification(violation) {
        // Create floating notification
        const notification = document.createElement('div');
        notification.style.cssText = `
            position: fixed;
            top: 50px;
            right: 20px;
            background: #fee2e2;
            border: 2px solid #fecaca;
            color: #991b1b;
            padding: 12px 16px;
            border-radius: 8px;
            font-weight: bold;
            z-index: 10000;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
            animation: slideIn 0.3s ease-out;
        `;
        
        notification.innerHTML = `
            <div style="font-size: 14px; margin-bottom: 4px;">⚠️ VIOLATION DETECTED</div>
            <div style="font-size: 12px;">Multiple persons in frame (${violation.personCount})</div>
            <div style="font-size: 11px; margin-top: 4px; opacity: 0.8;">-5% grade deduction applied</div>
        `;
        
        document.body.appendChild(notification);
        
        // Remove notification after 5 seconds
        setTimeout(() => {
            notification.remove();
        }, 5000);
    }
    
    updateExamViolations() {
        // Store violations data in hidden form field for exam submission
        const examForm = document.getElementById('examForm');
        if (examForm) {
            let violationsInput = examForm.querySelector('input[name="proctoring_violations"]');
            
            if (!violationsInput) {
                violationsInput = document.createElement('input');
                violationsInput.type = 'hidden';
                violationsInput.name = 'proctoring_violations';
                examForm.appendChild(violationsInput);
            }
            
            violationsInput.value = JSON.stringify({
                violations: this.violations,
                total_deduction: this.violations.length * 5,
                violation_count: this.violations.length
            });
        }
    }
}

// Initialize when page loads
document.addEventListener('DOMContentLoaded', function() {
    console.log('Initializing Python-based person detection...');
    window.personDetection = new PythonPersonDetection();
});

// Export for external use
window.PythonPersonDetection = PythonPersonDetection;