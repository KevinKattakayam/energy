"""Versioned, local-only model generations with fail-closed atomic activation.

Files under this directory must be produced locally; checksums catch accidental
corruption, not a malicious actor able to replace both the manifest and model.
"""
import argparse
import hashlib
import json
import os
import platform
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .artifacts import atomic_json
from .audit import RAW
from .data import ROOT, fingerprint
from .evaluation import metrics
from .phase3_backtest import enhanced_features
from .temporal_features import HORIZONS, SCHEMA as PHASE2_SCHEMA
from .temporal_train import MODELS as LEGACY_MODELS, load_raw, quantile_radius

GEN_ROOT = ROOT / 'models' / 'research_generations'
BUILDINGS = ('boys_hostel','girls_hostel','academic','library','dining_hall','facilities')
GENERATIONS = ('phase2', 'research_v1')
RESEARCH_SCHEMA = PHASE2_SCHEMA + ['lag_5m','lag_15m','lag_180m','change_1m','change_60m','rolling_min_60m','rolling_max_60m','rolling_mean_360m']
ORDER = ('persistence','training_median','moving_mean_60m','daily_naive','weekly_naive','seasonal_blend','ridge_recent','ridge_all','residual_ridge','hist_gradient_boosting')
RECENT = [0,1,2,5,6,13,14,15,16,17,18,19,20]


def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def allowed_generation(generation):
    if not isinstance(generation,str) or generation not in GENERATIONS:
        raise ValueError('Unknown or invalid generation identifier')
    return generation


def artifact_name(building,horizon):
    if building not in BUILDINGS or isinstance(horizon,bool) or horizon not in HORIZONS:
        raise ValueError('Unsupported building or horizon')
    return f'{building}_{horizon}m.joblib'


def safe_root():
    if GEN_ROOT.is_symlink(): raise ValueError('Generation root must not be a symlink')
    GEN_ROOT.mkdir(parents=True,exist_ok=True)
    return GEN_ROOT.resolve()


def generation_dir(generation):
    root=safe_root(); directory=root/allowed_generation(generation)
    if directory.is_symlink() or directory.resolve().parent!=root: raise ValueError('Untrusted generation directory')
    return directory


def validate_generation(generation, *, deep=False):
    directory=generation_dir(generation); manifest_path=directory/'manifest.json'
    if manifest_path.is_symlink() or not manifest_path.is_file(): raise ValueError('Generation manifest missing or untrusted')
    try: data=json.loads(manifest_path.read_text())
    except (OSError,ValueError) as exc: raise ValueError('Malformed generation manifest') from exc
    mode='phase2' if generation=='phase2' else 'research'
    if data.get('status')!='complete' or data.get('generation')!=generation or data.get('mode')!=mode or data.get('manifest_version')!=1: raise ValueError('Incomplete or incompatible generation')
    if data.get('dependencies')!={'numpy':np.__version__,'pandas':pd.__version__,'scikit_learn':sklearn.__version__,'joblib':joblib.__version__}: raise ValueError('Generation dependency versions differ')
    if generation=='research_v1' and (not isinstance(data.get('configuration'),dict) or data.get('configuration_sha256')!=digest(data['configuration'])): raise ValueError('Generation configuration fingerprint mismatch')
    entries=data.get('models')
    if not isinstance(entries,dict) or len(entries)!=len(BUILDINGS)*len(HORIZONS): raise ValueError('Generation must contain all 30 models')
    for building in BUILDINGS:
        for horizon in HORIZONS:
            name=artifact_name(building,horizon); item=entries.get(f'{building}:{horizon}')
            if not isinstance(item,dict) or item.get('filename')!=name or item.get('building')!=building or item.get('horizon_minutes')!=horizon or not isinstance(item.get('sha256'),str): raise ValueError('Invalid generation model metadata')
            path=directory/name
            if path.is_symlink() or not path.is_file() or path.resolve().parent!=directory.resolve() or path.stat().st_size>20_000_000: raise ValueError('Missing or untrusted generation artifact')
            if fingerprint(path)!=item['sha256']: raise ValueError('Generation artifact checksum mismatch')
            expected_schema=PHASE2_SCHEMA if generation=='phase2' else RESEARCH_SCHEMA
            if item.get('feature_schema')!=expected_schema or item.get('model_type') not in (set(ORDER)|{'ridge'}) or not isinstance(item.get('source_sha256'),str) or len(item['source_sha256'])!=64 or item.get('calibration_n',0)<30: raise ValueError('Invalid model schema or calibration metadata')
            if generation=='research_v1' and item.get('training_configuration_sha256')!=data['configuration_sha256']: raise ValueError('Model configuration mismatch')
            if deep:
                try: obj=joblib.load(path)
                except Exception as exc: raise ValueError('Invalid local artifact') from exc
                if not isinstance(obj,dict) or obj.get('mode')!='clock_time' or obj.get('building')!=building or obj.get('horizon_minutes')!=horizon or obj.get('schema')!=expected_schema or obj.get('source_sha256')!=item['source_sha256'] or obj.get('model_type')!=item['model_type'] or obj.get('provenance')!='VERIFIED_TIME_SERIES': raise ValueError('Artifact contents mismatch')
                boundary=obj.get('boundaries',{})
                try:
                    if item['boundaries']!=boundary or boundary['calibration']['eligible']!=item['calibration_n'] or not (pd.Timestamp(boundary['train']['target_last'])<pd.Timestamp(boundary['validation']['origin_first']) and pd.Timestamp(boundary['validation']['target_last'])<pd.Timestamp(boundary['calibration']['origin_first'])): raise ValueError('Invalid chronological boundaries')
                    if not np.isfinite(float(obj['median'])) or not np.isfinite(float(obj['peak_threshold_w'])): raise ValueError('Invalid baseline metadata')
                    if obj['model_type'] not in ('persistence','training_median','moving_mean_60m','daily_naive','weekly_naive','seasonal_blend') and obj.get('model') is None: raise ValueError('Missing learned estimator')
                except (KeyError,TypeError,ValueError) as exc: raise ValueError('Invalid artifact boundaries or estimator') from exc
                radii=obj.get('radii_w',{})
                if any(not isinstance(radii.get(k),(int,float)) or not np.isfinite(radii[k]) or radii[k]<0 for k in ('0.8','0.9')): raise ValueError('Invalid calibration metadata')
    return data


def activate(generation):
    generation=allowed_generation(generation); validate_generation(generation,deep=True); root=safe_root(); manifest=generation_dir(generation)/'manifest.json'
    previous=None; active=root/'active.json'
    if active.is_symlink(): raise ValueError('Untrusted active pointer')
    if active.exists():
        try: previous=json.loads(active.read_text()).get('generation')
        except (OSError,ValueError) as exc: raise ValueError('Malformed active pointer') from exc
        if previous is not None: allowed_generation(previous)
    atomic_json(active,{'version':1,'generation':generation,'manifest_sha256':fingerprint(manifest),'previous_generation':previous})
    return generation


def rollback():
    path=safe_root()/'active.json'
    if path.is_symlink() or not path.is_file(): raise ValueError('Active generation pointer missing or untrusted')
    try: pointer=json.loads(path.read_text())
    except (OSError,ValueError) as exc: raise ValueError('Malformed active pointer') from exc
    previous=pointer.get('previous_generation')
    if previous is None: raise ValueError('No previous generation is recorded')
    return activate(allowed_generation(previous))


def active_generation():
    path=safe_root()/'active.json'
    if path.is_symlink() or not path.is_file(): raise ValueError('Active generation pointer missing or untrusted')
    try: data=json.loads(path.read_text())
    except (OSError,ValueError) as exc: raise ValueError('Malformed active generation pointer') from exc
    generation=allowed_generation(data.get('generation'))
    if data.get('version')!=1 or data.get('manifest_sha256')!=fingerprint(generation_dir(generation)/'manifest.json'): raise ValueError('Active generation manifest checksum mismatch')
    validate_generation(generation)
    return generation


def load_artifact(generation,building,horizon,source_sha):
    name=artifact_name(building,horizon); manifest=validate_generation(generation); item=manifest['models'][f'{building}:{horizon}']
    if item.get('source_sha256')!=source_sha: raise ValueError('Source fingerprint differs from generation')
    path=generation_dir(generation)/name
    # The generation is local and trusted; a checksum does not make pickle safe
    # if an attacker can alter both the artifact and its manifest.
    try: obj=joblib.load(path)
    except Exception as exc: raise ValueError('Invalid or unreadable local artifact') from exc
    expected_schema=PHASE2_SCHEMA if generation=='phase2' else RESEARCH_SCHEMA
    if not isinstance(obj,dict) or obj.get('building')!=building or obj.get('horizon_minutes')!=horizon or obj.get('mode')!='clock_time' or obj.get('schema')!=expected_schema or obj.get('source_sha256')!=source_sha or obj.get('model_type')!=item.get('model_type') or obj.get('provenance')!='VERIFIED_TIME_SERIES': raise ValueError('Artifact metadata is incompatible')
    radii=obj.get('radii_w',{})
    if any(not isinstance(radii.get(k),(int,float)) or not np.isfinite(radii[k]) or radii[k]<0 for k in ('0.8','0.9')): raise ValueError('Invalid calibration metadata')
    return obj


def dependencies():
    return {'numpy':np.__version__,'pandas':pd.__version__,'scikit_learn':sklearn.__version__,'joblib':joblib.__version__}


def _write_artifact(path,obj):
    fd,tmp=tempfile.mkstemp(dir=path.parent,suffix='.tmp');os.close(fd)
    try:
        joblib.dump(obj,tmp); os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)


def register_phase2():
    root=safe_root(); target=generation_dir('phase2')
    if target.exists(): return validate_generation('phase2')
    status=json.loads((ROOT/'reports/temporal_run_status.json').read_text())
    if status.get('status')!='complete' or set(status.get('completed',[]))!=set(BUILDINGS): raise ValueError('Phase 2 generation is incomplete')
    stage=Path(tempfile.mkdtemp(prefix='.phase2-staging-',dir=root)); entries={}
    try:
        for b in BUILDINGS:
            for h in HORIZONS:
                name=artifact_name(b,h); old=LEGACY_MODELS/name
                if old.is_symlink() or not old.is_file() or old.resolve().parent!=LEGACY_MODELS.resolve(): raise ValueError('Missing or untrusted Phase 2 artifact')
                try: obj=joblib.load(old)
                except Exception as exc: raise ValueError('Unreadable Phase 2 artifact') from exc
                if obj.get('mode')!='clock_time' or obj.get('building')!=b or obj.get('horizon_minutes')!=h or obj.get('schema')!=PHASE2_SCHEMA or obj.get('provenance')!='VERIFIED_TIME_SERIES': raise ValueError('Incompatible Phase 2 artifact')
                if obj.get('dependency_versions',{}).get('scikit_learn')!=sklearn.__version__ or obj.get('dependency_versions',{}).get('numpy')!=np.__version__ or obj.get('dependency_versions',{}).get('pandas')!=pd.__version__: raise ValueError('Phase 2 dependency mismatch')
                dest=stage/name; shutil.copyfile(old,dest)
                entries[f'{b}:{h}']={'building':b,'horizon_minutes':h,'filename':name,'sha256':fingerprint(dest),'source_sha256':obj['source_sha256'],'model_type':obj['model_type'],'boundaries':obj['boundaries'],'feature_schema':obj['schema'],'calibration_n':obj['boundaries']['calibration']['eligible']}
        manifest={'manifest_version':1,'generation':'phase2','mode':'phase2','status':'complete','research_only':True,'created_utc':datetime.now(timezone.utc).isoformat(),'dependencies':dependencies(),'models':entries,'note':'Immutable copy of existing Phase 2 artifacts; historical metrics remain in their original reports.'}
        atomic_json(stage/'manifest.json',manifest); os.rename(stage,target)
        return validate_generation('phase2')
    except Exception:
        # No source or active files are changed. Preserve an incomplete staging
        # directory for inspection rather than presenting it as a generation.
        raise


def resource_snapshot():
    values={}
    with open('/proc/meminfo') as f:
        for line in f:
            if line.startswith(('MemAvailable:','SwapFree:')): values[line.split(':')[0]]=int(line.split()[1])
    with open('/proc/pressure/memory') as f:
        line=f.readline(); pressure=float(next(x.split('=')[1] for x in line.split() if x.startswith('avg10=')))
    values['psi_some_avg10']=pressure
    return values


def require_resources():
    s=resource_snapshot()
    if s.get('MemAvailable',0)<1_400_000 or s.get('SwapFree',0)<48_000 or s['psi_some_avg10']>2:
        raise RuntimeError('Host resource guard blocked training: '+json.dumps(s,sort_keys=True))
    return s


def _candidate_predictions(model_type,model,x,median):
    if model_type=='persistence': return x[:,0]
    if model_type=='training_median': return np.full(len(x),median)
    if model_type=='moving_mean_60m': return x[:,5]
    if model_type=='daily_naive': return x[:,7]
    if model_type=='weekly_naive': return x[:,8]
    if model_type=='seasonal_blend': return .5*(x[:,7]+x[:,8])
    columns=RECENT if model_type=='ridge_recent' else list(range(x.shape[1]))
    value=model.predict(x[:,columns])
    return value+x[:,7] if model_type=='residual_ridge' else value


def train_one(series,building,horizon,source_sha,config_sha):
    n=len(series);a=int(.70*n);b=int(.85*n); indexes=np.arange(n); targets=indexes+horizon
    frame=enhanced_features(series,horizon)
    if list(frame.columns)!=RESEARCH_SCHEMA: raise ValueError('Unexpected research feature schema')
    X=frame.to_numpy(); y=series.shift(-horizon).to_numpy(); sampled=(series.index.asi8//60_000_000_000)%60==0
    eligible=np.isfinite(X).all(axis=1)&np.isfinite(y)&sampled
    train=eligible&(targets<a); valid=eligible&(indexes>=a)&(targets<b); cal=eligible&(indexes>=b)&(targets<n)
    if min(train.sum(),valid.sum(),cal.sum())<40: raise ValueError('Insufficient train, validation or calibration data')
    median=float(np.median(y[train])); threshold=float(np.quantile(y[train],.95)); val_results={}; models={}
    for name in ORDER:
        model=None
        if name in ('ridge_recent','ridge_all','residual_ridge'):
            cols=RECENT if name=='ridge_recent' else list(range(X.shape[1])); model=make_pipeline(StandardScaler(),Ridge(alpha=10)); target=y[train]-X[train,7] if name=='residual_ridge' else y[train]; model.fit(X[train][:,cols],target)
        elif name=='hist_gradient_boosting':
            model=HistGradientBoostingRegressor(max_iter=35,max_leaf_nodes=15,l2_regularization=5,random_state=42,early_stopping=False);model.fit(X[train],y[train])
        models[name]=model; val_results[name]=metrics(y[valid],_candidate_predictions(name,model,X[valid],median))
    best=min(v['mae'] for v in val_results.values()); selected=next(name for name in ORDER if val_results[name]['mae']<=best*1.01+1e-12)
    residual=y[cal]-_candidate_predictions(selected,models[selected],X[cal],median)
    boundaries={}
    for name,mask in (('train',train),('validation',valid),('calibration',cal)):
        positions=np.flatnonzero(mask);boundaries[name]={'origin_first':str(series.index[positions[0]]),'origin_last':str(series.index[positions[-1]]),'target_first':str(series.index[positions[0]+horizon]),'target_last':str(series.index[positions[-1]+horizon]),'eligible':int(mask.sum())}
    return {'artifact_version':2,'mode':'clock_time','building':building,'horizon_minutes':horizon,'model_type':selected,'model':models[selected],'median':median,'schema':RESEARCH_SCHEMA,'schema_version':1,'source_sha256':source_sha,'provenance':'VERIFIED_TIME_SERIES','radii_w':{str(level):quantile_radius(residual,level) for level in (.8,.9)},'peak_threshold_w':threshold,'boundaries':boundaries,'seed':42,'dependencies':dependencies(),'validation':val_results,'training_configuration_sha256':config_sha,'selection_rationale':'First candidate in fixed simplicity order within 1% of minimum validation MAE','research_only':True}


def train_generation(generation='research_v1'):
    if generation!='research_v1': raise ValueError('Only the allowlisted research generation may be trained')
    root=safe_root(); target=generation_dir(generation)
    if target.exists(): raise FileExistsError('Generation already exists; it will not be overwritten')
    require_resources()
    source=json.loads((ROOT/'reports/provenance/source_manifest.json').read_text())
    config={'version':1,'generation':generation,'window_last_raw_observations':100000,'sampling_minutes':60,'partitions':{'train':.70,'validation':.15,'calibration':.15},'horizons_minutes':list(HORIZONS),'buildings':list(BUILDINGS),'candidates':list(ORDER),'selection':'first in fixed order within 1% of minimum validation MAE','seed':42,'features':RESEARCH_SCHEMA,'source_sha256':{b:source['building_files'][b]['sha256'] for b in BUILDINGS},'source_code_sha256':{'generator':fingerprint(Path(__file__)),'feature_builder':fingerprint(ROOT/'src/forecasting/phase3_backtest.py'),'base_features':fingerprint(ROOT/'src/forecasting/temporal_features.py'),'calibration':fingerprint(ROOT/'src/forecasting/temporal_train.py')},'dependencies':dependencies()}
    config_sha=digest(config); stage=Path(tempfile.mkdtemp(prefix='.research_v1-staging-',dir=root));entries={}; resources=[]
    atomic_json(stage/'run_status.json',{'status':'running','config_sha256':config_sha,'completed':0,'expected':30})
    try:
        for b in BUILDINGS:
            resources.append({'building':b,**require_resources()}); series,sha=load_raw(b)
            if sha!=config['source_sha256'][b]: raise ValueError('Source hash mismatch')
            for h in HORIZONS:
                require_resources()
                obj=train_one(series,b,h,sha,config_sha); name=artifact_name(b,h); dest=stage/name; _write_artifact(dest,obj)
                entries[f'{b}:{h}']={'building':b,'horizon_minutes':h,'filename':name,'sha256':fingerprint(dest),'source_sha256':sha,'model_type':obj['model_type'],'feature_schema':obj['schema'],'boundaries':obj['boundaries'],'validation_metrics':obj['validation'],'calibration_n':obj['boundaries']['calibration']['eligible'],'selection_rationale':obj['selection_rationale'],'training_configuration_sha256':config_sha}
                atomic_json(stage/'run_status.json',{'status':'running','config_sha256':config_sha,'completed':len(entries),'expected':30})
                print(b,h,obj['model_type'],flush=True)
            del series
        manifest={'manifest_version':1,'generation':generation,'mode':'research','status':'complete','research_only':True,'created_utc':datetime.now(timezone.utc).isoformat(),'dependencies':dependencies(),'configuration':config,'configuration_sha256':config_sha,'models':entries,'resource_observations':resources,'note':'Validation-selected research-serving models; no new independent test performance is claimed.'}
        atomic_json(stage/'manifest.json',manifest);atomic_json(stage/'run_status.json',{'status':'complete','config_sha256':config_sha,'completed':30,'expected':30})
        os.rename(stage,target)
        validate_generation(generation)
        return manifest
    except BaseException as exc:
        if stage.exists(): atomic_json(stage/'run_status.json',{'status':'failed','config_sha256':config_sha,'completed':len(entries),'expected':30,'error':str(exc)})
        raise


def main():
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=('register-phase2','train','activate','rollback','status'));parser.add_argument('--generation',default='research_v1');args=parser.parse_args()
    if args.action=='register-phase2': print(json.dumps({'registered':register_phase2()['generation']}))
    elif args.action=='train': print(json.dumps({'trained':train_generation(args.generation)['generation']}))
    elif args.action=='activate': print(json.dumps({'active':activate(args.generation)}))
    elif args.action=='rollback': print(json.dumps({'active':rollback()}))
    else: print(json.dumps({'active':active_generation()}))
if __name__=='__main__': main()
