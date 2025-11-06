import cv2
import numpy as np
import base64
from io import BytesIO
from PIL import Image
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
import logging

logger = logging.getLogger(__name__)

class PersonDetector:
    def __init__(self):
        # Load OpenCV's pre-trained face cascade classifier
        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        self.body_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_fullbody.xml')
        
        # Initialize background subtractor for motion detection
        self.bg_subtractor = cv2.createBackgroundSubtractorMOG2(detectShadows=True)
        
        # Detection parameters
        self.min_face_size = (30, 30)
        self.min_body_size = (50, 50)
        self.motion_threshold = 1000  # Minimum area for motion detection
        
    def detect_faces(self, frame):
        """Detect faces in the frame"""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=self.min_face_size,
            flags=cv2.CASCADE_SCALE_IMAGE
        )
        return faces
    
    def detect_motion(self, frame):
        """Detect motion in the frame"""
        fg_mask = self.bg_subtractor.apply(frame)
        
        # Remove noise
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel)
        
        # Find contours
        contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        motion_detected = False
        for contour in contours:
            if cv2.contourArea(contour) > self.motion_threshold:
                motion_detected = True
                break
                
        return motion_detected, fg_mask
    
    def detect_persons(self, frame):
        """Main detection function that combines face and motion detection"""
        try:
            # Detect faces
            faces = self.detect_faces(frame)
            
            # Detect motion
            motion_detected, _ = self.detect_motion(frame)
            
            # Process face coordinates for drawing frames
            face_boxes = []
            for (x, y, w, h) in faces:
                face_boxes.append({
                    'x': int(x),
                    'y': int(y), 
                    'width': int(w),
                    'height': int(h),
                    'confidence': 0.9,  # Face detection confidence
                    'type': 'face'
                })
            
            # Detection results
            result = {
                'persons_detected': len(faces),
                'faces_detected': len(faces),
                'motion_detected': motion_detected,
                'face_locations': faces.tolist() if len(faces) > 0 else [],
                'detection_boxes': face_boxes,  # New: boxes for frame drawing
                'has_person': len(faces) > 0 or motion_detected,
                'multiple_persons': len(faces) > 1,
                'frame_width': frame.shape[1],  # For scaling coordinates
                'frame_height': frame.shape[0]
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Error in person detection: {str(e)}")
            return {
                'persons_detected': 0,
                'faces_detected': 0,
                'motion_detected': False,
                'face_locations': [],
                'detection_boxes': [],
                'has_person': False,
                'multiple_persons': False,
                'frame_width': 0,
                'frame_height': 0,
                'error': str(e)
            }

# Global detector instance
detector = PersonDetector()

def base64_to_cv2(base64_string):
    """Convert base64 image string to OpenCV format"""
    try:
        # Remove data URL prefix if present
        if ',' in base64_string:
            base64_string = base64_string.split(',')[1]
        
        # Decode base64
        img_data = base64.b64decode(base64_string)
        
        # Convert to PIL Image
        pil_image = Image.open(BytesIO(img_data))
        
        # Convert to OpenCV format
        cv_image = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
        
        return cv_image
        
    except Exception as e:
        logger.error(f"Error converting base64 to cv2: {str(e)}")
        return None

@csrf_exempt
@require_http_methods(["POST"])
def detect_person_api(request):
    """API endpoint for person detection"""
    try:
        data = json.loads(request.body)
        image_data = data.get('image')
        
        if not image_data:
            return JsonResponse({
                'success': False,
                'error': 'No image data provided'
            })
        
        # Convert base64 to OpenCV image
        frame = base64_to_cv2(image_data)
        
        if frame is None:
            return JsonResponse({
                'success': False,
                'error': 'Failed to process image data'
            })
        
        # Detect persons
        result = detector.detect_persons(frame)
        
        return JsonResponse({
            'success': True,
            'detection': result
        })
        
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON data'
        })
    except Exception as e:
        logger.error(f"Error in detect_person_api: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        })