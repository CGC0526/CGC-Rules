import sys,json,gzip,subprocess,tempfile
from pathlib import Path
from e18_native_isolation import sha,PIN,VERSION,CASES,one
def main(coregz,source,out):
    out.mkdir(parents=True,exist_ok=True)
    raw=coregz.read_bytes();blob=source.read_bytes()
    assert sha(raw)==PIN and sha(blob)=='ebdf2ad838086af769574bdeee5e83620883cdbaa66067b5c64fabe03394f1bb'
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);core=d/'mihomo';core.write_bytes(gzip.decompress(raw));core.chmod(0o700)
        version=subprocess.check_output([str(core),'-v'],text=True);assert VERSION in version
        for ms in (100,2):
            for n in range(1,6):
                name=f'cold-{ms}-{n}';folder=d/name;folder.mkdir()
                r={}
                try:
                    r=one(core,folder,blob,'mainland-regional','classical',109809,out/(name+'.log'),CASES['mainland-regional'],poll=ms/1000)
                    if r['pass']:assert len(r['cases'])==16 and r['match_benchmark']['runs']==12
                except Exception as e:r={'pass':False,'exception':repr(e),'partial':locals().get('r',{})}
                rows.append(dict(name=name,**r))
                (out/'matrix.json').write_text(json.dumps(dict(version=version,core=PIN,sha256=sha(blob),results=rows),indent=2))
                print(name,r['pass'],r.get('reason'),flush=True)
    assert len(rows)==10 and all(r['pass'] for r in rows)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
