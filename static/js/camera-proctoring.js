/**
 * Camera Proctoring System for Exam Monitoring
 * Uses face-api.js for real-time face detection
 */

class CameraProctoring {
    constructor(options = {}) {
        this.video = null;
        this.canvas = null;
        this.stream = null;
        this.isInitialized = false;
        this.isMonitoring = false;
        this.faceDetectionInterval = null;
        
        // Proctoring rules - DISABLED AUTO-TERMINATION
        this.detectionTimer = null;
        this.noFaceTimer = null;
        this.noFaceTimerDuration = 999999000; // Effectively disabled
        this.humanDetectedTime = 0;
        this.requiredHumanTime = 1000; // Quick verification
        this.canContinueExam = true; // Always allow exam to continue
        
        // Status tracking
        this.faceCount = 0;
        this.lastDetectionTime = Date.now();
        this.violations = [];
        
        // Configuration
        this.config = {
            detectionInterval: 500, // Check every 500ms
            confidenceThreshold: 0.5,
            maxFaces: 1,
            ...options
        };
        
        // Callbacks
        this.onViolation = options.onViolation || this.defaultViolationHandler;
        this.onStatusChange = options.onStatusChange || this.defaultStatusHandler;
        this.onExamTerminate = options.onExamTerminate || this.defaultTerminateHandler;
        
        // Initialize face-api.js models
        this.initializeFaceAPI();
    }
    
    async initializeFaceAPI() {
        try {
            console.log('Loading face-api.js models...');
            
            // Load required models
            await faceapi.nets.tinyFaceDetector.loadFromUri('/static/js/models');
            await faceapi.nets.faceLandmark68Net.loadFromUri('/static/js/models');
            await faceapi.nets.faceRecognitionNet.loadFromUri('/static/js/models');
            
            console.log('Face-api.js models loaded successfully');
            this.isInitialized = true;
            this.onStatusChange('ready', 'Face detection system ready');
        } catch (error) {
            console.error('Failed to load face-api.js models:', error);
            this.onStatusChange('error', 'Failed to initialize face detection');
        }
    }
    
    async startCamera() {
        try {
            // Request camera permission
            this.stream = await navigator.mediaDevices.getUserMedia({
                video: {
                    width: { ideal: 640 },
                    height: { ideal: 480 },
                    facingMode: 'user'
                },
                audio: false
            });
            
            // Set up video element
            this.video = document.getElementById('proctoring-video');
            if (!this.video) {
                throw new Error('Video element not found');
            }
            
            this.video.srcObject = this.stream;
            
            return new Promise((resolve, reject) => {
                this.video.onloadedmetadata = () => {
                    this.video.play();
                    this.setupCanvas();
                    this.onStatusChange('camera-active', 'Camera started successfully');
                    resolve();
                };
                
                this.video.onerror = (error) => {
                    reject(new Error('Failed to start video: ' + error));
                };
            });
            
        } catch (error) {
            console.error('Camera access failed:', error);
            this.onStatusChange('error', 'Camera access denied or failed');
            throw error;
        }
    }
    
    setupCanvas() {
        this.canvas = document.getElementById('proctoring-canvas');
        if (!this.canvas) {
            this.canvas = document.createElement('canvas');
            this.canvas.id = 'proctoring-canvas';
            this.canvas.style.position = 'absolute';
            this.canvas.style.top = '0';
            this.canvas.style.left = '0';
            this.canvas.style.pointerEvents = 'none';
            this.video.parentNode.appendChild(this.canvas);
        }
        
        // Match canvas size to video
        this.canvas.width = this.video.videoWidth;
        this.canvas.height = this.video.videoHeight;
    }
    
    async startMonitoring() {
        if (!this.isInitialized) {
            throw new Error('Face detection not initialized');
        }
        
        if (!this.video || this.video.readyState !== 4) {
            throw new Error('Camera not ready');
        }
        
        this.isMonitoring = true;
        this.lastDetectionTime = Date.now();
        this.startDetectionLoop();
        this.startTimers();
        
        this.onStatusChange('monitoring', 'Proctoring started - Please look at the camera');
    }
    
    startDetectionLoop() {
        this.faceDetectionInterval = setInterval(async () => {
            if (!this.isMonitoring) return;
            
            try {
                await this.detectFaces();
            } catch (error) {
                console.error('Face detection error:', error);
            }
        }, this.config.detectionInterval);
    }
    
    async detectFaces() {
        if (!this.video || this.video.readyState !== 4) return;
        
        try {
            // Detect faces using tiny face detector for better performance
            const detections = await faceapi
                .detectAllFaces(this.video, new faceapi.TinyFaceDetectorOptions())
                .withFaceLandmarks();
            
            this.faceCount = detections.length;
            const currentTime = Date.now();
            
            // Clear previous drawings
            if (this.canvas) {
                const ctx = this.canvas.getContext('2d');
                ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
                
                // Draw face detection boxes
                if (detections.length > 0) {
                    detections.forEach(detection => {
                        const box = detection.detection.box;
                        ctx.strokeStyle = this.faceCount === 1 ? '#00ff00' : '#ff0000';
                        ctx.lineWidth = 2;
                        ctx.strokeRect(box.x, box.y, box.width, box.height);
                    });
                }
            }
            
            // Process detection results
            this.processDetectionResults(detections, currentTime);
            
        } catch (error) {
            console.error('Face detection failed:', error);
        }
    }
    
    processDetectionResults(detections, currentTime) {
        const faceCount = detections.length;
        
        if (faceCount === 0) {
            // No face detected
            this.handleNoFaceDetected(currentTime);
        } else if (faceCount === 1) {
            // Single face detected (good)
            this.handleSingleFaceDetected(currentTime);
        } else {
            // Multiple faces detected (violation)
            this.handleMultipleFacesDetected(faceCount);
        }
        
        // Update UI
        this.updateProctoringUI(faceCount);
    }
    
    handleNoFaceDetected(currentTime) {
        // Reset human detection time
        this.humanDetectedTime = 0;
        this.canContinueExam = false;
        
        // Start no-face timer if not already started
        if (!this.noFaceTimer) {
            this.noFaceTimer = setTimeout(() => {
                this.terminateExam('no_face', 'No human detected for 5 seconds');
            }, this.noFaceTimerDuration);
        }
        
        this.onStatusChange('no-face', 'Please position yourself in front of the camera');
    }
    
    handleSingleFaceDetected(currentTime) {
        // Clear no-face timer
        if (this.noFaceTimer) {
            clearTimeout(this.noFaceTimer);
            this.noFaceTimer = null;
        }
        
        // Accumulate human detection time
        const timeDiff = currentTime - this.lastDetectionTime;
        this.humanDetectedTime += timeDiff;
        
        // Check if human has been detected long enough
        if (this.humanDetectedTime >= this.requiredHumanTime) {
            if (!this.canContinueExam) {
                this.canContinueExam = true;
                this.onStatusChange('verified', 'Identity verified - You may continue with the exam');
            }
        } else {
            const remaining = Math.ceil((this.requiredHumanTime - this.humanDetectedTime) / 1000);
            this.onStatusChange('verifying', `Verifying identity... ${remaining}s remaining`);
        }
        
        this.lastDetectionTime = currentTime;
    }
    
    handleMultipleFacesDetected(faceCount) {
        // DISABLED: No longer terminate exam for multiple faces
        console.log(`Multiple faces detected (${faceCount}) - logging only, exam continues`);
        this.onStatusChange('multiple-faces', `Multiple people detected (${faceCount}) - monitoring only`);
    }
    
    startTimers() {
        // Monitor for no-face violations
        this.detectionTimer = setInterval(() => {
            const timeSinceLastDetection = Date.now() - this.lastDetectionTime;
            
            if (timeSinceLastDetection > this.noFaceTimerDuration && this.faceCount === 0) {
                this.terminateExam('no_face_timeout', 'No face detected for extended period');
            }
        }, 1000);
    }
    
    terminateExam(violationType, reason) {
        console.log(`Exam terminated: ${violationType} - ${reason}`);
        
        this.violations.push({
            type: violationType,
            reason: reason,
            timestamp: new Date().toISOString()
        });
        
        this.stopMonitoring();
        this.onExamTerminate(violationType, reason, this.violations);
    }
    
    stopMonitoring() {
        this.isMonitoring = false;
        
        // Clear intervals and timeouts
        if (this.faceDetectionInterval) {
            clearInterval(this.faceDetectionInterval);
            this.faceDetectionInterval = null;
        }
        
        if (this.detectionTimer) {
            clearInterval(this.detectionTimer);
            this.detectionTimer = null;
        }
        
        if (this.noFaceTimer) {
            clearTimeout(this.noFaceTimer);
            this.noFaceTimer = null;
        }
    }
    
    stopCamera() {
        this.stopMonitoring();
        
        if (this.stream) {
            this.stream.getTracks().forEach(track => track.stop());
            this.stream = null;
        }
        
        if (this.video) {
            this.video.srcObject = null;
        }
        
        this.onStatusChange('stopped', 'Camera stopped');
    }
    
    updateProctoringUI(faceCount) {
        const statusElement = document.getElementById('proctoring-status');
        const faceCountElement = document.getElementById('face-count');
        const verificationElement = document.getElementById('verification-status');
        
        if (faceCountElement) {
            faceCountElement.textContent = faceCount;
        }
        
        if (verificationElement) {
            const progress = Math.min(100, (this.humanDetectedTime / this.requiredHumanTime) * 100);
            verificationElement.style.width = `${progress}%`;
        }
        
        // Update exam interface based on verification status
        const examContainer = document.getElementById('examContainer');
        if (examContainer) {
            if (this.canContinueExam) {
                examContainer.classList.remove('exam-disabled');
            } else {
                examContainer.classList.add('exam-disabled');
            }
        }
    }
    
    // Default handlers
    defaultViolationHandler(type, message) {
        console.warn(`Proctoring violation: ${type} - ${message}`);
    }
    
    defaultStatusHandler(status, message) {
        console.log(`Proctoring status: ${status} - ${message}`);
        
        const statusElement = document.getElementById('proctoring-message');
        if (statusElement) {
            statusElement.textContent = message;
            statusElement.className = `proctoring-status ${status}`;
        }
    }
    
    defaultTerminateHandler(violationType, reason, violations) {
        alert(`Exam terminated due to proctoring violation: ${reason}`);
        
        // Redirect to exam termination page or submit exam
        const form = document.getElementById('examForm');
        if (form) {
            // Add violation data to form
            const violationInput = document.createElement('input');
            violationInput.type = 'hidden';
            violationInput.name = 'proctoring_violation';
            violationInput.value = JSON.stringify({
                type: violationType,
                reason: reason,
                violations: violations,
                timestamp: new Date().toISOString()
            });
            form.appendChild(violationInput);
            
            // Force submit the exam
            form.submit();
        }
    }
    
    // Public methods
    getStatus() {
        return {
            isInitialized: this.isInitialized,
            isMonitoring: this.isMonitoring,
            canContinueExam: this.canContinueExam,
            faceCount: this.faceCount,
            humanDetectedTime: this.humanDetectedTime,
            violations: this.violations
        };
    }
    
    isProctoringPassed() {
        return this.canContinueExam;
    }
}

// Export for use in other scripts
window.CameraProctoring = CameraProctoring;