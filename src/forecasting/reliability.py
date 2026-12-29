"""Observable input and calibration checks, not a numerical confidence score."""
import numpy as np
import pandas as pd

def forecast_reliability(history,calibration_n):
    if len(history)==0 or history.index.tz is None: raise ValueError('Timezone-aware history required')
    origin=history.index[-1]; last=history.last_valid_index()
    age_minutes=float((origin-last)/pd.Timedelta(minutes=1)) if last is not None else None
    recent=history.iloc[-1440:]; missing=int((~np.isfinite(recent.to_numpy(dtype=float))).sum()); short=len(recent)<1440
    calibration_sufficient=calibration_n>=30 if calibration_n is not None else None
    status='LIMITED' if last is None or age_minutes>0 or missing>0 or short or calibration_sufficient is not True else 'INPUT_CHECKS_PASSED'
    return {'status':status,'age_minutes_at_origin':age_minutes,'recent_grid_minutes':len(recent),'recent_missing_minutes':missing,'recent_history_shorter_than_24h':short,'calibration_n':calibration_n,'calibration_sufficient':calibration_sufficient,'interpretation':'Input and calibration checks only; not a forecast accuracy or coverage guarantee.'}
