#!/usr/bin/env python3
"""Fixed E18 versus RC artifact: no rule/alias byte or ID drift."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from build.recovery_plan import inspect,is_rule,sha
from e18_native_isolation import PIN,VERSION,one
import gzip,subprocess,tempfile
HOSTS=['translate.googleapis.com','translate.google.com']
E18='f1ead11582b3b76fc6513bac615598bac50d2ca9'
FIXED='a88980491b78e5f46cca86c235bc9aef0ab7cd5b6415d30ceffef06020f6a104'
def compare(old,new,fixed):
    a,ah=inspect(old);b,bh=inspect(new)
    assert a['source']==E18
    assert a['services'].keys()==b['services'].keys()
    assert a['retiredPaths']==b['retiredPaths']
    x={p:v for p,v in a['files'].items() if is_rule(p,v)}
    y={p:v for p,v in b['files'].items() if is_rule(p,v)}
    assert x==y,'non-approved rule/provider/alias changes'
    raw=(fixed/'TEST-MANIFEST.json').read_bytes()
    assert sha(raw)==FIXED
    verified=0
    for v in json.loads(raw)['files']:
        p=v['path']
        if p in y:
            assert sha((fixed/p).read_bytes())==v['sha256']==y[p]['sha256'],p
            verified+=1
    assert verified>0
    t=b['services']['translate']['policyIntent']
    assert t['exactHosts']==HOSTS and t['policy']=='DIRECT' and not t['automatic'] and not t['mitmChanges']
    paths={p:v for p,v in y.items() if v.get('id')=='translate'}
    assert len(paths)==9 and all(v['count']==2 for v in paths.values())
    return {'baselineSource':E18,'baselineManifestSHA256':ah,'candidateSource':b['source'],'candidateManifestSHA256':bh,'unchangedRuleAndAliasPaths':len(y),'unchangedIds':len(b['services']),'retiredPathsUnchanged':len(b['retiredPaths']),'verifiedFixedE18RulePaths':verified,'translateFormats':paths,'policyIntent':t}
def native(root,coregz,out):
    raw=coregz.read_bytes();assert sha(raw)==PIN
    m=json.loads((root/'manifest.json').read_bytes())
    results=[]
    with tempfile.TemporaryDirectory(prefix='cgc-rc-native-') as tmp:
        d=Path(tmp);core=d/'mihomo';core.write_bytes(gzip.decompress(raw));core.chmod(0o700)
        v=subprocess.check_output([str(core),'-v'],text=True,timeout=10);assert VERSION in v,v
        for fmt in ('classical','domain'):
            p=f'mihomo/{fmt}/translate.yaml';blob=(root/p).read_bytes()
            assert sha(blob)==m['files'][p]['sha256'] and m['files'][p]['count']==2
            test=d/fmt;test.mkdir()
            negatives=['sub.'+h for h in HOSTS]+[h+'.invalid' for h in HOSTS]+['fake'+h for h in HOSTS]+['google.com','googleapis.com','www.google.com','play.googleapis.com','gmail.com']
            try:r=one(core,test,blob,'translate',fmt,2,out/(fmt+'.log'),[HOSTS,negatives])
            except Exception as e:r={'pass':False,'error':repr(e)}
            results.append({'path':p,'sha256':sha(blob),**r})
            (out/'translate-native.json').write_text(json.dumps({'source':m['source'],'manifestSHA256':sha((root/'manifest.json').read_bytes()),'core':v,'coreGzipSHA256':PIN,'results':results},indent=2)+'\n')
            print(p,r['pass'],flush=True)
    assert len(results)==2 and all(r['pass'] for r in results)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,required=True);p.add_argument('--candidate',type=Path,required=True);p.add_argument('--fixed',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--core-gz',type=Path)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    proof=compare(a.baseline,a.candidate,a.fixed)
    (a.out/'candidate-comparison.json').write_text(json.dumps(proof,indent=2)+'\n')
    print('RC comparison',proof['unchangedRuleAndAliasPaths'],proof['verifiedFixedE18RulePaths'],flush=True)
    if a.core_gz:native(a.candidate,a.core_gz,a.out)
