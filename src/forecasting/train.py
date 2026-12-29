"""Select on chronological validation MAE, then evaluate frozen candidates on test."""
import argparse, platform, traceback
from datetime import datetime, timezone
import numpy as np
import pandas as pd
import sklearn, joblib
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from sklearn.ensemble import HistGradientBoostingRegressor
from .data import ROOT, BUILDINGS, PROVENANCE, load_sequence, source_path, fingerprint
from .features import make_examples, SCHEMA, SCHEMA_VERSION
from .evaluation import metrics, chronological_splits, improvement
from .artifacts import save_artifact, atomic_json

def train_building(building):
    p=load_sequence(building); X,y,origins=make_examples(p); masks=chronological_splits(origins,len(p));
    if min(map(np.sum,masks)) < 10: raise ValueError('Insufficient eligible train/validation/test cases')
    train,val,test=masks; median=float(np.median(y[train]));
    models={'persistence':None,'training_median':None,'ridge':make_pipeline(StandardScaler(),Ridge(alpha=10)), 'hist_gradient_boosting':HistGradientBoostingRegressor(max_iter=60,max_leaf_nodes=15,l2_regularization=5,random_state=42,early_stopping=False)}
    predictions={}; val_metrics={}
    for name,model in models.items():
        if model is not None: model.fit(X[train],y[train])
        pred = X[:,0] if name=='persistence' else np.full(len(y),median) if name=='training_median' else model.predict(X)
        predictions[name]=pred
        val_metrics[name]=metrics(y[val],pred[val])
    selected=min(models,key=lambda name:val_metrics[name]['mae'])
    # No test scores are consulted before the selected model is frozen.
    test_metrics={name:metrics(y[test],pred[test]) for name,pred in predictions.items()}
    selected_mae=test_metrics[selected]['mae']; persistence=test_metrics['persistence']['mae']; naive=min(test_metrics[n]['mae'] for n in ('persistence','training_median'))
    boundaries={name:{'origin_first':int(origins[mask][0]),'origin_last':int(origins[mask][-1]),'target_first':int(origins[mask][0]+1),'target_last':int(origins[mask][-1]+1),'n':int(mask.sum())} for name,mask in zip(('train','validation','test'),masks)}
    meta={'building':building,'horizon':1,'horizon_unit':'observation_steps','model_type':selected,'features':SCHEMA,'schema_version':SCHEMA_VERSION,'fingerprint':fingerprint(source_path(building)),'provenance':PROVENANCE,'boundaries':boundaries,'seed':42,'versions':{'python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__,'scikit_learn':sklearn.__version__,'joblib':joblib.__version__},'validation_metrics':val_metrics,'test_metrics':test_metrics,'created_utc':datetime.now(timezone.utc).isoformat(),'median':median,'model':models[selected]}
    result={k:v for k,v in meta.items() if k!='model'}
    result.update({'total_observations':len(p),'eligible_examples':len(y),'dropped_examples':int(len(p)-1-len(y)),'purged_at_boundaries':int(len(y)-sum(int(m.sum()) for m in masks)),'relative_to_persistence_percent':improvement(selected_mae,persistence),'relative_to_best_naive_percent':improvement(selected_mae,naive),'seasonal':'not applicable: sampling interval and calendar provenance unverified','constant_target_test':bool(np.ptp(y[test]) == 0)})
    report_dir=ROOT/'reports'/'predictions'; report_dir.mkdir(parents=True,exist_ok=True)
    frame=pd.DataFrame({'origin_index':origins[test],'target_index':origins[test]+1,'actual_w':y[test], 'prediction_w':predictions[selected][test], 'persistence_w':predictions['persistence'][test], 'training_median_w':predictions['training_median'][test]})
    tmp=report_dir/f'.{building}.tmp'; frame.to_csv(tmp,index=False); tmp.replace(report_dir/f'{building}_step1.csv')
    save_artifact(building,meta)
    return result

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--building',choices=BUILDINGS); args=parser.parse_args(); results={}; failures={}
    atomic_json(ROOT/'reports'/'run_status.json',{'status':'running','requested':[args.building] if args.building else list(BUILDINGS)})
    for building in ([args.building] if args.building else BUILDINGS):
        try:
            results[building]=train_building(building); r=results[building]; print(building,r['model_type'],'test MAE',round(r['test_metrics'][r['model_type']]['mae'],3),flush=True)
        except Exception as e:
            failures[building]=str(e); traceback.print_exc()
    atomic_json(ROOT/'reports'/'benchmark.json',{'protocol':'Chronological 70/15/15 by target index; crossing origins purged. Validation chooses model; frozen test rolling-origin evaluation uses earlier observed test readings as context. All models use identical eligible examples. No clock-time claims.', 'results':results,'failures':failures})
    atomic_json(ROOT/'reports'/'run_status.json',{'status':'failed' if failures else 'complete','completed':list(results),'failures':failures})
    if failures: raise SystemExit(1)
if __name__=='__main__': main()
