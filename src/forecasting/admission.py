"""Derive building decisions from the publisher comparison and raw audit."""
import json
from .data import ROOT, BUILDINGS
from .artifacts import atomic_json

def main():
    manifest=json.loads((ROOT/'reports/provenance/source_manifest.json').read_text()); q=json.loads((ROOT/'reports/raw_data_quality.json').read_text()); buildings={}
    for b in BUILDINGS:
        v=q['buildings'][b]; f=manifest['building_files'][b]
        content=bool(manifest['local_archive']['publisher_content_matched'] and f['matches_local_archive_member'] and f['sha256']==v['source_sha256'])
        structural=v['invalid_timestamps']==0 and v['duplicate_timestamps']==0 and v['out_of_order_pairs']==0 and v['rows']>=20000
        admitted=content and structural and b!='lecture_hall'
        status='VERIFIED_TIME_SERIES' if admitted else 'MEASUREMENT_UNCERTAIN' if b=='lecture_hall' and content and structural else 'SOURCE_VERIFIED_CONTENT_UNCONFIRMED' if not content else 'INVALID_DATA'
        v['admission_status']=status; v['clock_time_admitted']=admitted
        buildings[b]={'status':status,'clock_time_admitted':admitted,'reason':'Publisher size/MD5 matched archive; extracted meter SHA-256 matched ZIP member; documented units and mapping; ordered unique Unix timestamps; gaps explicitly represented.' if admitted else 'Lecture Hall zeros lack verified measurement-validity labels.' if status=='MEASUREMENT_UNCERTAIN' else 'Content or timestamp integrity not established.'}
    atomic_json(ROOT/'reports/raw_data_quality.json',q)
    atomic_json(ROOT/'reports/temporal_admission.json',{'policy':'Require published file size and checksum matching local archive, SHA-256 match extracted member, documented meter mapping, Unix seconds and watts, valid ordered unique timestamps and sufficient samples. Grid gaps and non-finite power remain missing. Lecture Hall is withheld pending zero-measurement investigation. Publisher MD5 is not a modern collision-resistant authentication signature.', 'buildings':buildings})
if __name__=='__main__': main()
