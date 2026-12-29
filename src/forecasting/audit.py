"""Read-only audit of all committed exports and locally present raw files."""
import numpy as np
import pandas as pd
from .data import ROOT, BUILDINGS, fingerprint
from .artifacts import atomic_json

RAW = dict(boys_hostel='boys_hostel_mains.csv', girls_hostel='girls_hostel_mains.csv', academic='acad_build_mains.csv', library='library_build_mains.csv', lecture_hall='lecture_build_mains.csv', dining_hall='mess_build_mains.csv', facilities='facilities_build_mains.csv')

def inspect(path):
    df = pd.read_csv(path); result={'rows':len(df),'columns':{c:str(t) for c,t in df.dtypes.items()},'sha256':fingerprint(path)}
    if 'timestamp' in df:
        t=pd.to_datetime(df.timestamp,errors='coerce'); dif=t.diff().dt.total_seconds(); counts=dif.value_counts().head(10)
        mode = dif[dif>0].mode(); step=float(mode.iloc[0]) if len(mode) else None
        result['timestamps']={'min':str(t.min()),'max':str(t.max()),'parse_failures':int(t.isna().sum()),'ordered':bool(t.is_monotonic_increasing),'duplicates':int(t.duplicated().sum()),'interval_seconds_top':{str(k):int(v) for k,v in counts.items()},'missing_intervals_at_modal_step':int(np.maximum(np.floor(dif.dropna()/step)-1,0).sum()) if step else None}
        result['calendar_mismatches']={c:int((pd.to_numeric(df[c],errors='coerce') != getattr(t.dt,prop)).sum()) for c,prop in [('hour','hour'),('day_of_week','dayofweek'),('month','month'),('day','day')] if c in df}
    if 'power' in df:
        p=pd.to_numeric(df.power,errors='coerce'); finite=p[np.isfinite(p)]; runs=p.ne(p.shift()).cumsum(); lengths=p.groupby(runs).size()
        result['power']={'missing_or_nonnumeric':int(p.isna().sum()),'nonfinite_nonmissing':int((~np.isfinite(p)&p.notna()).sum()),'zero_percent':float((finite==0).mean()*100) if len(finite) else None,'negative_percent':float((finite<0).mean()*100) if len(finite) else None,'mean':float(finite.mean()) if len(finite) else None,'std':float(finite.std()) if len(finite)>1 else None,'min':float(finite.min()) if len(finite) else None,'max':float(finite.max()) if len(finite) else None,'longest_exact_constant_run':int(lengths.max()) if len(lengths) else 0,'near_constant_6_observation_windows':int((p.rolling(6).std().abs()<1e-6).sum())}
    return result

def main():
    out={'provenance':'Processed time labels were reconstructed by fix_timestamps.py; original timing and processed measurement transformations are not established. Raw local files have source README identifying Unix timestamps and watts, but download origin/integrity is not authenticated. Raw files are ignored by Git and not assumed reproducible. Committed sequences are provisional; clock horizons and calendar features are disabled.', 'buildings':{}}
    rawroot=ROOT/'data/raw/energy_dataset/energy_dataset'
    for b in BUILDINGS:
        complete=inspect(ROOT/'data/processed'/f'{b}_complete.csv'); vertex=inspect(ROOT/'data/processed'/f'{b}_vertex_ai.csv'); raw=rawroot/RAW[b]
        raw_info={'available':raw.exists(),'filename':RAW[b]}
        if raw.exists():
            rdf=pd.read_csv(raw,usecols=['timestamp','power']); ts=pd.to_datetime(rdf.timestamp,unit='s',utc=True,errors='coerce'); power=pd.to_numeric(rdf.power,errors='coerce')
            raw_info.update(rows=len(rdf),sha256=fingerprint(raw),first_timestamp=str(ts.min()),last_timestamp=str(ts.max()),timestamp_parse_failures=int(ts.isna().sum()),duplicates=int(ts.duplicated().sum()),ordered=bool(ts.is_monotonic_increasing),missing_power=int(power.isna().sum()),zero_power_percent=float((power==0).mean()*100))
        power=complete['power']; status='PROVISIONAL_SEQUENCE' if complete['rows']>=100 and power['missing_or_nonnumeric'] < complete['rows']-100 else 'INSUFFICIENT_DATA'
        out['buildings'][b]={'status':status,'complete':complete,'vertex_ai':vertex,'local_raw':raw_info}
        print(b,status,complete['rows'], 'zero %',round(power['zero_percent'],2),'longest constant run',power['longest_exact_constant_run'],flush=True)
    atomic_json(ROOT/'reports/data_quality.json',out)
    lines=['# Data-quality audit','','Processed timestamps are fabricated; all results are provisional observation sequences. Raw files are locally present, described as Unix timestamps and watts in their README, but origin and download integrity have not been independently authenticated. No clock-time horizon is enabled.','', '| Building | Status | Rows | Zero % | Longest constant run | Local raw rows |','|---|---|---:|---:|---:|---:|']
    for b,v in out['buildings'].items():
        q=v['complete']['power']; lines.append(f"| {b} | {v['status']} | {v['complete']['rows']} | {q['zero_percent']:.2f} | {q['longest_exact_constant_run']} | {v['local_raw'].get('rows','unavailable')} |")
    lines += ['', 'The complete and Vertex exports, timestamp distributions, calendar mismatches, hashes and raw evidence are detailed in data_quality.json. Constant/zero readings do not establish whether consumption is genuine or a sensor fault.']
    (ROOT/'reports/data_quality.md').write_text('\n'.join(lines)+'\n')
if __name__=='__main__': main()
