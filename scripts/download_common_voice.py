"""
Download Common Voice datasets using Mozilla API credentials.

This script downloads Common Voice datasets for specified locales.
Common Voice datasets are available at: https://commonvoice.mozilla.org/en/datasets

Usage:
    python scripts/download_common_voice.py --locales en es fr --output-dir ./datasets
"""

import argparse
import os
import sys
import tarfile
import requests
from pathlib import Path
from typing import List, Optional

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Load environment variables directly (don't require full app config)
from dotenv import load_dotenv
load_dotenv()

MOZILLA_API_KEY = os.getenv('MOZILLA_API_KEY')
MOZILLA_CLIENT_ID = os.getenv('MOZILLA_CLIENT_ID')


# Common Voice dataset base URL (as of 2024)
# Datasets are typically available as direct downloads
CV_DATASET_BASE_URL = "https://mozilla-common-voice-datasets.s3.dualstack.us-west-2.amazonaws.com"
CV_VERSION = "cv-corpus"  # Version number may vary, check commonvoice.mozilla.org

# Alternative: Data Collective API (if using Mozilla credentials)
DATACOLLECTIVE_API_BASE = "https://datacollective.mozillafoundation.org/api"


def get_dataset_url(locale: str, version: str = "17.0") -> Optional[str]:
    """
    Get Common Voice dataset download URL.
    
    Note: Common Voice dataset URLs change frequently and are best obtained from:
    https://commonvoice.mozilla.org/en/datasets
    
    This function provides a best-guess URL format, but may need adjustment.
    """
    # Common Voice dataset URL format (as of 2024)
    # URL structure varies by version - check the website for exact format
    # Example format: https://mozilla-common-voice-datasets.s3.dualstack.us-west-2.amazonaws.com/cv-corpus-17.0-2024-06-19-{locale}.tar.gz
    
    # Return None to indicate manual download recommended
    return None


def download_with_credentials(url: str, output_path: str, api_key: Optional[str] = None, client_id: Optional[str] = None) -> bool:
    """
    Download a file. Common Voice S3 URLs are public and don't require authentication.
    Mozilla credentials may be needed for other APIs (e.g., Data Collective) but not for direct S3 downloads.
    """
    # Common Voice datasets from S3 are publicly accessible - no auth needed
    # Mozilla credentials might be for Data Collective API or other services
    headers = {}
    
    try:
        print(f"  Downloading from: {url}")
        response = requests.get(url, headers=headers, stream=True, timeout=300)
        
        if response.status_code == 200:
            total_size = int(response.headers.get('content-length', 0))
            downloaded = 0
            
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            with open(output_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        if total_size > 0:
                            percent = (downloaded / total_size) * 100
                            print(f"\r  Progress: {percent:.1f}% ({downloaded // (1024*1024)}MB/{total_size // (1024*1024)}MB)", end='', flush=True)
            
            print()  # New line after progress
            return True
        else:
            print(f"  ERROR: HTTP {response.status_code} - {response.text[:200]}")
            return False
    
    except Exception as e:
        print(f"  ERROR: {e}")
        return False


def extract_tar_gz(tar_path: str, extract_to: str) -> bool:
    """Extract a tar.gz file."""
    try:
        print(f"  Extracting {tar_path} to {extract_to}...")
        os.makedirs(extract_to, exist_ok=True)
        
        with tarfile.open(tar_path, 'r:gz') as tar:
            tar.extractall(path=extract_to)
        
        print(f"  ✓ Extracted successfully")
        return True
    except Exception as e:
        print(f"  ERROR extracting {tar_path}: {e}")
        return False


def download_dataset(locale: str, output_dir: str, version: str = "13.0") -> Optional[str]:
    """
    Download and extract Common Voice dataset for a locale.
    Returns path to extracted dataset directory, or None if failed.
    """
    print(f"\nProcessing locale: {locale}")
    
    # Common Voice datasets are best downloaded manually from the website
    # as URL formats change and may require authentication
    dataset_dir = os.path.join(output_dir, locale)
    
    # Check if dataset already exists
    if os.path.exists(dataset_dir) and os.path.isdir(dataset_dir):
        clips_dir = os.path.join(dataset_dir, 'clips')
        tsv_file = os.path.join(dataset_dir, f'{locale}.tsv')
        if os.path.exists(clips_dir) and os.path.exists(tsv_file):
            print(f"  ✓ Dataset already exists at: {dataset_dir}")
            return dataset_dir
    
    print(f"  ⚠ Dataset not found. Please download manually:")
    print(f"    1. Visit: https://commonvoice.mozilla.org/en/datasets")
    print(f"    2. Download the dataset for locale: {locale}")
    print(f"    3. Extract the tar.gz file")
    print(f"    4. Place extracted folder at: {dataset_dir}")
    print(f"    5. Ensure structure is: {dataset_dir}/{locale}/clips/ and {dataset_dir}/{locale}/{locale}.tsv")
    return None
    
    # Extract
    extract_dir = os.path.join(output_dir, locale)
    if not extract_tar_gz(tar_path, extract_dir):
        return None
    
    # Find the actual dataset directory (tar files often have nested structure)
    # Common Voice structure: cv-corpus-{version}-{locale}/{locale}/
    dataset_dir = os.path.join(extract_dir, f"cv-corpus-{version}-{locale}", locale)
    if not os.path.exists(dataset_dir):
        # Try alternative structure
        dataset_dir = os.path.join(extract_dir, locale)
        if not os.path.exists(dataset_dir):
            print(f"  WARNING: Could not find dataset directory. Check: {extract_dir}")
            return extract_dir  # Return parent dir
    
    print(f"  ✓ Dataset ready at: {dataset_dir}")
    return dataset_dir


def main():
    parser = argparse.ArgumentParser(
        description='Download Common Voice datasets'
    )
    parser.add_argument(
        '--locales',
        nargs='+',
        default=['en'],
        help='Locale codes to download (default: en)'
    )
    parser.add_argument(
        '--output-dir',
        default='./datasets',
        help='Output directory for datasets (default: ./datasets)'
    )
    parser.add_argument(
        '--version',
        default='17.0',
        help='Common Voice dataset version (default: 17.0). Check commonvoice.mozilla.org for latest version.'
    )
    
    args = parser.parse_args()
    
    print("Common Voice Dataset Downloader")
    print("=" * 60)
    print(f"Locales: {', '.join(args.locales)}")
    print(f"Output directory: {args.output_dir}")
    print(f"Dataset version: {args.version}")
    print("=" * 60)
    
    print(f"ℹ Common Voice Dataset Download Helper")
    print(f"  Note: Common Voice datasets are typically downloaded from:")
    print(f"  https://commonvoice.mozilla.org/en/datasets")
    print(f"  This script will check if datasets exist locally and provide download instructions.")
    
    downloaded_datasets = []
    
    for locale in args.locales:
        dataset_path = download_dataset(locale, args.output_dir, args.version)
        if dataset_path:
            downloaded_datasets.append((locale, dataset_path))
    
    print("\n" + "=" * 60)
    print("Download Summary:")
    print("=" * 60)
    
    if downloaded_datasets:
        print(f"✓ Found {len(downloaded_datasets)} dataset(s):")
        for locale, path in downloaded_datasets:
            print(f"  - {locale}: {path}")
        print(f"\nNext step: Process datasets using:")
        print(f"  python scripts/process_common_voice.py --dataset-path {args.output_dir} --locales {' '.join(args.locales)}")
    else:
        print("✗ No datasets found locally")
        print("\n📥 To download Common Voice datasets:")
        print("  1. Visit: https://commonvoice.mozilla.org/en/datasets")
        print("  2. Select and download the datasets for your desired locales")
        print("  3. Extract each tar.gz file")
        print(f"  4. Place extracted folders in: {args.output_dir}/")
        print("     Example structure: ./datasets/en/clips/ and ./datasets/en/en.tsv")
        print(f"\n  After downloading, run this script again to verify, or proceed with:")
        print(f"  python scripts/process_common_voice.py --dataset-path {args.output_dir} --locales {' '.join(args.locales)}")


if __name__ == '__main__':
    main()

