"""Generation lifecycle and service contract tests using trusted local fixtures."""
import json
from dataclasses import asdict
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import pytest
from src.forecasting import research_generation as gen
from src.forecasting import forecast_service as svc
from src.forecasting.data import fingerprint


def fixture_generation(root,name):
    d=root/name;d.mkdir(parents=True);schema=gen.PHASE2_SCHEMA if name=='phase2' else gen.RESEARCH_SCHEMA;entries={};config={'fixture':name};config_sha=gen.digest(config)
    for b in gen.BUILDINGS:
        for h in gen.HORIZONS:
            filename=gen.artifact_name(b,h); obj={'mode':'clock_time','building':b,'horizon_minutes':h,'schema':schema,'source_sha256':'a'*64,'model_type':'persistence','provenance':'VERIFIED_TIME_SERIES','radii_w':{'0.8':1.,'0.9':2.},'peak_threshold_w':100.,'median':1.,'model':None,'boundaries':{'train':{'target_last':'2019-12-01 00:00:00+00:00'},'validation':{'origin_first':'2019-12-02 00:00:00+00:00','target_last':'2019-12-15 00:00:00+00:00'},'calibration':{'eligible':50,'origin_first':'2019-12-16 00:00:00+00:00','target_last':'2020-01-01 00:00:00+00:00'}}}
            joblib.dump(obj,d/filename);entries[f'{b}:{h}']={'filename':filename,'building':b,'horizon_minutes':h,'sha256':fingerprint(d/filename),'source_sha256':'a'*64,'model_type':'persistence','feature_schema':schema,'boundaries':obj['boundaries'],'calibration_n':50,'training_configuration_sha256':config_sha}
    manifest={'manifest_version':1,'generation':name,'mode':'phase2' if name=='phase2' else 'research','status':'complete','dependencies':gen.dependencies(),'models':entries}
    if name!='phase2':manifest.update(configuration=config,configuration_sha256=config_sha)
    (d/'manifest.json').write_text(json.dumps(manifest));return d


def test_atomic_activation_preservation_and_rollback(tmp_path,monkeypatch):
    monkeypatch.setattr(gen,'GEN_ROOT',tmp_path);fixture_generation(tmp_path,'phase2');new=fixture_generation(tmp_path,'research_v1')
    gen.activate('phase2'); assert gen.active_generation()=='phase2'
    (new/'library_60m.joblib').write_bytes(b'corrupt')
    with pytest.raises(ValueError,match='checksum'): gen.activate('research_v1')
    assert gen.active_generation()=='phase2'
    (new/'library_60m.joblib').unlink(); good=fixture_generation(tmp_path/'other','research_v1'); (new/'library_60m.joblib').write_bytes((good/'library_60m.joblib').read_bytes())
    gen.activate('research_v1'); assert gen.active_generation()=='research_v1'
    gen.rollback();assert gen.active_generation()=='phase2'
    pointer=json.loads((tmp_path/'active.json').read_text());assert pointer['previous_generation']=='research_v1'


def test_incomplete_generation_and_missing_file_fail_closed(tmp_path,monkeypatch):
    monkeypatch.setattr(gen,'GEN_ROOT',tmp_path);d=fixture_generation(tmp_path,'research_v1'); p=d/'manifest.json';m=json.loads(p.read_text());m['status']='running';p.write_text(json.dumps(m))
    with pytest.raises(ValueError,match='Incomplete'): gen.activate('research_v1')
    assert not (tmp_path/'active.json').exists()
    m['status']='complete';p.write_text(json.dumps(m));(d/'library_60m.joblib').unlink()
    with pytest.raises(ValueError,match='Missing'):gen.activate('research_v1')


def test_failed_training_does_not_publish_or_replace_active_generation(tmp_path,monkeypatch):
    root=tmp_path/'project'; root.mkdir(); generations=root/'models'; generations.mkdir()
    monkeypatch.setattr(gen,'ROOT',root); monkeypatch.setattr(gen,'GEN_ROOT',generations)
    fixture_generation(generations,'phase2'); gen.activate('phase2')
    source=root/'reports/provenance/source_manifest.json'; source.parent.mkdir(parents=True)
    source.write_text(json.dumps({'building_files':{b:{'sha256':'a'*64} for b in gen.BUILDINGS}}))
    for name in ('phase3_backtest.py','temporal_features.py','temporal_train.py'):
        path=root/'src/forecasting'/name; path.parent.mkdir(parents=True,exist_ok=True); path.write_text('# fixture\n')
    monkeypatch.setattr(gen,'require_resources',lambda:{'MemAvailable':2_000_000,'SwapFree':100_000,'psi_some_avg10':0})
    monkeypatch.setattr(gen,'load_raw',lambda building:(None,'a'*64))
    calls=[]
    def fail_after_one(*args):
        calls.append(args)
        if len(calls)>1: raise RuntimeError('fixture training failure')
        return {'model_type':'persistence','schema':gen.RESEARCH_SCHEMA,'boundaries':{'calibration':{'eligible':50}},'validation':{},'selection_rationale':'fixture'}
    monkeypatch.setattr(gen,'train_one',fail_after_one)
    with pytest.raises(RuntimeError,match='fixture training failure'):
        gen.train_generation()
    assert gen.active_generation()=='phase2'
    assert not (generations/'research_v1').exists()
    stages=list(generations.glob('.research_v1-staging-*'))
    status=json.loads((stages[0]/'run_status.json').read_text())
    assert len(stages)==1 and status['status']=='failed' and status['completed']==1


def test_schema_mismatch_and_malformed_metadata(tmp_path,monkeypatch):
    monkeypatch.setattr(gen,'GEN_ROOT',tmp_path);d=fixture_generation(tmp_path,'research_v1');p=d/'manifest.json';m=json.loads(p.read_text());m['models']['library:60']['feature_schema']=['bad'];p.write_text(json.dumps(m))
    with pytest.raises(ValueError,match='schema'):gen.activate('research_v1')
    p.write_text('{broken')
    with pytest.raises(ValueError,match='Malformed'):gen.activate('research_v1')


def test_allowlist_and_traversal_rejected(tmp_path,monkeypatch):
    monkeypatch.setattr(gen,'GEN_ROOT',tmp_path)
    for name in ('../research_v1','research_v1/../../etc','unknown',''):
        with pytest.raises(ValueError):gen.activate(name)
    for b,h in [('lecture_hall',60),('library',7),('../library',60),('library',True)]:
        with pytest.raises(ValueError):gen.artifact_name(b,h)


def test_service_request_errors_are_structured():
    for req,code in [(svc.ForecastRequest('lecture_hall',60),'METER_EXCLUDED'),(svc.ForecastRequest('../library',60),'UNKNOWN_BUILDING'),(svc.ForecastRequest('library',7),'UNSUPPORTED_HORIZON'),(svc.ForecastRequest('library',60,'not-a-time'),'INVALID_ORIGIN'),(svc.ForecastRequest('library',60,None,'../phase2'),'INVALID_GENERATION')]:
        with pytest.raises(svc.ForecastError) as exc:svc.validate_request(req)
        assert exc.value.to_dict()['error']['code']==code


def test_shared_contract_target_reliability_and_feature_history(monkeypatch):
    t=pd.date_range('2020-01-01',periods=12000,freq='min',tz='UTC'); series=pd.Series(np.arange(len(t),dtype=float),index=t)
    a={'model_type':'persistence','model':None,'median':0.,'radii_w':{'0.8':1.,'0.9':2.},'peak_threshold_w':20000.,'boundaries':{'calibration':{'eligible':50,'target_last':str(t[10500])}}}
    monkeypatch.setattr(gen,'active_generation',lambda:'research_v1');monkeypatch.setattr(gen,'load_artifact',lambda *args:a);monkeypatch.setattr(svc,'verify_generation_code',lambda *args:None);monkeypatch.setattr(svc,'verify_research_artifact',lambda *args:None);monkeypatch.setattr(svc,'load_raw',lambda b:(series,'a'*64))
    out=asdict(svc.forecast(svc.ForecastRequest('library',60)))
    assert pd.Timestamp(out['target_utc'])-pd.Timestamp(out['origin_utc'])==pd.Timedelta(hours=1)
    assert out['prediction_w']==series.iloc[-1] and out['model_generation']=='research_v1' and out['historical_data'] is True
    assert out['interval_90_w']==[out['prediction_w']-2,out['prediction_w']+2]
    with pytest.raises(svc.ForecastError,match='selection and calibration'):svc.forecast(svc.ForecastRequest('library',60,str(t[10000])))
    broken=series.copy();broken.iloc[-2]=np.nan;monkeypatch.setattr(svc,'load_raw',lambda b:(broken,'a'*64))
    with pytest.raises(svc.ForecastError) as exc:svc.forecast(svc.ForecastRequest('library',60))
    assert exc.value.code=='INSUFFICIENT_HISTORY'


def test_guarded_supplemental_metadata_rejects_missing_corrupt_and_changed(tmp_path):
    from src.forecasting.phase3_supplemental import validate_resume_metadata
    from src.forecasting.phase3_backtest import config_hash
    with pytest.raises(ValueError,match='missing or malformed'):validate_resume_metadata(tmp_path)
    config={'source_sha256':{'library':'a'*64},'base_code_sha256':'b'*64};key=config_hash(config)
    (tmp_path/'coverage_plan.json').write_text(json.dumps({'config':config,'config_sha256':key}))
    (tmp_path/'run_status.json').write_text('{bad')
    with pytest.raises(ValueError,match='missing or malformed'):validate_resume_metadata(tmp_path)
    (tmp_path/'run_status.json').write_text(json.dumps({'status':'running','config_sha256':key}))
    validate_resume_metadata(tmp_path)
    for field in ('source_sha256','base_code_sha256'):
        changed=dict(config);changed[field]='changed';(tmp_path/'coverage_plan.json').write_text(json.dumps({'config':changed,'config_sha256':key}))
        with pytest.raises(ValueError,match='fingerprint'):validate_resume_metadata(tmp_path)
    (tmp_path/'coverage_plan.json').write_text(json.dumps({'config':config,'config_sha256':key}))
    (tmp_path/'run_status.json').write_text(json.dumps({'status':'complete','config_sha256':key}))
    with pytest.raises(ValueError,match='results metadata'):validate_resume_metadata(tmp_path)
    (tmp_path/'results.json').write_text(json.dumps({'status':'partial','config_sha256':key,'expected':15,'completed':2}))
    with pytest.raises(ValueError,match='incomplete'):validate_resume_metadata(tmp_path)


def test_generation_object_mismatch_and_symlink_rejected(tmp_path,monkeypatch):
    monkeypatch.setattr(gen,'GEN_ROOT',tmp_path);d=fixture_generation(tmp_path,'research_v1');mfile=d/'manifest.json';m=json.loads(mfile.read_text());path=d/'library_60m.joblib';obj=joblib.load(path);obj['building']='academic';joblib.dump(obj,path);m['models']['library:60']['sha256']=fingerprint(path);mfile.write_text(json.dumps(m))
    with pytest.raises(ValueError,match='contents mismatch'):gen.activate('research_v1')
    (tmp_path/'phase2').symlink_to(d,target_is_directory=True)
    with pytest.raises(ValueError,match='Untrusted'):gen.activate('phase2')


def test_generation_rejects_wrong_horizon_and_incompatible_artifact(tmp_path,monkeypatch):
    monkeypatch.setattr(gen,'GEN_ROOT',tmp_path);d=fixture_generation(tmp_path,'research_v1')
    with pytest.raises(ValueError):gen.load_artifact('research_v1','library',7,'a'*64)
    with pytest.raises(ValueError,match='Source fingerprint'):gen.load_artifact('research_v1','library',60,'b'*64)
    p=d/'manifest.json';m=json.loads(p.read_text());m['models']['library:60']['horizon_minutes']=30;p.write_text(json.dumps(m))
    with pytest.raises(ValueError,match='metadata'):gen.validate_generation('research_v1')


def test_stale_code_and_mismatched_artifact_are_explicit(monkeypatch):
    monkeypatch.setattr(gen,'validate_generation',lambda *a,**kw:{'configuration':{'source_code_sha256':{'generator':'bad'}}})
    with pytest.raises(svc.ForecastError) as exc:svc.verify_generation_code('research_v1')
    assert exc.value.code=='STALE_GENERATION'
    monkeypatch.setattr(gen,'validate_generation',lambda *a,**kw:{'configuration_sha256':'correct','models':{'library:60':{'training_configuration_sha256':'correct','boundaries':{},'validation_metrics':{}}}})
    with pytest.raises(svc.ForecastError) as exc:svc.verify_research_artifact('research_v1',svc.ForecastRequest('library',60),{'training_configuration_sha256':'wrong','boundaries':{},'validation':{},'schema_version':1})
    assert exc.value.code=='INVALID_ARTIFACT'


def test_dashboard_missing_active_artifact_and_scenario(tmp_path,monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.setattr(gen,'GEN_ROOT',tmp_path)
    app=AppTest.from_file(Path(__file__).resolve().parents[1] / 'src/dashboard/app.py',default_timeout=30).run()
    app.radio[0].set_value('1 hour').run();app.button[1].click().run()
    assert not app.exception and any('Clock-time forecast unavailable' in v.value for v in app.info)
    app.number_input[3].set_value(5.0).run()
    assert any('Hypothetical scenario amount: 10.00' in x.value for x in app.markdown)
    assert any('Navigate' in x.value for x in app.sidebar.markdown)


def test_dashboard_cli_parity_with_local_raw():
    import os, subprocess, sys
    from streamlit.testing.v1 import AppTest
    from src.forecasting.data import ROOT
    if not (ROOT/'data/raw/energy_dataset/energy_dataset/library_build_mains.csv').exists(): pytest.skip('Local raw meter unavailable')
    app=AppTest.from_file(Path(__file__).resolve().parents[1] / 'src/dashboard/app.py',default_timeout=45).run()
    app.selectbox[0].select('library').run();app.radio[0].set_value('1 hour').run();app.button[1].click().run()
    assert not app.exception
    dashboard=app.session_state['last_forecast']
    command=[sys.executable,'-m','src.forecasting.forecast_service','--building','library','--horizon-minutes','60']
    output=subprocess.run(command,check=True,text=True,capture_output=True,env={**os.environ,'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1','MKL_NUM_THREADS':'1'})
    assert dashboard==json.loads(output.stdout)
