"""Direct clock-horizon models with validation selection and independent calibration."""
import argparse, json, os, tempfile, platform
from collections import deque
from pathlib import Path
from datetime import datetime, timezone
import numpy as np
import pandas as pd
import joblib, sklearn
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import HistGradientBoostingRegressor
from .data import ROOT, fingerprint
from .audit import RAW
from .evaluation import metrics, improvement
from .artifacts import atomic_json
from .temporal_features import regular_grid, feature_table, HORIZONS, SCHEMA, SCHEMA_VERSION

MODELS=ROOT/'models/temporal_v1'; WINDOW=100000

def load_raw(building):
    manifest=json.loads((ROOT/'reports/provenance/source_manifest.json').read_text()); decision=json.loads((ROOT/'reports/temporal_admission.json').read_text())['buildings'][building]
    if not manifest['local_archive']['publisher_content_matched'] or not decision['clock_time_admitted']: raise ValueError('Clock-time admission blocked')
    source=ROOT/'data/raw/energy_dataset/energy_dataset'/RAW[building]; sha=manifest['building_files'][building]['sha256']
    if fingerprint(source)!=sha: raise ValueError('Raw meter fingerprint differs from verified archive member')
    chunks=deque(maxlen=2)
    for c in pd.read_csv(source,usecols=['timestamp','power'],chunksize=100000): chunks.append(c)
    raw=pd.concat(chunks,ignore_index=True).tail(WINDOW)
    grid=regular_grid(pd.to_datetime(pd.to_numeric(raw.timestamp,errors='coerce'),unit='s',utc=True,errors='coerce'),pd.to_numeric(raw.power,errors='coerce'))
    return grid,sha

def quantile_radius(residual,coverage):
    r=np.asarray(residual,dtype=float)
    if len(r)<30 or not np.isfinite(r).all(): raise ValueError('Insufficient finite calibration data')
    rank=min(len(r),int(np.ceil((len(r)+1)*coverage)))
    return float(np.partition(np.abs(r),rank-1)[rank-1])

def binary_metrics(actual,pred):
    a=np.asarray(actual,dtype=bool); p=np.asarray(pred,dtype=bool); tp=int((a&p).sum()); fp=int((~a&p).sum()); fn=int((a&~p).sum()); precision=tp/(tp+fp) if tp+fp else None; recall=tp/(tp+fn) if tp+fn else None
    return {'actual_events':int(a.sum()),'predicted_events':int(p.sum()),'true_positives':tp,'precision':precision,'recall':recall,'f1':2*tp/(2*tp+fp+fn) if (2*tp+fp+fn) else None}

def save_model(path,model):
    path.parent.mkdir(parents=True,exist_ok=True); fd,tmp=tempfile.mkstemp(dir=path.parent,suffix='.tmp'); os.close(fd)
    try: joblib.dump(model,tmp); os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def temporal_splits(eligible,n,h):
    a,b,c=int(.60*n),int(.75*n),int(.85*n)
    indices=np.arange(n); targets=indices+h
    return [eligible&(targets<a),eligible&(indices>=a)&(targets<b),eligible&(indices>=b)&(targets<c),eligible&(indices>=c)&(targets<n)]

def run(building,series,sha,h):
    n=len(series); a,b,c=int(.60*n),int(.75*n),int(.85*n)
    xdf=feature_table(series,h); y=series.shift(-h); indices=np.arange(n); targets=indices+h
    eligible=xdf.notna().all(axis=1).to_numpy() & y.notna().to_numpy() & (targets<n)
    masks=temporal_splits(eligible,n,h)
    if min(m.sum() for m in masks)<100: raise ValueError(f'Insufficient eligible samples for {building} {h}m')
    train,val,cal,test=masks; X=xdf.to_numpy(); yy=y.to_numpy(); median=float(np.median(yy[train])); threshold=float(np.quantile(yy[train],.95))
    models={'persistence':None,'training_median':None,'daily_naive':None,'weekly_naive':None,'ridge':make_pipeline(StandardScaler(),Ridge(alpha=10)),'hist_gradient_boosting':HistGradientBoostingRegressor(max_iter=35,max_leaf_nodes=15,l2_regularization=5,random_state=42,early_stopping=False)}
    valid_idx=np.flatnonzero(eligible); XE=X[eligible]; results={}; predictions={}
    for name,model in models.items():
        if model is not None: model.fit(X[train],yy[train])
        pv=XE[:,0] if name=='persistence' else np.full(len(XE),median) if name=='training_median' else XE[:,7] if name=='daily_naive' else XE[:,8] if name=='weekly_naive' else model.predict(XE)
        pred=np.full(n,np.nan); pred[valid_idx]=pv; predictions[name]=pred; results[name]=metrics(yy[val],pred[val])
    selected=min(results,key=lambda k:results[k]['mae']); pred=predictions[selected]
    radii={str(level):quantile_radius(yy[cal]-pred[cal],level) for level in (0.8,0.9)}
    test_metrics={k:metrics(yy[test],v[test]) for k,v in predictions.items()}
    best_naive=min(test_metrics[k]['mae'] for k in ('persistence','training_median','daily_naive','weekly_naive'))
    peak_mask=yy[test]>=threshold; peak_mae=float(np.mean(np.abs(pred[test][peak_mask]-yy[test][peak_mask]))) if peak_mask.any() else None
    bounds={name:{'origin_first':str(series.index[m][0]),'origin_last':str(series.index[m][-1]),'target_first':str(series.index[m][0]+pd.Timedelta(minutes=h)),'target_last':str(series.index[m][-1]+pd.Timedelta(minutes=h)),'eligible':int(m.sum()),'origin_candidates':int(count),'coverage':float(m.sum()/count)} for name,m,count in zip(('train','validation','calibration','test'),masks,(max(0,a-h),max(0,b-a-h),max(0,c-b-h),max(0,n-c-h)))}
    result={'building':building,'horizon_minutes':h,'source_sha256':sha,'source_release':'10.6084/m9.figshare.6007637.v1','feature_schema_version':SCHEMA_VERSION,'feature_schema':SCHEMA,'selected_model':selected,'validation':results,'test':test_metrics,'boundaries':bounds,'grid_rows':n,'missing_grid_power':int(series.isna().sum()),'grid_start':str(series.index[0]),'grid_end':str(series.index[-1]),'relative_to_persistence_percent':improvement(test_metrics[selected]['mae'],test_metrics['persistence']['mae']),'relative_to_best_naive_percent':improvement(test_metrics[selected]['mae'],best_naive),'peak_period_mae_w':peak_mae,'seed':42}
    uncertainty={'calibration_n':int(cal.sum()),'test_n':int(test.sum()),'radii_w':radii,'coverage':{k:float((np.abs(yy[test]-pred[test])<=radius).mean()) for k,radius in radii.items()},'mean_width_w':{k:2*radius for k,radius in radii.items()},'method':'Absolute calibration residual quantile; empirical time-series intervals, no exchangeability guarantee.'}
    peak={'threshold_training_quantile':.95,'threshold_w':threshold,'test_classification':binary_metrics(yy[test]>=threshold,pred[test]>=threshold),'predicted_90_interval_overlaps_threshold_count':int(((pred[test]-radii['0.9']<=threshold)&(pred[test]+radii['0.9']>=threshold)).sum()),'peak_period_mae_w':peak_mae}
    artifact={'artifact_version':1,'mode':'clock_time','building':building,'horizon_minutes':h,'model_type':selected,'model':models[selected],'median':median,'schema':SCHEMA,'schema_version':SCHEMA_VERSION,'source_sha256':sha,'provenance':'VERIFIED_TIME_SERIES','radii_w':radii,'peak_threshold_w':threshold,'boundaries':bounds,'seed':42,'dependency_versions':{'python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__,'scikit_learn':sklearn.__version__,'joblib':joblib.__version__},'validation':results,'test':test_metrics}
    save_model(MODELS/f'{building}_{h}m.joblib',artifact)
    out=ROOT/'reports/temporal_predictions'; out.mkdir(parents=True,exist_ok=True)
    data=pd.DataFrame({'origin_utc':series.index[test].astype(str),'target_utc':(series.index[test]+pd.Timedelta(minutes=h)).astype(str),'actual_w':yy[test],'prediction_w':pred[test],'persistence_w':predictions['persistence'][test],'daily_naive_w':predictions['daily_naive'][test],'weekly_naive_w':predictions['weekly_naive'][test]})
    tmp=out/f'.{building}_{h}.tmp.gz'; data.to_csv(tmp,index=False,compression='gzip'); tmp.replace(out/f'{building}_{h}m.csv.gz')
    return result,uncertainty,peak

def main():
    p=argparse.ArgumentParser(); p.add_argument('--building',choices=list(RAW)); args=p.parse_args()
    admission=json.loads((ROOT/'reports/temporal_admission.json').read_text())['buildings']; buildings=[args.building] if args.building else [b for b in RAW if admission[b]['clock_time_admitted']]
    if not buildings: raise SystemExit('No admitted building')
    results={}; uncertainty={}; peak={}; failures={}; atomic_json(ROOT/'reports/temporal_run_status.json',{'status':'running','requested':buildings})
    for building in buildings:
        try:
            grid,sha=load_raw(building); results[building]={}; uncertainty[building]={}; peak[building]={}
            for h in HORIZONS:
                r,u,k=run(building,grid,sha,h); results[building][str(h)]=r; uncertainty[building][str(h)]=u; peak[building][str(h)]=k
                print(building,h,r['selected_model'],'test MAE',round(r['test'][r['selected_model']]['mae'],2),flush=True)
        except Exception as exc:
            failures[building]=str(exc); print('FAILED',building,str(exc),flush=True)
    protocol='Last 100000 raw observations, explicit UTC minute grid preserving gaps. Direct horizons. 60/15/10/15 train/validation/calibration/test by grid time, crossing origins purged. Validation MAE selects model. Frozen rolling-origin test uses earlier test readings as history. All candidates share eligible cases. Clock-time source: publisher-size/MD5 matched archive and SHA-256 matched local ZIP members.'
    atomic_json(ROOT/'reports/temporal_benchmark.json',{'protocol':protocol,'results':results,'failures':failures}); atomic_json(ROOT/'reports/forecast_uncertainty.json',{'protocol':protocol,'results':uncertainty}); atomic_json(ROOT/'reports/peak_demand_evaluation.json',{'protocol':protocol,'results':peak})
    atomic_json(ROOT/'reports/temporal_run_status.json',{'status':'failed' if failures else 'complete','completed':[b for b in buildings if b not in failures],'failures':failures})
    if failures: raise SystemExit(1)
if __name__=='__main__': main()
