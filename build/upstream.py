"""Observe all sources or gate release against the previously published source."""
import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from source_signals import PREFIX,KINDS
from source_gate import baseline,decisions,verify_new_pins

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
    signals=[]
    invalid=False
    for line in lines:
        if not line.startswith(PREFIX):
            continue
        try:
            event=json.loads(line[len(PREFIX):])
            if set(event)!={'kind','item','reason'} or event['kind'] not in KINDS or not all(isinstance(v,str) and v for v in event.values()):
                raise ValueError('invalid signal')
            signals.append(event)
        except (ValueError,TypeError):
            invalid=True
    key = hashlib.sha256(json.dumps([name, status, sorted(evidence)]).encode()).hexdigest()
    return dict(source=name, status=status, fingerprint=key, evidence=evidence,signals=signals,invalidSignals=invalid)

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
    parser.add_argument('--prior-stable',help='published product commit; required for scoped release gate')
    args=parser.parse_args()
    context=baseline(args.prior_stable) if args.prior_stable else None
    folder=Path('.audit/upstream')
    folder.mkdir(parents=True,exist_ok=True)
    queue=[]
    for name,cmd in CHECKS.items():
        result=inspect(name,cmd)
        queue.append(result)
        (folder/'checks.json').write_text(json.dumps(dict(source=os.getenv('GITHUB_SHA'),
            complete=len(queue)==len(CHECKS),checks=queue,reviewGroups=review_groups(queue)),indent=2))
    scoped=decisions(queue,context) if context else None
    if scoped is not None:
        for name in context['changedFamilies']:
            if scoped[name]['state']=='pass':
                try:
                    scoped[name]['verifiedPins']=verify_new_pins(name)
                except Exception as exc:
                    scoped[name]=dict(state='block',reason='changed fixed input evidence failed',error=str(exc)[:300])
        report=json.loads((folder/'checks.json').read_text())
        report.update(baseline=context,releaseDecisions=scoped,releaseGatePassed=all(r['state']!='block' for r in scoped.values()))
        (folder/'checks.json').write_text(json.dumps(report,indent=2))
        print('Release baseline',json.dumps(context),flush=True)
        for family,result in scoped.items():
            print('Release gate',family,result['state'],result['reason'],flush=True)
    failed=[r['source'] for r in queue if r['status']]
    if failed:
        print('::warning::Source observation requires review: '+', '.join(failed))
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as out:
            print('### Upstream checks',file=out)
            for r in queue:
                print('-',r['source'],'review' if r['status'] else 'OK',r['fingerprint'][:12],file=out)
            if scoped is not None:
                print('### Release source gate',file=out)
                for family,result in scoped.items():print('-',family,result['state'],result['reason'],file=out)
    # Fail infrastructure faults even in observation mode.
    crashed=any(r['status'] not in (0,1) or r.get('invalidSignals') or
                any('Traceback (most recent call last)' in line for line in r['evidence'])
                for r in queue)
    blocked=any(r['state']=='block' for r in scoped.values()) if scoped is not None else bool(failed)
    return int(crashed or (blocked and not args.observe))

if __name__=='__main__':
    sys.exit(main())
