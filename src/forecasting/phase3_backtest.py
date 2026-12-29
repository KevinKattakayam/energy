"""Reproducible sampled historical folds; writes only reports/phase3.

All choices (dates, candidate models and 60-minute origin sampling) are fixed
before scores are computed. Raw meter data and Phase 2 artifacts are read-only.
"""
import argparse
import hashlib
import json
import os
import platform
import resource
import time
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import HistGradientBoostingRegressor, HistGradientBoostingClassifier
from sklearn.linear_model import Ridge, LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import average_precision_score, roc_auc_score, brier_score_loss

from .audit import RAW
from .artifacts import atomic_json
from .data import ROOT, fingerprint
from .temporal_features import feature_table, HORIZONS
from .temporal_train import quantile_radius

OUT=ROOT/'reports/phase3'
BUILDINGS=('boys_hostel','girls_hostel','academic','library','dining_hall','facilities')
FOLDS={'winter_2015':'2015-02-01T00:00:00Z','monsoon_2016':'2016-07-01T00:00:00Z','autumn_2017':'2017-11-01T00:00:00Z'}
ORIGIN_STEP=60
MIN_SAMPLES=25
PEAK_HORIZONS=(60,360)
MODEL_ORDER=('persistence','training_median','moving_mean_60m','daily_naive','weekly_naive','seasonal_blend','time_of_week_median','ridge_recent','ridge_recent_seasonal','ridge_all','residual_ridge','hist_gradient_boosting')


def fold_boundaries(start):
    t=pd.Timestamp(start)
    if t.tzinfo is None: raise ValueError('Fold start requires timezone')
    t=t.tz_convert('UTC')
    return {'warm_start':t-pd.Timedelta(days=98),'train_start':t-pd.Timedelta(days=91),'validation_start':t-pd.Timedelta(days=21),'calibration_start':t-pd.Timedelta(days=7),'test_start':t,'test_end':t+pd.Timedelta(days=14)}


def masks_for_fold(index,bounds,horizon,eligible,step=ORIGIN_STEP):
    if horizon not in HORIZONS or step<=0: raise ValueError('Unsupported horizon or sampling')
    target=index+pd.Timedelta(minutes=horizon)
    sampled=(index.asi8//60_000_000_000)%step==0
    borders=[bounds['train_start'],bounds['validation_start'],bounds['calibration_start'],bounds['test_start'],bounds['test_end']]
    masks=[]; candidates=[]
    for lo,hi in zip(borders,borders[1:]):
        domain=sampled & (index>=lo) & (target<hi)
        candidates.append(domain); masks.append(domain & eligible)
    return masks,candidates


def enhanced_features(series,h):
    f=feature_table(series,h)
    f['lag_5m']=series.shift(5); f['lag_15m']=series.shift(15); f['lag_180m']=series.shift(180)
    f['change_1m']=series-series.shift(1); f['change_60m']=series-series.shift(60)
    f['rolling_min_60m']=series.rolling(60,min_periods=60).min(); f['rolling_max_60m']=series.rolling(60,min_periods=60).max()
    f['rolling_mean_360m']=series.rolling(360,min_periods=360).mean()
    return f


def calculate_metrics(actual,prediction,scale):
    y=np.asarray(actual,dtype=float); p=np.asarray(prediction,dtype=float)
    if y.ndim!=1 or len(y)==0 or y.shape!=p.shape or not np.isfinite(y).all() or not np.isfinite(p).all(): raise ValueError('Invalid evaluation vectors')
    e=p-y; ae=np.abs(e); denom=float(np.abs(y).sum())
    return {'n':len(y),'mae':float(ae.mean()),'rmse':float(np.sqrt(np.mean(e**2))),'median_ae':float(np.median(ae)),'bias':float(e.mean()),'wape':float(ae.sum()/denom) if denom else None,'mase':float(ae.mean()/scale) if scale and np.isfinite(scale) else None}


def interval_metrics(actual,lower,upper,nominal):
    y=np.asarray(actual,dtype=float); lo=np.asarray(lower,dtype=float); hi=np.asarray(upper,dtype=float)
    if not len(y) or y.shape!=lo.shape or y.shape!=hi.shape or not np.isfinite(y).all() or not np.isfinite(lo).all() or not np.isfinite(hi).all() or (lo>hi).any() or not 0<nominal<1: raise ValueError('Invalid interval')
    width=hi-lo; alpha=1-nominal
    score=width+2/alpha*np.maximum(lo-y,0)+2/alpha*np.maximum(y-hi,0)
    return {'n':len(y),'coverage':float(np.mean((y>=lo)&(y<=hi))),'mean_width':float(width.mean()),'median_width':float(np.median(width)),'interval_score':float(score.mean())}


def build_intervals(cal_residual,pred,cal_regime,test_regime,nominal):
    residual=np.asarray(cal_residual,dtype=float); prediction=np.asarray(pred,dtype=float)
    if len(residual)<40 or not np.isfinite(residual).all(): raise ValueError('Insufficient calibration')
    radius=quantile_radius(residual,nominal); alpha=1-nominal
    lo,hi=np.quantile(residual,[alpha/2,1-alpha/2])
    recent=quantile_radius(residual[-max(40,len(residual)//2):],nominal)
    conditional=np.empty(len(prediction)); fallback=0
    for group in (False,True):
        group_res=residual[np.asarray(cal_regime)==group]
        r=quantile_radius(group_res,nominal) if len(group_res)>=40 else radius
        fallback+=int((np.asarray(test_regime)==group).sum()) if len(group_res)<40 else 0
        conditional[np.asarray(test_regime)==group]=r
    return {'global_absolute':(prediction-radius,prediction+radius,0), 'asymmetric':(prediction+lo,prediction+hi,0), 'recent_absolute':(prediction-recent,prediction+recent,0), 'load_regime_absolute':(prediction-conditional,prediction+conditional,fallback)}


def point_event_metrics(y,prob,threshold):
    y=np.asarray(y,dtype=bool); p=np.asarray(prob,dtype=float)
    if not len(y) or y.shape!=p.shape or not np.isfinite(p).all() or (p<0).any() or (p>1).any(): raise ValueError('Invalid event probabilities')
    decision=p>=threshold; tp=int((y&decision).sum()); fp=int((~y&decision).sum()); fn=int((y&~decision).sum()); tn=int((~y&~decision).sum());
    return {'n':len(y),'positive':int(y.sum()),'negative':int((~y).sum()),'tp':tp,'fp':fp,'fn':fn,'tn':tn,'precision':tp/(tp+fp) if tp+fp else None,'recall':tp/(tp+fn) if tp+fn else None,'f1':2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None,'false_alarm_rate':fp/(fp+tn) if fp+tn else None,'missed_event_rate':fn/(fn+tp) if fn+tp else None,'pr_auc':float(average_precision_score(y,p)) if y.any() else None,'roc_auc':float(roc_auc_score(y,p)) if y.any() and (~y).any() else None,'brier':float(brier_score_loss(y,p))}


def window_event(series,origin,horizon,threshold):
    """An event strictly after origin through t+h; unknown if any minute missing."""
    if horizon<=0: raise ValueError('Positive horizon required')
    window=series.iloc[origin+1:origin+horizon+1]
    if len(window)!=horizon or not np.isfinite(window.to_numpy()).all(): return None
    return bool((window.to_numpy()>=threshold).any())


def select_threshold(y,prob):
    y=np.asarray(y,dtype=bool)
    if not y.any() or y.all(): return None
    scores=[]
    for t in (0.2,0.3,0.4,0.5,0.6,0.7,0.8):
        d=np.asarray(prob)>=t; tp=int((d&y).sum()); fp=int((d&~y).sum()); fn=int((~d&y).sum()); scores.append((2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0,t))
    return max(scores,key=lambda item:(item[0],-abs(item[1]-.5)))[1]


def profile_from_training(index,values,train_mask,h):
    target=(index+pd.Timedelta(minutes=h)).tz_convert('Asia/Kolkata')
    key=np.asarray(target.dayofweek*1440+target.hour*60+target.minute)
    frame=pd.DataFrame({'key':key[train_mask], 'y':values[train_mask]})
    profile=frame.groupby('key').y.median(); fallback=float(np.median(values[train_mask]))
    return pd.Series(key).map(profile).fillna(fallback).to_numpy()


def choose_candidate(validation_metrics):
    best=min(v['mae'] for v in validation_metrics.values()); cutoff=best*1.01
    return next(name for name in MODEL_ORDER if name in validation_metrics and validation_metrics[name]['mae']<=cutoff+1e-12)


def evaluate_peak(X,y,predictions,train,val,cal,test,threshold,index,h):
    labels=y>=threshold; counts={k:{'positive':int(labels[m].sum()),'negative':int(m.sum()-labels[m].sum())} for k,m in zip(('train','validation','calibration','test'),(train,val,cal,test))}
    out={'target':'point exceedance at exactly t+h','window_event':'not benchmarked; distinct target requires all future minutes observed','threshold_w':threshold,'prevalence':counts,'models':{},'selected_classifier':None,'selected_decision_threshold':None,'selection':'validation PR-AUC; decision threshold validation F1 from fixed grid; no probability calibration'}
    event_probs={}; prevalence=float(labels[train].mean())
    event_probs['training_prevalence']=np.full(int(test.sum()),prevalence)
    event_probs['current_state']=(X[test,0]>=threshold).astype(float)
    event_probs['daily_seasonal_event']=(X[test,7]>=threshold).astype(float)
    event_probs['point_forecast_warning']=(predictions[test]>=threshold).astype(float)
    selected_prob=None
    if min(counts['train']['positive'],counts['train']['negative'])>=10 and min(counts['validation']['positive'],counts['validation']['negative'])>=2:
        fits={'logistic':make_pipeline(StandardScaler(),LogisticRegression(max_iter=400,class_weight='balanced',random_state=42)), 'hist_classifier':HistGradientBoostingClassifier(max_iter=35,max_leaf_nodes=15,l2_regularization=5,random_state=42,early_stopping=False)}
        candidates={}
        for name,model in fits.items():
            model.fit(X[train],labels[train]); pv=model.predict_proba(X[val])[:,1]
            candidates[name]=(float(average_precision_score(labels[val],pv)),model,pv)
        name=max(candidates,key=lambda k:candidates[k][0]); _,model,pv=candidates[name]; chosen=select_threshold(labels[val],pv)
        selected_prob=model.predict_proba(X[test])[:,1]; event_probs[name]=selected_prob
        out['selected_classifier']=name; out['selected_decision_threshold']=chosen; out['validation_pr_auc']={k:float(v[0]) for k,v in candidates.items()}
    for name,p in event_probs.items():
        cutoff=out['selected_decision_threshold'] if name==out['selected_classifier'] else .5
        out['models'][name]=point_event_metrics(labels[test],p,cutoff)
    records=[{'origin_utc':str(t),'target_utc':str(t+pd.Timedelta(minutes=h)),'actual_event':int(a),'selected_probability':float(p) if selected_prob is not None else None} for t,a,p in zip(index[test],labels[test],selected_prob if selected_prob is not None else np.full(int(test.sum()),np.nan))]
    return out,records


def run_fold(series,building,fold,h,source_sha):
    bounds=fold_boundaries(FOLDS[fold]); n=len(series); table=enhanced_features(series,h); target=series.shift(-h).to_numpy(); X=table.to_numpy(); valid_features=np.isfinite(X).all(axis=1); valid_target=np.isfinite(target); eligible=valid_features&valid_target
    masks,domains=masks_for_fold(series.index,bounds,h,eligible); train,val,cal,test=masks
    if min(int(m.sum()) for m in masks)<MIN_SAMPLES: return {'status':'insufficient_data','counts':{n:int(m.sum()) for n,m in zip(('train','validation','calibration','test'),masks)},'building':building,'fold':fold,'horizon':h}
    if int(cal.sum())<40: return {'status':'insufficient_calibration','building':building,'fold':fold,'horizon':h,'calibration_n':int(cal.sum())}
    median=float(np.median(target[train])); scale=float(np.mean(np.abs(X[train,0]-X[train,3]))); threshold=float(np.quantile(target[train],.95)); median_load=float(np.median(X[train,0]));
    where=np.flatnonzero(eligible); xx=X[eligible]; pred={};
    basics={'persistence':xx[:,0],'training_median':np.full(len(xx),median),'moving_mean_60m':xx[:,5],'daily_naive':xx[:,7],'weekly_naive':xx[:,8],'seasonal_blend':.5*(xx[:,7]+xx[:,8])}
    profile=profile_from_training(series.index,target,train,h); basics['time_of_week_median']=profile[eligible]
    for name,v in basics.items():
        vec=np.full(n,np.nan); vec[where]=v; pred[name]=vec
    recent_cols=[0,1,2,5,6,13,14,15,16,17,18,19,20]
    all_cols=list(range(X.shape[1]))
    for name,cols in (('ridge_recent',recent_cols),('ridge_recent_seasonal',recent_cols+[3,4,7,8]),('ridge_all',all_cols),('residual_ridge',all_cols)):
        model=make_pipeline(StandardScaler(),Ridge(alpha=10)); output=target[train]-X[train,7] if name=='residual_ridge' else target[train]; model.fit(X[train][:,cols],output); values=model.predict(xx[:,cols]);
        if name=='residual_ridge': values=values+xx[:,7]
        vec=np.full(n,np.nan); vec[where]=values; pred[name]=vec
    model=HistGradientBoostingRegressor(max_iter=35,max_leaf_nodes=15,l2_regularization=5,random_state=42,early_stopping=False); model.fit(X[train],target[train]); vec=np.full(n,np.nan);vec[where]=model.predict(xx);pred['hist_gradient_boosting']=vec
    val_results={name:calculate_metrics(target[val],v[val],scale) for name,v in pred.items()}; selected=choose_candidate(val_results)
    naive_names=('persistence','training_median','moving_mean_60m','daily_naive','weekly_naive','seasonal_blend','time_of_week_median'); best_naive=min(naive_names,key=lambda name:val_results[name]['mae']); best_seasonal=min(('daily_naive','weekly_naive','seasonal_blend'),key=lambda name:val_results[name]['mae'])
    test_results={name:calculate_metrics(target[test],v[test],scale) for name,v in pred.items()}; selected_mae=test_results[selected]['mae']; pers=test_results['persistence']['mae']; baseline=test_results[best_naive]['mae']; seasonal=test_results[best_seasonal]['mae']
    counts={}
    for part,mask,domain in zip(('train','validation','calibration','test'),masks,domains):
        counts[part]={'candidate_origins':int(domain.sum()),'eligible':int(mask.sum()),'missing_target':int((domain&~valid_target).sum()),'missing_feature_with_target':int((domain&valid_target&~valid_features).sum()),'coverage':float(mask.sum()/domain.sum()) if domain.any() else None}
    intervals={}
    for level in (.8,.9):
        intervals[str(level)]={}
        for strategy,(lower,upper,fallback) in build_intervals(target[cal]-pred[selected][cal],pred[selected][test],X[cal,0]>=median_load,X[test,0]>=median_load,level).items():
            metric=interval_metrics(target[test],lower,upper,level);metric['fallback_cases']=fallback;metric['by_current_load_regime']={}
            for group,label in ((False,'below_training_median'),(True,'at_or_above_training_median')):
                mask=(X[test,0]>=median_load)==group
                metric['by_current_load_regime'][label]=interval_metrics(target[test][mask],lower[mask],upper[mask],level) if mask.any() else None
            intervals[str(level)][strategy]=metric
    event,records=(evaluate_peak(X,target,pred[selected],train,val,cal,test,threshold,series.index,h) if h in PEAK_HORIZONS else (None,[]))
    info={'status':'complete','building':building,'fold':fold,'horizon':h,'source_sha256':source_sha,'boundaries':{k:str(v) for k,v in bounds.items()},'counts':counts,'selected_model':selected,'best_naive_validation_selected':best_naive,'best_seasonal_validation_selected':best_seasonal,'selection_policy':'first candidate within 1% of minimum validation MAE in fixed complexity order','validation':val_results,'test':test_results,'persistence_skill_percent':float(100*(pers-selected_mae)/pers) if pers else None,'naive_skill_percent':float(100*(baseline-selected_mae)/baseline) if baseline else None,'seasonal_skill_percent':float(100*(seasonal-selected_mae)/seasonal) if seasonal else None,'training_mase_scale':scale if scale else None,'threshold_w':threshold,'uncertainty':intervals,'peak':event,'peak_predictions':records}
    return info


def load_building(building,expected_sha):
    source=ROOT/'data/raw/energy_dataset/energy_dataset'/RAW[building]
    if fingerprint(source)!=expected_sha: raise ValueError('Source fingerprint mismatch')
    lo=min(fold_boundaries(v)['warm_start'] for v in FOLDS.values()); hi=max(fold_boundaries(v)['test_end'] for v in FOLDS.values()); chunks=[]
    for chunk in pd.read_csv(source,usecols=['timestamp','power'],chunksize=100000):
        ts=pd.to_numeric(chunk.timestamp,errors='coerce'); valid=(ts>=lo.timestamp())&(ts<hi.timestamp());
        if valid.any(): chunks.append(pd.DataFrame({'timestamp':ts[valid], 'power':pd.to_numeric(chunk.loc[valid,'power'],errors='coerce')}))
    if not chunks: raise ValueError('No raw observations in requested folds')
    raw=pd.concat(chunks,ignore_index=True); times=pd.to_datetime(raw.timestamp,unit='s',utc=True,errors='coerce')
    if times.isna().any() or times.duplicated().any() or not times.is_monotonic_increasing: raise ValueError('Invalid or unordered raw timestamps')
    if (times.dt.second!=0).any() or (times.dt.microsecond!=0).any(): raise ValueError('Raw timestamps not aligned to minute')
    return pd.Series(raw.power.to_numpy(dtype=float),index=pd.DatetimeIndex(times)).replace([np.inf,-np.inf],np.nan)


def grid_for_fold(raw,fold):
    bounds=fold_boundaries(FOLDS[fold]); idx=pd.date_range(bounds['warm_start'],bounds['test_end'],freq='min',inclusive='left',tz='UTC')
    return raw.reindex(idx)


def make_config():
    manifest=json.loads((ROOT/'reports/provenance/source_manifest.json').read_text()); admission=json.loads((ROOT/'reports/temporal_admission.json').read_text())['buildings']
    if not manifest['local_archive']['publisher_content_matched'] or any(not admission[b]['clock_time_admitted'] for b in BUILDINGS): raise ValueError('Provenance admission missing')
    return {'version':1,'source_sha256':{b:manifest['building_files'][b]['sha256'] for b in BUILDINGS},'fold_test_start_utc':FOLDS,'horizons_minutes':list(HORIZONS),'origin_sampling_minutes':ORIGIN_STEP,'train_days':70,'validation_days':14,'calibration_days':7,'test_days':14,'warmup_days':7,'candidate_order':MODEL_ORDER,'peak_horizons':PEAK_HORIZONS,'code_sha256':fingerprint(Path(__file__)),'feature_code_sha256':fingerprint(ROOT/'src/forecasting/temporal_features.py'),'calibration_code_sha256':fingerprint(ROOT/'src/forecasting/temporal_train.py'),'raw_mapping':{b:RAW[b] for b in BUILDINGS},'dependency_versions':{'python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__,'sklearn':sklearn.__version__},'seed':42}


def config_hash(config):
    return hashlib.sha256(json.dumps(config,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def validate_resume(existing,config):
    if existing.get('config_sha256')!=config_hash(config): raise ValueError('Resume fingerprint mismatch; use a new output directory or restore original code/config/data')


def available_memory_kib():
    with open('/proc/meminfo') as f:
        for line in f:
            if line.startswith('MemAvailable:'): return int(line.split()[1])
    return None


def publish_results(results,config,config_sha,start,failures):
    rows=[]; model_rows=[]; intervals=[]; peak_rows=[]; predictions=[]
    for r in results:
        if r['status']!='complete': continue
        selected=r['selected_model']; score=r['test'][selected]; row={'building':r['building'],'fold':r['fold'],'horizon_minutes':r['horizon'],'test_n':score['n'],'selected_model':selected,'mae_w':score['mae'],'rmse_w':score['rmse'],'median_ae_w':score['median_ae'],'bias_w':score['bias'],'wape':score['wape'],'mase':score['mase'],'persistence_mae_w':r['test']['persistence']['mae'],'daily_mae_w':r['test']['daily_naive']['mae'],'weekly_mae_w':r['test']['weekly_naive']['mae'],'best_naive_validation_selected':r['best_naive_validation_selected'],'best_seasonal_validation_selected':r['best_seasonal_validation_selected'],'persistence_skill_percent':r['persistence_skill_percent'],'seasonal_skill_percent':r['seasonal_skill_percent'],'forecast_coverage':r['counts']['test']['coverage']}
        rows.append(row)
        for name,metric in r['test'].items(): model_rows.append({'building':r['building'],'fold':r['fold'],'horizon_minutes':r['horizon'],'model':name,'validation_mae_w':r['validation'][name]['mae'],'test_mae_w':metric['mae'],'test_rmse_w':metric['rmse'],'test_n':metric['n'],'selected':name==selected})
        for level,strategies in r['uncertainty'].items():
            for strategy,metrics in strategies.items(): intervals.append({'building':r['building'],'fold':r['fold'],'horizon_minutes':r['horizon'],'nominal':float(level),'strategy':strategy,**metrics})
        if r['peak']:
            peak_rows.append({'building':r['building'],'fold':r['fold'],'horizon_minutes':r['horizon'],**r['peak']})
            predictions.extend([{'building':r['building'],'fold':r['fold'],'horizon_minutes':r['horizon'],**p} for p in r['peak_predictions']])
    frame=pd.DataFrame(rows); OUT.mkdir(parents=True,exist_ok=True)
    frame.to_csv(OUT/'fold_metrics.csv',index=False); pd.DataFrame(model_rows).to_csv(OUT/'model_comparison.csv',index=False); pd.DataFrame(predictions).to_csv(OUT/'peak_event_predictions.csv',index=False)
    summary=[]
    if len(frame):
        for (b,h),g in frame.groupby(['building','horizon_minutes'],sort=False):
            wins=int((g.persistence_skill_percent>1e-9).sum()); losses=int((g.persistence_skill_percent< -1e-9).sum()); ties=len(g)-wins-losses
            summary.append({'building':b,'horizon_minutes':int(h),'folds':len(g),'test_n':int(g.test_n.sum()),'mean_fold_mae_w':float(g.mae_w.mean()),'min_fold_mae_w':float(g.mae_w.min()),'max_fold_mae_w':float(g.mae_w.max()),'mean_fold_persistence_skill_percent':float(g.persistence_skill_percent.mean()),'folds_improving':wins,'folds_underperforming':losses,'folds_tied':ties,'selected_models':','.join(g.selected_model)})
    pd.DataFrame(summary).to_csv(OUT/'backtest_summary.csv',index=False)
    compact=[{k:v for k,v in r.items() if k not in ('peak_predictions','uncertainty','peak')} for r in results]
    atomic_json(OUT/'backtest_results.json',{'protocol':'Exploratory sampled rolling-origin test folds; prior historical results already inspected, so no pristine final holdout. No model is refit on test data.','config_sha256':config_sha,'results':compact,'failures':failures})
    atomic_json(OUT/'forecast_stability.json',{'unit':'per-building and horizon, unweighted mean across predeclared folds','summary':summary})
    ablation=[{'building':r['building'],'fold':r['fold'],'horizon':r['horizon'],'test_mae_w':{k:r['test'][k]['mae'] for k in ('persistence','ridge_recent','ridge_recent_seasonal','ridge_all','residual_ridge')}} for r in results if r['status']=='complete']
    atomic_json(OUT/'ablation_results.json',{'scope':'All completed folds, horizons and buildings; same eligible test cases. Descriptive comparisons; ablation test metrics do not select a model.','results':ablation})
    atomic_json(OUT/'uncertainty_comparison.json',{'protocol':'All four interval strategies predeclared; fit only on independent calibration, no test-tuned width. Conditional fallback below 40 calibration cases. Temporal dependence precludes coverage guarantees.','results':intervals})
    atomic_json(OUT/'peak_event_benchmark.json',{'protocol':'Point event y(t+h)>=training 95th percentile; 60 and 360 minutes only. Window event is a different target and not benchmarked. Classifier/model and threshold chosen on validation only. Classifier probabilities uncalibrated; no operational reliability claimed.','results':peak_rows})
    atomic_json(OUT/'reliability_analysis.json',{'policy':'Eligibility requires origin observation, exact target and all causal historical features; a full 60-minute and 360-minute history plus daily/weekly references. At least 40 independent calibration residuals required. Source fingerprint checked before run. No numerical confidence score.','results':[{'building':r['building'],'fold':r['fold'],'horizon':r['horizon'],'counts':r.get('counts',{}),'status':r['status']} for r in results]})
    excluded=[{'building':r['building'],'fold':r['fold'],'horizon':r['horizon'],'reason':r['status']} for r in results if r['status']!='complete']
    status='complete' if not failures and not excluded and len(results)==len(BUILDINGS)*len(FOLDS)*len(HORIZONS) else 'partial'
    atomic_json(OUT/'backtest_manifest.json',{'status':status,'config':config,'config_sha256':config_sha,'expected_combinations':len(BUILDINGS)*len(FOLDS)*len(HORIZONS),'completed_combinations':len(rows),'excluded':excluded,'failures':failures,'elapsed_seconds':round(time.monotonic()-start,2),'max_rss_mib':round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1),'available_memory_kib_at_finish':available_memory_kib(),'note':'No pristine holdout; all folds are retrospective exploration. Resume requires matching code/config/dependencies/input fingerprints.'})
    return status


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--resume',action='store_true'); args=parser.parse_args(); start=time.monotonic(); config=make_config(); digest=config_hash(config); manifest_path=OUT/'backtest_manifest.json'
    OUT.mkdir(parents=True,exist_ok=True)
    if manifest_path.exists():
        if not args.resume: raise SystemExit('Existing Phase 3 manifest: use --resume; refusing overwrite')
        validate_resume(json.loads(manifest_path.read_text()),config)
    atomic_json(manifest_path,{'status':'running','config':config,'config_sha256':digest,'expected_combinations':len(BUILDINGS)*len(FOLDS)*len(HORIZONS)})
    results=[]; failures={}
    for building in BUILDINGS:
        try:
            mem=available_memory_kib()
            if mem is not None and mem<700*1024: raise MemoryError(f'Host memory pressure: {mem} KiB available')
            raw=load_building(building,config['source_sha256'][building])
            for fold in FOLDS:
                grid=grid_for_fold(raw,fold)
                for h in HORIZONS:
                    path=OUT/'checkpoints'/building/f'{fold}_{h}m.json'
                    if path.exists():
                        saved=json.loads(path.read_text()); validate_resume(saved,config); r=saved['result']
                    else:
                        r=run_fold(grid,building,fold,h,config['source_sha256'][building]); atomic_json(path,{'config_sha256':digest,'result':r})
                    results.append(r); print(building,fold,h,r['status'],r.get('selected_model',''),flush=True)
            del raw,grid
        except Exception as exc:
            failures[building]=f'{type(exc).__name__}: {exc}'; print('FAILED',building,failures[building],flush=True)
    status=publish_results(results,config,digest,start,failures)
    if status!='complete': raise SystemExit('Backtest incomplete; inspect manifest and use --resume')
if __name__=='__main__': main()
