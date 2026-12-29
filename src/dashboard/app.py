"""Local campus energy forecasting and historical research dashboard."""
import sys
from dataclasses import asdict
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
import json
import numpy as np
import pandas as pd
import altair as alt
import streamlit as st
from src.forecasting.data import BUILDINGS, load_sequence, source_path, fingerprint
from src.forecasting.artifacts import load_artifact
from src.forecasting.predict import forecast
from src.forecasting.energy import scenario
from src.forecasting.phase3_report_guard import validate_published, validate_public_analysis
from src.forecasting.forecast_service import ForecastRequest, ForecastError, forecast as service_forecast
from src.forecasting.research_generation import active_generation

st.set_page_config(page_title='Campus Energy Demand Forecasting and Analytics', layout='wide')
st.markdown('''<style>
.block-container {max-width: 1440px; padding-top: 2rem; padding-bottom: 3rem;}
[data-testid="stMetric"] {background: rgba(127,127,127,.07); border: 1px solid rgba(127,127,127,.18); border-radius: .65rem; padding: .8rem;}
h1, h2, h3 {letter-spacing: -.02em;}
</style>''',unsafe_allow_html=True)
st.title('Campus Energy Demand Forecasting and Analytics')
st.caption('Historical research workspace · power in watts · no live meter connection')
st.sidebar.markdown('**Navigate**  \n[Overview](#campus-data-status) · [Forecast](#forecast)  \n[Backtesting](#historical-backtesting-and-model-comparison) · [Model performance](#model-performance)  \n[Peak demand](#peak-demand-research) · [Data quality](#data-quality-and-source-evidence)  \n[Scenarios](#hypothetical-energy-scenario) · [Methodology](#methodology)')
st.warning('Historical dataset; no live sensors. Processed timestamps were fabricated. Verified raw-meter clock-time forecasts and provisional observation-step forecasts are separate tasks.')
building=st.sidebar.selectbox('Building', BUILDINGS, format_func=lambda s:s.replace('_',' ').title())
try:
    data=load_sequence(building)
except (OSError, ValueError):
    st.error('Historical data unavailable. Check the committed processed CSV for this meter.'); st.stop()
st.header('Campus data status')
try: generation_name=active_generation()
except (OSError,ValueError,KeyError): generation_name='Unavailable'
a,b,c,d=st.columns(4)
a.metric('Admitted meters','6'); b.metric('Point horizons','5'); c.metric('Meter / horizon pairs','30'); d.metric('Serving mode','Research' if generation_name!='Unavailable' else 'Unavailable')
st.caption(f'Active generation: {generation_name}. Research use only; Phase 3 backtests evaluate separate historical models.')
try:
    decisions=json.loads((ROOT/'reports/temporal_admission.json').read_text())['buildings']
    st.dataframe(pd.DataFrame([{'Building': b.replace('_',' ').title(), 'Raw status': decisions[b]['status'], 'Clock-time forecasts': 'Admitted' if decisions[b]['clock_time_admitted'] else 'Blocked'} for b in BUILDINGS]), hide_index=True)
    st.caption('Raw archive matches the publisher size and MD5; extracted meters match ZIP-member SHA-256. Committed processed sequences remain provisional. Lecture Hall is measurement-uncertain.')
except (OSError, KeyError, ValueError):
    st.info('Raw provenance report unavailable. Run the raw audit when local source files are available.')
st.header('Historical overview')
st.write(f'{len(data):,} observations; index is sequence order, not verified time.')
finite=data[np.isfinite(data)]
if len(finite): st.write(f'Mean: {finite.mean():,.2f} W · minimum: {finite.min():,.2f} W · maximum: {finite.max():,.2f} W')
if len(finite) and np.ptp(finite)==0: st.warning('This sequence is constant. Zeros may reflect real consumption or unavailable/faulty measurements; this cannot be determined here.')
st.line_chart(pd.DataFrame({'Observed power (W)':data},index=pd.Index(range(len(data)),name='Observation index')))
st.header('Forecast')
horizon_label=st.radio('Available horizon', ['One observation step', '1 minute', '30 minutes', '1 hour', '6 hours', '24 hours'], horizontal=True)
if horizon_label != 'One observation step':
    st.info('Clock-time forecasts use authenticated local raw meter observations; point forecasts are not trajectories. Lecture Hall is excluded.')
st.caption('Horizon: one observation step for the provisional sequence forecast below. A historical replay uses only measurements through the selected origin.')
origin=st.number_input('Forecast origin index',min_value=0,max_value=len(data)-1,value=len(data)-1,step=1)
try:
    artifact=load_artifact(building)
    if fingerprint(source_path(building)) != artifact['fingerprint']: raise ValueError('Source data fingerprint differs from artifact')
    if st.button('Generate forecast'):
        result=forecast(building,data[:origin+1],artifact=artifact)
        st.write('Historical replay' if origin+1<len(data) else 'Forecast beyond the latest available observation')
        st.write(f"Origin index {origin} → target index {origin+1} (one observation step)")
        st.metric('Predicted power',f"{result['prediction_w']:,.2f} W")
        st.write(f"Persistence baseline: {result['persistence_w']:,.2f} W")
        if origin+1<len(data) and np.isfinite(data[origin+1]): st.write(f'Observed target: {data[origin+1]:,.2f} W')
except (FileNotFoundError, ValueError, KeyError, OSError):
    st.info('Forecast unavailable. Check data provenance and regenerate trusted local sequence artifacts.')
if horizon_label != 'One observation step':
    minutes={'1 minute':1,'30 minutes':30,'1 hour':60,'6 hours':360,'24 hours':1440}[horizon_label]
    st.subheader(f'Clock-time point forecast: {horizon_label}')
    historical=st.text_input('Optional historical origin (ISO 8601 with timezone)', value='', help='Leave empty for the last available historical reading. Replays before calibration ends are unavailable.')
    if st.button('Generate clock-time forecast'):
        try:
            temporal=service_forecast(ForecastRequest(building,minutes,historical or None))
            st.session_state['last_forecast']=asdict(temporal)
            st.caption(f"{building.replace('_', ' ').title()} · meter file: {temporal.meter_identity}")
            st.write(f"{temporal.forecast_mode}: {temporal.origin_utc} → {temporal.target_utc}")
            st.metric('Clock-time predicted power', f"{temporal.prediction_w:,.2f} W")
            st.write(f"Model: {temporal.model_identity}; generation: {temporal.model_generation}; persistence {temporal.persistence_w:,.2f} W; daily naive {temporal.daily_naive_w:,.2f} W; weekly naive {temporal.weekly_naive_w:,.2f} W")
            st.write(f"Empirical 80% interval: {temporal.interval_80_w[0]:,.2f}–{temporal.interval_80_w[1]:,.2f} W; 90% interval: {temporal.interval_90_w[0]:,.2f}–{temporal.interval_90_w[1]:,.2f} W")
            st.write(f"Training 95th percentile threshold: {temporal.peak_threshold_w:,.2f} W; point exceeds: {temporal.point_exceeds_threshold}; 90% interval overlaps: {temporal.interval_90_overlaps_threshold}")
            st.caption(temporal.calibration_status)
            rel=temporal.reliability; st.write(f"Input reliability: {rel['status']}; observation age at origin {rel['age_minutes_at_origin']} minutes; recent missing grid minutes {rel['recent_missing_minutes']}; calibration cases {rel['calibration_n']}.")
            st.caption(rel['interpretation'])
        except ForecastError as exc: st.info(f'Clock-time forecast unavailable ({exc.code}): {exc.message}')
    st.caption('The chart and metrics below describe the historical Phase 2 evaluation; they do not establish performance for another active generation.')
    try:
        tr=json.loads((ROOT/'reports/temporal_benchmark.json').read_text())['results'][building][str(minutes)]
        ur=json.loads((ROOT/'reports/forecast_uncertainty.json').read_text())['results'][building][str(minutes)]
        tm=tr['test'][tr['selected_model']]
        st.write(f"Clock-time held-out: {tm['n']:,} cases; MAE {tm['mae']:,.2f} W; RMSE {tm['rmse']:,.2f} W; test-origin coverage {tr['boundaries']['test']['coverage']:.1%}.")
        st.write(f"Held-out empirical interval coverage: 80% nominal {ur['coverage']['0.8']:.1%}, 90% nominal {ur['coverage']['0.9']:.1%}.")
        temporal_values=pd.read_csv(ROOT/'reports/temporal_predictions'/f'{building}_{minutes}m.csv.gz').set_index('target_utc')
        st.line_chart(temporal_values[['actual_w','prediction_w']])
        st.caption('Clock-time residual: prediction minus observed target (W).')
        st.line_chart(pd.DataFrame({'residual_w':temporal_values['prediction_w']-temporal_values['actual_w']}))
    except (OSError, KeyError, ValueError): st.info('Clock-time evaluation is unavailable for this building and horizon.')
st.header('Provisional sequence held-out evaluation')
try:
    status=json.loads((ROOT/'reports/run_status.json').read_text())
    if status.get('status') != 'complete' or building not in status.get('completed', []): raise ValueError('Training run is incomplete')
    report=json.loads((ROOT/'reports/benchmark.json').read_text()); r=report['results'][building]; selected=r['model_type']; m=r['test_metrics'][selected]; p=r['test_metrics']['persistence']; bounds=r['boundaries']['test']
    st.write(f"Selected: {selected} · MAE {m['mae']:,.2f} W · RMSE {m['rmse']:,.2f} W · persistence MAE {p['mae']:,.2f} W · {m['n']:,} cases")
    st.write(f"Test target indices {bounds['target_first']}–{bounds['target_last']}. Rolling origins can use earlier test observations as history; this is not a single-origin test-period forecast.")
    st.caption('Seasonal baseline unavailable because elapsed intervals are unverified. Validation selects the model; test results are held out.')
    values=pd.read_csv(ROOT/'reports/predictions'/f'{building}_step1.csv').set_index('target_index')
    st.line_chart(values[['actual_w','prediction_w']])
    st.caption('Residual: prediction minus observation, provisional sequence task.')
    st.line_chart(pd.DataFrame({'residual_w':values['prediction_w']-values['actual_w']}))
except (OSError, KeyError, ValueError):
    st.info('Evaluation unavailable. Check the local sequence benchmark files.')

st.header('Data quality and source evidence')
try:
    quality=json.loads((ROOT/'reports/raw_data_quality.json').read_text())['buildings'][building]
    st.write(f"Raw source status: {quality['admission_status']}; {quality['rows']:,} rows, {quality['gaps_over_60s']:,} gaps over one minute, {quality['missing_or_nonfinite_power']:,} missing or nonfinite power readings. Archive matches the publisher MD5 and size; file matches its ZIP member.")
    st.write(f"Raw timestamp range: {quality['min_timestamp_utc']} to {quality['max_timestamp_utc']}.")
    if building=='lecture_hall': st.warning('Lecture Hall has extensive zero periods; whether individual zeros reflect real consumption or unavailable/faulty measurements is unresolved.')
except (OSError, KeyError, ValueError): st.info('Raw data quality report unavailable.')
st.header('Hypothetical energy scenario')
st.caption('A user-defined arithmetic scenario, not an observed outcome or a recommendation to control equipment. Time-based building energy totals remain unavailable.')
reduction=st.number_input('Hypothetical load reduction (kW)', min_value=0.0, value=2.0, step=0.5)
duration=st.number_input('Hypothetical duration (hours)', min_value=0.0, value=1.0, step=0.5)
hypothetical=scenario(reduction,duration)['hypothetical_kwh']
st.write(f"Hypothetical reduction: {hypothetical:.2f} kWh")
tariff=st.number_input('Optional hypothetical tariff (currency units per kWh)', min_value=0.0, value=0.0, step=0.1)
if tariff: st.write(f'Hypothetical scenario amount: {hypothetical*tariff:.2f} currency units')

horizon_minutes={'One observation step':60,'1 minute':1,'30 minutes':30,'1 hour':60,'6 hours':360,'24 hours':1440}[horizon_label]
st.header('Historical backtesting and model comparison')
with st.expander('Historical backtesting and model comparison', expanded=False):
    st.caption('Exploratory 2015–2017 folds with hourly sampled origins. Some fixed folds lacked data; supplemental months were chosen on availability only. No pristine final holdout.')
    try:
        validate_published(ROOT/'reports/phase3')
        phase=pd.read_csv(ROOT/'reports/phase3/combined_fold_metrics.csv')
        subset=phase[(phase.building==building)&(phase.horizon_minutes==horizon_minutes)]
        if subset.empty:
            st.info('No multi-period results for this building and horizon.')
        else:
            st.write(f'Clock-time horizon: {horizon_minutes} minutes; per-fold held-out MAE in watts.')
            fold=st.radio('Historical fold', ['All']+subset['fold'].tolist(),horizontal=True)
            if fold!='All': subset=subset[subset['fold']==fold]
            st.dataframe(subset[['fold','plan','test_n','forecast_coverage','selected_model','mae_w','rmse_w','persistence_mae_w','daily_mae_w','weekly_mae_w','persistence_skill_percent']],hide_index=True)
            st.caption('Negative persistence skill indicates higher MAE than persistence.')
            try:
                validate_public_analysis(ROOT/'reports/phase3')
                intervals = pd.read_csv(ROOT/'reports/phase3/uncertainty_summary.csv')
                intervals = intervals[(intervals.building == building) & (intervals.horizon_minutes == horizon_minutes)]
                if not intervals.empty:
                    st.caption('Empirical interval coverage and mean width across available folds for this meter and horizon.')
                    st.dataframe(intervals[['strategy', 'nominal', 'n', 'coverage', 'mean_width_w']], hide_index=True)
            except (OSError, KeyError, ValueError):
                st.info('Phase 3 interval summary unavailable.')
            st.caption('Phase 3 per-case demand predictions were not retained; the Phase 2 historical actual and residual charts appear above.')
            st.bar_chart(subset.set_index('fold')[['mae_w','persistence_mae_w']])
            st.caption('Model selection used validation only; identical eligible cases were used for comparisons. Low coverage can limit interpretation.')
            comparison=pd.read_csv(ROOT/'reports/phase3/combined_model_comparison.csv')
            candidates=comparison[(comparison.building==building)&(comparison.horizon_minutes==horizon_minutes)]
            st.dataframe(candidates[['fold','model','validation_mae_w','test_mae_w','test_n','selected']],hide_index=True)
    except (OSError,KeyError,ValueError): st.info('Historical backtest unavailable. Verify the published Phase 3 reports.')
st.header('Peak-demand research')
with st.expander('Peak-demand research', expanded=False):
    st.caption('Point event: observed power at the target instant reaches the training 95th percentile. Window events are different and have not been benchmarked. Classifier probabilities are not calibrated; results do not establish operational reliability.')
    try:
        validate_public_analysis(ROOT/'reports/phase3')
        peaks=json.loads((ROOT/'reports/phase3/combined_peak_event_benchmark.json').read_text())['results']
        wanted=horizon_minutes if horizon_minutes in (60,360) else None
        selected_peaks=[p for p in peaks if p['building']==building and p['horizon_minutes']==wanted]
        if not selected_peaks: st.info('Peak classification was evaluated only at 60 and 360 minutes for admitted meters; insufficient or missing evidence for this selection.')
        else:
            rows=[]
            for p in selected_peaks:
                model=p['selected_classifier']; metrics=p['models'].get(model,{})
                rows.append({'fold':p['fold'],'threshold_w':p['threshold_w'],'test_events':p['prevalence']['test']['positive'],'classifier':model or 'insufficient events','precision':metrics.get('precision'),'recall':metrics.get('recall'),'f1':metrics.get('f1')})
            st.dataframe(pd.DataFrame(rows),hide_index=True)
            reliability=json.loads((ROOT/'reports/phase3/peak_probability_reliability.json').read_text())['results']
            bins=[{'fold':item['fold'], 'mean_probability':bin_['mean_probability'],
                   'event_rate':bin_['event_rate'], 'count':bin_['n']}
                  for item in reliability
                  if item['building']==building and item['horizon_minutes']==wanted
                  for bin_ in item['bins']]
            if bins:
                st.caption('Aggregated held-out probability bins; probabilities are uncalibrated. Counts reflect sampled cases.')
                bin_frame = pd.DataFrame(bins)
                st.dataframe(bin_frame, hide_index=True)
                chart = alt.Chart(bin_frame).mark_point(filled=True).encode(
                    x=alt.X('mean_probability:Q', scale=alt.Scale(domain=[0, 1]), title='Mean predicted probability'),
                    y=alt.Y('event_rate:Q', scale=alt.Scale(domain=[0, 1]), title='Observed event rate'),
                    color=alt.Color('fold:N', title='Historical fold'),
                    size=alt.Size('count:Q', title='Cases'),
                    tooltip=['fold:N', 'mean_probability:Q', 'event_rate:Q', 'count:Q'],
                )
                st.altair_chart(chart, width='stretch')
            else:
                st.info('Aggregated probability evidence is unavailable for this selection.')
    except (OSError,KeyError,ValueError): st.info('Peak event benchmark unavailable.')

st.header('Methodology')
with st.expander('Methodology', expanded=False):
    st.write('Known historical power and calendar information form causal features. Models are selected on chronological validation and empirical intervals use a separate calibration period. A 24-hour horizon is one point, not a trajectory.')
    st.write('Phase 3 compares fixed and availability-selected supplemental historical periods. These exploratory scores do not evaluate a separately trained serving generation, and there is no pristine holdout or live sensor feed.')
    st.caption('Dataset CC0; source-code licensing remains separate. Lecture Hall measurement validity and observed-energy integration remain unresolved.')

st.header('Model performance')
st.caption('Exploratory Phase 3 held-out MAE; these are not test scores for the active serving generation. Meter scales differ.')
try:
    validate_published(ROOT/'reports/phase3')
    heat=pd.read_csv(ROOT/'reports/phase3/combined_fold_metrics.csv')
    heat['weighted_error']=heat['mae_w']*heat['test_n']
    heat=heat.groupby(['building','horizon_minutes'],as_index=False)[['weighted_error','test_n']].sum()
    heat['mae_w']=heat['weighted_error']/heat['test_n']
    chart=alt.Chart(heat).mark_rect().encode(x=alt.X('horizon_minutes:O',title='Horizon (minutes)'),y=alt.Y('building:N',title='Meter'),color=alt.Color('mae_w:Q',title='MAE (W)',scale=alt.Scale(scheme='tealblues')),tooltip=['building:N','horizon_minutes:O',alt.Tooltip('mae_w:Q',format=',.2f'),'test_n:Q'])
    st.altair_chart(chart,width='stretch')
except (OSError,KeyError,ValueError): st.info('Model performance unavailable. Verify the published Phase 3 reports.')
