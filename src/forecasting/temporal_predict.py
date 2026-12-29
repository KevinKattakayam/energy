"""Predict only from admitted raw history and trusted local temporal artifacts."""
import argparse, json
import numpy as np
import pandas as pd
import joblib
import sklearn
from .data import ROOT
from .temporal_features import HORIZONS, SCHEMA, SCHEMA_VERSION, feature_table
from .temporal_train import load_raw, MODELS
from .reliability import forecast_reliability

def load_temporal_artifact(building,horizon,source_sha):
    if horizon not in HORIZONS: raise ValueError('Unsupported clock-time horizon')
    status=json.loads((ROOT/'reports/temporal_run_status.json').read_text())
    if status.get('status')!='complete' or building not in status.get('completed',[]): raise ValueError('Temporal training is incomplete or building is not admitted')
    path=MODELS/f'{building}_{horizon}m.joblib'
    if path.is_symlink() or path.resolve().parent!=MODELS.resolve(): raise ValueError('Untrusted artifact path')
    if not path.exists(): raise FileNotFoundError(f'Temporal artifact unavailable: {path.name}')
    try: a=joblib.load(path)
    except Exception as exc: raise ValueError(f'Invalid or unreadable artifact: {exc}') from exc
    if (a.get('artifact_version')!=1 or a.get('mode')!='clock_time' or a.get('building')!=building or a.get('horizon_minutes')!=horizon or a.get('schema')!=SCHEMA or a.get('schema_version')!=SCHEMA_VERSION or a.get('source_sha256')!=source_sha or a.get('provenance')!='VERIFIED_TIME_SERIES'):
        raise ValueError('Temporal artifact incompatible with input or schema')
    required=a.get('dependency_versions',{})
    if required.get('scikit_learn')!=sklearn.__version__ or required.get('numpy')!=np.__version__ or required.get('pandas')!=pd.__version__: raise ValueError('Artifact dependency versions do not match; retrain in this environment')
    return a

def predict_from_series(series,building,horizon,artifact,origin=None):
    if artifact.get('building')!=building or artifact.get('horizon_minutes')!=horizon or artifact.get('mode')!='clock_time' or artifact.get('schema')!=SCHEMA or artifact.get('schema_version')!=SCHEMA_VERSION or artifact.get('provenance')!='VERIFIED_TIME_SERIES': raise ValueError('Temporal artifact metadata mismatch')
    timestamp=series.index[-1] if origin is None else pd.Timestamp(origin)
    if timestamp.tzinfo is None: raise ValueError('Origin must include a timezone')
    timestamp=timestamp.tz_convert('UTC')
    if timestamp not in series.index: raise ValueError('Origin outside grid')
    if timestamp < pd.Timestamp(artifact['boundaries']['calibration']['target_last']): raise ValueError('Origin precedes the end of model selection and calibration')
    history=series.loc[:timestamp]; x=feature_table(history,horizon).iloc[-1]
    if not np.isfinite(x.to_numpy()).all(): raise ValueError('Insufficient exact-time history at origin')
    model=artifact['model_type']; v=x.to_numpy()
    if model=='persistence': prediction=v[0]
    elif model=='training_median': prediction=artifact['median']
    elif model=='daily_naive': prediction=v[7]
    elif model=='weekly_naive': prediction=v[8]
    else: prediction=artifact['model'].predict(v.reshape(1,-1))[0]
    if not np.isfinite(prediction): raise ValueError('Non-finite forecast')
    radii=artifact['radii_w']; threshold=artifact['peak_threshold_w']; prediction=float(prediction)
    return {'building':building,'origin_utc':str(timestamp),'target_utc':str(timestamp+pd.Timedelta(minutes=horizon)),'horizon_minutes':horizon,'mode':'historical replay' if timestamp<series.index[-1] else 'beyond available readings','selected_model':model,'prediction_w':prediction,'persistence_w':float(v[0]),'daily_naive_w':float(v[7]),'weekly_naive_w':float(v[8]),'interval_80_w':[prediction-radii['0.8'],prediction+radii['0.8']],'interval_90_w':[prediction-radii['0.9'],prediction+radii['0.9']],'peak_threshold_w':threshold,'point_exceeds_threshold':prediction>=threshold,'interval_90_overlaps_threshold':prediction-radii['0.9']<=threshold<=prediction+radii['0.9'],'warning':'Empirically calibrated intervals; no coverage guarantee under temporal dependence.', 'reliability':forecast_reliability(history, artifact['boundaries']['calibration'].get('eligible'))}

def main():
    p=argparse.ArgumentParser(); p.add_argument('--building',required=True); p.add_argument('--horizon-minutes',type=int,required=True,choices=HORIZONS); p.add_argument('--origin'); args=p.parse_args()
    series,sha=load_raw(args.building); artifact=load_temporal_artifact(args.building,args.horizon_minutes,sha)
    print(json.dumps(predict_from_series(series,args.building,args.horizon_minutes,artifact,args.origin),indent=2))
if __name__=='__main__': main()
