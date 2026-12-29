"""Compare local I-BLEND archive to captured publisher metadata and extracted files."""
import hashlib, json, zipfile
from .audit import RAW
from .data import ROOT, fingerprint
from .artifacts import atomic_json

def digest_file(path, algorithm):
    h=hashlib.new(algorithm)
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
    return h.hexdigest()

def main():
    pub=json.loads((ROOT/'reports/provenance/publisher_metadata.json').read_text()); energy=next(a for a in pub['articles'] if a['id']==6007637); official=energy['files'][0]
    archive=ROOT/'data/raw/energy_dataset.zip'; raw=ROOT/'data/raw/energy_dataset/energy_dataset'; files={}
    archive_md5=digest_file(archive,'md5'); matched=archive_md5==official['computed_md5']==official['supplied_md5'] and archive.stat().st_size==official['size']
    with zipfile.ZipFile(archive) as z:
        for b,name in RAW.items():
            p=raw/name; info=z.getinfo('energy_dataset/'+name); h=hashlib.sha256()
            with z.open(info) as f:
                for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
            extracted=fingerprint(p); member_hash=h.hexdigest()
            files[b]={'filename':name,'local_bytes':p.stat().st_size,'sha256':extracted,'archive_member_bytes':info.file_size,'archive_member_sha256':member_hash,'matches_local_archive_member':p.stat().st_size==info.file_size and extracted==member_hash}
            print(b,files[b]['matches_local_archive_member'],flush=True)
    obj={'schema_version':1,'identity':{'title':pub['collection']['title'],'authors':[a['full_name'] for a in pub['collection']['authors']],'institution':'IIIT Delhi','collection_doi':pub['collection']['doi'],'collection_version':pub['collection']['version'],'dataset_publication_date':pub['collection']['published_date'],'descriptor_publication_date':'2019-02-19','paper_doi':'10.1038/sdata.2019.15'},'evidence':{'descriptor':'https://www.nature.com/articles/sdata201915','collection':'https://api.figshare.com/v2/collections/3893581','articles':'https://api.figshare.com/v2/collections/3893581/articles','energy':'https://api.figshare.com/v2/articles/6007637','captured_publisher_metadata':'reports/provenance/publisher_metadata.json','author_reader':'https://github.com/i-blend/i-blend.github.io/blob/master/py_scripts/read_energy_occupancy.py','local_archive_readme':'data/raw/energy_dataset/energy_dataset/Readme.txt'},'documentation':{'timestamp':'Unix seconds; UTC instants; display in Asia/Kolkata','power_unit':'W','sampling':'meters logged every 30 seconds; published data aligned at one minute; gaps exist','license':'Publisher metadata lists dataset license CC0: https://creativecommons.org/publicdomain/zero/1.0/; source-code licensing remains separate.','limitations':'Paper describes missing readings due to power-supply and logging equipment failures; meter values are not verified fault labels.'},'legacy_download_ids':{'energy':'10797959','occupancy_in_legacy_script':'10797956','occupancy_publisher':'10797971','calendar':'10797956','weather':'12470675','status':'Legacy occupancy incorrectly uses calendar file ID.'},'local_archive':{'path':'data/raw/energy_dataset.zip','bytes':archive.stat().st_size,'sha256':fingerprint(archive),'publisher_file_id':official['id'],'publisher_bytes':official['size'],'publisher_md5':official['computed_md5'],'local_md5':archive_md5,'publisher_content_matched':matched,'note':'Archive matches the publisher size and MD5, an ordinary integrity comparison; publisher SHA-256 was not supplied. Each extracted file is additionally compared by SHA-256 to the corresponding ZIP member.'},'building_files':files}
    atomic_json(ROOT/'reports/provenance/source_manifest.json',obj)
    if not matched or not all(x['matches_local_archive_member'] for x in files.values()): raise SystemExit('Archive or extracted file mismatch')
if __name__=='__main__':main()
