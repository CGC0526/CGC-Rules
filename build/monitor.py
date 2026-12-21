from verify import *
import sys
from source_signals import signal, temporary
lock=json.loads(P('sources/lock.json').read_text())
repo=lock['project']
def latest():
    try:
        meta=json.loads(get('https://api.github.com/repos/'+repo))
        if meta['archived'] or meta['full_name']!=repo:
            signal('critical',repo,'project moved or archived')
            raise SystemExit(1)
        return json.loads(get('https://api.github.com/repos/'+repo+'/commits/'+meta['default_branch'],5000000))['sha']
    except Exception as e:
        signal('temporary' if temporary(e) else 'critical',repo,'repository identity unavailable')
        raise SystemExit(1)
sha=latest()
def probe(p):
    try:
        url=lock['telegram'] if p.endswith('.txt') else f'https://raw.githubusercontent.com/{repo}/{sha}/'+('LICENSE' if 'LICENSE' in p else p.removeprefix('sources/'))
        raw=get(url)
        if sha256(raw).hexdigest()==lock['hashes'][p]:return ''
        old=set(P(p).read_text().splitlines());new=set(raw.decode().splitlines())
        reasons=['content changed']
        if 'LICENSE' in p:reasons.append('license review required')
        signal('critical' if 'LICENSE' in p else 'drift',p,'latest bytes changed')
        if len(old-new)>0.1*len(old) or len(new-old)>0.2*len(old):reasons.append('large delta')
        if p.endswith('.txt'):
            import ipaddress
            for n in new:ipaddress.ip_network(n)
        return f'{p}: +{len(new-old)} -{len(old-new)} '+', '.join(reasons)
    except Exception as e:
        signal(('temporary' if temporary(e) else 'critical') if 'LICENSE' in p else 'drift',p,'latest endpoint unavailable/invalid')
        return f'{p}: {e}'
def monitor():
    with ThreadPoolExecutor(4) as pool:changes=list(filter(None,pool.map(probe,lock['hashes'])))
    print('upstream',sha,'changes',len(changes),*changes,sep='\n')
    if changes:print('::warning::Review upstream diff and licensing before changing lock. Retain approved snapshots.')
    return changes
if __name__=='__main__':
    locked_sha=lock['commit']
    changes=monitor()
    if "--strict" in sys.argv:sys.exit(bool(changes))
    outcome='No changes'
    if changes and '--candidate' in sys.argv:
        from refresh import stage
        try:
            staged=stage(repo,sha,lock)
            outcome='Isolated candidate staged; inspect before adoption' if staged else 'No byte changes on retry; review original warnings'
        except Exception as e:
            outcome='Candidate blocked; retain approved snapshots'
            print('::warning::Candidate blocked, retain snapshots. Review the paths above.',type(e).__name__)
    elif changes:
        outcome='Changes detected; review required'
    summary=os.getenv('GITHUB_STEP_SUMMARY')
    if summary:
        with open(summary,'a',encoding='utf-8') as out:
            print('## Upstream review',f'- Upstream commit: `{sha}`',
                  f'- Locked inputs flagged: {len(changes)}',f'- Outcome: {outcome}',
                  f'- [Compare locked and observed upstream](https://github.com/{repo}/compare/{locked_sha}...{sha})',
                  '',sep='\n',file=out)
