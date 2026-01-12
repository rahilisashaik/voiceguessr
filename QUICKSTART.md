# Quick Start Guide

## Complete Pipeline Setup

Follow these steps to get your voice cloning pipeline running:

### 1. Setup Environment

```bash
# Install dependencies
pip install -r requirements.txt

# Copy and configure environment variables
cp env.example .env
# Edit .env and add your:
# - CARTESIA_API_KEY (required)
# - MOZILLA_API_KEY and MOZILLA_CLIENT_ID (for dataset access)
```

### 2. Start Database

```bash
# Start PostgreSQL
docker-compose up -d db

# Wait a few seconds for DB to be ready, then run migrations
alembic upgrade head
```

### 3. Download Common Voice Datasets

```bash
# Download datasets using your Mozilla API credentials
python scripts/download_common_voice.py \
  --locales en es fr \
  --output-dir ./datasets \
  --version 13.0

# Note: Check https://commonvoice.mozilla.org/en/datasets for latest version number
# If API download fails, download manually and extract to ./datasets/{locale}/
```

### 4. Process Datasets

```bash
# Process downloaded datasets to extract best voice clips
python scripts/process_common_voice.py \
  --dataset-path ./datasets \
  --output-dir ./storage/ref_clips \
  --locales en es fr \
  --max-speakers 50

# This will:
# - Extract 6-12 second clips per speaker
# - Filter by quality (SNR, duration, loudness)
# - Generate voices_metadata.json
```

### 5. Import Voices to Database

```bash
# Import processed voices into PostgreSQL
python scripts/import_voices.py \
  --metadata-path ./storage/ref_clips/voices_metadata.json
```

### 6. Start API Server

```bash
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`

### 7. Test the Pipeline

#### Get available languages:
```bash
curl http://localhost:8000/languages
```

#### Get available voices:
```bash
curl "http://localhost:8000/voices?language=en&region=us"
```

#### Clone a voice in Cartesia:
```bash
curl -X POST http://localhost:8000/clone \
  -H "Content-Type: application/json" \
  -d '{"voice_key": "your-voice-key-uuid-here"}'
```

#### Synthesize speech:
```bash
curl -X POST http://localhost:8000/synthesize \
  -H "Content-Type: application/json" \
  -d '{
    "cartesia_voice_id": "your-cartesia-voice-id",
    "text": "Hello, this is a test",
    "output_language": "en"
  }' \
  --output synthesized.wav
```

## Directory Structure

```
voiceguessr/
├── datasets/              # Downloaded Common Voice datasets
│   ├── en/
│   ├── es/
│   └── fr/
├── storage/
│   ├── ref_clips/        # Processed voice clips (6-12s WAV files)
│   │   └── voices_metadata.json
│   └── audio/            # Generated TTS audio files
├── app/                  # FastAPI application
├── scripts/              # Processing scripts
└── alembic/              # Database migrations
```

## Troubleshooting

### Dataset Download Issues

- **API download fails**: Download manually from https://commonvoice.mozilla.org/en/datasets
- **Wrong version**: Check the latest version number on the Common Voice website
- **Missing credentials**: Ensure MOZILLA_API_KEY and MOZILLA_CLIENT_ID are set in .env

### Processing Issues

- **Missing audio libraries**: Run `pip install librosa soundfile numpy`
- **Low quality clips**: Adjust MIN_SNR and duration thresholds in process_common_voice.py
- **Memory errors**: Process locales one at a time or reduce --max-speakers

### Cartesia API Issues

- **Clone fails**: Verify CARTESIA_API_KEY is correct and Cartesia API is accessible
- **Synthesize fails**: Check that voice_id exists and is valid
- **API format errors**: Update app/services/cartesia.py with correct Cartesia API endpoints

## Next Steps

1. Test with a small dataset first (e.g., just English with 10 speakers)
2. Adjust quality thresholds based on your needs
3. Pre-generate voice previews for faster user experience
4. Set up production deployment (consider Docker, environment variables, etc.)

