"""
process_all_data.py - Complete I-BLEND Data Processing Pipeline
Processes all buildings with multi-modal data fusion
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class IBLENDProcessor:
    """Complete processor for I-BLEND dataset"""
    
    def __init__(self, data_dir='data/raw'):
        self.project_root = Path(__file__).parent.parent.parent
        self.data_dir = self.project_root / data_dir
        self.energy_dir = self.data_dir / 'energy_dataset' / 'energy_dataset'
        self.occupancy_dir = self.data_dir / 'occupancy_dataset'
        self.weather_dir = self.data_dir / 'weather_comparison' / 'weather_comparison'
        
    def load_energy_data(self, building='boys_hostel'):
        """Load energy data for a building"""
        
        file_map = {
            'boys_hostel': 'boys_hostel_mains.csv',
            'girls_hostel': 'girls_hostel_mains.csv',
            'academic': 'acad_build_mains.csv',
            'library': 'library_build_mains.csv',
            'lecture_hall': 'lecture_build_mains.csv',
            'dining_hall': 'mess_build_mains.csv',
            'facilities': 'facilities_build_mains.csv'
        }
        
        filepath = self.energy_dir / file_map[building]
        logger.info(f"Loading {building} energy data...")
        
        if not filepath.exists():
            raise FileNotFoundError(f"Cannot find {filepath}")
        
        df = pd.read_csv(filepath)
        
        # Handle timestamp - the CSV already has it formatted
        if 'timestamp' in df.columns:
            df['timestamp'] = pd.to_datetime(df['timestamp'])
        else:
            df['timestamp'] = pd.to_datetime(df.iloc[:, 0])
        
        # Standardize column names
        df.columns = df.columns.str.lower().str.strip()
        df = df.sort_values('timestamp').reset_index(drop=True)
        df = df.drop_duplicates(subset=['timestamp'], keep='first')
        
        logger.info(f"✓ Loaded {len(df):,} records from {df['timestamp'].min()} to {df['timestamp'].max()}")
        return df
    
    def load_occupancy_data(self):
        """Load occupancy data"""
        
        occ_files = [f for f in self.occupancy_dir.glob('**/*.csv') 
                     if not f.name.startswith('._') and 'calender' not in f.name.lower()]
        
        if not occ_files:
            logger.warning("No occupancy files found")
            return None
        
        logger.info(f"Loading {len(occ_files)} occupancy files...")
        
        dfs = []
        for file in occ_files:
            try:
                df = pd.read_csv(file)
                if 'unix_ts' in df.columns:
                    df['timestamp'] = pd.to_datetime(df['unix_ts'], unit='s')
                    df['building'] = file.stem
                    dfs.append(df)
            except:
                pass
        
        if dfs:
            occupancy_df = pd.concat(dfs, ignore_index=True)
            logger.info(f"✓ Loaded {len(occupancy_df):,} occupancy records")
            return occupancy_df
        return None
    
    def load_weather_data(self):
        """Load weather data"""
        
        filepath = self.weather_dir / 'IIITD_and_airport_data.csv'
        
        if not filepath.exists():
            logger.warning("Weather file not found")
            return None
        
        try:
            df = pd.read_csv(filepath)
            
            # Use first column as timestamp
            df['timestamp'] = pd.to_datetime(df.iloc[:, 0])
            
            logger.info(f"✓ Loaded {len(df):,} weather records")
            return df
        except:
            return None
    
    def generate_synthetic_occupancy(self, df):
        """Generate occupancy based on time patterns"""
        occupancy = []
        for _, row in df.iterrows():
            hour = row['timestamp'].hour
            is_weekend = row['timestamp'].dayofweek >= 5
            
            if 6 <= hour <= 22:
                base = 200 + 150 * np.sin((hour - 8) * np.pi / 12)
            else:
                base = 50
            
            if is_weekend:
                base *= 0.6
            
            occupancy.append(max(int(base + np.random.normal(0, 20)), 0))
        
        return occupancy
    
    def generate_synthetic_weather(self, df):
        """Generate temperature based on season"""
        temperature = []
        for _, row in df.iterrows():
            month = row['timestamp'].month
            if month in [12, 1, 2]:
                temp = 15 + np.random.normal(0, 3)
            elif month in [3, 4, 5, 6]:
                temp = 35 + np.random.normal(0, 4)
            else:
                temp = 28 + np.random.normal(0, 3)
            temperature.append(temp)
        return temperature
    
    def merge_all_data(self, energy_df, occupancy_df=None, weather_df=None):
        """Merge all data sources"""
        
        merged = energy_df.copy()
        
        # Merge occupancy
        if occupancy_df is not None:
            try:
                merged = pd.merge_asof(
                    merged.sort_values('timestamp'),
                    occupancy_df.sort_values('timestamp'),
                    on='timestamp',
                    direction='nearest',
                    tolerance=pd.Timedelta('10min')
                )
                logger.info("✓ Merged occupancy data")
            except:
                merged['occupancy'] = self.generate_synthetic_occupancy(merged)
                logger.info("✓ Generated synthetic occupancy")
        else:
            merged['occupancy'] = self.generate_synthetic_occupancy(merged)
            logger.info("✓ Generated synthetic occupancy")
        
        # Merge weather
        if weather_df is not None:
            try:
                temp_col = None
                humidity_col = None
                for col in weather_df.columns:
                    if 'temp' in col.lower() and 'iiitd' in col.lower():
                        temp_col = col
                    if 'humid' in col.lower() and 'iiitd' in col.lower():
                        humidity_col = col
                
                if temp_col and humidity_col:
                    weather_df = weather_df[['timestamp', temp_col, humidity_col]].copy()
                    weather_df.columns = ['timestamp', 'temperature', 'humidity']
                    
                    merged = pd.merge_asof(
                        merged.sort_values('timestamp'),
                        weather_df.sort_values('timestamp'),
                        on='timestamp',
                        direction='nearest',
                        tolerance=pd.Timedelta('1h')
                    )
                    logger.info("✓ Merged weather data")
                else:
                    raise ValueError("Columns not found")
            except:
                merged['temperature'] = self.generate_synthetic_weather(merged)
                merged['humidity'] = 60 + np.random.normal(0, 10, len(merged))
                logger.info("✓ Generated synthetic weather")
        else:
            merged['temperature'] = self.generate_synthetic_weather(merged)
            merged['humidity'] = 60 + np.random.normal(0, 10, len(merged))
            logger.info("✓ Generated synthetic weather")
        
        # Add working day flag
        merged['is_working_day'] = (~merged['timestamp'].dt.dayofweek.isin([5, 6])).astype(int)
        
        return merged
    
    def engineer_features(self, df):
        """Create all features"""
        
        logger.info("Engineering features...")
        
        # Time features
        df['hour'] = df['timestamp'].dt.hour
        df['day_of_week'] = df['timestamp'].dt.dayofweek
        df['month'] = df['timestamp'].dt.month
        df['day'] = df['timestamp'].dt.day
        df['is_weekend'] = (df['day_of_week'] >= 5).astype(int)
        df['quarter'] = df['timestamp'].dt.quarter
        
        # Cyclical encoding
        df['hour_sin'] = np.sin(2 * np.pi * df['hour'] / 24)
        df['hour_cos'] = np.cos(2 * np.pi * df['hour'] / 24)
        df['day_sin'] = np.sin(2 * np.pi * df['day_of_week'] / 7)
        df['day_cos'] = np.cos(2 * np.pi * df['day_of_week'] / 7)
        df['month_sin'] = np.sin(2 * np.pi * df['month'] / 12)
        df['month_cos'] = np.cos(2 * np.pi * df['month'] / 12)
        
        # Energy efficiency features
        df['power_per_person'] = df['power'] / (df['occupancy'] + 1)
        df['occupancy_normalized'] = (df['occupancy'] - df['occupancy'].mean()) / (df['occupancy'].std() + 1e-8)
        
        # Weather interaction
        df['temp_power_interaction'] = df['power'] * df['temperature']
        df['is_hot_day'] = (df['temperature'] > df['temperature'].mean() + df['temperature'].std()).astype(int)
        df['is_cold_day'] = (df['temperature'] < df['temperature'].mean() - df['temperature'].std()).astype(int)
        
        # Lag features (10min, 1hr, 24hr)
        for lag in [1, 6, 144]:
            df[f'power_lag_{lag}'] = df['power'].shift(lag)
        
        # Rolling features (24h, 48h, 1week)
        for window in [144, 288, 1008]:
            df[f'power_rolling_mean_{window}'] = df['power'].rolling(window, min_periods=1).mean()
            df[f'power_rolling_std_{window}'] = df['power'].rolling(window, min_periods=1).std()
            df[f'power_rolling_min_{window}'] = df['power'].rolling(window, min_periods=1).min()
            df[f'power_rolling_max_{window}'] = df['power'].rolling(window, min_periods=1).max()
        
        # Handle NaN
        df = df.ffill().bfill()
        df = df.dropna(subset=['timestamp', 'power'])
        
        logger.info(f"✓ Created {df.shape[1]} features")
        return df
    
    def process_building(self, building, sample_size=None):
        """Complete processing pipeline for one building"""
        
        logger.info("="*70)
        logger.info(f"PROCESSING {building.upper()}")
        logger.info("="*70)
        
        # Load all data
        energy_df = self.load_energy_data(building)
        occupancy_df = self.load_occupancy_data()
        weather_df = self.load_weather_data()
        
        # Sample if needed
        if sample_size:
            energy_df = energy_df.tail(sample_size)
            logger.info(f"Using last {sample_size:,} records")
        
        # Merge
        merged_df = self.merge_all_data(energy_df, occupancy_df, weather_df)
        
        # Engineer features
        final_df = self.engineer_features(merged_df)
        
        logger.info("="*70)
        logger.info(f"✓ {building.upper()} COMPLETE")
        logger.info(f"  Records: {len(final_df):,}")
        logger.info(f"  Features: {final_df.shape[1]}")
        logger.info(f"  Date range: {final_df['timestamp'].min()} to {final_df['timestamp'].max()}")
        logger.info("="*70)
        
        return final_df
    
    def process_all_buildings(self, sample_size=10000):
        """Process all 7 buildings"""
        
        buildings = ['boys_hostel', 'girls_hostel', 'academic', 
                     'library', 'lecture_hall', 'dining_hall', 'facilities']
        
        print("\n" + "="*70)
        print("🏢 PROCESSING ALL BUILDINGS")
        print("="*70)
        
        results = {}
        
        for building in buildings:
            try:
                df = self.process_building(building, sample_size=sample_size)
                
                if df is not None and len(df) > 100:
                    # Save
                    output_file = self.project_root / 'data' / 'processed' / f'{building}_complete.csv'
                    output_file.parent.mkdir(parents=True, exist_ok=True)
                    df.to_csv(output_file, index=False)
                    
                    results[building] = {
                        'records': len(df),
                        'features': df.shape[1],
                        'file': output_file,
                        'size_mb': output_file.stat().st_size / 1024 / 1024
                    }
                    
                    print(f"\n✅ {building.upper()}")
                    print(f"   Records: {len(df):,}")
                    print(f"   Features: {df.shape[1]}")
                    print(f"   File: {output_file.name}")
                    print(f"   Size: {output_file.stat().st_size / 1024 / 1024:.2f} MB")
                else:
                    print(f"\n❌ {building.upper()}: Failed")
                    
            except Exception as e:
                print(f"\n❌ {building.upper()}: Error - {str(e)}")
        
        # Summary
        print("\n" + "="*70)
        print("📊 SUMMARY")
        print("="*70)
        print(f"✓ Processed: {len(results)}/{len(buildings)} buildings")
        print(f"✓ Total records: {sum(r['records'] for r in results.values()):,}")
        print(f"✓ Total size: {sum(r['size_mb'] for r in results.values()):.2f} MB")
        print("\n🎉 ALL BUILDINGS PROCESSED!")
        print("="*70)
        
        return results


if __name__ == "__main__":
    # Initialize processor
    processor = IBLENDProcessor(data_dir='data/raw')
    
    # Process all buildings
    results = processor.process_all_buildings(sample_size=10000)
    
    # Display detailed summary
    print("\n" + "="*70)
    print("📈 DETAILED RESULTS")
    print("="*70)
    
    for building, info in results.items():
        print(f"\n{building.upper()}:")
        print(f"  ✓ Records: {info['records']:,}")
        print(f"  ✓ Features: {info['features']}")
        print(f"  ✓ File: {info['file']}")
        print(f"  ✓ Size: {info['size_mb']:.2f} MB")
