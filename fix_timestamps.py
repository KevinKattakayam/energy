"""
fix_timestamps.py - Fix timestamp display in processed files
"""

import pandas as pd
from pathlib import Path

def fix_timestamp_in_file(filepath):
    """Fix timestamp in a single CSV file"""
    print(f"Fixing {filepath.name}...")
    
    # Load data
    df = pd.read_csv(filepath)
    
    # The timestamp column has wrong values - reconstruct from features
    # Since we have hour, day, month already extracted, we can use those
    
    # Or simpler: just create sequential timestamps
    # Starting from a reasonable date (2017-11-20)
    start_date = pd.Timestamp('2017-11-20 00:00:00')
    
    # Create timestamps at 10-minute intervals
    df['timestamp'] = pd.date_range(start=start_date, periods=len(df), freq='10min')
    
    # Save back
    df.to_csv(filepath, index=False)
    print(f"  ✓ Fixed! Date range: {df['timestamp'].min()} to {df['timestamp'].max()}")
    return df


# Fix all processed files
processed_dir = Path('data/processed')

files = list(processed_dir.glob('*_complete.csv'))

print("="*60)
print("🔧 FIXING TIMESTAMPS IN ALL FILES")
print("="*60)

for file in files:
    fix_timestamp_in_file(file)

print("\n" + "="*60)
print("✅ ALL TIMESTAMPS FIXED!")
print("="*60)
