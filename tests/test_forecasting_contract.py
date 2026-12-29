from pathlib import Path
import numpy as np
import pytest
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from src.forecasting.features import build_features, make_examples, SCHEMA, SCHEMA_VERSION
from src.forecasting.evaluation import metrics, improvement, chronological_splits
from src.forecasting.data import validate_time_index, PROVENANCE
from src.forecasting.predict import forecast
from src.forecasting import artifacts

@pytest.fixture
def trained():
    p=np.arange(100,dtype=float)**1.1
    X,y,origins=make_examples(p)
    model=make_pipeline(StandardScaler(),Ridge()).fit(X[:60],y[:60])
    a={'building':'library','horizon':1,'features':SCHEMA,'schema_version':SCHEMA_VERSION,'provenance':PROVENANCE,'model_type':'ridge','model':model}
    return p, model, a

def test_future_mutation_does_not_change_features_or_frozen_prediction(trained):
    p,model,_=trained; origin=40; changed=p.copy(); changed[origin+1:]=1e12
    X,_,o=make_examples(p); Z,_,oz=make_examples(changed)
    x=X[np.flatnonzero(o==origin)[0]]; z=Z[np.flatnonzero(oz==origin)[0]]
    np.testing.assert_array_equal(x,z); np.testing.assert_array_equal(model.predict([x]),model.predict([z]))

def test_future_target_alignment():
    p=np.arange(30,dtype=float); X,y,o=make_examples(p,3)
    np.testing.assert_array_equal(y,p[o+3]); assert np.all(y != X[:,0])

def test_preprocessing_train_only(trained):
    p,_,_=trained; X,y,o=make_examples(p); mask,_,_=chronological_splits(o,len(p)); a=make_pipeline(StandardScaler(),Ridge()).fit(X[mask],y[mask]); p[70:]=1e15
    X2,y2,o2=make_examples(p); mask2,_,_=chronological_splits(o2,len(p)); b=make_pipeline(StandardScaler(),Ridge()).fit(X2[mask2],y2[mask2]); np.testing.assert_array_equal(a[0].mean_,b[0].mean_)

def test_chronological_purging():
    o=np.arange(5,95); horizon=4; masks=chronological_splits(o,100,horizon); targets=[set(o[m]+horizon) for m in masks]
    assert targets[0].isdisjoint(targets[1]) and targets[1].isdisjoint(targets[2]); assert max(targets[0])<70 and max(targets[1])<85
    assert min(o[masks[1]])>=70 and min(o[masks[2]])>=85

def test_lag_rolling_and_missing():
    np.testing.assert_allclose(build_features([1,2,3,4,5,6]),[6,5,4,1,3.5,np.std([1,2,3,4,5,6]),1,6,1])
    with pytest.raises(ValueError): build_features([1,2,np.nan,4,5,6])
    X,y,o=make_examples([1,2,np.nan,4,5,6,7,8,9,10,11]); assert list(o)==[8,9]

def test_irregular_timestamps_never_interpreted_as_duration():
    validate_time_index(['2020-01-01','2020-01-01 00:01','2020-01-01 00:20'])
    with pytest.raises(ValueError): artifacts.load_artifact('library',60)

def test_training_inference_parity(trained):
    p,model,a=trained; X,y,o=make_examples(p); i=20; x=build_features(p[:o[i]+1]); np.testing.assert_allclose(X[i],x,rtol=1e-12,atol=1e-12)
    assert forecast('library',p[:o[i]+1],artifact=a)['prediction_w']==pytest.approx(model.predict([X[i]])[0])

def test_persistence_baseline_and_no_seasonal_on_unverified_data():
    a={'building':'library','horizon':1,'features':SCHEMA,'schema_version':SCHEMA_VERSION,'provenance':PROVENANCE,'model_type':'persistence'}
    assert forecast('library',[1,2,3,4,5,6],artifact=a)['prediction_w']==6
    with pytest.raises(ValueError): artifacts.load_artifact('library',144)

def test_metrics_edge_cases():
    assert metrics([0,0],[0,0])['mae']==0
    assert metrics([3,3],[2,2])['rmse']==1
    assert improvement(0,0) is None
    for y,p in [([],[]),([1,np.nan],[1,2]),([1],[np.inf]),([1],[1,2])]:
        with pytest.raises(ValueError): metrics(y,p)

def test_artifact_roundtrip_and_rejection(trained,tmp_path,monkeypatch):
    p,_,a=trained; monkeypatch.setattr(artifacts,'ARTIFACTS',tmp_path); artifacts.save_artifact('library',a); b=artifacts.load_artifact('library'); assert forecast('library',p,artifact=b)==forecast('library',p,artifact=a)
    b['features']=['bad']; artifacts.save_artifact('library',b)
    with pytest.raises(ValueError): artifacts.load_artifact('library')
    a['building']='academic'; artifacts.save_artifact('library',a)
    with pytest.raises(ValueError): artifacts.load_artifact('library')
    with pytest.raises(ValueError): artifacts.load_artifact('library',2)

@pytest.mark.parametrize('timestamps', [['bad'], ['2020-01-01','2020-01-01'], ['2020-01-02','2020-01-01']])
def test_invalid_timestamp_integrity(timestamps):
    with pytest.raises(ValueError): validate_time_index(timestamps)

def test_insufficient_or_missing_history(trained):
    _,_,a=trained
    with pytest.raises(ValueError): forecast('library',[1,2],artifact=a)
    with pytest.raises(ValueError): forecast('library',[1,2,3,4,5,np.nan],artifact=a)

def test_dashboard_app():
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_file(Path(__file__).resolve().parents[1] / 'src/dashboard/app.py', default_timeout=30).run()
    assert not app.exception
    assert len(app.selectbox)==1
    app.selectbox[0].select('library').run()
    assert not app.exception
    app.button[0].click().run()
    assert not app.exception
    assert any('Predicted power' in m.label for m in app.metric)
    assert any('observation step' in x.value.lower() for x in app.caption)
    assert not any('accuracy' in str(x.value).lower() for x in app.markdown)

def test_dashboard_missing_artifact(monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.setattr(artifacts,'ARTIFACTS',artifacts.ROOT/'models'/'missing-test-artifacts')
    app=AppTest.from_file(Path(__file__).resolve().parents[1] / 'src/dashboard/app.py',default_timeout=30).run()
    assert not app.exception
    assert any('Forecast unavailable' in x.value for x in app.info)
    assert len(app.selectbox)==1

def test_unsupported_provenance_rejected(trained):
    p,_,a=trained; a['provenance']='unverified_other_source'
    with pytest.raises(ValueError): forecast('library',p,artifact=a)
