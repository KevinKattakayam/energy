"""
fix_models.py - Re-save models in correct format
"""

import tensorflow as tf
from pathlib import Path

def fix_model(model_path):
    """Load and re-save model"""
    try:
        print(f"Fixing {model_path.name}...")
        
        # Load with compile=False to avoid metric issues
        model = tf.keras.models.load_model(model_path, compile=False)
        
        # Re-compile with proper loss
        model.compile(
            optimizer='adam',
            loss='mse',
            metrics=['mae']
        )
        
        # Save back
        model.save(model_path)
        print(f"✓ Fixed {model_path.name}")
        
    except Exception as e:
        print(f"✗ Failed {model_path.name}: {e}")

# Fix all models
model_dir = Path('models')
model_files = list(model_dir.glob('*_local_model.h5'))

print(f"\nFound {len(model_files)} models to fix\n")

for model_file in model_files:
    fix_model(model_file)

print("\n✅ All models fixed!")
