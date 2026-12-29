import argparse, json
import numpy as np
from .data import load_sequence, fingerprint, source_path, PROVENANCE
from .features import build_features
from .artifacts import load_artifact

def forecast(building, history, horizon=1, artifact=None):
    a = artifact if artifact is not None else load_artifact(building, horizon)
    if a['building'] != building or a['horizon'] != horizon: raise ValueError('Artifact building or horizon mismatch')
    from .features import SCHEMA, SCHEMA_VERSION
    if a.get('provenance') != PROVENANCE: raise ValueError('Unsupported data provenance')
    if a['features'] != SCHEMA or a['schema_version'] != SCHEMA_VERSION: raise ValueError('Incompatible feature schema')
    if 'boundaries' in a and len(history)-1 < a['boundaries']['validation']['target_last']:
        raise ValueError('Historical origin precedes completion of model selection')
    x = build_features(history)
    if a['model_type'] == 'persistence': p = x[0]
    elif a['model_type'] == 'training_median': p = a['median']
    else: p = a['model'].predict(x.reshape(1,-1))[0]
    if not np.isfinite(p): raise ValueError('Non-finite prediction')
    return {'prediction_w':float(p), 'persistence_w':float(x[0]), 'horizon':horizon, 'unit':'observation steps', 'model':a['model_type']}

def main():
    p = argparse.ArgumentParser(); p.add_argument('--building', required=True); p.add_argument('--origin', type=int); args = p.parse_args()
    data=load_sequence(args.building); a=load_artifact(args.building)
    if fingerprint(source_path(args.building)) != a['fingerprint']: raise ValueError('Source fingerprint differs from training data')
    origin = len(data)-1 if args.origin is None else args.origin
    if origin < 0 or origin >= len(data): raise ValueError('Origin out of range')
    result=forecast(args.building,data[:origin+1],artifact=a); result.update(origin_index=origin,target_index=origin+1,mode='historical replay' if origin+1<len(data) else 'beyond available data')
    print(json.dumps(result,indent=2))
if __name__ == '__main__': main()
