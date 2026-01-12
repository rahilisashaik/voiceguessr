# Complete Pipeline Execution Steps

Follow these steps to run the entire voice cloning pipeline from start to finish.

## Prerequisites

- Python 3.11+ installed
- Docker installed (for PostgreSQL)
- Your `.env` file configured with:
  - `CARTESIA_API_KEY` (required)
  - `MOZILLA_API_KEY` and `MOZILLA_CLIENT_ID` (optional)
  - `DATABASE_URL` (required)

---

## Step 1: Install Dependencies

```bash
# Install Python packages
pip install -r requirements.txt
```

---

## Step 2: Set Up Database

```bash
# Start PostgreSQL using Docker
docker-compose up -d db

# Wait a few seconds for the database to start, then run migrations
alembic upgrade head
```

**Verify database is running:**
```bash
docker ps | grep db
```

---

## Step 3: Download Common Voice Datasets

Common Voice datasets need to be downloaded manually from the website.

### 3a. Download Datasets

1. Visit: **https://commonvoice.mozilla.org/en/datasets**
2. For each locale you want (e.g., English, Spanish, French):
   - Click on the locale name
   - Download the latest dataset (`.tar.gz` file)
   - Extract the tar.gz file

### 3b. Organize Datasets

Place extracted datasets in the `./datasets/` directory with this structure:

```
./datasets/
├── en/
│   ├── clips/          # Audio files (.mp3)
│   └── en.tsv          # Metadata file
├── es/
│   ├── clips/
│   └── es.tsv
└── fr/
    ├── clips/
    └── fr.tsv
```

**Note:** After extracting, you typically get a folder like `cv-corpus-17.0-en/`. 
You need to move the inner `en/` folder to `./datasets/en/`.

Example:
```bash
# After extracting
tar -xzf cv-corpus-17.0-en.tar.gz

# Move to correct location
mv cv-corpus-17.0-en/en ./datasets/en
```

### 3c. Verify Datasets

```bash
# Check if datasets are in the correct location
python scripts/download_common_voice.py \
  --locales en es fr \
  --output-dir ./datasets
```

You should see: `✓ Found X dataset(s)`

---

## Step 4: Process Datasets (Extract Best Clips)

This step extracts the best 6-12 second clips per speaker and filters by quality.

```bash
python scripts/process_common_voice.py \
  --dataset-path ./datasets \
  --output-dir ./storage/ref_clips \
  --locales en es fr \
  --max-speakers 50
```

**What this does:**
- Processes audio files from Common Voice
- Selects best 6-12 second clips per speaker
- Filters by quality (SNR, duration, loudness normalization)
- Generates `voices_metadata.json` in `./storage/ref_clips/`

**Note:** This may take a while depending on dataset size. You can reduce `--max-speakers` for faster processing.

---

## Step 5: Import Voices into Database

```bash
python scripts/import_voices.py \
  --metadata-path ./storage/ref_clips/voices_metadata.json
```

**Verify import:**
```bash
# Connect to database (using docker exec)
docker exec -it voiceguessr-db-1 psql -U postgres -d voiceguessr -c "SELECT COUNT(*) FROM voices;"
```

---

## Step 6: Start the API Server

```bash
uvicorn app.main:app --reload
```

The API will be available at: **http://localhost:8000**

**Verify it's running:**
- Open browser: http://localhost:8000/docs (Swagger UI)
- Or check health: http://localhost:8000/health

---

## Step 7: Use the Pipeline

### 7a. Get Available Languages

```bash
curl http://localhost:8000/languages
```

### 7b. Get Available Voices

```bash
# Get all English voices
curl "http://localhost:8000/voices?language=en"

# Get Spanish voices from Mexico
curl "http://localhost:8000/voices?language=es&region=mx"
```

### 7c. Clone a Voice in Cartesia

First, get a `voice_key` from step 7b, then:

```bash
curl -X POST http://localhost:8000/clone \
  -H "Content-Type: application/json" \
  -d '{
    "voice_key": "YOUR-VOICE-KEY-UUID-HERE"
  }'
```

**Response will include:** `cartesia_voice_id`

**Note:** Cloning happens lazily - the first time you clone a voice, it sends the audio to Cartesia. Subsequent requests return the cached `cartesia_voice_id`.

### 7d. Synthesize Speech

Use the `cartesia_voice_id` from step 7c:

```bash
curl -X POST http://localhost:8000/synthesize \
  -H "Content-Type: application/json" \
  -d '{
    "cartesia_voice_id": "YOUR-CARTESIA-VOICE-ID-HERE",
    "text": "Hello, this is a test of the voice cloning pipeline!",
    "output_language": "en"
  }' \
  --output synthesized.wav
```

Play the audio:
```bash
# On macOS
afplay synthesized.wav

# On Linux
aplay synthesized.wav  # or use your preferred audio player
```

### 7e. Multilingual TTS

Generate speech in a different language using the same cloned voice:

```bash
curl -X POST http://localhost:8000/synthesize \
  -H "Content-Type: application/json" \
  -d '{
    "cartesia_voice_id": "YOUR-CARTESIA-VOICE-ID-HERE",
    "text": "Hola, esta es una prueba de síntesis multilingüe.",
    "output_language": "es"
  }' \
  --output synthesized_es.wav
```

---

## Quick Reference: Complete Workflow

```bash
# 1. Setup
pip install -r requirements.txt
docker-compose up -d db
alembic upgrade head

# 2. Download datasets manually from commonvoice.mozilla.org
#    Extract and organize in ./datasets/{locale}/

# 3. Process datasets
python scripts/process_common_voice.py \
  --dataset-path ./datasets \
  --output-dir ./storage/ref_clips \
  --locales en es fr \
  --max-speakers 50

# 4. Import to database
python scripts/import_voices.py \
  --metadata-path ./storage/ref_clips/voices_metadata.json

# 5. Start API
uvicorn app.main:app --reload

# 6. Use API (in another terminal or via browser)
#    Visit: http://localhost:8000/docs
```

---

## Troubleshooting

### Database Connection Issues

```bash
# Check if database is running
docker ps | grep db

# Check database logs
docker-compose logs db

# Restart database
docker-compose restart db
```

### Processing Script Errors

- **Missing audio libraries**: `pip install librosa soundfile numpy`
- **Memory errors**: Reduce `--max-speakers` or process one locale at a time
- **File not found**: Verify dataset structure matches expected format

### API Errors

- **Cartesia API errors**: Verify `CARTESIA_API_KEY` in `.env` is correct
- **Voice not found**: Ensure voices were imported to database (step 5)
- **Clone fails**: Check that reference audio files exist in `./storage/ref_clips/`

### Verify Everything is Set Up

```bash
# Check database has voices
docker exec -it voiceguessr-db-1 psql -U postgres -d voiceguessr -c "SELECT locale, COUNT(*) FROM voices GROUP BY locale;"

# Check processed clips exist
ls -lh ./storage/ref_clips/*.wav | head -5

# Check API health
curl http://localhost:8000/health
```

---

## Next Steps

- Test with a small dataset first (e.g., 10 speakers)
- Adjust quality thresholds in `process_common_voice.py` if needed
- Pre-generate voice previews for faster user experience
- Set up production deployment (consider environment variables, security, etc.)

