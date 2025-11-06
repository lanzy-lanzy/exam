/**
 * Advanced Person Detection Camera Proctoring System
 * Detects exactly 1 person for exam requirements with performance optimization
 * Shows visual frames around detected persons
 */

class PersonDetectionProctoring {
    constructor(options = {}) {
        this.video = null;
        this.canvas = null;
        this.overlayCanvas = null;
        this.stream = null;
        this.isInitialized = false;
        this.isMonitoring = false;
        this.detectionInterval = null;
        
        // Person detection state
        this.detectedPersons = [];
        this.lastPersonCount = 0;
        this.personDetectionHistory = [];
        this.verificationTimer = null;
        this.requiredDetectionTime = 3000; // 3 seconds to verify 1 person
        this.singlePersonDetectedTime = 0;
        this.lastDetectionUpdate = Date.now();
        
        // Detection thresholds
        this.motionThreshold = 25;
        this.personConfidenceThreshold = 0.6;
        this.minPersonSize = { width: 60, height: 80 }; // Minimum person dimensions
        
        // Performance settings
        this.config = {
            detectionInterval: 1000, // Check every 1 second
            canvasScale: 0.25, // Scale down for performance
            enableVisualFrames: true,
            frameColor: '#00ff00', // Green for valid detection
            errorFrameColor: '#ff0000', // Red for invalid detection
            maxDetectionHistory: 10,
            ...options
        };
        
        // Exam state
        this.examRequirementMet = false;
        this.currentStatus = 'initializing';
        
        // Callbacks
        this.onPersonDetected = options.onPersonDetected || this.defaultPersonHandler;
        this.onStatusChange = options.onStatusChange || this.defaultStatusHandler;
        this.onExamRequirementMet = options.onExamRequirementMet || this.defaultRequirementHandler;
        
        this.isInitialized = true;
        this.onStatusChange('ready', 'Person detection system ready');
    }
    
    async startCamera() {
        try {
            this.stream = await navigator.mediaDevices.getUserMedia({
                video: {
                    width: { ideal: 640, max: 1280 },
                    height: { ideal: 480, max: 720 },
                    frameRate: { ideal: 15, max: 30 },
                    facingMode: 'user'
                },
                audio: false
            });
            
            this.video = document.getElementById('proctoring-video');
            if (!this.video) {
                throw new Error('Video element not found');
            }
            
            this.video.srcObject = this.stream;
            
            return new Promise((resolve, reject) => {
                this.video.onloadedmetadata = () => {
                    this.video.play();
                    this.setupCanvases();
                    this.onStatusChange('camera-active', 'Camera started - Looking for exactly 1 person');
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
    
    setupCanvases() {
        // Detection canvas (hidden, used for processing)
        this.canvas = document.getElementById('proctoring-canvas');
        if (!this.canvas) {
            this.canvas = document.createElement('canvas');
            this.canvas.id = 'proctoring-canvas';
            this.canvas.style.display = 'none';
            document.body.appendChild(this.canvas);
        }
        
        // Set canvas size based on video
        const rect = this.video.getBoundingClientRect();
        this.canvas.width = rect.width * this.config.canvasScale;
        this.canvas.height = rect.height * this.config.canvasScale;
        
        // Overlay canvas for visual frames
        if (this.config.enableVisualFrames) {
            this.overlayCanvas = document.getElementById('detection-overlay');
            if (!this.overlayCanvas) {
                this.overlayCanvas = document.createElement('canvas');
                this.overlayCanvas.id = 'detection-overlay';
                this.overlayCanvas.style.position = 'absolute';
                this.overlayCanvas.style.top = this.video.offsetTop + 'px';
                this.overlayCanvas.style.left = this.video.offsetLeft + 'px';
                this.overlayCanvas.style.pointerEvents = 'none';
                this.overlayCanvas.style.zIndex = '10';
                this.video.parentNode.appendChild(this.overlayCanvas);
            }
            
            this.overlayCanvas.width = rect.width;
            this.overlayCanvas.height = rect.height;
        }
    }
    
    async startMonitoring() {
        if (!this.video || this.video.readyState !== 4) {
            throw new Error('Camera not ready');
        }
        
        this.isMonitoring = true;
        this.lastDetectionUpdate = Date.now();
        this.startDetectionLoop();
        
        this.onStatusChange('monitoring', 'Scanning for exactly 1 person...');
    }
    
    startDetectionLoop() {
        this.detectionInterval = setInterval(() => {
            if (!this.isMonitoring) return;
            
            try {
                this.detectPersons();
            } catch (error) {
                console.error('Person detection error:', error);
            }
        }, this.config.detectionInterval);
    }
    
    detectPersons() {
        if (!this.video || this.video.readyState !== 4) return;
        
        const ctx = this.canvas.getContext('2d');
        ctx.drawImage(this.video, 0, 0, this.canvas.width, this.canvas.height);
        
        // Get image data for processing
        const imageData = ctx.getImageData(0, 0, this.canvas.width, this.canvas.height);
        
        // Detect motion areas that could be persons
        const motionAreas = this.detectMotionAreas(imageData);
        
        // Filter and validate potential persons
        const persons = this.validatePersons(motionAreas);
        
        // Update detection state
        this.updatePersonDetection(persons);
        
        // Draw visual frames if enabled
        if (this.config.enableVisualFrames) {
            this.drawDetectionFrames(persons);
        }
    }
    
    detectMotionAreas(imageData) {
        const areas = [];
        const data = imageData.data;
        const width = imageData.width;
        const height = imageData.height;
        
        // Simple region-based motion detection
        const blockSize = 20; // Check in 20x20 pixel blocks
        
        for (let y = 0; y < height - blockSize; y += blockSize) {
            for (let x = 0; x < width - blockSize; x += blockSize) {
                const motion = this.calculateBlockMotion(data, x, y, blockSize, width);
                
                if (motion > this.motionThreshold) {
                    areas.push({
                        x: x * (1 / this.config.canvasScale),
                        y: y * (1 / this.config.canvasScale),
                        width: blockSize * (1 / this.config.canvasScale),
                        height: blockSize * (1 / this.config.canvasScale),
                        motion: motion
                    });
                }
            }
        }
        
        // Merge nearby areas
        return this.mergeNearbyAreas(areas);
    }
    
    calculateBlockMotion(data, startX, startY, blockSize, width) {
        if (!this.previousImageData) {
            this.previousImageData = new Uint8ClampedArray(data);
            return 0;
        }
        
        let totalDiff = 0;
        let pixelCount = 0;
        
        for (let y = startY; y < startY + blockSize; y++) {
            for (let x = startX; x < startX + blockSize; x++) {
                const index = (y * width + x) * 4;
                
                // Calculate grayscale difference
                const currentGray = (data[index] + data[index + 1] + data[index + 2]) / 3;
                const prevGray = (this.previousImageData[index] + this.previousImageData[index + 1] + this.previousImageData[index + 2]) / 3;
                
                totalDiff += Math.abs(currentGray - prevGray);
                pixelCount++;
            }
        }
        
        // Update previous frame data
        this.previousImageData = new Uint8ClampedArray(data);
        
        return pixelCount > 0 ? totalDiff / pixelCount : 0;
    }
    
    mergeNearbyAreas(areas) {
        const merged = [];
        const processed = new Set();
        
        for (let i = 0; i < areas.length; i++) {
            if (processed.has(i)) continue;
            
            let group = [areas[i]];
            processed.add(i);
            
            // Find nearby areas
            for (let j = i + 1; j < areas.length; j++) {
                if (processed.has(j)) continue;
                
                if (this.areAreasNearby(areas[i], areas[j], 50)) {
                    group.push(areas[j]);
                    processed.add(j);
                }
            }
            
            // Merge group into single area
            if (group.length > 0) {
                merged.push(this.mergeAreaGroup(group));
            }
        }
        
        return merged;
    }
    
    areAreasNearby(area1, area2, maxDistance) {
        const centerX1 = area1.x + area1.width / 2;
        const centerY1 = area1.y + area1.height / 2;
        const centerX2 = area2.x + area2.width / 2;
        const centerY2 = area2.y + area2.height / 2;
        
        const distance = Math.sqrt(Math.pow(centerX2 - centerX1, 2) + Math.pow(centerY2 - centerY1, 2));
        return distance <= maxDistance;
    }
    
    mergeAreaGroup(group) {
        const minX = Math.min(...group.map(a => a.x));
        const minY = Math.min(...group.map(a => a.y));
        const maxX = Math.max(...group.map(a => a.x + a.width));
        const maxY = Math.max(...group.map(a => a.y + a.height));
        
        return {
            x: minX,
            y: minY,
            width: maxX - minX,
            height: maxY - minY,
            motion: Math.max(...group.map(a => a.motion)),
            confidence: this.calculatePersonConfidence(maxX - minX, maxY - minY)
        };
    }
    
    validatePersons(areas) {
        return areas.filter(area => {
            // Check minimum size for a person
            if (area.width < this.minPersonSize.width || area.height < this.minPersonSize.height) {
                return false;
            }
            
            // Check aspect ratio (person should be taller than wide)
            const aspectRatio = area.height / area.width;
            if (aspectRatio < 1.2 || aspectRatio > 3.0) {
                return false;
            }
            
            // Check if confidence is high enough
            area.confidence = this.calculatePersonConfidence(area.width, area.height);
            return area.confidence >= this.personConfidenceThreshold;
        });
    }
    
    calculatePersonConfidence(width, height) {
        // Simple confidence based on size and aspect ratio
        const aspectRatio = height / width;
        const idealAspectRatio = 1.8; // Typical person aspect ratio
        const aspectScore = 1 - Math.abs(aspectRatio - idealAspectRatio) / idealAspectRatio;
        
        // Size score (larger is generally better for person detection)
        const sizeScore = Math.min(1, (width * height) / (150 * 200));
        
        return (aspectScore * 0.6 + sizeScore * 0.4);
    }
    
    updatePersonDetection(persons) {
        this.detectedPersons = persons;
        const personCount = persons.length;
        
        // Add to history
        this.personDetectionHistory.push({
            count: personCount,
            timestamp: Date.now(),
            persons: [...persons]
        });
        
        // Keep only recent history
        if (this.personDetectionHistory.length > this.config.maxDetectionHistory) {
            this.personDetectionHistory.shift();
        }
        
        // Check for consistent single person detection
        const currentTime = Date.now();
        const timeDiff = currentTime - this.lastDetectionUpdate;
        
        if (personCount === 1) {
            this.singlePersonDetectedTime += timeDiff;
            
            if (this.singlePersonDetectedTime >= this.requiredDetectionTime) {
                if (!this.examRequirementMet) {
                    this.examRequirementMet = true;
                    this.currentStatus = 'verified';
                    this.onExamRequirementMet();
                    this.onStatusChange('verified', '✅ Exactly 1 person detected - Exam requirement met');
                }
            } else {
                const remaining = Math.ceil((this.requiredDetectionTime - this.singlePersonDetectedTime) / 1000);
                this.currentStatus = 'verifying';
                this.onStatusChange('verifying', `Verifying single person... ${remaining}s remaining`);
            }
        } else {
            // Reset timer if not exactly 1 person
            this.singlePersonDetectedTime = 0;
            
            if (personCount === 0) {
                this.currentStatus = 'no-person';
                this.onStatusChange('no-person', '❌ No person detected - Please position yourself in front of camera');
            } else if (personCount > 1) {
                this.currentStatus = 'multiple-persons';
                this.onStatusChange('multiple-persons', `❌ ${personCount} persons detected - Only 1 person allowed`);
            }
        }
        
        this.lastPersonCount = personCount;
        this.lastDetectionUpdate = currentTime;
        
        // Notify about person detection
        this.onPersonDetected(personCount, persons);
    }
    
    drawDetectionFrames(persons) {
        if (!this.overlayCanvas) return;
        
        const ctx = this.overlayCanvas.getContext('2d');
        ctx.clearRect(0, 0, this.overlayCanvas.width, this.overlayCanvas.height);
        
        persons.forEach((person, index) => {
            // Choose frame color based on detection state
            let frameColor = this.config.frameColor;
            if (this.lastPersonCount === 0) {
                frameColor = this.config.errorFrameColor;
            } else if (this.lastPersonCount > 1) {
                frameColor = this.config.errorFrameColor;
            } else if (this.lastPersonCount === 1 && this.examRequirementMet) {
                frameColor = this.config.frameColor;
            } else {
                frameColor = '#ffaa00'; // Orange for verifying
            }
            
            // Draw detection frame
            ctx.strokeStyle = frameColor;
            ctx.lineWidth = 3;
            ctx.strokeRect(person.x, person.y, person.width, person.height);
            
            // Draw confidence and label
            ctx.fillStyle = frameColor;
            ctx.font = '14px Arial';
            const label = `Person ${index + 1} (${Math.round(person.confidence * 100)}%)`;
            const textY = person.y > 20 ? person.y - 5 : person.y + person.height + 15;
            ctx.fillText(label, person.x, textY);
            
            // Draw corner markers for better visibility
            this.drawCornerMarkers(ctx, person, frameColor);
        });
        
        // Draw status indicator
        this.drawStatusIndicator(ctx);
    }
    
    drawCornerMarkers(ctx, person, color) {
        const cornerSize = 15;
        const { x, y, width, height } = person;
        
        ctx.strokeStyle = color;
        ctx.lineWidth = 3;
        
        // Top-left
        ctx.beginPath();
        ctx.moveTo(x, y + cornerSize);
        ctx.lineTo(x, y);
        ctx.lineTo(x + cornerSize, y);
        ctx.stroke();
        
        // Top-right
        ctx.beginPath();
        ctx.moveTo(x + width - cornerSize, y);
        ctx.lineTo(x + width, y);
        ctx.lineTo(x + width, y + cornerSize);
        ctx.stroke();
        
        // Bottom-left
        ctx.beginPath();
        ctx.moveTo(x, y + height - cornerSize);
        ctx.lineTo(x, y + height);
        ctx.lineTo(x + cornerSize, y + height);
        ctx.stroke();
        
        // Bottom-right
        ctx.beginPath();
        ctx.moveTo(x + width - cornerSize, y + height);
        ctx.lineTo(x + width, y + height);
        ctx.lineTo(x + width, y + height - cornerSize);
        ctx.stroke();
    }
    
    drawStatusIndicator(ctx) {
        const indicator = {
            x: 10,
            y: 10,
            width: 200,
            height: 60
        };
        
        // Background
        ctx.fillStyle = 'rgba(0, 0, 0, 0.7)';
        ctx.fillRect(indicator.x, indicator.y, indicator.width, indicator.height);
        
        // Status text
        ctx.fillStyle = 'white';
        ctx.font = '12px Arial';
        ctx.fillText(`Persons: ${this.lastPersonCount}`, indicator.x + 10, indicator.y + 20);
        ctx.fillText(`Status: ${this.currentStatus}`, indicator.x + 10, indicator.y + 40);
        
        // Progress bar for verification
        if (this.currentStatus === 'verifying') {
            const progress = this.singlePersonDetectedTime / this.requiredDetectionTime;
            const barWidth = indicator.width - 20;
            const barHeight = 8;
            const barY = indicator.y + 45;
            
            // Progress background
            ctx.fillStyle = 'rgba(255, 255, 255, 0.3)';
            ctx.fillRect(indicator.x + 10, barY, barWidth, barHeight);
            
            // Progress fill
            ctx.fillStyle = '#00ff00';
            ctx.fillRect(indicator.x + 10, barY, barWidth * progress, barHeight);
        }
    }
    
    stopMonitoring() {
        this.isMonitoring = false;
        
        if (this.detectionInterval) {
            clearInterval(this.detectionInterval);
            this.detectionInterval = null;
        }
        
        if (this.verificationTimer) {
            clearTimeout(this.verificationTimer);
            this.verificationTimer = null;
        }
        
        // Clear overlay
        if (this.overlayCanvas) {
            const ctx = this.overlayCanvas.getContext('2d');
            ctx.clearRect(0, 0, this.overlayCanvas.width, this.overlayCanvas.height);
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
    
    // Default handlers
    defaultPersonHandler(count, persons) {
        console.log(`Detected ${count} person(s):`, persons);
    }
    
    defaultStatusHandler(status, message) {
        console.log(`Person detection status: ${status} - ${message}`);
        
        const statusElement = document.getElementById('proctoring-message');
        if (statusElement) {
            statusElement.textContent = message;
            statusElement.className = `proctoring-status ${status}`;
        }
    }
    
    defaultRequirementHandler() {
        console.log('Exam requirement met: Exactly 1 person detected');
    }
    
    // Public methods
    getStatus() {
        return {
            isInitialized: this.isInitialized,
            isMonitoring: this.isMonitoring,
            examRequirementMet: this.examRequirementMet,
            currentStatus: this.currentStatus,
            detectedPersons: this.detectedPersons,
            personCount: this.lastPersonCount,
            detectionHistory: this.personDetectionHistory
        };
    }
    
    isProctoringPassed() {
        return this.examRequirementMet;
    }
    
    getDetectedPersons() {
        return this.detectedPersons;
    }
}

// Export for use in other scripts
window.PersonDetectionProctoring = PersonDetectionProctoring;