#!/usr/bin/env python3
\"\"\"
Download face-api.js models for camera proctoring functionality.
This script downloads the required models for face detection.
\"\"\"

import os
import requests
import sys
from pathlib import Path

def download_file(url, filepath):
    \"\"\"Download a file from URL to filepath\"\"\"
    try:
        response = requests.get(url, stream=True)
        response.raise_for_status()
        
        with open(filepath, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        
        print(f\"Downloaded: {filepath}\")
        return True
    except Exception as e:
        print(f\"Failed to download {url}: {e}\")
        return False

def main():
    \"\"\"Download face-api.js models\"\"\"
    # Base URL for face-api.js models
    base_url = \"https://raw.githubusercontent.com/justadudewhohacks/face-api.js/master/weights\"
    
    # Create models directory
    models_dir = Path(\"static/js/models\")
    models_dir.mkdir(parents=True, exist_ok=True)
    
    # List of required model files
    models = [
        \"tiny_face_detector_model-weights_manifest.json\",
        \"tiny_face_detector_model-shard1\",
        \"face_landmark_68_model-weights_manifest.json\", 
        \"face_landmark_68_model-shard1\",
        \"face_recognition_model-weights_manifest.json\",
        \"face_recognition_model-shard1\",
        \"face_recognition_model-shard2\"
    ]
    
    print(\"Downloading face-api.js models...\")
    
    success_count = 0
    for model in models:
        url = f\"{base_url}/{model}\"
        filepath = models_dir / model
        
        if download_file(url, filepath):
            success_count += 1
    
    print(f\"\\nDownload complete: {success_count}/{len(models)} files downloaded successfully.\")
    
    if success_count == len(models):
        print(\"All models downloaded successfully! Camera proctoring is ready to use.\")
    else:
        print(\"Some models failed to download. Camera proctoring may not work properly.\")
        print(\"You can try running this script again or download manually from:\")
        print(\"https://github.com/justadudewhohacks/face-api.js/tree/master/weights\")

if __name__ == \"__main__\":
    try:
        import requests
    except ImportError:
        print(\"Error: requests library not found.\")
        print(\"Please install it with: pip install requests\")
        sys.exit(1)
    
    main()