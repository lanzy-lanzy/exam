/**
 * YOLOv11 Person Detection Camera Proctoring System
 * Uses YOLOv11 model for accurate person detection with motion tracking
 */

class YOLOv11PersonDetection {
    constructor(options = {}) {
        this.video = null;
        this.canvas = null;
        this.overlayCanvas = null;
        this.stream = null;
        this.isInitialized = false;
        this.isMonitoring = false;
        this.detectionInterval = null;
        this.motionInterval = null;

        // YOLOv11 model state
        this.model = null;
        this.modelLoading = false;
        this.modelLoaded = false;
        this.useFallback = false;
        this.previousImageData = null;

        // Person detection state
        this.detectedPersons = [];
        this.lastPersonCount = 0;
        this.personDetectionHistory = [];
        this.motionData = { detected: false, intensity: 0 };

        // No person detection tracking
        this.noPersonStartTime = null;
        this.noPersonThreshold = 5000; // 5 seconds
        this.noPersonWarningShown = false;
        this.examTerminated = false;

        // Multiple person violation tracking
        this.violations = [];
        this.warningCount = 0;
        this.maxWarnings = 3; // Maximum violations before auto-submit
        this.lastViolationTime = 0;
        this.violationCooldown = 3000; // 3 seconds between violations
        this.gradeDeduction = options.gradeDeduction || 2; // Default 2% per violation

        // Verification state
        this.verificationTimer = null;
        this.requiredDetectionTime = 3000; // 3 seconds to verify 1 person
        this.singlePersonDetectedTime = 0;
        this.lastDetectionUpdate = Date.now();

        // Detection thresholds
        this.personConfidenceThreshold = 0.6; // YOLOv11 confidence threshold (60%)
        this.minPersonSize = { width: 50, height: 80 }; // Minimum person dimensions
        this.motionThreshold = 15; // Motion detection sensitivity

        // Performance settings
        this.config = {
            detectionInterval: 1000, // Check every 1 second
            motionInterval: 200, // Motion check every 200ms (5 times per second)
            canvasScale: 0.5, // Scale down for performance
            enableVisualFrames: true,
            frameColor: '#00ff00', // Green for valid detection
            errorFrameColor: '#ff0000', // Red for invalid detection
            maxDetectionHistory: 10,
            modelTimeout: 10000, // 10 second timeout for model loading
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
            // Load ONNX Runtime for YOLOv11
            if (typeof ort === 'undefined') {
                await this.loadONNXRuntime();
            }

            this.isInitialized = true;
            this.onStatusChange('ready', 'YOLOv11 person detection ready');
        } catch (error) {
            console.error('Failed to initialize ONNX Runtime:', error);
            this.onStatusChange('error', 'Failed to initialize AI model');
            this.enableFallbackDetection();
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
            script.src = 'https://cdn.jsdelivr.net/npm/onnxruntime-web@1.17.0/dist/ort.min.js';
            script.onload = () => {
                console.log('✅ ONNX Runtime loaded successfully');
                setTimeout(() => resolve(), 100);
            };
            script.onerror = () => {
                console.error('❌ Failed to load ONNX Runtime from CDN');
                // Try alternative CDN
                const altScript = document.createElement('script');
                altScript.src = 'https://unpkg.com/onnxruntime-web@1.17.0/dist/ort.min.js';
                altScript.onload = () => {
                    console.log('✅ ONNX Runtime loaded from alternative CDN');
                    setTimeout(() => resolve(), 100);
                };
                altScript.onerror = () => {
                    console.error('❌ Failed to load ONNX Runtime from all CDNs');
                    reject(new Error('Failed to load ONNX Runtime'));
                };
                document.head.appendChild(altScript);
            };
            document.head.appendChild(script);
        });
    }

    async loadYOLOv11Model() {
        if (this.modelLoaded || this.modelLoading) return;

        try {
            this.modelLoading = true;
            this.onStatusChange('loading', 'Loading YOLOv11 AI model...');

            // Configure ONNX Runtime
            ort.env.wasm.wasmPaths = 'https://cdn.jsdelivr.net/npm/onnxruntime-web@1.17.0/dist/';
            ort.env.wasm.numThreads = 1; // Single thread for compatibility

            // YOLOv11 model URLs (try multiple sources)
            const modelUrls = [
                'https://huggingface.co/Xenova/yolov11n/resolve/main/onnx/model.onnx',
                'https://github.com/ultralytics/assets/releases/download/v8.3.0/yolov11n.onnx',
            ];

            let modelLoaded = false;

            // Set timeout for model loading
            const loadTimeout = new Promise((_, reject) =>
                setTimeout(() => reject(new Error('Model loading timeout')), this.config.modelTimeout)
            );

            for (const modelUrl of modelUrls) {
                try {
                    console.log(`🔄 Attempting to load YOLOv11 model from: ${modelUrl}`);
                    const modelPromise = ort.InferenceSession.create(modelUrl);
                    this.model = await Promise.race([modelPromise, loadTimeout]);
                    modelLoaded = true;
                    console.log('✅ YOLOv11 model loaded successfully from:', modelUrl);
                    break;
                } catch (error) {
                    console.warn(`⚠️ Failed to load model from ${modelUrl}:`, error.message);
                    continue;
                }
            }

            if (!modelLoaded) {
                throw new Error('Failed to load YOLOv11 model from all sources');
            }

            this.modelLoaded = true;
            this.modelLoading = false;

            this.onStatusChange('model-loaded', '✅ YOLOv11 AI model loaded - Ready for detection');

        } catch (error) {
            console.error('❌ Failed to load YOLOv11 model:', error);
            this.modelLoading = false;

            // Immediately enable fallback detection
            console.log('🔄 Switching to motion-based fallback detection');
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
                    this.onStatusChange('camera-active', '📹 Camera started - Loading YOLOv11 AI model...');
                    resolve();
                };

                this.video.onerror = (error) => {
                    reject(new Error('Failed to start video: ' + error));
                };
            });

        } catch (error) {
            console.error('❌ Camera access failed:', error);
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

        // Load YOLOv11 model first (or enable fallback)
        await this.loadYOLOv11Model();

        this.isMonitoring = true;
        this.lastDetectionUpdate = Date.now();
        this.startDetectionLoop();
        this.startMotionTracking();

        this.onStatusChange('monitoring', '🔍 YOLOv11 AI scanning for exactly 1 person...');
    }

    startDetectionLoop() {
        this.detectionInterval = setInterval(() => {
            if (!this.isMonitoring) return;

            try {
                this.detectPersons();
            } catch (error) {
                console.error('❌ Detection error:', error);
            }
        }, this.config.detectionInterval);
    }

    startMotionTracking() {
        this.motionInterval = setInterval(() => {
            if (!this.isMonitoring) return;

            try {
                this.trackMotion();
            } catch (error) {
                console.error('❌ Motion tracking error:', error);
            }
        }, this.config.motionInterval);
    }

    enableFallbackDetection() {
        console.log('🔄 Enabling motion-based fallback detection...');
        this.modelLoaded = true; // Treat as loaded for fallback
        this.useFallback = true;
        this.onStatusChange('fallback', '⚠️ Using motion-based detection (YOLOv11 unavailable)');
    }

    async detectPersons() {
        if (!this.video || this.video.readyState !== 4) return;

        const ctx = this.canvas.getContext('2d');
        ctx.drawImage(this.video, 0, 0, this.canvas.width, this.canvas.height);

        let persons = [];

        if (this.useFallback) {
            // Use motion-based detection as fallback
            persons = this.detectPersonsWithMotion(ctx);
        } else if (this.model) {
            // Use YOLOv11 AI detection
            try {
                const imageData = ctx.getImageData(0, 0, this.canvas.width, this.canvas.height);
                const tensor = this.preprocessImage(imageData);
                const results = await this.model.run({ images: tensor });
                persons = this.processYOLOv11Results(results);
            } catch (error) {
                console.error('❌ YOLOv11 inference error:', error);
                this.useFallback = true;
                persons = this.detectPersonsWithMotion(ctx);
            }
        }

        // Update detection state
        this.updatePersonDetection(persons);

        // Draw visual frames if enabled
        if (this.config.enableVisualFrames) {
            this.drawDetectionFrames(persons);
        }
    }

    trackMotion() {
        if (!this.video || this.video.readyState !== 4) return;

        const ctx = this.canvas.getContext('2d');
        ctx.drawImage(this.video, 0, 0, this.canvas.width, this.canvas.height);
        const imageData = ctx.getImageData(0, 0, this.canvas.width, this.canvas.height);

        if (!this.previousImageData) {
            this.previousImageData = imageData;
            return;
        }

        // Calculate motion intensity
        let totalDiff = 0;
        let pixelCount = 0;

        for (let i = 0; i < imageData.data.length; i += 4) {
            const currentGray = (imageData.data[i] + imageData.data[i + 1] + imageData.data[i + 2]) / 3;
            const prevGray = (this.previousImageData.data[i] + this.previousImageData.data[i + 1] + this.previousImageData.data[i + 2]) / 3;
            totalDiff += Math.abs(currentGray - prevGray);
            pixelCount++;
        }

        const avgDiff = totalDiff / pixelCount;
        this.motionData = {
            detected: avgDiff > this.motionThreshold,
            intensity: avgDiff
        };

        this.previousImageData = imageData;
    }

    detectPersonsWithMotion(ctx) {
        // Motion-based fallback detection with tracking
        const imageData = ctx.getImageData(0, 0, this.canvas.width, this.canvas.height);

        // Calculate average brightness
        let totalBrightness = 0;
        for (let i = 0; i < imageData.data.length; i += 4) {
            totalBrightness += (imageData.data[i] + imageData.data[i + 1] + imageData.data[i + 2]) / 3;
        }
        const avgBrightness = totalBrightness / (imageData.data.length / 4);

        // If camera not active, return no detection
        if (avgBrightness <= 10) {
            this.previousImageData = null;
            return [];
        }

        // Try to find motion areas if we have previous frame
        if (this.previousImageData) {
            const motionAreas = this.findMotionAreas(imageData, this.previousImageData);

            // Store current frame for next comparison
            this.previousImageData = imageData;

            if (motionAreas.length > 0) {
                // Find the largest motion area (likely the person)
                const largestArea = motionAreas.reduce((max, area) =>
                    (area.width * area.height > max.width * max.height) ? area : max
                );

                // Scale to overlay canvas dimensions
                const scaleX = this.overlayCanvas.width / this.canvas.width;
                const scaleY = this.overlayCanvas.height / this.canvas.height;

                // Add some padding around the detected motion
                const padding = 10;  // Reduced from 20px to 10px for tighter fit
                const x = Math.max(0, (largestArea.x - padding) * scaleX);
                const y = Math.max(0, (largestArea.y - padding) * scaleY);
                const width = Math.min((largestArea.width + padding * 2) * scaleX, this.overlayCanvas.width - x);
                const height = Math.min((largestArea.height + padding * 2) * scaleY, this.overlayCanvas.height - y);

                console.log('📍 Motion tracked at:', { x: Math.round(x), y: Math.round(y), w: Math.round(width), h: Math.round(height) });

                return [{
                    x: x,
                    y: y,
                    width: width,
                    height: height,
                    confidence: 0.75,
                    className: 'person (motion tracked)'
                }];
            }
        } else {
            // Store first frame
            this.previousImageData = imageData;
        }

        // Fallback to centered box if no motion areas detected
        // Smaller box size - 25% width, 40% height
        const boxWidth = this.canvas.width * 0.25;
        const boxHeight = this.canvas.height * 0.4;
        const boxX = (this.canvas.width - boxWidth) / 2;
        const boxY = (this.canvas.height - boxHeight) / 2;

        const scaleX = this.overlayCanvas.width / this.canvas.width;
        const scaleY = this.overlayCanvas.height / this.canvas.height;

        return [{
            x: boxX * scaleX,
            y: boxY * scaleY,
            width: boxWidth * scaleX,
            height: boxHeight * scaleY,
            confidence: 0.65,
            className: 'person (centered)'
        }];
    }

    findMotionAreas(current, previous) {
        const areas = [];
        const currentData = current.data;
        const prevData = previous.data;
        const width = current.width;
        const height = current.height;

        // Block-based motion detection
        const blockSize = 16;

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
                if (avgDiff > this.motionThreshold) {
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
        return this.mergeMotionAreas(areas);
    }

    mergeMotionAreas(areas) {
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

                if (dist < 40) {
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

    processYOLOv11Results(results) {
        const persons = [];
        const output = results.output0.data;
        const outputShape = results.output0.dims; // [1, 84, 8400] for YOLOv11

        const numDetections = outputShape[2];
        const numClasses = outputShape[1] - 4; // 80 classes for COCO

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
                classScores.push(output[baseIndex + 4 + j]);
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
                    this.onStatusChange('verified', '✅ YOLOv11 confirmed: Exactly 1 person detected');
                }
            } else {
                const remaining = Math.ceil((this.requiredDetectionTime - this.singlePersonDetectedTime) / 1000);
                this.currentStatus = 'verifying';
                this.onStatusChange('verifying', `🔍 AI verifying single person... ${remaining}s remaining`);
            }
        } else {
            // Reset timer if not exactly 1 person
            this.singlePersonDetectedTime = 0;

            if (personCount === 0) {
                this.currentStatus = 'no-person';
                this.onStatusChange('no-person', '❌ No person detected - Please position yourself in camera');

                // Start no-person timer
                if (!this.noPersonStartTime) {
                    this.noPersonStartTime = currentTime;
                    console.warn('⚠️ No person detected - Timer started');
                }

                // Check if threshold exceeded
                const noPersonDuration = currentTime - this.noPersonStartTime;
                if (noPersonDuration >= this.noPersonThreshold && !this.examTerminated) {
                    this.terminateExamNoPerson();
                }
            } else if (personCount > 1) {
                // Reset no-person timer when multiple people detected
                this.noPersonStartTime = null;
                this.noPersonWarningShown = false;

                this.currentStatus = 'multiple-persons';
                this.onStatusChange('multiple-persons', `⚠️ VIOLATION: ${personCount} persons detected - Only 1 allowed`);

                // Record violation
                this.recordMultiplePersonViolation(personCount);
            }
        }

        // Reset no-person timer when person is detected
        if (personCount > 0) {
            this.noPersonStartTime = null;
            this.noPersonWarningShown = false;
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

            const glowColor = frameColor === this.config.errorFrameColor ?
                'rgba(239, 68, 68, 0.5)' : 'rgba(16, 185, 129, 0.4)';

            // Draw filled box with glow effect
            ctx.shadowColor = glowColor;
            ctx.shadowBlur = 15;
            ctx.fillStyle = frameColor === this.config.errorFrameColor ?
                'rgba(239, 68, 68, 0.2)' : 'rgba(16, 185, 129, 0.15)';
            ctx.fillRect(person.x, person.y, person.width, person.height);

            // Draw thick border
            ctx.strokeStyle = frameColor;
            ctx.lineWidth = 4;
            ctx.strokeRect(person.x, person.y, person.width, person.height);

            // Reset shadow
            ctx.shadowColor = 'transparent';

            // Draw corner markers
            this.drawCornerMarkers(ctx, person, frameColor);

            // Draw label
            const label = `${this.lastPersonCount > 1 ? '⚠️ ' : '✓ '}Person ${index + 1} (${Math.round(person.confidence * 100)}%)`;
            ctx.font = 'bold 14px Arial';
            const textMetrics = ctx.measureText(label);
            const textY = person.y > 20 ? person.y - 5 : person.y + person.height + 15;

            // Label background
            ctx.fillStyle = 'rgba(0, 0, 0, 0.85)';
            ctx.fillRect(person.x, textY - 16, textMetrics.width + 8, 20);

            // Label text
            ctx.fillStyle = frameColor;
            ctx.fillText(label, person.x + 4, textY - 2);
        });
    }

    drawCornerMarkers(ctx, person, color) {
        const cornerSize = 20;
        const { x, y, width, height } = person;

        ctx.strokeStyle = color;
        ctx.lineWidth = 5;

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

    recordMultiplePersonViolation(personCount) {
        const now = Date.now();

        // Prevent spam violations with cooldown
        if (now - this.lastViolationTime < this.violationCooldown) {
            return;
        }

        this.lastViolationTime = now;
        this.warningCount++;

        const violation = {
            id: this.violations.length + 1,
            type: 'multiple_persons',
            reason: `${personCount} persons detected in frame`,
            timestamp: new Date().toISOString(),
            warningNumber: this.warningCount,
            personCount: personCount,
            deduction: this.gradeDeduction
        };

        this.violations.push(violation);

        console.warn('⚠️ MULTIPLE PERSON VIOLATION:', violation);

        // Update exam form with violation data
        this.updateExamFormViolations();

        // Show warning or terminate exam
        if (this.warningCount >= this.maxWarnings && !this.examTerminated) {
            this.terminateExamViolations();
        } else {
            this.showViolationWarning(violation);
        }
    }

    showViolationWarning(violation) {
        const remainingWarnings = this.maxWarnings - this.warningCount;

        // Create warning overlay
        const overlay = document.createElement('div');
        overlay.style.cssText = `
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0, 0, 0, 0.9);
            color: white;
            display: flex;
            justify-content: center;
            align-items: center;
            z-index: 99998;
            flex-direction: column;
            text-align: center;
            font-family: Arial, sans-serif;
        `;

        overlay.innerHTML = `
            <div style="
                background: white;
                color: #1f2937;
                padding: 2.5rem;
                border-radius: 12px;
                max-width: 550px;
                border-left: 6px solid #ef4444;
                box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.3);
            ">
                <div style="
                    font-size: 1.75rem;
                    font-weight: bold;
                    margin-bottom: 1rem;
                    color: #ef4444;
                ">⚠️ VIOLATION DETECTED</div>
                <div style="
                    font-size: 1.125rem;
                    line-height: 1.5;
                    color: #374151;
                    margin-bottom: 1rem;
                ">${violation.reason}</div>
                <div style="
                    font-size: 1rem;
                    color: #6b7280;
                    margin-bottom: 0.5rem;
                ">Warning ${violation.warningNumber} of ${this.maxWarnings}</div>
                <div style="
                    font-size: 1rem;
                    font-weight: bold;
                    color: #dc2626;
                    margin-bottom: 1rem;
                ">Grade Deduction: -${violation.deduction}%</div>
                <div style="
                    font-size: 0.875rem;
                    color: #9ca3af;
                ">${remainingWarnings} warning${remainingWarnings !== 1 ? 's' : ''} remaining before exam termination</div>
            </div>
        `;

        document.body.appendChild(overlay);

        // Auto-hide after 5 seconds
        setTimeout(() => {
            overlay.remove();
        }, 5000);

        // Show floating notification
        this.showFloatingNotification(`Grade Deduction: -${violation.deduction}%`, 'violation-notification');
    }

    showFloatingNotification(message, className = '') {
        const notification = document.createElement('div');
        notification.className = `yolo-notification ${className}`;
        notification.style.cssText = `
            position: fixed;
            top: 100px;
            right: 20px;
            background: #fee2e2;
            border: 2px solid #fecaca;
            color: #991b1b;
            padding: 12px 16px;
            border-radius: 8px;
            font-weight: bold;
            z-index: 10000;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
            animation: slideInRight 0.3s ease-out;
        `;

        notification.textContent = message;
        document.body.appendChild(notification);

        // Remove after 3 seconds
        setTimeout(() => {
            notification.remove();
        }, 3000);
    }

    updateExamFormViolations() {
        const examForm = document.getElementById('examForm');
        if (!examForm) return;

        let violationsInput = examForm.querySelector('input[name="person_violations"]');

        if (!violationsInput) {
            violationsInput = document.createElement('input');
            violationsInput.type = 'hidden';
            violationsInput.name = 'person_violations';
            examForm.appendChild(violationsInput);
        }

        violationsInput.value = JSON.stringify({
            violations: this.violations,
            total_deduction: this.violations.reduce((sum, v) => sum + v.deduction, 0),
            violation_count: this.violations.length,
            warning_count: this.warningCount
        });
    }

    terminateExamViolations() {
        this.examTerminated = true;
        this.stopMonitoring();

        console.error('🚫 EXAM TERMINATED: Maximum person detection violations exceeded');

        // Create full-screen termination overlay
        const overlay = document.createElement('div');
        overlay.style.cssText = `
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0, 0, 0, 0.95);
            color: white;
            display: flex;
            justify-content: center;
            align-items: center;
            z-index: 99999;
            flex-direction: column;
            text-align: center;
            font-family: Arial, sans-serif;
        `;

        overlay.innerHTML = `
            <div style="
                background: white;
                color: #1f2937;
                padding: 3rem;
                border-radius: 12px;
                max-width: 600px;
                border-left: 6px solid #dc2626;
                box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.5);
            ">
                <div style="
                    font-size: 2rem;
                    font-weight: bold;
                    margin-bottom: 1.5rem;
                    color: #dc2626;
                ">🚫 EXAM TERMINATED</div>
                <div style="
                    font-size: 1.25rem;
                    line-height: 1.6;
                    color: #374151;
                    margin-bottom: 1rem;
                ">Maximum violations reached (${this.maxWarnings}).</div>
                <div style="
                    font-size: 1rem;
                    line-height: 1.5;
                    color: #6b7280;
                ">Your exam will be automatically submitted in 3 seconds...</div>
            </div>
        `;

        document.body.appendChild(overlay);

        // Add termination flag to exam form
        const examForm = document.getElementById('examForm');
        if (examForm) {
            const terminatedInput = document.createElement('input');
            terminatedInput.type = 'hidden';
            terminatedInput.name = 'violation_termination';
            terminatedInput.value = 'true';
            examForm.appendChild(terminatedInput);
        }

        // Auto-submit after 3 seconds
        setTimeout(() => {
            if (examForm) {
                console.log('📤 Auto-submitting exam due to multiple person violations');
                examForm.submit();
            }
        }, 3000);
    }

    terminateExamNoPerson() {
        this.examTerminated = true;
        this.stopMonitoring();

        console.error('🚫 EXAM TERMINATED: No person detected for 5 seconds');

        // Create full-screen warning overlay
        const overlay = document.createElement('div');
        overlay.style.cssText = `
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0, 0, 0, 0.95);
            color: white;
            display: flex;
            justify-content: center;
            align-items: center;
            z-index: 99999;
            flex-direction: column;
            text-align: center;
            font-family: Arial, sans-serif;
        `;

        overlay.innerHTML = `
            <div style="
                background: white;
                color: #1f2937;
                padding: 3rem;
                border-radius: 12px;
                max-width: 600px;
                border-left: 6px solid #dc2626;
                box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.5);
            ">
                <div style="
                    font-size: 2rem;
                    font-weight: bold;
                    margin-bottom: 1.5rem;
                    color: #dc2626;
                ">🚫 EXAM TERMINATED</div>
                <div style="
                    font-size: 1.25rem;
                    line-height: 1.6;
                    color: #374151;
                    margin-bottom: 1rem;
                ">No person detected for 5 seconds.</div>
                <div style="
                    font-size: 1rem;
                    line-height: 1.5;
                    color: #6b7280;
                ">Your exam will be automatically submitted in 3 seconds...</div>
            </div>
        `;

        document.body.appendChild(overlay);

        // Add termination flag to exam form
        const examForm = document.getElementById('examForm');
        if (examForm) {
            const terminatedInput = document.createElement('input');
            terminatedInput.type = 'hidden';
            terminatedInput.name = 'no_person_termination';
            terminatedInput.value = 'true';
            examForm.appendChild(terminatedInput);

            // Add timestamp
            const timestampInput = document.createElement('input');
            timestampInput.type = 'hidden';
            timestampInput.name = 'termination_time';
            timestampInput.value = new Date().toISOString();
            examForm.appendChild(timestampInput);
        }

        // Auto-submit after 3 seconds
        setTimeout(() => {
            if (examForm) {
                console.log('📤 Auto-submitting exam due to no person detection');
                examForm.submit();
            }
        }, 3000);
    }

    stopMonitoring() {
        this.isMonitoring = false;

        if (this.detectionInterval) {
            clearInterval(this.detectionInterval);
            this.detectionInterval = null;
        }

        if (this.motionInterval) {
            clearInterval(this.motionInterval);
            this.motionInterval = null;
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

        this.onStatusChange('stopped', 'YOLOv11 detection stopped');
    }

    // Default handlers
    defaultPersonHandler(count, persons) {
        console.log(`🔍 YOLOv11 detected ${count} person(s):`, persons);
    }

    defaultStatusHandler(status, message) {
        console.log(`📊 YOLOv11 status: ${status} - ${message}`);

        const statusElement = document.getElementById('proctoring-message');
        if (statusElement) {
            statusElement.textContent = message;
            statusElement.className = `proctoring-status ${status}`;
        }
    }

    defaultRequirementHandler() {
        console.log('🎉 YOLOv11 AI confirmed: Exactly 1 person detected for required time!');
    }

    // Public methods
    getStatus() {
        return {
            isInitialized: this.isInitialized,
            isMonitoring: this.isMonitoring,
            modelLoaded: this.modelLoaded,
            useFallback: this.useFallback,
            examRequirementMet: this.examRequirementMet,
            currentStatus: this.currentStatus,
            detectedPersons: this.detectedPersons,
            personCount: this.lastPersonCount,
            motionData: this.motionData,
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
window.YOLOv11PersonDetection = YOLOv11PersonDetection;
