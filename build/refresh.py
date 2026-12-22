"""Stage changed sources outside the trusted tree. Never edit overrides."""
import sys,json,hashlib,tempfile,shutil,subprocess,datetime,difflib
from pathlib import Path as P
from verify import get
from concurrent.futures import ThreadPoolExecutor
def stage(repo,sha,lock,observed=None):
    if not __import__('re').fullmatch('[a-f0-9]{40}',sha):raise ValueError('bad commit')
    target=P('.audit')/sha
    if target.exists():raise ValueError('review existing candidate first')
    target.mkdir(parents=True)
    for k in ('build','profiles','tests','rules','overrides','sources'):
        shutil.copytree(k,target/k,ignore=shutil.ignore_patterns('__pycache__'))
    for name in ('VERSION','LICENSE'):
        shutil.copy(name,target)
    def fetch(p):
        url=lock['telegram'] if p.endswith('.txt') else f'https://raw.githubusercontent.com/{repo}/{sha}/'+('LICENSE' if 'LICENSE' in p else p.removeprefix('sources/'))
        return p,observed[p] if observed is not None else get(url)
    changes=[]
    changed_inputs=[]
    with ThreadPoolExecutor(4) as pool:
        for p,raw in pool.map(fetch,lock['hashes']):
            h=hashlib.sha256(raw).hexdigest()
            if h==lock['hashes'][p]:continue
            if 'LICENSE' in p:raise ValueError('new license requires separate review')
            old=P(p).read_text().splitlines()
            new=raw.decode().splitlines()
            diff=list(difflib.unified_diff(old,new,fromfile=p,tofile=p,lineterm=''))
            changes+=diff or [f'{p}: byte-only change {lock["hashes"][p]} -> {h}']
            changed_inputs.append(p)
            if len(set(old)-set(new))>len(old)*.1 or len(set(new)-set(old))>len(old)*.2:
                (target/'review.diff').write_text('\n'.join(changes))
                raise ValueError('large delta, review manually: '+p)
            (target/p).write_bytes(raw)
            lock['hashes'][p]=h
    if not changed_inputs:
        shutil.rmtree(target)
        print('No input changes')
        return False
    (target/'review.diff').write_text('\n'.join(changes))
    evidence_path=target/'sources/region-classification.json'
    evidence=json.loads(evidence_path.read_bytes())
    if evidence['commit']!=lock['commit']:
        raise ValueError('region classification baseline is stale')
    # Keep reviewed membership unchanged and validate every include edge below.
    evidence['commit']=sha
    evidence_path.write_text(json.dumps(evidence,indent=2,ensure_ascii=False)+'\n')
    lock.update(commit=sha,retrieved=datetime.datetime.now(datetime.timezone.utc).isoformat())
    (target/'sources/lock.json').write_text(json.dumps(lock,indent=2)+'\n')
    for cmd in [['build/compile.py',sha],['tests/region_membership.py'],['tests/check.py']]:
        subprocess.run([sys.executable,*cmd],cwd=target,check=True)
    print('Isolated candidate only. Inspect raw diff, network scope, and provenance before PR.',target)
    return True
if __name__=='__main__':
    import monitor
    stage(monitor.repo,monitor.sha,monitor.lock)
