"""Reject incomplete, mixed-configuration and stale Phase 3 report sets."""
import json
from .data import fingerprint

def validate_inputs(root):
    primary=json.loads((root/'backtest_manifest.json').read_text())
    results=json.loads((root/'backtest_results.json').read_text())
    plan=json.loads((root/'supplemental/coverage_plan.json').read_text())
    supplement=json.loads((root/'supplemental/results.json').read_text())
    supplement_run=json.loads((root/'supplemental/run_status.json').read_text())
    if primary.get('status') not in ('complete','partial') or primary.get('failures'):
        raise ValueError('Fixed-fold run is incomplete or has failures')
    if results.get('config_sha256')!=primary.get('config_sha256') or results.get('failures') or sum(r.get('status')=='complete' for r in results.get('results',[]))!=primary.get('completed_combinations'): raise ValueError('Fixed-fold report fingerprint or count mismatch')
    if supplement_run.get('status')!='complete' or supplement_run.get('config_sha256')!=plan.get('config_sha256') or supplement.get('status')!='complete' or supplement.get('failures') or supplement.get('config_sha256')!=plan.get('config_sha256') or supplement.get('completed')!=supplement.get('expected'):
        raise ValueError('Supplemental run is incomplete or mismatched')
    return {'fixed_fold_metrics':fingerprint(root/'fold_metrics.csv'),'fixed_model_comparison':fingerprint(root/'model_comparison.csv'),'fixed_peak':fingerprint(root/'peak_event_benchmark.json'),'fixed_uncertainty':fingerprint(root/'uncertainty_comparison.json'),'fixed_ablation':fingerprint(root/'ablation_results.json'),'supplemental_results':fingerprint(root/'supplemental/results.json')}

def validate_published(root):
    fingerprints=validate_inputs(root)
    combined=json.loads((root/'combined_summary.json').read_text())
    if combined.get('status')!='complete_for_three_observed_periods' or combined.get('input_fingerprints')!=fingerprints:
        raise ValueError('Combined reports are incomplete or stale')
    outputs={'fold_metrics':fingerprint(root/'combined_fold_metrics.csv'),'model_comparison':fingerprint(root/'combined_model_comparison.csv')}
    if combined.get('output_fingerprints')!=outputs: raise ValueError('Combined report output fingerprint mismatch')
    return combined

def validate_analysis(root):
    validate_published(root)
    manifest=json.loads((root/'analysis_manifest.json').read_text())
    if manifest.get('status')!='complete' or manifest.get('combined_summary_sha256')!=fingerprint(root/'combined_summary.json') or manifest.get('peak_sha256')!=fingerprint(root/'combined_peak_event_benchmark.json') or manifest.get('peak_predictions_sha256')!=fingerprint(root/'combined_peak_event_predictions.csv'):
        raise ValueError('Peak analysis is incomplete or stale')
    return manifest


def validate_public_analysis(root):
    """Validate the aggregate release independently of private case files."""
    validate_published(root)
    original = json.loads((root / 'analysis_manifest.json').read_text())
    public = json.loads((root / 'public_analysis_manifest.json').read_text())
    expected = {
        'original_analysis_manifest_sha256': fingerprint(root / 'analysis_manifest.json'),
        'combined_summary_sha256': fingerprint(root / 'combined_summary.json'),
        'peak_sha256': fingerprint(root / 'combined_peak_event_benchmark.json'),
        'peak_reliability_sha256': fingerprint(root / 'peak_probability_reliability.json'),
        'uncertainty_summary_sha256': fingerprint(root / 'uncertainty_summary.csv'),
    }
    if original.get('status') != 'complete' or original.get('combined_summary_sha256') != expected['combined_summary_sha256'] or original.get('peak_sha256') != expected['peak_sha256']:
        raise ValueError('Original analysis manifest is incomplete or stale')
    if public.get('status') != 'complete' or public.get('schema_version') != 1 or public.get('fingerprints') != expected:
        raise ValueError('Public analysis reports are incomplete or stale')
    return public
