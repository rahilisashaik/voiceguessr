# VoiceGuessr

A voice cloning and multilingual TTS pipeline using Cartesia and Common Voice.

## Overview

This application provides:
- Voice selection from Common Voice dataset
- Voice cloning via Cartesia API
- Multilingual text-to-speech synthesis

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Copy `env.example` to `.env` and configure:
```bash
cp env.example .env
# Edit .env and add your:
# - CARTESIA_API_KEY (required for voice cloning/TTS)
# - MOZILLA_API_KEY and MOZILLA_CLIENT_ID (optional, for Common Voice API access)
```

3. Set up the database:
```bash
# Start PostgreSQL (Docker)
docker-compose up -d db

# Run migrations
alembic upgrade head
```

4. Run the application:
```bash
uvicorn app.main:app --reload
```

## API Endpoints

- `GET /languages` - List supported languages and regions
- `GET /voices?language={lang}&region={region}` - List available voices
- `POST /clone` - Clone a voice in Cartesia
- `POST /synthesize` - Generate speech using a cloned voice

## Common Voice Dataset Processing

### Step-by-Step: Download and Process Common Voice Datasets

1. **Download Common Voice datasets** (using Mozilla API credentials):
```bash
# Download datasets for specific locales
python scripts/download_common_voice.py --locales en es fr --output-dir ./datasets

# If download fails, manually download from:
# https://commonvoice.mozilla.org/en/datasets
# Then extract to ./datasets/{locale}/
```

2. **Process datasets** (extract best clips, filter by quality):
```bash
python scripts/process_common_voice.py \
  --dataset-path ./datasets \
  --output-dir ./storage/ref_clips \
  --locales en es fr \
  --max-speakers 50
```

3. **Import processed voices into database**:
```bash
python scripts/import_voices.py --metadata-path ./storage/ref_clips/voices_metadata.json
```

4. **Start the API server**:
```bash
uvicorn app.main:app --reload
```

### Workflow Summary

```
Download CV Dataset → Process Clips → Import to DB → Clone in Cartesia → Synthesize TTS
```

## Stack

- **Backend**: FastAPI (Python)
- **Database**: PostgreSQL
- **Voice API**: Cartesia
- **Voice Source**: Common Voice (CC0 dataset)

