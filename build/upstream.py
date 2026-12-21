"""Observe independently. Only an all-clear result can authorize a release."""
import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

CHECKS = {
    'v2fly': ['build/monitor.py', '--strict'],
    **{k: ['build/'+k+'_watch.py', '--strict']
       for k in ('network','bulk','native','compat','geox')},
    'regional': ['tests/region_source.py','--online'],
}

def inspect(name, args):
    try:
        run = subprocess.run([sys.executable,*args], capture_output=True, text=True,
                             errors='replace', timeout=1200)
        lines = (run.stdout + run.stderr).splitlines()
        status = run.returncode
    except subprocess.TimeoutExpired:
        lines, status = ['timeout'], 124
    print(name, 'exit', status, flush=True)
    for line in lines:
        print(' |',line[:500])
    evidence = [s[:500] for s in lines if s.startswith(('sources/', '::warning::','Traceback (most recent call last)'))]
    evidence = (evidence or lines[-5:]) if status else []
    key = hashlib.sha256(json.dumps([name, status, sorted(evidence)]).encode()).hexdigest()
    return dict(source=name, status=status, fingerprint=key, evidence=evidence)

def review_groups(queue):
    """Group related signals for review, retaining each original release gate."""
    groups={}
    for row in queue:
        if not row['status']:
            continue
        for signal in row['evidence'] or ['missing diagnostic']:
            lower=signal.lower()
            key=row['source']
            if 'hagezi' in lower:
                key='hagezi'
            elif 'compat-loon-ai-non-cn' in lower:
                key='loon-ai-geosite'
            elif 'cn-bgp-ip' in lower:
                key='cn-bgp-ip'
            groups.setdefault(key,[]).append(dict(source=row['source'],signal=signal,
                                                   fingerprint=row['fingerprint']))
    return groups

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--observe',action='store_true')
    args=parser.parse_args()
    folder=Path('.audit/upstream')
    folder.mkdir(parents=True,exist_ok=True)
    queue=[]
    for name,cmd in CHECKS.items():
        result=inspect(name,cmd)
        queue.append(result)
        (folder/'checks.json').write_text(json.dumps(dict(source=os.getenv('GITHUB_SHA'),
            complete=len(queue)==len(CHECKS),checks=queue,reviewGroups=review_groups(queue)),indent=2))
    failed=[r['source'] for r in queue if r['status']]
    if failed:
        print('::warning::Review before release: '+', '.join(failed))
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as out:
            print('### Upstream checks',file=out)
            for r in queue:
                print('-',r['source'],'review' if r['status'] else 'OK',r['fingerprint'][:12],file=out)
    # Fail infrastructure faults even in observation mode.
    crashed=any(r['status'] not in (0,1) or
                any('Traceback (most recent call last)' in line for line in r['evidence'])
                for r in queue)
    return int(crashed or (bool(failed) and not args.observe))

if __name__=='__main__':
    sys.exit(main())
