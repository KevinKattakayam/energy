from pathlib import Path
import hashlib
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
BUILDINGS = ('boys_hostel', 'girls_hostel', 'academic', 'library', 'lecture_hall', 'dining_hall', 'facilities')
PROVENANCE = 'PROVISIONAL_SEQUENCE'

def source_path(building):
    if building not in BUILDINGS:
        raise ValueError('Unsupported building')
    return ROOT / 'data' / 'processed' / f'{building}_complete.csv'

def fingerprint(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()

def load_sequence(building):
    df = pd.read_csv(source_path(building), usecols=['power'])
    return pd.to_numeric(df['power'], errors='coerce').to_numpy(dtype=float)

def validate_time_index(times):
    t = pd.to_datetime(times, errors='coerce', utc=True, format='mixed')
    if t.isna().any() or t.duplicated().any() or not t.is_monotonic_increasing:
        raise ValueError('Timestamps must be valid, unique, and strictly increasing')
    return t
