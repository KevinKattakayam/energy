"""Summaries of already frozen exploratory backtests; never selects models."""
import json
import pandas as pd
import numpy as np
from .data import ROOT, fingerprint
from .artifacts import atomic_json
from .phase3_reporting import atomic_csv
from .phase3_report_guard import validate_published

OUT=ROOT/'reports/phase3'

def main():
    validate_published(OUT)
    files=list((OUT/'checkpoints').glob('*/*.json'))+list((OUT/'supplemental/checkpoints').glob('*/*.json')); rows=[]
    for path in files:
        r=json.loads(path.read_text())['result']
        if r.get('status')=='complete' and r.get('peak'):
            rows += [{'building':r['building'],'fold':r['fold'],'horizon_minutes':r['horizon'],**p} for p in r['peak_predictions']]
    predictions=pd.DataFrame(rows); atomic_csv(predictions,OUT/'combined_peak_event_predictions.csv')
    reliability=[]
    if len(predictions):
        for key,g in predictions.groupby(['building','fold','horizon_minutes']):
            valid=g[g.selected_probability.notna()]; positives=int(valid.actual_event.sum()); bins=[]
            if len(valid):
                p=valid.selected_probability.to_numpy(); y=valid.actual_event.to_numpy();
                for low in np.arange(0,1,.2):
                    mask=(p>=low)&(p<(low+.2) if low<.8 else p<=1)
                    if mask.any(): bins.append({'lower':round(float(low),1),'upper':round(float(low+.2),1),'n':int(mask.sum()),'mean_probability':float(p[mask].mean()),'event_rate':float(y[mask].mean())})
                ece=sum(v['n']*abs(v['mean_probability']-v['event_rate']) for v in bins)/len(valid)
            else: ece=None
            reliability.append({'building':key[0],'fold':key[1],'horizon_minutes':int(key[2]),'n':len(valid),'positives':positives,'expected_calibration_error_five_bins':ece,'bins':bins,'interpretation':'insufficient positive events for reliable calibration assessment' if positives<10 else 'descriptive held-out bin comparison; classifier probabilities are not calibrated'})
    atomic_json(OUT/'peak_probability_reliability.json',{'protocol':'Descriptive held-out probability bins; not used to recalibrate or select models.','results':reliability})
    uncertainty=json.loads((OUT/'combined_uncertainty_comparison.json').read_text())['results']; summary=[]
    for building in sorted({v['building'] for v in uncertainty}):
        for h in sorted({v['horizon_minutes'] for v in uncertainty if v['building']==building}):
            for nominal in (.8,.9):
                for strategy in ('global_absolute','asymmetric','recent_absolute','load_regime_absolute'):
                    rs=[r for r in uncertainty if r['building']==building and r['horizon_minutes']==h and r['nominal']==nominal and r['strategy']==strategy]
                    if not rs: continue
                    n=sum(r['n'] for r in rs); summary.append({'building':building,'horizon_minutes':h,'nominal':nominal,'strategy':strategy,'folds':len(rs),'n':n,'coverage':sum(r['coverage']*r['n'] for r in rs)/n,'mean_width_w':sum(r['mean_width']*r['n'] for r in rs)/n,'min_fold_coverage':min(r['coverage'] for r in rs),'max_fold_coverage':max(r['coverage'] for r in rs),'mean_interval_score':sum(r['interval_score']*r['n'] for r in rs)/n,'fallback_cases':sum(r['fallback_cases'] for r in rs)})
    atomic_csv(pd.DataFrame(summary),OUT/'uncertainty_summary.csv')
    comp=pd.read_csv(OUT/'combined_model_comparison.csv'); names=['persistence','ridge_recent','ridge_recent_seasonal','ridge_all','residual_ridge']; results=[]
    for (h,model),g in comp[comp.model.isin(names)].groupby(['horizon_minutes','model']):
        results.append({'horizon_minutes':int(h),'model':model,'folds':len(g),'n':int(g.test_n.sum()),'sample_weighted_mae_w':float((g.test_mae_w*g.test_n).sum()/g.test_n.sum())})
    atomic_csv(pd.DataFrame(results),OUT/'ablation_summary.csv')
    atomic_json(OUT/'combined_forecast_stability.json',json.loads((OUT/'combined_summary.json').read_text()))
    atomic_json(OUT/'analysis_manifest.json',{'status':'complete','combined_summary_sha256':fingerprint(OUT/'combined_summary.json'),'peak_sha256':fingerprint(OUT/'combined_peak_event_benchmark.json'),'peak_predictions_sha256':fingerprint(OUT/'combined_peak_event_predictions.csv')})
    print('peak cases',len(predictions),'reliability groups',len(reliability),'uncertainty summaries',len(summary))
if __name__=='__main__': main()
