"""
validate_all_data.py - Comprehensive dataset validation
Checks if all data meets requirements for ML training
"""

import pandas as pd
import numpy as np
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

class DatasetValidator:
    """Validate processed datasets"""
    
    def __init__(self, data_dir='data/processed'):
        self.data_dir = Path(data_dir)
        self.results = {}
        
    def validate_file(self, filepath):
        """Validate a single CSV file"""
        
        building = filepath.stem.replace('_complete', '')
        print(f"\n{'='*70}")
        print(f"🔍 VALIDATING: {building.upper()}")
        print(f"{'='*70}")
        
        checks = {}
        
        try:
            # Load data
            df = pd.read_csv(filepath)
            checks['file_loaded'] = '✅ PASS'
            
            # 1. Check file size
            file_size_mb = filepath.stat().st_size / 1024 / 1024
            print(f"📦 File Size: {file_size_mb:.2f} MB")
            checks['file_size'] = '✅ PASS' if file_size_mb > 0.5 else '⚠️ WARNING'
            
            # 2. Check record count
            record_count = len(df)
            print(f"📊 Records: {record_count:,}")
            checks['record_count'] = '✅ PASS' if record_count >= 1000 else '❌ FAIL'
            
            # 3. Check feature count
            feature_count = df.shape[1]
            print(f"🔢 Features: {feature_count}")
            checks['feature_count'] = '✅ PASS' if feature_count >= 25 else '⚠️ WARNING'
            
            # 4. Check timestamp
            if 'timestamp' in df.columns:
                df['timestamp'] = pd.to_datetime(df['timestamp'])
                print(f"📅 Date Range: {df['timestamp'].min()} to {df['timestamp'].max()}")
                
                # Check if dates are reasonable (not 1970)
                if df['timestamp'].min().year >= 2013:
                    checks['timestamp'] = '✅ PASS'
                else:
                    checks['timestamp'] = '❌ FAIL - Wrong dates'
            else:
                checks['timestamp'] = '❌ FAIL - Missing'
                
            # 5. Check required columns
            required_cols = ['power', 'occupancy', 'temperature', 'hour', 
                           'day_of_week', 'is_weekend']
            
            missing_cols = [col for col in required_cols if col not in df.columns]
            
            if not missing_cols:
                print(f"✅ Required Columns: All present")
                checks['required_columns'] = '✅ PASS'
            else:
                print(f"❌ Missing Columns: {missing_cols}")
                checks['required_columns'] = f'❌ FAIL - Missing {len(missing_cols)}'
            
            # 6. Check missing values
            missing_count = df.isnull().sum().sum()
            missing_pct = (missing_count / (len(df) * len(df.columns))) * 100
            print(f"🔍 Missing Values: {missing_count} ({missing_pct:.2f}%)")
            checks['missing_values'] = '✅ PASS' if missing_pct < 5 else '⚠️ WARNING'
            
            # 7. Check power values
            if 'power' in df.columns:
                power_stats = {
                    'mean': df['power'].mean(),
                    'std': df['power'].std(),
                    'min': df['power'].min(),
                    'max': df['power'].max()
                }
                print(f"⚡ Power Stats:")
                print(f"   Mean: {power_stats['mean']:.2f}W")
                print(f"   Std: {power_stats['std']:.2f}W")
                print(f"   Range: {power_stats['min']:.2f}W - {power_stats['max']:.2f}W")
                
                # Check if values are reasonable
                if 1000 <= power_stats['mean'] <= 100000 and power_stats['std'] > 0:
                    checks['power_values'] = '✅ PASS'
                else:
                    checks['power_values'] = '⚠️ WARNING - Unusual values'
            else:
                checks['power_values'] = '❌ FAIL - Missing'
                
            # 8. Check temperature values
            if 'temperature' in df.columns:
                temp_valid = df['temperature'].notna().sum()
                temp_pct = (temp_valid / len(df)) * 100
                temp_mean = df['temperature'].mean()
                
                print(f"🌡️ Temperature:")
                print(f"   Valid: {temp_pct:.1f}%")
                print(f"   Mean: {temp_mean:.1f}°C")
                
                if temp_pct > 95 and 0 <= temp_mean <= 50:
                    checks['temperature'] = '✅ PASS'
                else:
                    checks['temperature'] = '⚠️ WARNING'
            else:
                checks['temperature'] = '❌ FAIL - Missing'
                
            # 9. Check occupancy values
            if 'occupancy' in df.columns:
                occ_mean = df['occupancy'].mean()
                occ_max = df['occupancy'].max()
                print(f"👥 Occupancy:")
                print(f"   Mean: {occ_mean:.0f} people")
                print(f"   Max: {occ_max:.0f} people")
                
                if occ_mean > 0:
                    checks['occupancy'] = '✅ PASS'
                else:
                    checks['occupancy'] = '⚠️ WARNING'
            else:
                checks['occupancy'] = '❌ FAIL - Missing'
                
            # 10. Check lag features
            lag_features = [c for c in df.columns if 'lag' in c]
            print(f"⏱️ Lag Features: {len(lag_features)}")
            checks['lag_features'] = '✅ PASS' if len(lag_features) >= 3 else '⚠️ WARNING'
            
            # 11. Check rolling features
            rolling_features = [c for c in df.columns if 'rolling' in c]
            print(f"📈 Rolling Features: {len(rolling_features)}")
            checks['rolling_features'] = '✅ PASS' if len(rolling_features) >= 6 else '⚠️ WARNING'
            
            # 12. Check time features
            time_features = ['hour', 'day_of_week', 'month', 'hour_sin', 'hour_cos']
            time_present = sum(1 for f in time_features if f in df.columns)
            print(f"🕐 Time Features: {time_present}/{len(time_features)}")
            checks['time_features'] = '✅ PASS' if time_present >= 4 else '⚠️ WARNING'
            
            # 13. Data distribution check
            print(f"\n📊 Data Distribution:")
            print(f"   Hour range: {df['hour'].min()}-{df['hour'].max()}")
            print(f"   Weekend records: {df['is_weekend'].sum():,} ({df['is_weekend'].mean()*100:.1f}%)")
            
            # 14. Check for duplicates
            duplicates = df.duplicated(subset=['timestamp']).sum()
            print(f"🔍 Duplicate timestamps: {duplicates}")
            checks['duplicates'] = '✅ PASS' if duplicates == 0 else '⚠️ WARNING'
            
            # Overall score
            passed = sum(1 for v in checks.values() if '✅' in str(v))
            total = len(checks)
            score = (passed / total) * 100
            
            print(f"\n{'='*70}")
            print(f"📊 OVERALL SCORE: {passed}/{total} ({score:.1f}%)")
            
            if score >= 90:
                print(f"✅ EXCELLENT - Ready for ML training!")
                overall = 'EXCELLENT'
            elif score >= 75:
                print(f"✅ GOOD - Minor issues, but usable")
                overall = 'GOOD'
            elif score >= 60:
                print(f"⚠️ FAIR - Some issues need attention")
                overall = 'FAIR'
            else:
                print(f"❌ POOR - Significant issues found")
                overall = 'POOR'
            
            self.results[building] = {
                'checks': checks,
                'score': score,
                'overall': overall,
                'records': record_count,
                'features': feature_count,
                'size_mb': file_size_mb
            }
            
            return checks, score
            
        except Exception as e:
            print(f"❌ ERROR: {str(e)}")
            return None, 0
    
    def validate_all(self):
        """Validate all files in directory"""
        
        files = sorted(self.data_dir.glob('*_complete.csv'))
        
        print("\n" + "="*70)
        print("🔍 COMPREHENSIVE DATASET VALIDATION")
        print("="*70)
        print(f"Found {len(files)} processed files")
        
        for filepath in files:
            self.validate_file(filepath)
        
        # Final summary
        self.print_summary()
    
    def print_summary(self):
        """Print validation summary"""
        
        print("\n" + "="*70)
        print("📊 VALIDATION SUMMARY")
        print("="*70)
        
        if not self.results:
            print("❌ No results to display")
            return
        
        # Table header
        print(f"\n{'Building':<20} {'Score':<10} {'Status':<12} {'Records':<10} {'Features':<10}")
        print("-" * 70)
        
        # Table rows
        for building, result in self.results.items():
            print(f"{building:<20} {result['score']:.1f}%{'':<4} {result['overall']:<12} "
                  f"{result['records']:<10,} {result['features']:<10}")
        
        # Overall stats
        avg_score = np.mean([r['score'] for r in self.results.values()])
        total_records = sum(r['records'] for r in self.results.values())
        total_size = sum(r['size_mb'] for r in self.results.values())
        
        print("\n" + "="*70)
        print(f"✓ Average Score: {avg_score:.1f}%")
        print(f"✓ Total Records: {total_records:,}")
        print(f"✓ Total Size: {total_size:.2f} MB")
        print(f"✓ Buildings Validated: {len(self.results)}")
        
        # Final recommendation
        print("\n" + "="*70)
        if avg_score >= 90:
            print("✅ ALL DATASETS ARE EXCELLENT - READY FOR ML TRAINING! 🚀")
        elif avg_score >= 75:
            print("✅ DATASETS ARE GOOD - You can proceed with training!")
        elif avg_score >= 60:
            print("⚠️ DATASETS ARE FAIR - Consider fixing warnings before training")
        else:
            print("❌ DATASETS NEED IMPROVEMENT - Fix critical issues first")
        print("="*70)


if __name__ == "__main__":
    validator = DatasetValidator(data_dir='data/processed')
    validator.validate_all()
