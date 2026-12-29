"""Exact UTC-minute grid features, shared by training and inference.

The grid preserves absent minutes as NaN. Row shifts are valid only because
`regular_grid` explicitly constructs the calendar minute grid first.
"""
import numpy as np
import pandas as pd
HORIZONS=(1,30,60,360,1440)
SCHEMA=['last','lag_1m','lag_60m','lag_1d','lag_7d','rolling_mean_60m','rolling_std_60m','day_naive','week_naive','target_hour_sin','target_hour_cos','target_weekday_sin','target_weekday_cos']
SCHEMA_VERSION=1

def regular_grid(timestamps, power):
    t=pd.DatetimeIndex(pd.to_datetime(timestamps,utc=True,errors='coerce'))
    if t.isna().any() or t.has_duplicates or not t.is_monotonic_increasing or len(t)==0: raise ValueError('Invalid, duplicate or unordered timestamps')
    if (t.second!=0).any() or (t.microsecond!=0).any(): raise ValueError('Observations are not aligned to UTC minutes')
    index=pd.date_range(t[0],t[-1],freq='min',tz='UTC')
    if len(index)>250000: raise ValueError('Window exceeds bounded grid size')
    return pd.Series(np.asarray(power,dtype=float),index=t).replace([np.inf,-np.inf],np.nan).reindex(index)

def feature_table(series,horizon):
    if horizon not in HORIZONS: raise ValueError('Unsupported horizon')
    if series.index.tz is None or not series.index.equals(pd.date_range(series.index[0],series.index[-1],freq='min',tz='UTC')): raise ValueError('Explicit UTC one-minute grid required')
    p=series; target=(p.index+pd.Timedelta(minutes=horizon)).tz_convert('Asia/Kolkata'); hour=target.hour+target.minute/60; weekday=target.dayofweek
    return pd.DataFrame({'last':p,'lag_1m':p.shift(1),'lag_60m':p.shift(60),'lag_1d':p.shift(1440),'lag_7d':p.shift(10080),'rolling_mean_60m':p.rolling(60,min_periods=60).mean(),'rolling_std_60m':p.rolling(60,min_periods=60).std(ddof=0),'day_naive':p.shift(1440-horizon),'week_naive':p.shift(10080-horizon),'target_hour_sin':np.sin(2*np.pi*hour/24),'target_hour_cos':np.cos(2*np.pi*hour/24),'target_weekday_sin':np.sin(2*np.pi*weekday/7),'target_weekday_cos':np.cos(2*np.pi*weekday/7)},index=p.index)[SCHEMA]
