from pathlib import Path
import json
import numpy as np
import pandas as pd
import pytest
from src.forecasting.data import ROOT, fingerprint
from src.forecasting.provenance import admit_clock_time, validate_mapping, verify_local_fingerprint
from src.forecasting.raw_ingestion import iter_raw
from src.forecasting.temporal_data import exact_target, seasonal_reference
from src.forecasting.energy import scenario

GOOD={k:True for k in ('publisher_authenticated_content','documented_meter_mapping','unix_seconds','timezone_known','watts','ordered_unique_timestamps','sufficient_observations','measurement_quality_acceptable')}

def test_source_manifest_and_admission():
    obj=json.loads((ROOT/'reports/provenance/source_manifest.json').read_text())
    assert obj['schema_version']==1 and len(obj['building_files'])==7
    assert obj['local_archive']['publisher_content_matched'] is True and all(f['matches_local_archive_member'] for f in obj['building_files'].values())
    assert not admit_clock_time({**GOOD,'publisher_authenticated_content':False})
    decisions=json.loads((ROOT/'reports/temporal_admission.json').read_text())['buildings']; assert sum(x['clock_time_admitted'] for x in decisions.values())==6; assert not decisions['lecture_hall']['clock_time_admitted']

def test_hash_and_meter_mapping(tmp_path):
    p=tmp_path/'library_build_mains.csv'; p.write_text('content')
    assert verify_local_fingerprint(p,fingerprint(p)); p.write_text('altered')
    with pytest.raises(ValueError): verify_local_fingerprint(p,'0'*64)
    with pytest.raises(ValueError): validate_mapping('library','lecture_build_mains.csv')

def test_raw_ingestion_preserves_original_values_and_immutable(tmp_path):
    p=tmp_path/'library_build_mains.csv'; p.write_text('timestamp,power\n1376073000,0\n1376073060,bad\n1376073180,-1\n1376073180,2\n1376073120,3\n')
    before=fingerprint(p); chunks=list(iter_raw(p,'library',timezone='Asia/Kolkata',chunksize=2)); d=pd.concat(chunks)
    assert fingerprint(p)==before and d.source_row.tolist()==list(range(5))
    assert str(d.timestamp_utc.iloc[0])=='2013-08-09 18:30:00+00:00'
    assert d.power_w.iloc[0]==0 and np.isnan(d.power_w.iloc[1]) and d.power_w.iloc[2]==-1
    assert d.timestamp_utc.duplicated().sum()==1 and not d.timestamp_utc.is_monotonic_increasing
    with pytest.raises(ValueError): list(iter_raw(p,'library',timezone=None))

def test_exact_elapsed_target_and_provenance_guard():
    times=pd.to_datetime(['2020-01-01 00:00Z','2020-01-01 00:01Z','2020-01-01 00:30Z','2020-01-01 01:00Z']); p=[1,2,3,4]
    assert exact_target(times,p,0,'30min',GOOD)==(2,3.0)
    with pytest.raises(ValueError): exact_target(times,p,1,'30min',GOOD)
    with pytest.raises(ValueError): exact_target(times,[1,2,np.nan,4],0,'30min',GOOD)
    with pytest.raises(ValueError): exact_target(times,p,0,'2min',GOOD)
    with pytest.raises(ValueError): exact_target(times,p,0,'30min',{})

def test_seasonal_never_uses_future_reference():
    times=pd.date_range('2020-01-01',periods=4,freq='h',tz='UTC'); p=[1,2,3,4]
    assert seasonal_reference(times,p,1,times[2],'2h',GOOD)==1
    with pytest.raises(ValueError): seasonal_reference(times,p,0,times[3],'1h',GOOD)

def test_hypothetical_scenario():
    assert scenario(2,1)['hypothetical_kwh']==2
    assert 'Hypothetical' in scenario(2,1)['label']
    with pytest.raises(ValueError): scenario(-1,2)

def test_dashboard_provenance_and_scenario():
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_file(Path(__file__).resolve().parents[1] / 'src/dashboard/app.py',default_timeout=30).run()
    assert not app.exception
    assert any('publisher size and md5' in str(x.value).lower() for x in app.caption)
    assert any('hypothetical reduction' in str(x.value).lower() for x in app.markdown)
    assert any('observation step' in str(x.value).lower() for x in app.caption)

def test_reconstruction_preserves_rows_no_overwrite_or_implicit_admission(tmp_path):
    from src.forecasting.reconstruct import reconstruct
    p=tmp_path/'library_build_mains.csv'; p.write_text('timestamp,power\n1376073000,0\ninvalid,NA\n1376073120,42\n')
    out=tmp_path/'reconstructed'/'library.csv'; before=fingerprint(p)
    reconstruct(p,'library',out,before,limit=2)
    data=pd.read_csv(out); meta=json.loads(out.with_suffix('.json').read_text())
    assert fingerprint(p)==before and len(data)==2
    assert data.original_timestamp.tolist()==['1376073000','invalid']
    assert data.power_w.iloc[0]==0 and pd.isna(data.power_w.iloc[1])
    assert meta['clock_time_admitted'] is False and meta['sample_limit']==2
    with pytest.raises(FileExistsError): reconstruct(p,'library',out,before,limit=2)


def test_time_grid_features_future_mutation_and_prefix_parity():
    from src.forecasting.temporal_features import regular_grid, feature_table
    t=pd.date_range('2020-01-01',periods=12000,freq='min',tz='UTC'); p=np.arange(len(t),dtype=float); origin=11000
    grid=regular_grid(t,p); x=feature_table(grid,60).iloc[origin]
    changed=p.copy(); changed[origin+1:]=1e14; mutated=feature_table(regular_grid(t,changed),60).iloc[origin]
    np.testing.assert_allclose(x,mutated)
    prefix=feature_table(grid.iloc[:origin+1],60).iloc[-1]; np.testing.assert_allclose(x,prefix)
    missing=grid.copy(); missing.iloc[origin-10]=np.nan
    assert pd.isna(feature_table(missing,60).iloc[origin]['rolling_mean_60m'])
    assert x['day_naive']==p[origin-(1440-60)] and x['week_naive']==p[origin-(10080-60)]

def test_calibration_partition_and_interval_edges():
    from src.forecasting.temporal_train import temporal_splits,quantile_radius,binary_metrics
    n=1000; h=30; masks=temporal_splits(np.ones(n,dtype=bool),n,h); train,val,cal,test=masks
    assert max(np.flatnonzero(train)+h)<600 and max(np.flatnonzero(val)+h)<750
    assert min(np.flatnonzero(cal))>=750 and max(np.flatnonzero(cal)+h)<850 and min(np.flatnonzero(test))>=850
    assert quantile_radius(np.zeros(40),0.9)==0
    assert quantile_radius(np.arange(40),0.8)>=0
    with pytest.raises(ValueError): quantile_radius(np.ones(29),0.9)
    assert binary_metrics([True,False],[False,True])['f1']==0

def test_temporal_inference_artifact_isolation_and_parity():
    from src.forecasting.temporal_features import regular_grid,feature_table,SCHEMA,SCHEMA_VERSION
    from src.forecasting.temporal_predict import predict_from_series
    t=pd.date_range('2020-01-01',periods=11000,freq='min',tz='UTC'); series=regular_grid(t,np.arange(len(t),dtype=float))
    a={'building':'library','horizon_minutes':60,'mode':'clock_time','schema':SCHEMA,'schema_version':SCHEMA_VERSION,'provenance':'VERIFIED_TIME_SERIES','model_type':'persistence','radii_w':{'0.8':2,'0.9':3},'peak_threshold_w':12000,'boundaries':{'calibration':{'target_last':str(t[10500])}}}
    forecast=predict_from_series(series,'library',60,a)
    assert forecast['prediction_w']==feature_table(series,60).iloc[-1]['last']
    assert forecast['interval_90_w']==[forecast['prediction_w']-3,forecast['prediction_w']+3]
    with pytest.raises(ValueError): predict_from_series(series,'library',60,{**a,'mode':'sequence'})
    with pytest.raises(ValueError): predict_from_series(series,'library',60,a,str(t[10000]))

def test_dashboard_clock_time_forecast_and_measurement_uncertain_block():
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_file(Path(__file__).resolve().parents[1] / 'src/dashboard/app.py',default_timeout=45).run()
    app.selectbox[0].select('library').run()
    app.radio[0].set_value('1 hour').run()
    app.button[1].click().run()
    assert not app.exception
    assert any(x.label=='Clock-time predicted power' for x in app.metric)
    assert any('empirical 80% interval' in str(x.value).lower() for x in app.markdown)
    app.selectbox[0].select('lecture_hall').run()
    app.button[1].click().run()
    assert not app.exception
    assert any('clock-time forecast unavailable' in str(x.value).lower() for x in app.info)

def test_sequence_replay_cannot_precede_model_selection():
    from src.forecasting.predict import forecast
    from src.forecasting.features import SCHEMA, SCHEMA_VERSION
    artifact={'building':'library','horizon':1,'features':SCHEMA,'schema_version':SCHEMA_VERSION,'provenance':'PROVISIONAL_SEQUENCE','model_type':'persistence','boundaries':{'validation':{'target_last':10}}}
    with pytest.raises(ValueError): forecast('library',list(range(10)),artifact=artifact)
    assert forecast('library',list(range(11)),artifact=artifact)['prediction_w']==10

def test_frozen_temporal_ridge_prediction_ignores_future_mutation():
    from sklearn.linear_model import Ridge
    from src.forecasting.temporal_features import regular_grid, feature_table, SCHEMA, SCHEMA_VERSION
    from src.forecasting.temporal_predict import predict_from_series
    times=pd.date_range('2020-01-01',periods=12000,freq='min',tz='UTC'); p=1000+np.sin(np.arange(len(times))/50)*100
    series=regular_grid(times,p); table=feature_table(series,60).dropna(); model=Ridge().fit(table.iloc[:300].to_numpy(),p[table.index.get_indexer_for(table.index[:300])])
    artifact={'building':'library','horizon_minutes':60,'mode':'clock_time','schema':SCHEMA,'schema_version':SCHEMA_VERSION,'provenance':'VERIFIED_TIME_SERIES','model_type':'ridge','model':model,'radii_w':{'0.8':2,'0.9':3},'peak_threshold_w':12000,'boundaries':{'calibration':{'target_last':str(times[10500])}}}
    origin=times[11000]; original=predict_from_series(series,'library',60,artifact,str(origin))
    mutated=series.copy(); mutated.loc[mutated.index>origin]=1e12
    changed=predict_from_series(mutated,'library',60,artifact,str(origin))
    assert original['prediction_w']==pytest.approx(changed['prediction_w'])
    assert original['prediction_w']==pytest.approx(model.predict([feature_table(series,60).loc[origin].to_numpy()])[0])
