"""
Common Voice Dataset Processing Script

This script processes Common Voice datasets to:
1. Extract the best 6-12 second reference clips per speaker
2. Filter by quality (SNR, VAD, loudness normalization)
3. Prepare clips for voice cloning

Usage:
    python scripts/process_common_voice.py --dataset-path /path/to/common-voice --output-dir ./storage/ref_clips --locales en es fr
"""

import argparse
import os
import csv
import json
import uuid
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from collections import defaultdict
import subprocess
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import librosa
    import soundfile as sf
    import numpy as np
except ImportError:
    print("ERROR: Required audio processing libraries not installed.")
    print("Please install: pip install librosa soundfile numpy")
    sys.exit(1)


# Configuration
MIN_CLIP_DURATION = 6.0  # seconds
MAX_CLIP_DURATION = 12.0  # seconds
TARGET_SAMPLE_RATE = 16000  # Hz
MIN_SNR = 10.0  # dB (Signal-to-Noise Ratio threshold)
TARGET_LOUDNESS = -23.0  # LUFS (Loudness Units relative to Full Scale)


def check_audio_quality(audio_path: str) -> Tuple[bool, float, Optional[float]]:
    """
    Check audio quality metrics.
    Returns: (is_valid, duration, snr_estimate)
    """
    try:
        # Load audio
        audio, sr = librosa.load(audio_path, sr=TARGET_SAMPLE_RATE, mono=True)
        duration = len(audio) / sr
        
        # Check duration
        if duration < MIN_CLIP_DURATION or duration > MAX_CLIP_DURATION:
            return False, duration, None
        
        # Simple SNR estimation (variance-based heuristic)
        # This is a simplified approach - in production, use proper SNR calculation
        signal_power = np.var(audio)
        noise_floor = np.percentile(np.abs(audio), 10) ** 2
        if noise_floor > 0:
            snr_db = 10 * np.log10(signal_power / noise_floor)
        else:
            snr_db = float('inf')
        
        is_valid = snr_db >= MIN_SNR
        
        return is_valid, duration, snr_db
    
    except Exception as e:
        print(f"Error processing {audio_path}: {e}")
        return False, 0.0, None


def normalize_loudness(audio: np.ndarray, target_lufs: float = TARGET_LOUDNESS) -> np.ndarray:
    """
    Normalize audio loudness using RMS-based approach.
    Simplified version - for production, use proper LUFS calculation.
    """
    # Calculate RMS
    rms = np.sqrt(np.mean(audio ** 2))
    if rms == 0:
        return audio
    
    # Target RMS (approximation)
    target_rms = 10 ** (target_lufs / 20) * 0.1
    
    # Normalize
    normalized = audio * (target_rms / rms)
    
    # Prevent clipping
    max_val = np.max(np.abs(normalized))
    if max_val > 0.95:
        normalized = normalized * (0.95 / max_val)
    
    return normalized


def extract_best_clip(
    audio_path: str,
    output_path: str,
    duration_target: float = 10.0
) -> bool:
    """
    Extract and process the best clip from an audio file.
    For Common Voice, clips are usually pre-segmented, so we mainly normalize.
    """
    try:
        # Load audio
        audio, sr = librosa.load(audio_path, sr=TARGET_SAMPLE_RATE, mono=True)
        duration = len(audio) / sr
        
        # If audio is within target duration, use it as-is (maybe trim silence)
        if duration <= MAX_CLIP_DURATION:
            # Trim silence
            audio_trimmed, _ = librosa.effects.trim(audio, top_db=20)
            if len(audio_trimmed) / sr >= MIN_CLIP_DURATION:
                audio = audio_trimmed
        else:
            # Take first MAX_CLIP_DURATION seconds
            max_samples = int(MAX_CLIP_DURATION * sr)
            audio = audio[:max_samples]
        
        # Normalize loudness
        audio = normalize_loudness(audio)
        
        # Ensure we have minimum duration
        if len(audio) / sr < MIN_CLIP_DURATION:
            return False
        
        # Save processed audio
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        sf.write(output_path, audio, TARGET_SAMPLE_RATE, format='WAV')
        
        return True
    
    except Exception as e:
        print(f"Error extracting clip from {audio_path}: {e}")
        return False


def parse_common_voice_metadata(tsv_path: str) -> List[Dict]:
    """Parse Common Voice metadata TSV file."""
    voices = []
    with open(tsv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f, delimiter='\t')
        for row in reader:
            voices.append(row)
    return voices


def get_locale_to_region_mapping() -> Dict[str, List[str]]:
    """Map locale codes to region codes."""
    return {
        'en': ['us', 'uk', 'au', 'ca'],
        'es': ['mx', 'es', 'ar', 'co'],
        'fr': ['fr', 'ca'],
        'hi': ['in'],
        'de': ['de', 'at'],
        'it': ['it'],
        'pt': ['br', 'pt'],
        'ja': ['jp'],
        'zh': ['cn', 'tw'],
        'ko': ['kr'],
    }


def process_common_voice_dataset(
    dataset_path: str,
    output_dir: str,
    locales: List[str],
    max_speakers_per_locale: int = 50
):
    """
    Process Common Voice dataset and prepare reference clips.
    
    Args:
        dataset_path: Path to Common Voice dataset directory
        output_dir: Output directory for processed clips
        locales: List of locale codes to process
        max_speakers_per_locale: Maximum number of speakers per locale
    """
    locale_to_region = get_locale_to_region_mapping()
    processed_voices = []
    
    for locale in locales:
        print(f"\nProcessing locale: {locale}")
        
        # Common Voice structure: {locale}/clips/ and {locale}/{locale}.tsv
        locale_dir = os.path.join(dataset_path, locale)
        clips_dir = os.path.join(locale_dir, 'clips')
        tsv_path = os.path.join(locale_dir, f'{locale}.tsv')
        
        if not os.path.exists(clips_dir) or not os.path.exists(tsv_path):
            print(f"  WARNING: Missing clips or TSV for {locale}, skipping")
            continue
        
        # Parse metadata
        print(f"  Reading metadata from {tsv_path}")
        metadata = parse_common_voice_metadata(tsv_path)
        print(f"  Found {len(metadata)} clips in metadata")
        
        # Group by client_id (speaker)
        speakers = defaultdict(list)
        for row in metadata:
            client_id = row.get('client_id') or row.get('clientId', '')
            if client_id:
                speakers[client_id].append(row)
        
        print(f"  Found {len(speakers)} unique speakers")
        
        # Process each speaker
        processed_count = 0
        regions = locale_to_region.get(locale, [locale])
        
        for client_id, clips in list(speakers.items())[:max_speakers_per_locale]:
            if processed_count >= max_speakers_per_locale:
                break
            
            # Find best clip for this speaker
            best_clip = None
            best_score = -1
            
            for clip_meta in clips:
                clip_filename = clip_meta.get('path') or clip_meta.get('audioFilename', '')
                if not clip_filename:
                    continue
                
                clip_path = os.path.join(clips_dir, clip_filename)
                if not os.path.exists(clip_path):
                    continue
                
                # Check quality
                is_valid, duration, snr = check_audio_quality(clip_path)
                if is_valid and snr:
                    # Score: prefer clips close to 10 seconds with good SNR
                    duration_score = 1.0 - abs(duration - 10.0) / 5.0
                    snr_score = min(snr / 30.0, 1.0)
                    score = duration_score * 0.5 + snr_score * 0.5
                    
                    if score > best_score:
                        best_score = score
                        best_clip = (clip_path, clip_meta, duration, snr)
            
            if best_clip:
                clip_path, clip_meta, duration, snr = best_clip
                
                # Generate output filename
                voice_key = str(uuid.uuid4())
                output_filename = f"{voice_key}.wav"
                output_path = os.path.join(output_dir, output_filename)
                
                # Extract and process clip
                if extract_best_clip(clip_path, output_path):
                    # Store voice info
                    region = regions[0] if len(regions) == 1 else regions[processed_count % len(regions)]
                    
                    processed_voices.append({
                        'voice_key': voice_key,
                        'locale': locale,
                        'region': region,
                        'client_id': client_id,
                        'ref_clip_path': output_filename,  # Relative path
                        'quality_score': float(best_score),
                        'original_path': clip_path,
                        'duration': duration,
                        'snr': snr,
                    })
                    
                    processed_count += 1
                    if processed_count % 10 == 0:
                        print(f"  Processed {processed_count} speakers...")
        
        print(f"  Processed {processed_count} speakers for {locale}")
    
    # Save metadata JSON
    metadata_path = os.path.join(output_dir, 'voices_metadata.json')
    with open(metadata_path, 'w') as f:
        json.dump(processed_voices, f, indent=2)
    
    print(f"\n✓ Processed {len(processed_voices)} voices total")
    print(f"✓ Metadata saved to {metadata_path}")
    
    return processed_voices


def main():
    parser = argparse.ArgumentParser(
        description='Process Common Voice dataset for voice cloning'
    )
    parser.add_argument(
        '--dataset-path',
        required=True,
        help='Path to Common Voice dataset directory'
    )
    parser.add_argument(
        '--output-dir',
        default='./storage/ref_clips',
        help='Output directory for processed clips (default: ./storage/ref_clips)'
    )
    parser.add_argument(
        '--locales',
        nargs='+',
        default=['en', 'es', 'fr'],
        help='Locale codes to process (default: en es fr)'
    )
    parser.add_argument(
        '--max-speakers',
        type=int,
        default=50,
        help='Maximum speakers per locale (default: 50)'
    )
    
    args = parser.parse_args()
    
    if not os.path.exists(args.dataset_path):
        print(f"ERROR: Dataset path does not exist: {args.dataset_path}")
        sys.exit(1)
    
    os.makedirs(args.output_dir, exist_ok=True)
    
    print("Common Voice Dataset Processing")
    print("=" * 50)
    print(f"Dataset path: {args.dataset_path}")
    print(f"Output directory: {args.output_dir}")
    print(f"Locales: {', '.join(args.locales)}")
    print(f"Max speakers per locale: {args.max_speakers}")
    print("=" * 50)
    
    processed_voices = process_common_voice_dataset(
        dataset_path=args.dataset_path,
        output_dir=args.output_dir,
        locales=args.locales,
        max_speakers_per_locale=args.max_speakers
    )
    
    print(f"\n✓ Done! Processed {len(processed_voices)} voices.")
    print(f"\nNext step: Import voices_metadata.json into database using:")
    print("  python scripts/import_voices.py --metadata-path storage/ref_clips/voices_metadata.json")


if __name__ == '__main__':
    main()

