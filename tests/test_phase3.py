from pathlib import Path
"""Small deterministic fixtures; no raw dataset required."""
import json
import numpy as np
import pandas as pd
import pytest
from src.forecasting import phase3_backtest as bt
from src.forecasting.reliability import forecast_reliability


def test_fold_boundaries_sampling_and_crossing_purge():
    b=bt.fold_boundaries('2015-02-01T00:00:00Z'); index=pd.date_range(b['warm_start'],b['test_end'],freq='min',inclusive='left'); masks,domains=bt.masks_for_fold(index,b,1440,np.ones(len(index),dtype=bool))
    assert all((index[m].minute==0).all() for m in masks)
    edges=[b['validation_start'],b['calibration_start'],b['test_start'],b['test_end']]
    for m,edge in zip(masks,edges): assert ((index[m]+pd.Timedelta(days=1))<edge).all()
    assert all(not np.any(masks[i]&masks[j]) for i in range(4) for j in range(i))
    assert all((m<=d).all() for m,d in zip(masks,domains))


def test_folds_nonoverlapping_and_timezone():
    bounds=[bt.fold_boundaries(x) for x in bt.FOLDS.values()]
    assert all(a['test_end']<=b['test_start'] for a,b in zip(bounds,bounds[1:]))
    with pytest.raises(ValueError): bt.fold_boundaries('2015-01-01')


def test_future_values_cannot_change_training_profile():
    idx=pd.date_range('2020-01-01',periods=2000,freq='h',tz='UTC'); values=np.arange(len(idx),dtype=float); train=np.arange(len(idx))<1200
    original=bt.profile_from_training(idx,values,train,60); mutated=values.copy();mutated[~train]=1e12
    np.testing.assert_array_equal(original,bt.profile_from_training(idx,mutated,train,60))
    # 18:30 UTC is midnight in Asia/Kolkata, not the same UTC weekday.
    local=(idx[0]+pd.Timedelta(minutes=60)).tz_convert('Asia/Kolkata'); assert str(local.tz)=='Asia/Kolkata'


def test_resume_rejects_changed_code_or_input():
    config={'source':'abc','code':'old'}; existing={'config_sha256':bt.config_hash(config)}; bt.validate_resume(existing,config)
    with pytest.raises(ValueError): bt.validate_resume(existing,{'source':'changed','code':'old'})
    with pytest.raises(ValueError): bt.validate_resume(existing,{'source':'abc','code':'new'})


def test_incomplete_run_never_marked_complete(tmp_path,monkeypatch):
    monkeypatch.setattr(bt,'OUT',tmp_path)
    assert bt.publish_results([],{},'test',__import__('time').monotonic(),{'a':'broken'})=='partial'
    assert json.loads((tmp_path/'backtest_manifest.json').read_text())['status']=='partial'


def test_metrics_zero_denominators_and_invalid_values():
    m=bt.calculate_metrics([0,0],[0,0],0); assert m['wape'] is None and m['mase'] is None
    with pytest.raises(ValueError): bt.calculate_metrics([1,np.nan],[1,2],1)
    assert bt.choose_candidate({'persistence':{'mae':1.005},'ridge_all':{'mae':1.0}})=='persistence'


def test_interval_bounds_coverage_score_and_sparse_fallback():
    residual=np.arange(-20,20,dtype=float); pred=np.array([10.,20.]); groups=np.array([True]*39+[False]); test_groups=np.array([True,False])
    intervals=bt.build_intervals(residual,pred,groups,test_groups,.9)
    assert intervals['load_regime_absolute'][2]==2
    for lo,hi,_ in intervals.values(): assert np.all(lo<=hi)
    result=bt.interval_metrics([0.,10.],[0.,0.],[5.,5.],.8)
    assert result['coverage']==.5 and result['mean_width']==5 and result['interval_score']==pytest.approx(30)
    with pytest.raises(ValueError): bt.build_intervals(np.ones(39),pred,groups[:39],test_groups,.9)
    with pytest.raises(ValueError): bt.interval_metrics([1],[2],[0],.9)


def test_peak_point_and_window_semantics_and_missingness():
    s=pd.Series([0.,0.,3.,0.,5.]); assert bt.window_event(s,0,3,2)==True
    assert s.iloc[3]<2  # point at t+3 is negative despite a window event
    missing=s.copy(); missing.iloc[1]=np.nan; assert bt.window_event(missing,0,3,2) is None
    assert bt.window_event(s,3,3,2) is None
    m=bt.point_event_metrics([0,0],[0.1,0.2],.5); assert m['precision'] is None and m['recall'] is None and m['f1'] is None and m['pr_auc'] is None and m['roc_auc'] is None
    assert bt.select_threshold([0,0],[.1,.2]) is None
    assert bt.select_threshold([0,1,1],[.1,.8,.7]) in (.2,.3,.4,.5,.6,.7,.8)


def test_reliability_does_not_claim_numerical_confidence():
    index=pd.date_range('2021-01-01',periods=1440,freq='min',tz='UTC'); history=pd.Series(np.ones(1440),index=index)
    assert forecast_reliability(history,50)['status']=='INPUT_CHECKS_PASSED'
    history.iloc[-10]=np.nan; r=forecast_reliability(history,50); assert r['status']=='LIMITED' and r['recent_missing_minutes']==1
    assert forecast_reliability(history,None)['calibration_sufficient'] is None


def test_corrupt_artifact_is_handled(tmp_path,monkeypatch):
    from src.forecasting import temporal_predict as tp
    (tmp_path/'reports').mkdir(); (tmp_path/'reports/temporal_run_status.json').write_text('{"status":"complete","completed":["library"]}')
    models=tmp_path/'models'; models.mkdir(); (models/'library_60m.joblib').write_bytes(b'not a model')
    monkeypatch.setattr(tp,'ROOT',tmp_path); monkeypatch.setattr(tp,'MODELS',models)
    with pytest.raises(ValueError,match='Invalid or unreadable artifact'): tp.load_temporal_artifact('library',60,'x')


def test_dashboard_backtesting_and_missing_report(monkeypatch):
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_file(Path(__file__).resolve().parents[1] / 'src/dashboard/app.py',default_timeout=30).run()
    assert not app.exception
    assert any('Historical backtesting' in x.label for x in app.expander)
    assert any('Peak-demand research' in x.label for x in app.expander)
    original=pd.read_csv
    def guarded(filepath,*args,**kwargs):
        if str(filepath).endswith('combined_fold_metrics.csv'): raise FileNotFoundError('fixture report absent')
        return original(filepath,*args,**kwargs)
    monkeypatch.setattr(pd,'read_csv',guarded)
    missing=AppTest.from_file(Path(__file__).resolve().parents[1] / 'src/dashboard/app.py',default_timeout=30).run()
    assert not missing.exception and any('Historical backtest unavailable' in x.value for x in missing.info)


def test_dashboard_lecture_hall_peak_evidence_unavailable():
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_file(Path(__file__).resolve().parents[1] / 'src/dashboard/app.py',default_timeout=30).run()
    app.selectbox[0].select('lecture_hall').run()
    assert not app.exception
    assert any('insufficient or missing evidence' in x.value.lower() for x in app.info)


def test_report_guard_rejects_running_and_stale_reports(tmp_path):
    from src.forecasting.phase3_report_guard import validate_inputs, validate_published
    (tmp_path/'supplemental').mkdir()
    def write(name,value): (tmp_path/name).write_text(json.dumps(value))
    write('backtest_manifest.json',{'status':'running','config_sha256':'a','completed_combinations':1,'failures':{}})
    write('backtest_results.json',{'config_sha256':'a','failures':{},'results':[{'status':'complete'}]})
    write('supplemental/coverage_plan.json',{'config_sha256':'b'})
    write('supplemental/run_status.json',{'config_sha256':'b','status':'complete'})
    write('supplemental/results.json',{'config_sha256':'b','status':'complete','expected':1,'completed':1,'failures':{}})
    (tmp_path/'fold_metrics.csv').write_text('fold\na\n');(tmp_path/'model_comparison.csv').write_text('model\na\n')
    for name in ('peak_event_benchmark.json','uncertainty_comparison.json','ablation_results.json'): (tmp_path/name).write_text('{}')
    (tmp_path/'combined_fold_metrics.csv').write_text('fold\na\n'); (tmp_path/'combined_model_comparison.csv').write_text('model\na\n')
    with pytest.raises(ValueError,match='incomplete'): validate_inputs(tmp_path)
    write('backtest_manifest.json',{'status':'partial','config_sha256':'a','completed_combinations':1,'failures':{}})
    from src.forecasting.data import fingerprint
    fingerprints=validate_inputs(tmp_path); outputs={'fold_metrics':fingerprint(tmp_path/'combined_fold_metrics.csv'),'model_comparison':fingerprint(tmp_path/'combined_model_comparison.csv')}
    write('combined_summary.json',{'status':'complete_for_three_observed_periods','input_fingerprints':fingerprints,'output_fingerprints':outputs})
    validate_published(tmp_path)
    (tmp_path/'fold_metrics.csv').write_text('fold\nchanged\n')
    with pytest.raises(ValueError,match='stale'): validate_published(tmp_path)


def test_public_analysis_checks_aggregate_fingerprints_without_case_files(tmp_path):
    import shutil
    from src.forecasting.phase3_report_guard import validate_analysis, validate_public_analysis
    source = Path(__file__).resolve().parents[1] / 'reports/phase3'
    for name in ('backtest_manifest.json', 'backtest_results.json', 'fold_metrics.csv',
                 'model_comparison.csv', 'peak_event_benchmark.json', 'uncertainty_comparison.json',
                 'ablation_results.json', 'combined_summary.json', 'combined_fold_metrics.csv',
                 'combined_model_comparison.csv', 'analysis_manifest.json',
                 'combined_peak_event_benchmark.json', 'peak_probability_reliability.json',
                 'uncertainty_summary.csv', 'public_analysis_manifest.json',
                 'supplemental/coverage_plan.json', 'supplemental/results.json',
                 'supplemental/run_status.json'):
        destination = tmp_path / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / name, destination)
    validate_public_analysis(tmp_path)
    with pytest.raises(FileNotFoundError):
        validate_analysis(tmp_path)
    with (tmp_path / 'peak_probability_reliability.json').open('a') as output:
        output.write(' ')
    with pytest.raises(ValueError, match='Public analysis'):
        validate_public_analysis(tmp_path)
