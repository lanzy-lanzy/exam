/**
 * YOLOv8 Person Detection Camera Proctoring System
 * Uses YOLOv8 model for accurate person detection in exam proctoring
 */

class YOLOv8PersonDetection {
    constructor(options = {}) {
        this.video = null;
        this.canvas = null;
        this.overlayCanvas = null;
        this.stream = null;
        this.isInitialized = false;
        this.isMonitoring = false;
        this.detectionInterval = null;
        
        // YOLOv8 model state
        this.model = null;
        this.modelLoading = false;
        this.modelLoaded = false;
        this.useFallback = false;
        this.previousImageData = null;
        
        // Person detection state
        this.detectedPersons = [];
        this.lastPersonCount = 0;
        this.personDetectionHistory = [];
        this.verificationTimer = null;
        this.requiredDetectionTime = 3000; // 3 seconds to verify 1 person
        this.singlePersonDetectedTime = 0;
        this.lastDetectionUpdate = Date.now();
        
        // Detection thresholds
        this.personConfidenceThreshold = 0.5; // YOLOv8 confidence threshold
        this.minPersonSize = { width: 50, height: 80 }; // Minimum person dimensions
        
        // Performance settings
        this.config = {
            detectionInterval: 1000, // Check every 1 second
            canvasScale: 0.5, // Scale down for performance
            enableVisualFrames: true,
            frameColor: '#00ff00', // Green for valid detection
            errorFrameColor: '#ff0000', // Red for invalid detection
            modelUrl: 'https://cdn.jsdelivr.net/npm/@ultralytics/yolov8@latest/yolov8n.onnx',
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
        
        // Initialize ONNX Runtime
        this.initializeONNX();
    }
    
    async initializeONNX() {
        try {
            // Load ONNX Runtime for YOLOv8
            if (typeof ort === 'undefined') {
                await this.loadONNXRuntime();
            }
            
            this.isInitialized = true;
            this.onStatusChange('ready', 'YOLOv8 person detection ready');
        } catch (error) {
            console.error('Failed to initialize ONNX Runtime:', error);
            this.onStatusChange('error', 'Failed to initialize AI model');
        }
    }
    
    async loadONNXRuntime() {
        return new Promise((resolve, reject) => {
            // Check if ONNX Runtime is already loaded
            if (typeof ort !== 'undefined') {
                resolve();
                return;
            }
            
            const script = document.createElement('script');
            script.src = 'https://cdn.jsdelivr.net/npm/onnxruntime-web@1.16.3/dist/ort.min.js';
            script.onload = () => {
                console.log('ONNX Runtime loaded successfully');
                // Wait a bit for ort to be fully available
                setTimeout(() => resolve(), 100);
            };
            script.onerror = () => {
                console.error('Failed to load ONNX Runtime from CDN');
                // Try alternative CDN
                const altScript = document.createElement('script');
                altScript.src = 'https://unpkg.com/onnxruntime-web@1.16.3/dist/ort.min.js';
                altScript.onload = () => {
                    console.log('ONNX Runtime loaded from alternative CDN');
                    setTimeout(() => resolve(), 100);
                };
                altScript.onerror = () => reject(new Error('Failed to load ONNX Runtime from all CDNs'));
                document.head.appendChild(altScript);
            };
            document.head.appendChild(script);
        });
    }
    
    async loadYOLOv8Model() {
        if (this.modelLoaded || this.modelLoading) return;
        
        try {
            this.modelLoading = true;
            this.onStatusChange('loading', 'Loading YOLOv8 AI model...');
            
            // Configure ONNX Runtime
            ort.env.wasm.wasmPaths = 'https://cdn.jsdelivr.net/npm/onnxruntime-web@1.16.3/dist/';
            ort.env.wasm.numThreads = 1; // Use single thread for better compatibility
            
            // Try multiple model URLs as fallback
            const modelUrls = [
                'https://huggingface.co/Xenova/yolov8n/resolve/main/onnx/model.onnx',
                'https://github.com/ultralytics/ultralytics/releases/download/v8.0.0/yolov8n.onnx',
                // Fallback to a simpler detection method if YOLOv8 fails
            ];
            
            let modelLoaded = false;
            
            for (const modelUrl of modelUrls) {
                try {
                    console.log(`Attempting to load YOLOv8 model from: ${modelUrl}`);
                    this.model = await ort.InferenceSession.create(modelUrl);
                    modelLoaded = true;
                    console.log('YOLOv8 model loaded successfully from:', modelUrl);
                    break;
                } catch (error) {
                    console.warn(`Failed to load model from ${modelUrl}:`, error);
                    continue;
                }
            }
            
            if (!modelLoaded) {
                throw new Error('Failed to load YOLOv8 model from all sources');
            }
            
            this.modelLoaded = true;
            this.modelLoading = false;
            
            this.onStatusChange('model-loaded', 'YOLOv8 AI model loaded - Ready for detection');
            
        } catch (error) {
            console.error('Failed to load YOLOv8 model:', error);
            this.modelLoading = false;
            
            // Fallback to simple detection
            this.onStatusChange('error', 'YOLOv8 unavailable - Using basic detection');
            this.enableFallbackDetection();
        }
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
                    this.onStatusChange('camera-active', 'Camera started - Loading AI model...');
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
        
        // Load YOLOv8 model first
        await this.loadYOLOv8Model();
        
        this.isMonitoring = true;
        this.lastDetectionUpdate = Date.now();
        this.startDetectionLoop();
        
        this.onStatusChange('monitoring', 'YOLOv8 AI scanning for exactly 1 person...');
    }
    
    startDetectionLoop() {
        this.detectionInterval = setInterval(() => {
            if (!this.isMonitoring || !this.modelLoaded) return;
            
            try {
                this.detectPersonsWithYOLO();
            } catch (error) {
                console.error('YOLOv8 detection error:', error);
            }
        }, this.config.detectionInterval);
    }
    
    enableFallbackDetection() {
        console.log('Enabling fallback person detection...');
        this.modelLoaded = true; // Treat as loaded for fallback
        this.useFallback = true;
        this.onStatusChange('fallback', 'Using basic person detection (AI unavailable)');
    }
    
    async detectPersonsWithYOLO() {
        if (!this.video || this.video.readyState !== 4) return;
        
        const ctx = this.canvas.getContext('2d');
        ctx.drawImage(this.video, 0, 0, this.canvas.width, this.canvas.height);
        
        let persons = [];
        
        if (this.useFallback) {
            // Use simple motion-based detection as fallback
            persons = this.detectPersonsWithFallback(ctx);
        } else if (this.model) {
            // Use YOLOv8 AI detection
            try {
                // Get image data for YOLOv8
                const imageData = ctx.getImageData(0, 0, this.canvas.width, this.canvas.height);
                
                // Preprocess image for YOLOv8
                const tensor = this.preprocessImage(imageData);
                
                // Run YOLOv8 inference
                const results = await this.model.run({ images: tensor });
                
                // Process YOLOv8 results
                persons = this.processYOLOResults(results);
            } catch (error) {
                console.error('YOLOv8 inference error, switching to fallback:', error);
                this.useFallback = true;
                persons = this.detectPersonsWithFallback(ctx);
            }
        }
        
        // Update detection state
        this.updatePersonDetection(persons);
        
        // Draw visual frames if enabled
        if (this.config.enableVisualFrames) {
            this.drawDetectionFrames(persons);
        }
    }
    
    detectPersonsWithFallback(ctx) {
        // Simple fallback detection using motion and size estimation
        const imageData = ctx.getImageData(0, 0, this.canvas.width, this.canvas.height);
        
        // Look for motion areas that could be persons
        if (!this.previousImageData) {
            this.previousImageData = imageData;
            return [];
        }
        
        const motionAreas = this.findMotionAreas(imageData, this.previousImageData);
        this.previousImageData = imageData;
        
        // Filter areas that look like persons
        const persons = motionAreas.filter(area => {
            const aspectRatio = area.height / area.width;
            return aspectRatio > 1.2 && aspectRatio < 3.0 && 
                   area.width > 40 && area.height > 60;
        }).map(area => ({
            x: area.x * (this.overlayCanvas.width / this.canvas.width),
            y: area.y * (this.overlayCanvas.height / this.canvas.height),
            width: area.width * (this.overlayCanvas.width / this.canvas.width),
            height: area.height * (this.overlayCanvas.height / this.canvas.height),
            confidence: 0.7, // Fallback confidence
            className: 'person (fallback)'
        }));
        
        return persons;
    }
    
    findMotionAreas(current, previous) {
        const areas = [];
        const currentData = current.data;
        const prevData = previous.data;
        const width = current.width;
        const height = current.height;
        
        // Simple block-based motion detection
        const blockSize = 20;
        
        for (let y = 0; y < height - blockSize; y += blockSize) {
            for (let x = 0; x < width - blockSize; x += blockSize) {
                let totalDiff = 0;
                let pixelCount = 0;
                
                for (let by = 0; by < blockSize; by++) {
                    for (let bx = 0; bx < blockSize; bx++) {
                        const index = ((y + by) * width + (x + bx)) * 4;
                        const currentGray = (currentData[index] + currentData[index + 1] + currentData[index + 2]) / 3;
                        const prevGray = (prevData[index] + prevData[index + 1] + prevData[index + 2]) / 3;
                        totalDiff += Math.abs(currentGray - prevGray);
                        pixelCount++;
                    }
                }
                
                const avgDiff = totalDiff / pixelCount;
                if (avgDiff > 15) { // Motion threshold
                    areas.push({
                        x: x,
                        y: y,
                        width: blockSize,
                        height: blockSize,
                        motion: avgDiff
                    });
                }
            }
        }
        
        // Merge nearby motion areas
        return this.mergeNearbyMotionAreas(areas);
    }
    
    mergeNearbyMotionAreas(areas) {
        if (areas.length === 0) return [];
        
        const merged = [];
        const processed = new Set();
        
        for (let i = 0; i < areas.length; i++) {
            if (processed.has(i)) continue;
            
            let group = [areas[i]];
            processed.add(i);
            
            for (let j = i + 1; j < areas.length; j++) {
                if (processed.has(j)) continue;
                
                const dist = Math.sqrt(
                    Math.pow(areas[i].x - areas[j].x, 2) + 
                    Math.pow(areas[i].y - areas[j].y, 2)
                );
                
                if (dist < 50) {
                    group.push(areas[j]);
                    processed.add(j);
                }
            }
            
            if (group.length > 0) {
                const minX = Math.min(...group.map(a => a.x));
                const minY = Math.min(...group.map(a => a.y));
                const maxX = Math.max(...group.map(a => a.x + a.width));
                const maxY = Math.max(...group.map(a => a.y + a.height));
                
                merged.push({
                    x: minX,
                    y: minY,
                    width: maxX - minX,
                    height: maxY - minY
                });
            }
        }
        
        return merged;
    }
    
    preprocessImage(imageData) {
        const { width, height, data } = imageData;
        
        // Convert RGBA to RGB and normalize to [0, 1]
        const rgbData = new Float32Array(3 * width * height);
        
        for (let i = 0; i < width * height; i++) {
            rgbData[i] = data[i * 4] / 255.0;           // R
            rgbData[width * height + i] = data[i * 4 + 1] / 255.0;     // G
            rgbData[2 * width * height + i] = data[i * 4 + 2] / 255.0; // B
        }
        
        // Create tensor with shape [1, 3, height, width]
        return new ort.Tensor('float32', rgbData, [1, 3, height, width]);
    }
    
    processYOLOResults(results) {
        const persons = [];
        const output = results.output0.data;
        const outputShape = results.output0.dims; // [1, 84, 8400] for YOLOv8
        
        const numDetections = outputShape[2];
        const numClasses = outputShape[1] - 5; // 80 classes for COCO
        
        for (let i = 0; i < numDetections; i++) {
            const baseIndex = i * outputShape[1];
            
            // Extract bounding box coordinates
            const centerX = output[baseIndex];
            const centerY = output[baseIndex + 1];
            const width = output[baseIndex + 2];
            const height = output[baseIndex + 3];
            
            // Extract confidence scores for all classes
            const classScores = [];
            for (let j = 0; j < numClasses; j++) {
                classScores.push(output[baseIndex + 5 + j]);
            }
            
            // Find the class with highest confidence
            const maxScore = Math.max(...classScores);
            const classId = classScores.indexOf(maxScore);
            
            // Check if it's a person (class 0 in COCO dataset) and meets confidence threshold
            if (classId === 0 && maxScore >= this.personConfidenceThreshold) {
                // Convert from center coordinates to corner coordinates
                const x = (centerX - width / 2) * this.overlayCanvas.width;
                const y = (centerY - height / 2) * this.overlayCanvas.height;
                const w = width * this.overlayCanvas.width;
                const h = height * this.overlayCanvas.height;
                
                // Validate person size
                if (w >= this.minPersonSize.width && h >= this.minPersonSize.height) {
                    persons.push({
                        x: Math.max(0, x),
                        y: Math.max(0, y),
                        width: Math.min(w, this.overlayCanvas.width - x),
                        height: Math.min(h, this.overlayCanvas.height - y),
                        confidence: maxScore,
                        classId: classId,
                        className: 'person'
                    });
                }
            }
        }
        
        return persons;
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
                    this.onStatusChange('verified', '✅ YOLOv8 AI confirmed: Exactly 1 person detected');
                }
            } else {
                const remaining = Math.ceil((this.requiredDetectionTime - this.singlePersonDetectedTime) / 1000);
                this.currentStatus = 'verifying';
                this.onStatusChange('verifying', `AI verifying single person... ${remaining}s remaining`);
            }
        } else {
            // Reset timer if not exactly 1 person
            this.singlePersonDetectedTime = 0;
            
            if (personCount === 0) {
                this.currentStatus = 'no-person';
                this.onStatusChange('no-person', '❌ AI detected: No person - Please position yourself in camera');
            } else if (personCount > 1) {
                this.currentStatus = 'multiple-persons';
                this.onStatusChange('multiple-persons', `❌ AI detected: ${personCount} persons - Only 1 person allowed`);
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
            ctx.font = 'bold 14px Arial';
            const label = `Person ${index + 1} (${Math.round(person.confidence * 100)}%)`;
            const textY = person.y > 20 ? person.y - 5 : person.y + person.height + 15;
            
            // Add text background
            const textMetrics = ctx.measureText(label);
            ctx.fillStyle = 'rgba(0, 0, 0, 0.7)';
            ctx.fillRect(person.x, textY - 16, textMetrics.width + 8, 20);
            
            // Draw text
            ctx.fillStyle = frameColor;
            ctx.fillText(label, person.x + 4, textY - 2);
            
            // Draw corner markers for better visibility
            this.drawCornerMarkers(ctx, person, frameColor);
        });
        
        // Draw AI status indicator
        this.drawAIStatusIndicator(ctx);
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
    
    drawAIStatusIndicator(ctx) {
        const indicator = {
            x: 10,
            y: 10,
            width: 250,
            height: 90
        };
        
        // Background
        ctx.fillStyle = 'rgba(0, 0, 0, 0.8)';
        ctx.fillRect(indicator.x, indicator.y, indicator.width, indicator.height);
        
        // Title
        const detectionType = this.useFallback ? 'Basic Detection' : 'YOLOv8 AI Detection';
        ctx.fillStyle = this.useFallback ? '#f59e0b' : '#00ff00';
        ctx.font = 'bold 12px Arial';
        ctx.fillText(detectionType, indicator.x + 10, indicator.y + 18);
        
        // Status text
        ctx.fillStyle = 'white';
        ctx.font = '11px Arial';
        ctx.fillText(`Persons: ${this.lastPersonCount}`, indicator.x + 10, indicator.y + 35);
        ctx.fillText(`Status: ${this.currentStatus}`, indicator.x + 10, indicator.y + 50);
        
        const modelStatus = this.useFallback ? 'Fallback Mode' : (this.modelLoaded ? 'AI Loaded' : 'Loading...');
        ctx.fillText(`Model: ${modelStatus}`, indicator.x + 10, indicator.y + 65);
        
        // Progress bar for verification
        if (this.currentStatus === 'verifying') {
            const progress = this.singlePersonDetectedTime / this.requiredDetectionTime;
            const barWidth = indicator.width - 20;
            const barHeight = 6;
            const barY = indicator.y + 75;
            
            // Progress background
            ctx.fillStyle = 'rgba(255, 255, 255, 0.3)';
            ctx.fillRect(indicator.x + 10, barY, barWidth, barHeight);
            
            // Progress fill
            ctx.fillStyle = this.useFallback ? '#f59e0b' : '#00ff00';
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
        
        this.onStatusChange('stopped', 'YOLOv8 detection stopped');
    }
    
    // Default handlers
    defaultPersonHandler(count, persons) {
        console.log(`YOLOv8 detected ${count} person(s):`, persons);
    }
    
    defaultStatusHandler(status, message) {
        console.log(`YOLOv8 status: ${status} - ${message}`);
        
        const statusElement = document.getElementById('proctoring-message');
        if (statusElement) {
            statusElement.textContent = message;
            statusElement.className = `proctoring-status ${status}`;
        }
    }
    
    defaultRequirementHandler() {
        console.log('🎉 YOLOv8 AI confirmed: Exactly 1 person detected for required time!');
    }
    
    // Public methods
    getStatus() {
        return {
            isInitialized: this.isInitialized,
            isMonitoring: this.isMonitoring,
            modelLoaded: this.modelLoaded,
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
// Export for use in other scripts
window.YOLOv8PersonDetection = YOLOv8PersonDetection;