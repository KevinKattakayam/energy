"""Fail-closed entry point for the fingerprinted Phase 3 supplemental runner.

The legacy implementation is kept byte-for-byte so existing checkpoint source
fingerprints remain valid. Resume requires intact plan and run metadata.
"""
import json
import sys
from . import phase3_supplemental_legacy as legacy
from . import phase3_backtest as backtest

OUT=legacy.OUT


def validate_resume_metadata(root):
    try:
        plan=json.loads((root/'coverage_plan.json').read_text())
        status=json.loads((root/'run_status.json').read_text())
    except (OSError,ValueError,TypeError) as exc:
        raise ValueError('Supplemental resume metadata is missing or malformed') from exc
    if not isinstance(plan,dict) or not isinstance(plan.get('config'),dict) or plan.get('config_sha256')!=backtest.config_hash(plan['config']):
        raise ValueError('Supplemental resume plan fingerprint mismatch')
    if not isinstance(status,dict) or status.get('status') not in ('running','partial','complete') or status.get('config_sha256')!=plan['config_sha256']:
        raise ValueError('Supplemental run status is malformed or mismatched')
    if status['status']=='complete':
        try: result=json.loads((root/'results.json').read_text())
        except (OSError,ValueError,TypeError) as exc: raise ValueError('Supplemental results metadata is missing or malformed') from exc
        if not isinstance(result,dict) or result.get('status')!='complete' or result.get('config_sha256')!=plan['config_sha256'] or result.get('completed')!=result.get('expected'):
            raise ValueError('Supplemental results are incomplete or mismatched')
    return plan


def main():
    if '--resume' in sys.argv[1:]:
        try: validate_resume_metadata(OUT)
        except ValueError as exc: raise SystemExit(str(exc)) from exc
    legacy.OUT=OUT
    legacy.main()
if __name__=='__main__': main()
