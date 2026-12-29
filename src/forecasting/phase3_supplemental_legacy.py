"""Coverage-only supplemental folds after predeclared folds lacked data.

The data-availability rule is applied before any supplemental model scores are
computed. This exploratory addition is reported separately from the primary run.
"""
import argparse, json, time
from pathlib import Path
import numpy as np
import pandas as pd
from . import phase3_backtest as bt
from .data import ROOT, fingerprint
from .audit import RAW
from .artifacts import atomic_json

OUT=ROOT/'reports/phase3/supplemental'
TARGETS={'boys_hostel':[2016], 'girls_hostel':[2015,2016]}


def load_range(building,expected):
    source=ROOT/'data/raw/energy_dataset/energy_dataset'/RAW[building]
    if fingerprint(source)!=expected: raise ValueError('Raw fingerprint mismatch')
    chunks=[]; lo=pd.Timestamp('2014-09-01',tz='UTC').timestamp(); hi=pd.Timestamp('2017-02-01',tz='UTC').timestamp()
    for c in pd.read_csv(source,usecols=['timestamp','power'],chunksize=100000):
        t=pd.to_numeric(c.timestamp,errors='coerce'); mask=(t>=lo)&(t<hi)
        if mask.any(): chunks.append(pd.DataFrame({'timestamp':t[mask],'power':pd.to_numeric(c.loc[mask,'power'],errors='coerce')}))
    d=pd.concat(chunks,ignore_index=True); ts=pd.to_datetime(d.timestamp,unit='s',utc=True,errors='coerce')
    if ts.isna().any() or ts.duplicated().any() or not ts.is_monotonic_increasing: raise ValueError('Invalid timestamps')
    return pd.Series(d.power.to_numpy(dtype=float),index=pd.DatetimeIndex(ts)).replace([np.inf,-np.inf],np.nan)


def scan(raw,year):
    diagnostics=[]; chosen=None
    for month in range(1,13):
        start=pd.Timestamp(year=year,month=month,day=1,tz='UTC'); bounds=bt.fold_boundaries(start); idx=pd.date_range(bounds['warm_start'],bounds['test_end'],freq='min',inclusive='left',tz='UTC'); grid=raw.reindex(idx)
        x=bt.enhanced_features(grid,1440).to_numpy(); y=grid.shift(-1440).to_numpy(); eligible=np.isfinite(x).all(axis=1)&np.isfinite(y)
        masks,_=bt.masks_for_fold(idx,bounds,1440,eligible); counts=[int(m.sum()) for m in masks]; qualifies=counts[0]>=25 and counts[1]>=25 and counts[2]>=40 and counts[3]>=25
        diagnostics.append({'start_utc':str(start),'counts_1440m':counts,'qualifies':qualifies})
        if qualifies and chosen is None: chosen=start
    return chosen,diagnostics


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--resume',action='store_true'); args=parser.parse_args(); OUT.mkdir(parents=True,exist_ok=True); plan_path=OUT/'coverage_plan.json'
    source=json.loads((ROOT/'reports/provenance/source_manifest.json').read_text()); source_hash={b:source['building_files'][b]['sha256'] for b in TARGETS}
    config={'purpose':'supplement failed coverage only; choose first eligible calendar month within same year from availability, without inspecting supplemental forecast errors','targets':TARGETS,'minimum_1440m_cases':{'train':25,'validation':25,'calibration':40,'test':25},'origin_minutes':bt.ORIGIN_STEP,'source_sha256':source_hash,'base_code_sha256':fingerprint(Path(bt.__file__)),'feature_code_sha256':fingerprint(ROOT/'src/forecasting/temporal_features.py'),'calibration_code_sha256':fingerprint(ROOT/'src/forecasting/temporal_train.py'),'supplement_code_sha256':fingerprint(Path(__file__))}
    digest=bt.config_hash(config)
    if plan_path.exists():
        if not args.resume: raise SystemExit('Supplemental plan exists; use --resume')
        saved=json.loads(plan_path.read_text()); bt.validate_resume(saved,config); plan=saved['plan']
    else:
        plan={}
        for b,years in TARGETS.items():
            raw=load_range(b,source_hash[b]); plan[b]={}
            for year in years:
                chosen,diagnostics=scan(raw,year); plan[b][str(year)]={'selected_start':str(chosen) if chosen is not None else None,'screen':diagnostics}
                print('availability plan',b,year,str(chosen),flush=True)
        atomic_json(plan_path,{'config':config,'config_sha256':digest,'plan':plan,'note':'Availability-only supplemental screening after the initial fixed folds exposed gaps. Results remain exploratory; this is not a new pristine holdout.'})
    atomic_json(OUT/'run_status.json',{'status':'running','config_sha256':digest})
    results=[]; failures={}; starttime=time.monotonic()
    for b,years in TARGETS.items():
        raw=load_range(b,source_hash[b])
        for year in years:
            start=plan[b][str(year)]['selected_start']
            if not start: failures[f'{b}_{year}']='No candidate month satisfied availability rule'; continue
            key=f'coverage_{year}'; bt.FOLDS[key]=start; bounds=bt.fold_boundaries(start); grid=raw.reindex(pd.date_range(bounds['warm_start'],bounds['test_end'],freq='min',inclusive='left',tz='UTC'))
            for h in bt.HORIZONS:
                path=OUT/'checkpoints'/b/f'{year}_{h}.json'
                if path.exists(): saved=json.loads(path.read_text()); bt.validate_resume(saved,config); r=saved['result']
                else: r=bt.run_fold(grid,b,key,h,source_hash[b]); atomic_json(path,{'config_sha256':digest,'result':r})
                results.append(r); print('supplement',b,year,h,r['status'],r.get('selected_model',''),flush=True)
    summary=[]
    for r in results:
        if r['status']=='complete':
            m=r['test'][r['selected_model']]; summary.append({'building':r['building'],'fold':r['fold'],'horizon_minutes':r['horizon'],'selected_model':r['selected_model'],'test_n':m['n'],'mae_w':m['mae'],'rmse_w':m['rmse'],'persistence_mae_w':r['test']['persistence']['mae'],'daily_mae_w':r['test']['daily_naive']['mae'],'weekly_mae_w':r['test']['weekly_naive']['mae'],'persistence_skill_percent':r['persistence_skill_percent'],'coverage':r['counts']['test']['coverage']})
    pd.DataFrame(summary).to_csv(OUT/'fold_metrics.csv',index=False)
    compact=[{k:v for k,v in r.items() if k!='peak_predictions'} for r in results]
    atomic_json(OUT/'results.json',{'config_sha256':digest,'results':compact,'failures':failures,'expected':15,'completed':len(summary),'status':'complete' if len(summary)==15 and not failures else 'partial','elapsed_seconds':round(time.monotonic()-starttime,2),'note':'Supplemental folds were chosen based only on availability, after fixed folds failed. They do not replace fixed-fold results and are exploratory.'})
    atomic_json(OUT/'run_status.json',{'status':'complete' if len(summary)==15 and not failures else 'partial','config_sha256':digest,'completed':len(summary),'expected':15,'failures':failures})
    if len(summary)!=15 or failures: raise SystemExit('Supplemental run partial')
if __name__=='__main__': main()
