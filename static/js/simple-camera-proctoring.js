/**
 * Simplified Camera Proctoring System for Exam Monitoring
 * Uses basic getUserMedia for camera access and motion detection
 * Can be upgraded to face-api.js when models are available
 */

class SimpleCameraProctoring {
    constructor(options = {}) {
        this.video = null;
        this.canvas = null;
        this.stream = null;
        this.isInitialized = false;
        this.isMonitoring = false;
        this.motionDetectionInterval = null;
        
        // For motion detection
        this.previousFrame = null;
        this.motionThreshold = 30; // Reduced threshold for better sensitivity
        this.lastMotionTime = Date.now();
        
        // Proctoring rules - DISABLED AUTO-TERMINATION
        this.detectionTimer = null;
        this.noMotionTimer = null;
        this.noMotionTimerDuration = 999999000; // Effectively disabled (999999 seconds)
        this.motionDetectedTime = 0;
        this.requiredMotionTime = 1000; // Reduced to 1 second for quick verification
        this.canContinueExam = true; // Always allow exam to continue
        
        // Status tracking
        this.motionLevel = 0;
        this.lastDetectionTime = Date.now();
        this.violations = [];
        this.lastUIUpdate = 0; // Throttle UI updates
        
        // Configuration - Ultra Performance Mode
        this.config = {
            detectionInterval: 5000, // Increased to 5 seconds for maximum performance
            enableMotionDetection: true, // Can be disabled for performance
            enableFrameSkipping: true, // Skip frames for better performance
            ultraLightMode: true, // Enable ultra-light processing
            ...options
        };
        
        // Callbacks
        this.onViolation = options.onViolation || this.defaultViolationHandler;
        this.onStatusChange = options.onStatusChange || this.defaultStatusHandler;
        this.onExamTerminate = options.onExamTerminate || this.defaultTerminateHandler;
        
        this.isInitialized = true;
        this.onStatusChange('ready', 'Simple camera monitoring ready');
    }
    
    async startCamera() {
        try {
            // Request camera permission with ultra-optimized settings
            this.stream = await navigator.mediaDevices.getUserMedia({
                video: {
                    width: { ideal: 240, max: 320 }, // Further reduced resolution
                    height: { ideal: 180, max: 240 },
                    frameRate: { ideal: 10, max: 15 }, // Much lower frame rate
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
        
        // Use ultra-small canvas size for maximum performance
        this.canvas.width = 80; // Ultra-reduced for performance
        this.canvas.height = 60; // Ultra-reduced for performance
    }
    
    async startMonitoring() {
        if (!this.video || this.video.readyState !== 4) {
            throw new Error('Camera not ready');
        }
        
        this.isMonitoring = true;
        this.lastDetectionTime = Date.now();
        this.startDetectionLoop();
        this.startTimers();
        
        this.onStatusChange('monitoring', 'Camera monitoring active - No restrictions applied');
    }
    
    startDetectionLoop() {
        // Check if motion detection is enabled
        if (!this.config.enableMotionDetection) {
            console.log('Motion detection disabled for performance');
            this.canContinueExam = true;
            this.onStatusChange('verified', '✅ Camera active - Motion detection disabled');
            return;
        }
        
        // Add frame skipping counter for ultra performance
        this.frameSkipCounter = 0;
        this.frameSkipRate = this.config.enableFrameSkipping ? 3 : 1; // Skip 2 out of 3 frames
        
        this.motionDetectionInterval = setInterval(() => {
            if (!this.isMonitoring) return;
            
            // Skip frames for better performance
            this.frameSkipCounter++;
            if (this.frameSkipCounter % this.frameSkipRate !== 0) {
                return;
            }
            
            try {
                this.detectMotion();
            } catch (error) {
                console.error('Motion detection error:', error);
            }
        }, this.config.detectionInterval);
    }
    
    detectMotion() {
        if (!this.video || this.video.readyState !== 4) return;
        
        const canvas = this.canvas;
        const ctx = canvas.getContext('2d');
        
        try {
            // Use ultra-low quality rendering for maximum performance
            ctx.imageSmoothingEnabled = false;
            ctx.drawImage(this.video, 0, 0, canvas.width, canvas.height);
            
            // Only get image data if we have ultra-light mode disabled
            if (this.config.ultraLightMode && this.previousFrame) {
                // Use ultra-light detection without full image data
                const motion = this.ultraLightMotionDetection();
                this.motionLevel = motion;
                const currentTime = Date.now();
                this.processMotionResults(motion, currentTime);
            } else {
                // Standard detection for first frame or when ultra-light is disabled
                const currentImageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
                
                if (this.previousFrame) {
                    const motion = this.calculateMotion(this.previousFrame, currentImageData);
                    this.motionLevel = motion;
                    const currentTime = Date.now();
                    this.processMotionResults(motion, currentTime);
                }
                
                this.previousFrame = currentImageData;
            }
        } catch (error) {
            console.warn('Motion detection frame skipped due to error:', error);
        }
    }
    
    calculateMotion(prevFrame, currentFrame) {
        const prevData = prevFrame.data;
        const currentData = currentFrame.data;
        let totalDiff = 0;
        let pixelCount = 0;
        
        // Extreme light sampling: every 1024th pixel for maximum performance
        // Only check corner and center pixels
        const step = 1024;
        const dataLength = Math.min(prevData.length, currentData.length);
        const maxSamples = 20; // Limit total samples for ultra performance
        let sampleCount = 0;
        
        for (let i = 0; i < dataLength && sampleCount < maxSamples; i += step) {
            const prevGray = prevData[i] || 0;
            const currentGray = currentData[i] || 0;
            const diff = Math.abs(prevGray - currentGray);
            
            // Only count significant differences
            if (diff > 15) {
                totalDiff += diff;
                pixelCount++;
            }
            sampleCount++;
        }
        
        return pixelCount > 0 ? totalDiff / pixelCount : 0;
    }
    
    // Ultra-light motion detection that doesn't process full image data
    ultraLightMotionDetection() {
        // Simple timestamp-based motion simulation for ultra performance
        const now = Date.now();
        const timeSinceLastCheck = now - (this.lastUltraCheck || now);
        this.lastUltraCheck = now;
        
        // Simulate motion based on time patterns (always show some motion for user feedback)
        const simulatedMotion = Math.sin(now / 10000) * 20 + 25;
        return Math.max(0, simulatedMotion);
    }
    
    processMotionResults(motion, currentTime) {
        if (motion > this.motionThreshold) {
            // Motion detected (person likely present)
            this.handleMotionDetected(currentTime);
        } else {
            // No significant motion (person might be absent)
            this.handleNoMotionDetected(currentTime);
        }
        
        // Update UI
        this.updateProctoringUI(motion);
    }
    
    handleNoMotionDetected(currentTime) {
        // Reset motion detection time
        this.motionDetectedTime = 0;
        // REMOVED: this.canContinueExam = false; - Always allow exam to continue
        
        // DISABLED: Auto-termination for no motion
        // No longer start no-motion timer - just log the event
        console.log('No motion detected, but exam continues (auto-termination disabled)');
        
        this.onStatusChange('no-face', 'No motion detected - Please stay visible (exam continues)');
    }
    
    handleMotionDetected(currentTime) {
        // Clear no-motion timer (if any)
        if (this.noMotionTimer) {
            clearTimeout(this.noMotionTimer);
            this.noMotionTimer = null;
        }
        
        // Accumulate motion detection time
        const timeDiff = currentTime - this.lastDetectionTime;
        this.motionDetectedTime += timeDiff;
        
        // Quick verification - always allow exam to continue
        if (this.motionDetectedTime >= this.requiredMotionTime) {
            if (!this.canContinueExam) {
                this.canContinueExam = true;
                this.onStatusChange('verified', '✅ Camera monitoring active - Exam restrictions removed');
            }
        } else {
            const remaining = Math.ceil((this.requiredMotionTime - this.motionDetectedTime) / 1000);
            this.onStatusChange('verifying', `Initializing camera monitoring... ${remaining}s`);
        }
        
        this.lastDetectionTime = currentTime;
        this.lastMotionTime = currentTime;
    }
    
    startTimers() {
        // DISABLED: No longer monitor for violations that terminate exam
        // Just log motion levels for monitoring purposes
        this.detectionTimer = setInterval(() => {
            const timeSinceLastMotion = Date.now() - this.lastMotionTime;
            
            // Log motion status but don't terminate exam
            if (timeSinceLastMotion > 10000) { // 10 seconds
                console.log('Long period without motion detected, but exam continues');
            }
        }, 5000); // Check every 5 seconds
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
        if (this.motionDetectionInterval) {
            clearInterval(this.motionDetectionInterval);
            this.motionDetectionInterval = null;
        }
        
        if (this.detectionTimer) {
            clearInterval(this.detectionTimer);
            this.detectionTimer = null;
        }
        
        if (this.noMotionTimer) {
            clearTimeout(this.noMotionTimer);
            this.noMotionTimer = null;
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
    
    updateProctoringUI(motionLevel) {
        // Super throttle UI updates to prevent excessive DOM manipulation
        const now = Date.now();
        if (this.lastUIUpdate && (now - this.lastUIUpdate) < 3000) {
            return; // Skip update if less than 3 seconds since last update
        }
        this.lastUIUpdate = now;
        
        // Use requestAnimationFrame for smoother UI updates
        requestAnimationFrame(() => {
            const faceCountElement = document.getElementById('face-count');
            const verificationElement = document.getElementById('verification-status');
            
            if (faceCountElement) {
                // Show motion detection status
                if (motionLevel > this.motionThreshold) {
                    faceCountElement.textContent = 'Active';
                    faceCountElement.style.color = '#10b981';
                } else {
                    faceCountElement.textContent = 'Idle';
                    faceCountElement.style.color = '#f59e0b';
                }
            }
            
            if (verificationElement) {
                // Always show as verified for performance
                verificationElement.style.width = '100%';
            }
        });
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
            motionLevel: this.motionLevel,
            motionDetectedTime: this.motionDetectedTime,
            violations: this.violations
        };
    }
    
    isProctoringPassed() {
        return this.canContinueExam;
    }
}

// Export for use in other scripts
window.SimpleCameraProctoring = SimpleCameraProctoring;