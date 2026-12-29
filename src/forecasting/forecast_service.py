"""Typed local forecasting contract shared by CLI and Streamlit."""
import argparse
import json
from dataclasses import asdict, dataclass
from typing import Optional

import numpy as np
import pandas as pd

from .audit import RAW
from .data import ROOT, fingerprint
from .phase3_backtest import enhanced_features
from .reliability import forecast_reliability
from . import research_generation as generations
from .temporal_features import HORIZONS
from .temporal_predict import predict_from_series as phase2_predict
from .temporal_train import load_raw


@dataclass(frozen=True)
class ForecastRequest:
    building: str
    horizon_minutes: int
    origin: Optional[str] = None
    generation: str = 'active'


@dataclass(frozen=True)
class ForecastResponse:
    building: str
    meter_identity: str
    forecast_mode: str
    origin_utc: str
    target_utc: str
    horizon_minutes: int
    prediction_w: float
    persistence_w: float
    daily_naive_w: float
    weekly_naive_w: float
    model_identity: str
    model_generation: str
    interval_80_w: list
    interval_90_w: list
    calibration_status: str
    calibration_n: int
    data_provenance: str
    reliability: dict
    historical_data: bool
    peak_threshold_w: float
    point_exceeds_threshold: bool
    interval_90_overlaps_threshold: bool
    limitations: list


class ForecastError(ValueError):
    def __init__(self,code,message):
        super().__init__(message);self.code=code;self.message=message
    def to_dict(self): return {'error':{'code':self.code,'message':self.message}}


def validate_request(request):
    if not isinstance(request,ForecastRequest): raise ForecastError('INVALID_REQUEST','Expected a ForecastRequest')
    if request.building=='lecture_hall': raise ForecastError('METER_EXCLUDED','Lecture Hall measurement validity is unresolved')
    if request.building not in generations.BUILDINGS: raise ForecastError('UNKNOWN_BUILDING','Building is not admitted')
    if isinstance(request.horizon_minutes,bool) or not isinstance(request.horizon_minutes,int) or request.horizon_minutes not in HORIZONS: raise ForecastError('UNSUPPORTED_HORIZON','Unsupported clock-time horizon')
    if request.generation!='active' and request.generation not in generations.GENERATIONS: raise ForecastError('INVALID_GENERATION','Generation is not allowlisted')
    if request.origin is not None:
        if not isinstance(request.origin,str) or len(request.origin)>80: raise ForecastError('INVALID_ORIGIN','Origin must be a short ISO timestamp')
        try: timestamp=pd.Timestamp(request.origin)
        except (TypeError,ValueError,OverflowError): raise ForecastError('INVALID_ORIGIN','Origin must be an ISO timestamp with a timezone')
        if pd.isna(timestamp) or timestamp.tzinfo is None: raise ForecastError('INVALID_ORIGIN','Origin must include a timezone')
    return request


def research_predict(series,request,artifact):
    timestamp=series.index[-1] if request.origin is None else pd.Timestamp(request.origin).tz_convert('UTC')
    if timestamp not in series.index: raise ForecastError('ORIGIN_OUT_OF_RANGE','Origin is outside the available historical grid')
    if timestamp < pd.Timestamp(artifact['boundaries']['calibration']['target_last']): raise ForecastError('ORIGIN_TOO_EARLY','Origin precedes completion of selection and calibration')
    history=series.loc[:timestamp]; frame=enhanced_features(history,request.horizon_minutes)
    if list(frame.columns)!=generations.RESEARCH_SCHEMA: raise ForecastError('SCHEMA_MISMATCH','Feature schema differs from the generation')
    x=frame.iloc[-1].to_numpy(dtype=float)
    if not np.isfinite(x).all(): raise ForecastError('INSUFFICIENT_HISTORY','Required exact-time history is unavailable')
    model_type=artifact['model_type']
    if model_type not in generations.ORDER: raise ForecastError('INVALID_ARTIFACT','Model type is unsupported')
    value=float(generations._candidate_predictions(model_type,artifact['model'],x.reshape(1,-1),artifact['median'])[0])
    if not np.isfinite(value): raise ForecastError('INVALID_PREDICTION','Model produced a non-finite forecast')
    return {'origin_utc':str(timestamp),'target_utc':str(timestamp+pd.Timedelta(minutes=request.horizon_minutes)), 'mode':'historical replay' if timestamp<series.index[-1] else 'beyond available readings','prediction_w':value,'persistence_w':float(x[0]),'daily_naive_w':float(x[7]),'weekly_naive_w':float(x[8]),'selected_model':model_type,'reliability':forecast_reliability(history,artifact['boundaries']['calibration']['eligible'])}


def verify_generation_code(generation):
    if generation!='research_v1': return
    manifest=generations.validate_generation(generation); source=manifest['configuration']['source_code_sha256']
    paths={'generator':ROOT/'src/forecasting/research_generation.py','feature_builder':ROOT/'src/forecasting/phase3_backtest.py','base_features':ROOT/'src/forecasting/temporal_features.py','calibration':ROOT/'src/forecasting/temporal_train.py'}
    if any(source.get(key)!=fingerprint(path) for key,path in paths.items()): raise ForecastError('STALE_GENERATION','Relevant training or feature code changed; a compatible generation is required')


def verify_research_artifact(generation,request,artifact):
    if generation!='research_v1': return
    manifest=generations.validate_generation(generation); item=manifest['models'][f'{request.building}:{request.horizon_minutes}']
    if artifact.get('training_configuration_sha256')!=manifest.get('configuration_sha256') or item.get('training_configuration_sha256')!=manifest.get('configuration_sha256') or artifact.get('boundaries')!=item.get('boundaries') or artifact.get('validation')!=item.get('validation_metrics') or artifact.get('schema_version')!=1:
        raise ForecastError('INVALID_ARTIFACT','Artifact metadata does not match the generation manifest')


def forecast(request):
    validate_request(request)
    try:
        generation=generations.active_generation() if request.generation=='active' else generations.allowed_generation(request.generation)
        verify_generation_code(generation)
        series,sha=load_raw(request.building)
        artifact=generations.load_artifact(generation,request.building,request.horizon_minutes,sha)
        verify_research_artifact(generation,request,artifact)
        if generation=='phase2':
            try: value=phase2_predict(series,request.building,request.horizon_minutes,artifact,request.origin)
            except ValueError as exc: raise ForecastError('FORECAST_UNAVAILABLE',str(exc)) from exc
        else: value=research_predict(series,request,artifact)
        prediction=float(value['prediction_w']);radii=artifact['radii_w'];threshold=float(artifact['peak_threshold_w'])
        if not np.isfinite(threshold): raise ForecastError('INVALID_ARTIFACT','Invalid peak threshold')
        return ForecastResponse(building=request.building,meter_identity=RAW[request.building],forecast_mode=value['mode'],origin_utc=value['origin_utc'],target_utc=value['target_utc'],horizon_minutes=request.horizon_minutes,prediction_w=prediction,persistence_w=float(value['persistence_w']),daily_naive_w=float(value['daily_naive_w']),weekly_naive_w=float(value['weekly_naive_w']),model_identity=value['selected_model'],model_generation=generation,interval_80_w=[prediction-radii['0.8'],prediction+radii['0.8']],interval_90_w=[prediction-radii['0.9'],prediction+radii['0.9']],calibration_status='empirical; no temporal coverage guarantee',calibration_n=int(artifact['boundaries']['calibration']['eligible']),data_provenance='VERIFIED_TIME_SERIES',reliability=value['reliability'],historical_data=True,peak_threshold_w=threshold,point_exceeds_threshold=prediction>=threshold,interval_90_overlaps_threshold=prediction-radii['0.9']<=threshold<=prediction+radii['0.9'],limitations=['Historical data, no live sensors','No pristine independent test for the final serving generation','Intervals are empirical and may under-cover','Point forecast, not a forecast trajectory'])
    except ForecastError: raise
    except (OSError,ValueError,KeyError,TypeError) as exc:
        raise ForecastError('FORECAST_UNAVAILABLE','Required local data or compatible generation is unavailable; inspect local logs and metadata') from exc


def main():
    p=argparse.ArgumentParser();p.add_argument('--building',required=True);p.add_argument('--horizon-minutes',type=int,required=True);p.add_argument('--origin');p.add_argument('--generation',default='active');args=p.parse_args()
    try: print(json.dumps(asdict(forecast(ForecastRequest(args.building,args.horizon_minutes,args.origin,args.generation))),indent=2,allow_nan=False))
    except ForecastError as exc: print(json.dumps(exc.to_dict()));raise SystemExit(2)
if __name__=='__main__':main()
