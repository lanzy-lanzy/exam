@echo off
echo Downloading face-api.js models for camera proctoring...

if not exist \"static\\js\\models\" mkdir \"static\\js\\models\"

echo Downloading tiny_face_detector models...
curl -o \"static\\js\\models\\tiny_face_detector_model-weights_manifest.json\" \"https://raw.githubusercontent.com/justadudewhohacks/face-api.js/master/weights/tiny_face_detector_model-weights_manifest.json\"
curl -o \"static\\js\\models\\tiny_face_detector_model-shard1\" \"https://raw.githubusercontent.com/justadudewhohacks/face-api.js/master/weights/tiny_face_detector_model-shard1\"

echo Downloading face_landmark_68 models...
curl -o \"static\\js\\models\\face_landmark_68_model-weights_manifest.json\" \"https://raw.githubusercontent.com/justadudewhohacks/face-api.js/master/weights/face_landmark_68_model-weights_manifest.json\"
curl -o \"static\\js\\models\\face_landmark_68_model-shard1\" \"https://raw.githubusercontent.com/justadudewhohacks/face-api.js/master/weights/face_landmark_68_model-shard1\"

echo Downloading face_recognition models...
curl -o \"static\\js\\models\\face_recognition_model-weights_manifest.json\" \"https://raw.githubusercontent.com/justadudewhohacks/face-api.js/master/weights/face_recognition_model-weights_manifest.json\"
curl -o \"static\\js\\models\\face_recognition_model-shard1\" \"https://raw.githubusercontent.com/justadudewhohacks/face-api.js/master/weights/face_recognition_model-shard1\"
curl -o \"static\\js\\models\\face_recognition_model-shard2\" \"https://raw.githubusercontent.com/justadudewhohacks/face-api.js/master/weights/face_recognition_model-shard2\"

echo Download complete! Camera proctoring models are ready.
pause