"""Materialize raw observations without repair, only for local provenance investigation."""
import argparse, json, os, tempfile
from pathlib import Path
from .data import ROOT, BUILDINGS, fingerprint
from .audit import RAW
from .provenance import verify_local_fingerprint
from .raw_ingestion import iter_raw
from .artifacts import atomic_json

OUTPUT=ROOT/'data/reconstructed_v1'

def reconstruct(source, building, output, expected_sha256, *, limit=None):
    source=Path(source); output=Path(output)
    if limit is not None and limit<=0: raise ValueError('Limit must be positive')
    verify_local_fingerprint(source,expected_sha256)
    if output.exists() or output.with_suffix('.json').exists(): raise FileExistsError('Refusing to overwrite reconstruction')
    output.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=output.parent,suffix='.tmp'); os.close(fd)
    count=0
    try:
        for chunk in iter_raw(source,building,timezone='Asia/Kolkata'):
            if limit is not None: chunk=chunk.iloc[:max(limit-count,0)]
            if len(chunk): chunk.to_csv(tmp,mode='a' if count else 'w',header=(count==0),index=False)
            count+=len(chunk)
            if limit is not None and count>=limit: break
        if not count: raise ValueError('No observations to reconstruct')
        if fingerprint(source)!=expected_sha256: raise ValueError('Source changed during reconstruction')
        # Exclusive creation prevents accidental overwrite of existing results.
        os.link(tmp,output)
        atomic_json(output.with_suffix('.json'),{'schema_version':1,'building':building,'source_sha256':expected_sha256,'output_sha256':fingerprint(output),'rows':count,'sample_limit':limit,'source_version':'I-BLEND collection v1, local archive content unconfirmed','status':'SOURCE_VERIFIED_CONTENT_UNCONFIRMED' if building!='lecture_hall' else 'MEASUREMENT_UNCERTAIN','clock_time_admitted':False,'timezone':'UTC instant, Asia/Kolkata display','power_unit':'W','method':'Original columns and source row retained; no sorting, filling, deletion or resampling.'})
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
    return output

def main():
    p=argparse.ArgumentParser(); p.add_argument('--building',choices=BUILDINGS,required=True); p.add_argument('--limit',type=int); args=p.parse_args()
    manifest=json.loads((ROOT/'reports/provenance/source_manifest.json').read_text()); meta=manifest['building_files'][args.building]
    tag=f'_first{args.limit}' if args.limit else '_full'; source=ROOT/'data/raw/energy_dataset/energy_dataset'/RAW[args.building]
    print(reconstruct(source,args.building,OUTPUT/f'{args.building}{tag}.csv',meta['sha256'],limit=args.limit))
if __name__=='__main__': main()
