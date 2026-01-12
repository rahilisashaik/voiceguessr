"""
Import processed voices from Common Voice into the database.

Usage:
    python scripts/import_voices.py --metadata-path ./storage/ref_clips/voices_metadata.json
"""

import argparse
import json
import sys
import os
from uuid import UUID

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.config import settings
from app.models import Voice


def import_voices(metadata_path: str):
    """Import voices from metadata JSON into database."""
    
    # Load metadata
    with open(metadata_path, 'r') as f:
        voices_data = json.load(f)
    
    # Create database session
    engine = create_engine(settings.database_url)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()
    
    try:
        imported_count = 0
        skipped_count = 0
        
        for voice_data in voices_data:
            voice_key = UUID(voice_data['voice_key'])
            
            # Check if voice already exists
            existing = db.query(Voice).filter(Voice.voice_key == voice_key).first()
            if existing:
                print(f"  Skipping {voice_key} (already exists)")
                skipped_count += 1
                continue
            
            # Create voice record
            voice = Voice(
                voice_key=voice_key,
                locale=voice_data['locale'],
                region=voice_data['region'],
                client_id=voice_data['client_id'],
                ref_clip_path=voice_data['ref_clip_path'],
                quality_score=voice_data.get('quality_score'),
            )
            
            db.add(voice)
            imported_count += 1
            
            if imported_count % 10 == 0:
                print(f"  Imported {imported_count} voices...")
                db.commit()
        
        db.commit()
        print(f"\n✓ Imported {imported_count} voices")
        if skipped_count > 0:
            print(f"  Skipped {skipped_count} existing voices")
    
    except Exception as e:
        db.rollback()
        print(f"ERROR: {e}")
        sys.exit(1)
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(
        description='Import processed voices into database'
    )
    parser.add_argument(
        '--metadata-path',
        required=True,
        help='Path to voices_metadata.json file'
    )
    
    args = parser.parse_args()
    
    if not os.path.exists(args.metadata_path):
        print(f"ERROR: Metadata file does not exist: {args.metadata_path}")
        sys.exit(1)
    
    print("Importing voices into database...")
    print(f"Metadata file: {args.metadata_path}")
    print("=" * 50)
    
    import_voices(args.metadata_path)
    print("\n✓ Done!")


if __name__ == '__main__':
    main()

