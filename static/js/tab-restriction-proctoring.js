/**
 * Tab Restriction Proctoring System
 * Monitors tab switching and window focus changes during exam
 */

class TabRestrictionProctoring {
    constructor(options = {}) {
        this.isActive = false;
        this.violations = [];
        this.warningCount = 0;
        this.maxWarnings = 3; // Maximum warnings before forced submission
        this.lastViolationTime = 0;
        this.violationCooldown = 2000; // 2 seconds between violations
        
        // Configuration
        this.config = {
            enableWarnings: true,
            enableForceSubmission: true,
            showViolationOverlay: true,
            warningDuration: 5000, // 5 seconds
            gradeDeduction: 2, // 2% per violation
            ...options
        };
        
        // Callbacks
        this.onViolation = options.onViolation || this.defaultViolationHandler;
        this.onWarning = options.onWarning || this.defaultWarningHandler;
        this.onExamTerminate = options.onExamTerminate || this.defaultTerminateHandler;
        
        // DOM elements
        this.warningOverlay = null;
        this.violationCounter = null;
        
        this.initialize();
    }
    
    initialize() {
        this.createWarningOverlay();
        this.setupEventListeners();
        this.updateExamForm();
        console.log('Tab restriction proctoring initialized');
    }
    
    start() {
        this.isActive = true;
        this.showSystemMessage('Tab restriction monitoring active', 'info');
        console.log('Tab restriction monitoring started');
    }
    
    stop() {
        this.isActive = false;
        console.log('Tab restriction monitoring stopped');
    }
    
    setupEventListeners() {
        // Page visibility change (main tab switching detection)
        document.addEventListener('visibilitychange', () => {
            if (this.isActive && document.hidden) {
                this.recordViolation('tab_switch', 'Student switched to another tab or window');
            }
        });
        
        // Window blur (lost focus)
        window.addEventListener('blur', () => {
            if (this.isActive) {
                this.recordViolation('window_blur', 'Browser window lost focus');
            }
        });
        
        // Window focus (returned to exam)
        window.addEventListener('focus', () => {
            if (this.isActive && this.violations.length > 0) {
                this.showReturnWarning();
            }
        });
        
        // Prevent common shortcuts that might be used to switch tabs
        document.addEventListener('keydown', (e) => {
            if (!this.isActive) return;
            
            // Prevent Ctrl+Tab, Ctrl+Shift+Tab, Alt+Tab, Ctrl+T, Ctrl+N, etc.
            if ((e.ctrlKey || e.metaKey) && (
                e.key === 'Tab' || 
                e.key === 't' || 
                e.key === 'T' ||
                e.key === 'n' || 
                e.key === 'N' ||
                e.key === 'w' || 
                e.key === 'W' ||
                e.key === 'r' ||
                e.key === 'R'
            )) {
                e.preventDefault();
                this.showKeyboardWarning();
                return false;
            }
            
            // Prevent Alt+Tab
            if (e.altKey && e.key === 'Tab') {
                e.preventDefault();
                this.showKeyboardWarning();
                return false;
            }
            
            // Prevent F11 (fullscreen toggle)
            if (e.key === 'F11') {
                e.preventDefault();
                this.showKeyboardWarning();
                return false;
            }
        });
        
        // Prevent right-click context menu
        document.addEventListener('contextmenu', (e) => {
            if (this.isActive) {
                e.preventDefault();
                this.showMessage('Right-click disabled during exam', 'warning');
                return false;
            }
        });
        
        // Prevent F12 (developer tools)
        document.addEventListener('keydown', (e) => {
            if (this.isActive && e.key === 'F12') {
                e.preventDefault();
                this.recordViolation('other', 'Attempted to open developer tools');
                return false;
            }
        });
    }
    
    recordViolation(type, reason) {
        const now = Date.now();
        
        // Prevent spam violations
        if (now - this.lastViolationTime < this.violationCooldown) {
            return;
        }
        
        this.lastViolationTime = now;
        this.warningCount++;
        
        const violation = {
            id: this.violations.length + 1,
            type: type,
            reason: reason,
            timestamp: new Date().toISOString(),
            warningNumber: this.warningCount,
            deduction: this.config.gradeDeduction
        };
        
        this.violations.push(violation);
        
        console.warn('TAB RESTRICTION VIOLATION:', violation);
        
        // Update form with violation data
        this.updateExamForm();
        
        // Show warning or terminate exam
        if (this.warningCount >= this.maxWarnings && this.config.enableForceSubmission) {
            this.terminateExam();
        } else {
            this.showViolationWarning(violation);
        }
        
        // Trigger callback
        this.onViolation(type, reason, violation);
    }
    
    showViolationWarning(violation) {
        const remainingWarnings = this.maxWarnings - this.warningCount;
        
        this.showWarningOverlay(
            `⚠️ VIOLATION DETECTED: ${violation.reason}`,
            `Warning ${violation.warningNumber} of ${this.maxWarnings}. ${remainingWarnings} warnings remaining before exam termination.`,
            'error'
        );
        
        // Show grade deduction notification
        this.showFloatingNotification(
            `Grade Deduction: -${violation.deduction}%`,
            'violation-notification'
        );
    }
    
    showReturnWarning() {
        this.showMessage(
            `You have ${this.violations.length} tab switching violation(s). Continued violations may result in exam termination.`,
            'warning'
        );
    }
    
    showKeyboardWarning() {
        this.showMessage('Keyboard shortcut disabled during exam', 'warning');
    }
    
    terminateExam() {
        this.stop();
        
        this.showWarningOverlay(
            '🚫 EXAM TERMINATED',
            `Maximum violations reached (${this.maxWarnings}). Your exam will be automatically submitted.`,
            'terminal',
            false // Don't auto-hide
        );
        
        // Add termination flag to form
        const examForm = document.getElementById('examForm');
        if (examForm) {
            const terminatedInput = document.createElement('input');
            terminatedInput.type = 'hidden';
            terminatedInput.name = 'force_terminated';
            terminatedInput.value = 'true';
            examForm.appendChild(terminatedInput);
        }
        
        // Auto-submit after 3 seconds
        setTimeout(() => {
            if (examForm) {
                examForm.submit();
            }
        }, 3000);
        
        this.onExamTerminate('tab_switch', 'Maximum tab switching violations exceeded', this.violations);
    }
    
    createWarningOverlay() {
        this.warningOverlay = document.createElement('div');
        this.warningOverlay.id = 'tab-restriction-overlay';
        this.warningOverlay.style.cssText = `
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0, 0, 0, 0.9);
            color: white;
            display: none;
            justify-content: center;
            align-items: center;
            z-index: 99999;
            flex-direction: column;
            text-align: center;
            font-family: Arial, sans-serif;
        `;
        
        document.body.appendChild(this.warningOverlay);
    }
    
    showWarningOverlay(title, message, type = 'warning', autoHide = true) {
        const colors = {
            warning: '#f59e0b',
            error: '#ef4444',
            terminal: '#dc2626',
            info: '#3b82f6'
        };
        
        this.warningOverlay.innerHTML = `
            <div style="
                background: white;
                color: #1f2937;
                padding: 2rem;
                border-radius: 12px;
                max-width: 500px;
                border-left: 6px solid ${colors[type]};
                box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.3);
            ">
                <div style="
                    font-size: 1.5rem;
                    font-weight: bold;
                    margin-bottom: 1rem;
                    color: ${colors[type]};
                ">${title}</div>
                <div style="
                    font-size: 1rem;
                    line-height: 1.5;
                    color: #374151;
                ">${message}</div>
                ${autoHide ? `
                <div style="
                    margin-top: 1.5rem;
                    font-size: 0.875rem;
                    color: #6b7280;
                ">This message will close automatically...</div>
                ` : ''}
            </div>
        `;
        
        this.warningOverlay.style.display = 'flex';
        
        if (autoHide) {
            setTimeout(() => {
                this.warningOverlay.style.display = 'none';
            }, this.config.warningDuration);
        }
    }
    
    showFloatingNotification(message, className = '') {
        const notification = document.createElement('div');
        notification.className = `tab-restriction-notification ${className}`;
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
    
    showMessage(message, type = 'info') {
        // Show in proctoring status area if available
        const statusElement = document.getElementById('proctoring-message');
        if (statusElement) {
            statusElement.textContent = message;
            statusElement.className = `proctoring-status ${type}`;
            
            // Reset after 3 seconds
            setTimeout(() => {
                statusElement.textContent = 'System Active';
                statusElement.className = 'proctoring-status';
            }, 3000);
        }
    }
    
    showSystemMessage(message, type = 'info') {
        this.showFloatingNotification(message, `system-${type}`);
    }
    
    updateExamForm() {
        const examForm = document.getElementById('examForm');
        if (!examForm) return;
        
        let violationsInput = examForm.querySelector('input[name="tab_violations"]');
        
        if (!violationsInput) {
            violationsInput = document.createElement('input');
            violationsInput.type = 'hidden';
            violationsInput.name = 'tab_violations';
            examForm.appendChild(violationsInput);
        }
        
        violationsInput.value = JSON.stringify({
            violations: this.violations,
            total_deduction: this.violations.reduce((sum, v) => sum + v.deduction, 0),
            violation_count: this.violations.length,
            warning_count: this.warningCount
        });
    }
    
    getStatus() {
        return {
            isActive: this.isActive,
            violationCount: this.violations.length,
            warningCount: this.warningCount,
            maxWarnings: this.maxWarnings,
            remainingWarnings: this.maxWarnings - this.warningCount,
            totalDeduction: this.violations.reduce((sum, v) => sum + v.deduction, 0)
        };
    }
    
    // Default handlers
    defaultViolationHandler(type, reason, violation) {
        console.warn(`Tab restriction violation: ${type} - ${reason}`);
    }
    
    defaultWarningHandler(violation) {
        console.warn(`Tab restriction warning: ${violation.warningNumber}/${this.maxWarnings}`);
    }
    
    defaultTerminateHandler(violationType, reason, violations) {
        console.error(`Exam terminated: ${violationType} - ${reason}`);
    }
}

// CSS animations
const style = document.createElement('style');
style.textContent = `
    @keyframes slideInRight {
        from {
            transform: translateX(100%);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
    
    .tab-restriction-notification {
        animation: slideInRight 0.3s ease-out;
    }
    
    .violation-notification {
        background: #fee2e2 !important;
        border-color: #fecaca !important;
        color: #991b1b !important;
    }
    
    .system-info {
        background: #dbeafe !important;
        border-color: #bfdbfe !important;
        color: #1e40af !important;
    }
    
    .system-warning {
        background: #fef3c7 !important;
        border-color: #fde68a !important;
        color: #92400e !important;
    }
`;

document.head.appendChild(style);

// Export for global use
window.TabRestrictionProctoring = TabRestrictionProctoring;