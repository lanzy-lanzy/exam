# PowerShell script to download face-api.js models
Write-Host \"Downloading face-api.js models for camera proctoring...\" -ForegroundColor Green

# Create models directory if it doesn't exist
$modelsDir = \"static\\js\\models\"
if (!(Test-Path $modelsDir)) {
    New-Item -ItemType Directory -Path $modelsDir -Force
}

# Base URL for face-api.js models
$baseUrl = \"https://raw.githubusercontent.com/justadudewhohacks/face-api.js/master/weights\"

# List of required model files
$models = @(
    \"tiny_face_detector_model-weights_manifest.json\",
    \"tiny_face_detector_model-shard1\",
    \"face_landmark_68_model-weights_manifest.json\",
    \"face_landmark_68_model-shard1\",
    \"face_recognition_model-weights_manifest.json\",
    \"face_recognition_model-shard1\",
    \"face_recognition_model-shard2\"
)

$successCount = 0

foreach ($model in $models) {
    $url = \"$baseUrl/$model\"
    $filepath = Join-Path $modelsDir $model
    
    try {
        Write-Host \"Downloading $model...\" -ForegroundColor Yellow
        Invoke-WebRequest -Uri $url -OutFile $filepath -ErrorAction Stop
        Write-Host \"Downloaded: $filepath\" -ForegroundColor Green
        $successCount++
    }
    catch {
        Write-Host \"Failed to download $model : $($_.Exception.Message)\" -ForegroundColor Red
    }
}

Write-Host \"\\nDownload complete: $successCount/$($models.Count) files downloaded successfully.\" -ForegroundColor Cyan

if ($successCount -eq $models.Count) {
    Write-Host \"All models downloaded successfully! Camera proctoring is ready to use.\" -ForegroundColor Green
} else {
    Write-Host \"Some models failed to download. Camera proctoring may not work properly.\" -ForegroundColor Yellow
    Write-Host \"You can try running this script again or download manually from:\" -ForegroundColor Yellow
    Write-Host \"https://github.com/justadudewhohacks/face-api.js/tree/master/weights\" -ForegroundColor Yellow
}

Read-Host \"Press Enter to continue\"