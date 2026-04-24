"""
download_iblend.py - Download I-BLEND Dataset from Figshare
"""

import requests
import zipfile
import os
from pathlib import Path
from tqdm import tqdm
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class IBLENDDownloader:
    """Download and extract I-BLEND dataset"""
    
    def __init__(self, save_dir='data/raw'):
        self.save_dir = Path(save_dir)
        self.save_dir.mkdir(parents=True, exist_ok=True)
        
        # Figshare direct download URLs
        self.datasets = {
            'energy': {
                'url': 'https://springernature.figshare.com/ndownloader/files/10797959',
                'filename': 'energy_dataset.zip',
                'extract_to': 'energy_dataset'
            },
            'occupancy': {
                'url': 'https://springernature.figshare.com/ndownloader/files/10797956',
                'filename': 'occupancy_dataset.zip',
                'extract_to': 'occupancy_dataset'
            },
            'weather': {
                'url': 'https://springernature.figshare.com/ndownloader/files/12470675',
                'filename': 'weather_comparison.zip',
                'extract_to': 'weather_comparison'
            },
            'calendar': {
                'url': 'https://springernature.figshare.com/ndownloader/files/10797956',
                'filename': 'iiitd_calender_schedule.zip',
                'extract_to': 'iiitd_calender_schedule'
            }
        }
    
    def download_file(self, url, filename):
        """Download file with progress bar"""
        filepath = self.save_dir / filename
        
        if filepath.exists():
            logger.info(f"✓ {filename} already exists")
            return filepath
        
        logger.info(f"Downloading {filename}...")
        
        try:
            response = requests.get(url, stream=True)
            response.raise_for_status()
            
            total_size = int(response.headers.get('content-length', 0))
            
            with open(filepath, 'wb') as f, tqdm(
                desc=filename,
                total=total_size,
                unit='B',
                unit_scale=True,
                unit_divisor=1024,
            ) as pbar:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
                    pbar.update(len(chunk))
            
            logger.info(f"✓ Downloaded {filename}")
            return filepath
            
        except Exception as e:
            logger.error(f"Failed to download {filename}: {e}")
            return None
    
    def extract_zip(self, zip_path, extract_to):
        """Extract ZIP file"""
        extract_dir = self.save_dir / extract_to
        
        if extract_dir.exists():
            logger.info(f"✓ {extract_to} already extracted")
            return extract_dir
        
        logger.info(f"Extracting {zip_path.name}...")
        
        try:
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(extract_dir)
            
            logger.info(f"✓ Extracted to {extract_dir}")
            return extract_dir
            
        except Exception as e:
            logger.error(f"Failed to extract {zip_path}: {e}")
            return None
    
    def download_all(self):
        """Download and extract all datasets"""
        logger.info("="*60)
        logger.info("Starting I-BLEND Dataset Download")
        logger.info("="*60)
        
        for dataset_name, dataset_info in self.datasets.items():
            logger.info(f"\nProcessing {dataset_name}...")
            
            # Download
            zip_path = self.download_file(
                dataset_info['url'],
                dataset_info['filename']
            )
            
            if zip_path is None:
                continue
            
            # Extract
            self.extract_zip(zip_path, dataset_info['extract_to'])
        
        logger.info("\n" + "="*60)
        logger.info("Download Complete!")
        logger.info("="*60)
        self.verify_download()
    
    def verify_download(self):
        """Verify all files are downloaded"""
        logger.info("\nVerifying downloaded files...")
        
        expected_files = {
            'energy_dataset': [
                'boys_hostel_mains.csv',
                'girls_hostel_mains.csv',
                'acad_build_mains.csv',
                'library_build_mains.csv',
                'lecture_build_mains.csv',
                'mess_build_mains.csv',
                'facilities_build_mains.csv',
                'all_buildings_power.csv'
            ],
            'occupancy_dataset': ['*.csv'],
            'weather_comparison': ['IIITD_and_airport_data.csv'],
            'iiitd_calender_schedule': ['*.csv']
        }
        
        for folder, files in expected_files.items():
            folder_path = self.save_dir / folder
            
            if not folder_path.exists():
                logger.warning(f"⚠️  Missing folder: {folder}")
                continue
            
            if files == ['*.csv']:
                csv_files = list(folder_path.glob('*.csv'))
                if csv_files:
                    logger.info(f"✓ {folder}: {len(csv_files)} CSV files found")
                else:
                    logger.warning(f"⚠️  {folder}: No CSV files found")
            else:
                for file in files:
                    if (folder_path / file).exists():
                        logger.info(f"✓ {file}")
                    else:
                        logger.warning(f"⚠️  Missing: {file}")


def main():
    """Main download function"""
    downloader = IBLENDDownloader(save_dir='data/raw')
    downloader.download_all()
    
    logger.info("\n" + "="*60)
    logger.info("Next Steps:")
    logger.info("="*60)
    logger.info("1. Run: python src/data/data.py")
    logger.info("2. This will load and preprocess the downloaded data")
    logger.info("3. Then train your models!")


if __name__ == "__main__":
    main()
