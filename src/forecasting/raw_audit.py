"""Bounded per-building raw quality and raw-versus-processed comparison."""
from collections import Counter
import numpy as np
import pandas as pd
from .data import ROOT, BUILDINGS, fingerprint
from .audit import RAW
from .raw_ingestion import iter_raw
from .artifacts import atomic_json

RAWROOT=ROOT/'data/raw/energy_dataset/energy_dataset'

def investigate(building):
    path=RAWROOT/RAW[building]; arrays=[]; ts=[]; v=[]; c=[]; pf=[]
    for chunk in iter_raw(path,building,timezone='Asia/Kolkata'):
        arrays.append(chunk.power_w.to_numpy()); ts.append(pd.to_numeric(chunk.original_timestamp,errors='coerce').to_numpy(dtype=float))
        if building=='lecture_hall':
            v.append(pd.to_numeric(chunk.voltage,errors='coerce').to_numpy()); c.append(pd.to_numeric(chunk.current,errors='coerce').to_numpy()); pf.append(pd.to_numeric(chunk.power_factor,errors='coerce').to_numpy())
    p=np.concatenate(arrays); t=np.concatenate(ts); n=len(p); finite=np.isfinite(p); valid_t=np.isfinite(t)
    dt=np.diff(t); diffs=Counter(dt[np.isfinite(dt)].tolist()); top=[{'seconds':float(x),'count':int(y)} for x,y in diffs.most_common(12)]
    z=finite & (p==0); starts=np.flatnonzero(z & np.r_[True,~z[:-1]]); ends=np.flatnonzero(z & np.r_[~z[1:],True]); lengths=ends-starts+1
    longest=int(lengths.max()) if len(lengths) else 0
    status='MEASUREMENT_UNCERTAIN' if building=='lecture_hall' else 'SOURCE_VERIFIED_CONTENT_UNCONFIRMED'
    q25,q50,q75=np.quantile(p[finite],[.25,.5,.75]) if finite.any() else (np.nan,np.nan,np.nan)
    upper=q75+10*(q75-q25)
    quality={'descriptive_outlier_screen':{'method':'Q3 + 10 * IQR, descriptive only; no engineering rating or fault inference','upper_w':float(upper) if np.isfinite(upper) else None,'count_above_upper':int((p[finite]>upper).sum())},'meter_file':path.name,'source_sha256':fingerprint(path),'file_size_bytes':path.stat().st_size,'rows':n,'timestamp_unit':'unix seconds','display_timezone':'Asia/Kolkata','unit':'W','invalid_timestamps':int((~valid_t).sum()),'duplicate_timestamps':int(len(t[valid_t])-len(np.unique(t[valid_t]))),'out_of_order_pairs':int((dt<0).sum()),'interval_seconds_top':top,'gaps_over_60s':int((dt>60).sum()),'missing_minutes_from_gaps':int(np.maximum(np.floor(dt[np.isfinite(dt)]/60)-1,0).sum()),'non_minute_or_fractional_intervals':int((np.isfinite(dt)&(dt!=60)).sum()),'missing_or_nonfinite_power':int((~finite).sum()),'zero_power_count':int(z.sum()),'negative_power_count':int((finite & (p<0)).sum()),'min_power_w':float(np.min(p[finite])) if finite.any() else None,'max_power_w':float(np.max(p[finite])) if finite.any() else None,'max_identical_consecutive_values':int(np.max(np.diff(np.r_[0, np.flatnonzero(p[1:]!=p[:-1])+1,n]))),'longest_zero_run':longest,'min_timestamp_utc':str(pd.to_datetime(np.min(t[valid_t]),unit='s',utc=True)) if valid_t.any() else None,'max_timestamp_utc':str(pd.to_datetime(np.max(t[valid_t]),unit='s',utc=True)) if valid_t.any() else None,'admission_status':status,'clock_time_admitted':False}
    proc=pd.read_csv(ROOT/'data/processed'/f'{building}_complete.csv',usecols=['power']).power.to_numpy(dtype=float); m=len(proc)
    tail=p[-m:] if n>=m else np.array([]); equal=np.isclose(tail,proc,rtol=0,atol=1e-8,equal_nan=True) if len(tail)==m else np.array([],dtype=bool)
    # Candidate contiguous runs checked against first, middle and last values before full exact comparison.
    candidates=np.flatnonzero(np.isclose(p[:n-m+1],proc[0],rtol=0,atol=1e-8,equal_nan=True)) if n>=m else np.array([],dtype=int)
    if len(candidates):
        candidates=candidates[np.isclose(p[candidates+m//2],proc[m//2],rtol=0,atol=1e-8,equal_nan=True)&np.isclose(p[candidates+m-1],proc[-1],rtol=0,atol=1e-8,equal_nan=True)]
    if np.ptp(proc)==0 and np.isfinite(proc).all():
        different=~np.isclose(p,proc[0],rtol=0,atol=1e-8,equal_nan=True); cumulative=np.r_[0,np.cumsum(different)]; matching=np.flatnonzero(cumulative[m:]-cumulative[:-m]==0)
    else:
        matching=np.array([i for i in candidates if np.isclose(p[i:i+m],proc,rtol=0,atol=1e-8,equal_nan=True).all()],dtype=int)
    comparison={'processed_rows':m,'tolerance_w_absolute':1e-8,'relative_tolerance':0,'raw_tail_start_index':int(n-m),'raw_tail_positionwise_matches':int(equal.sum()),'raw_tail_positionwise_mismatches':int(len(equal)-equal.sum()),'full_contiguous_match_count':int(len(matching)),'first_contiguous_match_raw_index':int(matching[0]) if len(matching) else None,'last_contiguous_match_raw_index':int(matching[-1]) if len(matching) else None,'tail_timestamps_utc':[str(pd.to_datetime(t[-m],unit='s',utc=True)),str(pd.to_datetime(t[-1],unit='s',utc=True))] if n>=m else None,'method':'Positionwise comparison to raw tail plus complete contiguous raw sequence search; absolute tolerance 1e-8 W, no relative tolerance. Does not establish alternate noncontiguous mappings.'}
    lecture=None
    if building=='lecture_hall':
        i=int(np.argmax(lengths)); nonzero=finite & (p!=0); years=pd.to_datetime(t,unit='s',utc=True,errors='coerce').year.to_numpy(); annual={}
        for yr in sorted(set(years[np.isfinite(years)])):
            mask=years==yr; annual[str(int(yr))]={'rows':int(mask.sum()),'zero':int((mask&z).sum()),'nonzero':int((mask&nonzero).sum())}
        voltage=np.concatenate(v); current=np.concatenate(c); powerfactor=np.concatenate(pf)
        def summary(x, mask):
            q=x[mask&np.isfinite(x)]; return {'finite_count':len(q),'median':float(np.median(q)) if len(q) else None,'nonzero_count':int((q!=0).sum())}
        lecture={'zero_count':int(z.sum()),'nonzero_count':int(nonzero.sum()),'longest_zero_run_observations':longest,'longest_zero_run_start_utc':str(pd.to_datetime(t[starts[i]],unit='s',utc=True)),'longest_zero_run_end_utc':str(pd.to_datetime(t[ends[i]],unit='s',utc=True)),'first_nonzero_utc':str(pd.to_datetime(t[np.flatnonzero(nonzero)[0]],unit='s',utc=True)) if nonzero.any() else None,'last_nonzero_utc':str(pd.to_datetime(t[np.flatnonzero(nonzero)[-1]],unit='s',utc=True)) if nonzero.any() else None,'zero_run_count':len(lengths),'zero_runs_at_least_10000_observations':int((lengths>=10000).sum()),'annual_distribution':annual,'voltage_when_zero':summary(voltage,z),'current_when_zero':summary(current,z),'power_factor_when_zero':summary(powerfactor,z),'voltage_when_nonzero':summary(voltage,nonzero),'current_when_nonzero':summary(current,nonzero),'power_factor_when_nonzero':summary(powerfactor,nonzero)}
    return quality,comparison,lecture

def main():
    quality={}; comparisons={}; decisions={}; lecture=None
    for b in BUILDINGS:
        q,c,l=investigate(b); quality[b]=q; comparisons[b]=c
        decisions[b]={'status':q['admission_status'],'clock_time_admitted':False,'reason':'Publisher metadata supports dataset semantics, but local archive content is not independently matched to publisher; Lecture Hall also has uncertain measurement validity.' if b=='lecture_hall' else 'Publisher metadata supports dataset semantics, but local archive content is not independently matched to publisher.'}
        if l: lecture=l
        print(b,'rows',q['rows'],'tail matches',c['raw_tail_positionwise_matches'],'contiguous matches',c['full_contiguous_match_count'],flush=True)
    atomic_json(ROOT/'reports/raw_data_quality.json',{'method':'Sequential 100000-row reads; no imputation or resampling; gap counts assume documented one-minute grid and do not infer causes. Negative readings retained.','buildings':quality})
    atomic_json(ROOT/'reports/raw_processed_comparison.json',{'buildings':comparisons})
    atomic_json(ROOT/'reports/temporal_admission.json',{'policy':'Clock-time admission requires independently authenticated publisher content, documented mapping, Unix seconds, known timezone, watts, ordered unique timestamps, sufficient observations and acceptable measurement quality. No local hash alone is authentication.', 'buildings':decisions})
    atomic_json(ROOT/'reports/provenance/lecture_hall_statistics.json',lecture)
    from .admission import main as update_admission
    update_admission()
if __name__=='__main__': main()
