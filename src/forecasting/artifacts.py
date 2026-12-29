import os, json, tempfile
from pathlib import Path
import joblib
from .data import ROOT, BUILDINGS, PROVENANCE
from .features import SCHEMA, SCHEMA_VERSION

ARTIFACTS = ROOT / 'models' / 'forecasting'

def atomic_json(path, obj):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent, suffix='.tmp')
    try:
        with os.fdopen(fd, 'w') as f: json.dump(obj, f, indent=2, allow_nan=False)
        os.replace(name, path)
    finally:
        if os.path.exists(name): os.unlink(name)

def save_artifact(building, artifact):
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=ARTIFACTS, suffix='.tmp'); os.close(fd)
    try:
        joblib.dump(artifact, name); os.replace(name, ARTIFACTS / f'{building}_step1.joblib')
    finally:
        if os.path.exists(name): os.unlink(name)

def load_artifact(building, horizon=1):
    if building not in BUILDINGS or horizon != 1: raise ValueError('Unsupported building or observation-step horizon')
    status_path = ROOT / 'reports' / 'run_status.json'
    if not status_path.exists(): raise ValueError('Training run status is missing')
    status = json.loads(status_path.read_text())
    if status.get('status') != 'complete' or building not in status.get('completed', []): raise ValueError('Training run is incomplete or building was not completed')
    path = ARTIFACTS / f'{building}_step1.joblib'
    if not path.exists(): raise FileNotFoundError(f'Forecast artifact missing: {path}')
    # Only fixed project-controlled paths; never accept user-supplied artifact paths.
    if path.is_symlink() or path.resolve().parent != ARTIFACTS.resolve(): raise ValueError('Untrusted artifact path')
    try: a = joblib.load(path)
    except Exception as exc: raise ValueError(f'Invalid or unreadable artifact: {exc}') from exc
    if (a.get('building') != building or a.get('horizon') != horizon or a.get('features') != SCHEMA or a.get('schema_version') != SCHEMA_VERSION or a.get('provenance') != PROVENANCE):
        raise ValueError('Artifact metadata incompatible with requested forecast')
    return a
