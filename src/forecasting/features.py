import numpy as np
import pandas as pd

SCHEMA = ['last', 'lag_1', 'lag_2', 'lag_5', 'mean_6', 'std_6', 'min_6', 'max_6', 'change_1']
SCHEMA_VERSION = 1

def build_features(power):
    """One origin: last element is available at origin, no future values accepted."""
    p = np.asarray(power, dtype=float)
    if len(p) < 6 or not np.isfinite(p[-6:]).all():
        raise ValueError('Insufficient finite consecutive history (six observations required)')
    w = p[-6:]
    return np.array([w[-1],w[-2],w[-3],w[0],w.mean(),w.std(),w.min(),w.max(),w[-1]-w[-2]])

def make_examples(power, horizon=1):
    if not isinstance(horizon, int) or horizon < 1:
        raise ValueError('Horizon must be a positive integer')
    s = pd.Series(np.asarray(power, dtype=float)).replace([np.inf, -np.inf], np.nan)
    rolling = s.rolling(6, min_periods=6)
    X = pd.DataFrame({'last':s, 'lag_1':s.shift(1), 'lag_2':s.shift(2), 'lag_5':s.shift(5), 'mean_6':rolling.mean(), 'std_6':rolling.std(ddof=0), 'min_6':rolling.min(), 'max_6':rolling.max(), 'change_1':s-s.shift(1)})
    y = s.shift(-horizon)
    mask = X.notna().all(axis=1) & y.notna()
    origins = np.flatnonzero(mask.to_numpy())
    return X.loc[mask, SCHEMA].to_numpy(), y.loc[mask].to_numpy(), origins
