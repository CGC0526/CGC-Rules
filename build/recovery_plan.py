"""Read-only compatibility recovery planning and physical rule-byte drill.
Never writes refs, never creates a publishable product, never weakens continuity.
The plan constrains a future forward source build, which still needs all gates.
"""
import argparse,hashlib,json,shutil,tempfile
from pathlib import Path
from collections import Counter
from build.promotion import legal_path
from build.retire import unique_json,validate_release_transition

CLIENTS={'Surge','Loon','Shadowrocket','Stash','mihomo'}
IDENTITY=('id','client','format','aliasOf')
def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(data):return hashlib.sha256(data).hexdigest()
def version(x):return tuple(int(i) for i in x.split('.'))
def payload_meta(x):return {k:x[k] for k in ('bytes','sha256',*IDENTITY,'count') if k in x}
def is_rule(p,meta):return p.split('/')[0] in CLIENTS and ('client' in meta or 'aliasOf' in meta)
def inspect(root):
    root=Path(root);raw=(root/'manifest.json').read_bytes();m=unique_json(raw)
    require(m['schema']==3,'unknown manifest schema')
    actual=set()
    for p in root.rglob('*'):
        require(not p.is_symlink() and (p.is_dir() or p.is_file()),'unsafe tree path')
        if p.is_file():actual.add(p.relative_to(root).as_posix())
    require(actual==set(m['files'])|{'manifest.json'},'input tree inventory differs from manifest')
    for p,entry in m['files'].items():
        require(legal_path(p),'unsafe manifest name: '+p)
        b=(root/p).read_bytes()
        require((len(b),sha(b))==(entry['bytes'],entry['sha256']),'input content mismatch: '+p)
    return m,sha(raw)

def plan(prior,current,prior_sha,current_sha):
    require(version(prior['version'])<version(current['version']),'not a forward transition')
    removed,_=validate_release_transition(prior,current,prior_sha)
    old,current_files=prior['files'],current['files']
    old_rules={p for p,v in old.items() if is_rule(p,v)}
    live={p for p,v in current_files.items() if is_rule(p,v)}
    require(old_rules-live<=removed,'unapproved retirement')
    entries={}
    for p in sorted(live):
        e=current_files[p]
        if p in old_rules:
            require(all(old[p].get(k)==e.get(k) for k in IDENTITY),'identity drift: '+p)
            entries[p]={'origin':'prior','payload':payload_meta(old[p])}
        else:
            entries[p]={'origin':'candidate','payload':payload_meta(e)}
    # A new spelling of an existing canonical path must track the restored
    # canonical bytes, not the later spelling's obsolete payload hash.
    for p,row in entries.items():
        target=row['payload'].get('aliasOf')
        if target:
            require(target in entries and 'aliasOf' not in entries[target]['payload'],'bad alias target: '+p)
            meta=entries[target]['payload']
            row['origin']=entries[target]['origin']
            row['sourcePath']=target
            row['payload']['bytes']=meta['bytes'];row['payload']['sha256']=meta['sha256']
    require(not set(entries)&set(current.get('retiredPaths',{})),'retired path resurrected')
    return {'schema':1,'kind':'non-deployable-rule-recovery-plan','priorVersion':prior['version'],
        'candidateVersion':current['version'],'priorSource':prior['source'],'candidateSource':current['source'],
        'priorManifestSHA256':prior_sha,'candidateManifestSHA256':current_sha,
        'requiredRetiredPaths':current.get('retiredPaths',{}),'requiredIds':sorted(current['services']),
        'candidateFilePaths':sorted(current['files']),'entries':entries,
        'summary':{'priorRulePaths':len(old_rules),'candidateRulePaths':len(live),
            'retainedExisting':len(live&old_rules),'retainedNew':len(live-old_rules),
            'restoredChanged':sum(old[p]['sha256']!=current_files[p]['sha256'] for p in live&old_rules),
            'retiredNotRestored':len(old_rules-live),
            'originCounts':dict(Counter(x['origin'] for x in entries.values()))},
        'restriction':'Rule-only compatibility target; not release manifest, not approved source, never deploy; a separately reviewed newer source build must reproduce it.'}

def verify_payload(root,expected):
    root=Path(root);actual=set()
    for f in root.rglob('*'):
        require(not f.is_symlink(),'symlink in drill')
        if f.is_file():actual.add(f.relative_to(root).as_posix())
    require(actual==set(expected),'rule path missing or extra')
    for p,row in expected.items():
        b=(root/p).read_bytes();e=row['payload']
        require((len(b),sha(b))==(e['bytes'],e['sha256']),'recovery byte mismatch: '+p)
    return len(actual)

def materialize_drill(prior_root,current_root,p):
    roots={'prior':Path(prior_root),'candidate':Path(current_root)}
    entries=p['entries']
    with tempfile.TemporaryDirectory(prefix='cgc-recovery-rule-drill-') as tmp:
        root=Path(tmp)
        for name,row in entries.items():
            dest=root/name;dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(roots[row['origin']]/row.get('sourcePath',name),dest)
        count=verify_payload(root,entries)
        # Inject a real corrupt byte and an absent subscription, verify rejection.
        first=root/next(iter(entries));good=first.read_bytes()
        first.write_bytes(good+b'\n')
        try:verify_payload(root,entries)
        except ValueError as e:require('byte mismatch' in str(e),'wrong corrupt check')
        else:raise ValueError('corruption incorrectly accepted')
        first.write_bytes(good);first.unlink()
        try:verify_payload(root,entries)
        except ValueError as e:require('missing or extra' in str(e),'wrong missing check')
        else:raise ValueError('missing path incorrectly accepted')
        first.write_bytes(good)
        require(verify_payload(root,entries)==count,'recovery recheck')
    return {'actualRestoredRulePaths':count,'injectedCorruptionRejected':True,'injectedMissingPathRejected':True,
            'restoredBytesVerified':True,'deployable':False}

def verify_forward(root,p):
    """Optional emergency target verification; NOT approval or a publish action."""
    current,_=inspect(root)
    require(version(current['version'])>version(p['candidateVersion']),'forward restoration must increase version')
    require(set(p['requiredIds'])<=set(current['services']),'lost current IDs')
    require(set(p['candidateFilePaths'])<=set(current['files']),'lost current paths')
    require(current.get('retiredPaths',{})==p['requiredRetiredPaths'],'retirement history differs')
    require(not set(p['requiredRetiredPaths'])&set(current['files']),'retired path restored')
    for name,row in p['entries'].items():
        require(payload_meta(current['files'][name])==row['payload'],'forward payload or identity differs: '+name)
    return len(p['entries'])

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--prior',type=Path);a.add_argument('--candidate',type=Path);a.add_argument('--out',type=Path)
    a.add_argument('--verify-forward',type=Path);a.add_argument('--plan',type=Path)
    args=a.parse_args()
    if args.verify_forward:
        require(args.plan is not None,'missing plan')
        doc=unique_json(args.plan.read_bytes())
        require(doc['kind']=='non-deployable-rule-recovery-plan','wrong plan type')
        print('Forward target payload verifies',verify_forward(args.verify_forward,doc),'paths; ordinary release gates still required')
        return
    require(args.prior and args.candidate and args.out,'prior, candidate and out required')
    old,oldsha=inspect(args.prior);new,newsha=inspect(args.candidate)
    p=plan(old,new,oldsha,newsha)
    p['drill']=materialize_drill(args.prior,args.candidate,p)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(p,ensure_ascii=False,sort_keys=True,indent=1)+'\n')
    print('RECOVERY-PLAN',json.dumps(p['summary']|p['drill'],sort_keys=True))
if __name__=='__main__':main()
