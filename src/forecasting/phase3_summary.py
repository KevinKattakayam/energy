"""Combine fixed and availability-only supplemental folds without hiding exclusions."""
import json
from pathlib import Path
import pandas as pd
from .data import ROOT, fingerprint
from .artifacts import atomic_json
from .phase3_report_guard import validate_inputs
from .phase3_reporting import atomic_csv

OUT=ROOT/'reports/phase3'

def main():
    input_fingerprints=validate_inputs(OUT)
    primary=pd.read_csv(OUT/'fold_metrics.csv'); primary['plan']='fixed'
    raw_supplement=json.loads((OUT/'supplemental/results.json').read_text())['results']; supplemental_rows=[]
    for r in raw_supplement:
        if r['status']!='complete': continue
        selected=r['selected_model']; score=r['test'][selected]
        supplemental_rows.append({'building':r['building'],'fold':r['fold'],'horizon_minutes':r['horizon'],'test_n':score['n'],'selected_model':selected,'mae_w':score['mae'],'rmse_w':score['rmse'],'median_ae_w':score['median_ae'],'bias_w':score['bias'],'wape':score['wape'],'mase':score['mase'],'persistence_mae_w':r['test']['persistence']['mae'],'daily_mae_w':r['test']['daily_naive']['mae'],'weekly_mae_w':r['test']['weekly_naive']['mae'],'best_naive_validation_selected':r['best_naive_validation_selected'],'best_seasonal_validation_selected':r['best_seasonal_validation_selected'],'persistence_skill_percent':r['persistence_skill_percent'],'seasonal_skill_percent':r['seasonal_skill_percent'],'forecast_coverage':r['counts']['test']['coverage'],'plan':'availability-only supplemental'})
    supplement=pd.DataFrame(supplemental_rows); combined=pd.concat([primary,supplement],ignore_index=True)
    atomic_csv(combined,OUT/'combined_fold_metrics.csv')
    summary=[]
    for (building,h),g in combined.groupby(['building','horizon_minutes'],sort=False):
        n=int(g.test_n.sum()); model=float((g.mae_w*g.test_n).sum()/n); persistence=float((g.persistence_mae_w*g.test_n).sum()/n); daily=float((g.daily_mae_w*g.test_n).sum()/n); weekly=float((g.weekly_mae_w*g.test_n).sum()/n)
        summary.append({'building':building,'horizon_minutes':int(h),'folds':len(g),'test_n':n,'weighted_mae_w':model,'weighted_persistence_w':persistence,'weighted_daily_w':daily,'weighted_weekly_w':weekly,'weighted_persistence_skill_percent':100*(persistence-model)/persistence if persistence else None,'min_fold_mae_w':float(g.mae_w.min()),'max_fold_mae_w':float(g.mae_w.max()),'selected_models':' / '.join(g.selected_model),'coverage_min':float(g.forecast_coverage.min())})
    atomic_csv(pd.DataFrame(summary),OUT/'combined_backtest_summary.csv')
    sup=json.loads((OUT/'supplemental/results.json').read_text())['results']; peak=json.loads((OUT/'peak_event_benchmark.json').read_text())['results']; unc=json.loads((OUT/'uncertainty_comparison.json').read_text())['results']; ablation=json.loads((OUT/'ablation_results.json').read_text())['results']; comparisons=pd.read_csv(OUT/'model_comparison.csv'); added=[]
    for r in sup:
        if r['status']!='complete': continue
        if r['peak']: peak.append({'building':r['building'],'fold':r['fold'],'horizon_minutes':r['horizon'],**r['peak']})
        for level,strategies in r['uncertainty'].items():
            for strategy,metric in strategies.items(): unc.append({'building':r['building'],'fold':r['fold'],'horizon_minutes':r['horizon'],'nominal':float(level),'strategy':strategy,**metric})
        ablation.append({'building':r['building'],'fold':r['fold'],'horizon':r['horizon'],'test_mae_w':{k:r['test'][k]['mae'] for k in ('persistence','ridge_recent','ridge_recent_seasonal','ridge_all','residual_ridge')}})
        for name,metric in r['test'].items(): added.append({'building':r['building'],'fold':r['fold'],'horizon_minutes':r['horizon'],'model':name,'validation_mae_w':r['validation'][name]['mae'],'test_mae_w':metric['mae'],'test_rmse_w':metric['rmse'],'test_n':metric['n'],'selected':name==r['selected_model']})
    atomic_csv(pd.concat([comparisons,pd.DataFrame(added)],ignore_index=True),OUT/'combined_model_comparison.csv')
    atomic_json(OUT/'combined_peak_event_benchmark.json',{'protocol':'Point events at exact target; fixed folds plus availability-only supplemental folds, all exploratory. Window events not benchmarked.','results':peak})
    atomic_json(OUT/'combined_uncertainty_comparison.json',{'protocol':'Fixed and availability-only supplemental folds; four predeclared calibration-only interval strategies; no exchangeability guarantee.','results':unc})
    atomic_json(OUT/'combined_ablation_results.json',{'protocol':'Same eligible test cases, exploratory; no model selection based on these test comparisons.','results':ablation})
    skills=[x['weighted_persistence_skill_percent'] for x in summary]; tally={'improving':sum(x>1e-9 for x in skills),'underperforming':sum(x< -1e-9 for x in skills),'tied':sum(abs(x)<=1e-9 for x in skills)}
    atomic_json(OUT/'combined_summary.json',{'report_generator_sha256':fingerprint(Path(__file__)),'input_fingerprints':input_fingerprints,'output_fingerprints':{'fold_metrics':fingerprint(OUT/'combined_fold_metrics.csv'),'model_comparison':fingerprint(OUT/'combined_model_comparison.csv')},'status':'complete_for_three_observed_periods' if len(summary)==30 and all(x['folds']==3 for x in summary) else 'partial','fixed_folds_completed':len(primary),'fixed_folds_excluded':15,'supplemental_folds_completed':len(supplement),'total_fold_horizon_combinations':len(combined),'sampling':'Hourly origins; dates for supplemental folds chosen after fixed-fold missingness was observed using only a predeclared coverage screen and not forecast scores. All results exploratory, no pristine final holdout.','aggregation':'Sample-weighted MAE across three disjoint test periods per building/horizon; no independence/significance claim.','comparison_to_persistence_30_building_horizon_combinations':tally,'summary':summary})
    print('fold combinations',len(combined),'building-horizon combinations',len(summary),'tally',tally)
if __name__=='__main__': main()
