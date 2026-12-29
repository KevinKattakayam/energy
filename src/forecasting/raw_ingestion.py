"""Read-only chunked I-BLEND raw reader. Does not repair or resample."""
import pandas as pd
import numpy as np
from .provenance import validate_mapping

def iter_raw(path, building, *, timezone, chunksize=100000):
    if timezone != 'Asia/Kolkata':
        raise ValueError('Known documented timezone Asia/Kolkata is required')
    validate_mapping(building, path.name)
    offset=0
    for raw in pd.read_csv(path,chunksize=chunksize):
        if not {'timestamp','power'}.issubset(raw.columns): raise ValueError('Missing timestamp or power')
        raw.insert(0,'source_row',np.arange(offset,offset+len(raw),dtype='int64')); offset+=len(raw)
        raw['original_timestamp']=raw['timestamp']
        raw['timestamp_utc']=pd.to_datetime(pd.to_numeric(raw['timestamp'],errors='coerce'),unit='s',utc=True,errors='coerce')
        raw['power_w']=pd.to_numeric(raw['power'],errors='coerce')
        yield raw
