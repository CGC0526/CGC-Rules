"""Offline link, coverage and rollback gates. No writes to remote refs."""
import json,subprocess,tempfile,csv,hashlib,sys,os
sys.path.insert(0,'.')
from build.retire import verify_transition,REGIONAL_IDS
from pathlib import Path as P
def require(ok,reason):
    if not ok:raise ValueError(reason)
def data(path):return json.loads(P(path).read_bytes())
def can_restore(old,live):
    return set(live['files'])<=set(old['files'])
def check_prior(prior,now,prior_digest=None):
    removed=verify_transition(prior,now,prior_digest)
    retired_ids={now['retiredPaths'][p]['oldId'] for p in removed
                 if now['retiredPaths'][p].get('kind')=='regional-supplement'}
    require(prior['services'].keys()-now['services'].keys()==retired_ids and retired_ids<=REGIONAL_IDS.keys(),'lost service ID')
    for k,part in prior['files'].items():
        if k not in removed:require(all(part.get(a)==now['files'][k].get(a) for a in ('id','format','client','aliasOf')),k)
    return removed
def catalog(m):
    items=list(csv.DictReader(open('docs/catalog.csv',encoding='utf-8-sig')))
    root='https://raw.githubusercontent.com/CGC0526/CGC-Rules/'
    paths=set()
    refs=set()
    for r in items:
        p=r['Stable'].removeprefix(root+'stable/')
        d=m['files'][p]
        ref=r['Fixed'].removeprefix(root).split('/')[0]
        require(len(ref)==40 and all(x in '0123456789abcdef' for x in ref),ref)
        require(r['Fixed']==root+ref+'/'+p and p not in paths,p)
        for key in ['id','client','format','count','bytes','sha256']:
            require(str(d[key])==r['SHA256' if key=='sha256' else key],(p,key))
        if 'ShortStable' in r:
            alias=m.get('shortPaths',{}).get(p,p)
            require(r['ShortStable']==root+'stable/'+alias and r['ShortFixed']==root+ref+'/'+alias and r['Name']==m['services'][d['id']].get('displayName',d['id']),p)
        refs.add(ref);paths.add(p)
    require(len(refs)==1 and paths=={k for k,d in m['files'].items() if 'client' in d},'catalog incomplete')
    print('catalog',len(paths),'pairs',refs.pop())
def drill(root):
    env=dict(os.environ,GIT_AUTHOR_NAME='test',GIT_AUTHOR_EMAIL='test@example.invalid',GIT_COMMITTER_NAME='test',GIT_COMMITTER_EMAIL='test@example.invalid')
    with tempfile.TemporaryDirectory() as tmp:
        def git(*args):
            return subprocess.check_output(['git',*args],cwd=tmp,env=env,text=True).strip()
        git('init','-q','-b','stable')
        git('--work-tree='+str(root.resolve()),'add','-f','-A','--','.')
        good=git('write-tree')
        prev=git('commit-tree',good,'-m','known')
        file=P(tmp)/'Surge/domain/translate.list'
        file.parent.mkdir(parents=True)
        file.write_text('broken.invalid\n')
        git('add','Surge/domain/translate.list')
        bad=git('commit-tree',git('write-tree'),'-p',prev,'-m','synthetic fault')
        require(git('rev-parse',bad+'^{tree}')!=good,'fault injection failed')
        git('update-ref','refs/heads/stable',bad)
        recovered=git('commit-tree',good,'-p',bad,'-m','restore')
        git('update-ref','refs/heads/stable',recovered,bad)
        require(git('rev-parse','stable^{tree}')==good,'restore failed')
        require(git('rev-parse','stable^')==bad,'history lost')
        print('isolated recovery passed',good)
if __name__=='__main__':
    root=P('dist');m=data(root/'manifest.json')
    if '--catalog' in sys.argv:catalog(m)
    if '--prior' in sys.argv:
        prior_path=P(sys.argv[sys.argv.index('--prior')+1])
        prior=data(prior_path)
        retired=check_prior(prior,m,hashlib.sha256(prior_path.read_bytes()).hexdigest())
        print('retained',len(prior['files'])-len(retired),'prior paths and',len(prior['services']),'IDs; retired only declared paths:',len(retired))
        if not can_restore(prior,m):print('guard blocks rollback to smaller prior manifest')
    drill(root)
