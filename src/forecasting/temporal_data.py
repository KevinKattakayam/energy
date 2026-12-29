"""Exact-time fixture-capable primitives; real data require evidence-based admission."""
import numpy as np
import pandas as pd
from .provenance import admit_clock_time

def require_admission(evidence):
    if not admit_clock_time(evidence): raise ValueError('Clock-time forecasting blocked by provenance or data-quality admission')

def exact_target(times, power, origin, horizon, evidence):
    require_admission(evidence)
    t=pd.DatetimeIndex(times)
    if t.tz is None or t.has_duplicates or not t.is_monotonic_increasing: raise ValueError('Timezone-aware ordered unique timestamps required')
    delta=pd.Timedelta(horizon)
    if delta not in (pd.Timedelta(minutes=1),pd.Timedelta(minutes=30),pd.Timedelta(hours=1),pd.Timedelta(hours=6),pd.Timedelta(hours=24)): raise ValueError('Unsupported horizon')
    if origin < 0 or origin >= len(t): raise ValueError('Origin out of range')
    idx=t.get_indexer([t[origin]+delta])[0]
    if idx<0 or not np.isfinite(power[idx]): raise ValueError('Exact target missing')
    return int(idx),float(power[idx])

def seasonal_reference(times,power,origin,target_time,period,evidence):
    require_admission(evidence)
    t=pd.DatetimeIndex(times); target=pd.Timestamp(target_time); reference=target-pd.Timedelta(period)
    if t.tz is None or t.has_duplicates or not t.is_monotonic_increasing or reference>t[origin]: raise ValueError('Invalid or future seasonal reference')
    idx=t.get_indexer([reference])[0]
    if idx<0 or not np.isfinite(power[idx]): raise ValueError('Seasonal reference unavailable')
    return float(power[idx])
