"""Stage only the verified V2Fly material captured by this day's observation.
Other families receive bounded semantic delta reports, not automatically swapped locks.
"""
import copy
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path as P
from collections import Counter
from refresh import stage
from intake import predicate_risk, route
from alerts import healthy, complete, digest

ROOT=P('.audit/upstream')
SENSITIVE=rb'(?i)(?:-----BEGIN (?:[A-Z]+ )?PRIVATE KEY|gh[pousr]_[a-z0-9]{32,}|github_pat_[a-z0-9_]{40,}|(?:ss|vmess|trojan|vless)://[^\s]{8,}|[?&](?:access_token|token|password|api_key)=[^\s]{5,}|https?://[^/\s]+:[^/\s]+@)'

def sha(raw):return hashlib.sha256(raw).hexdigest()

def inputs(report,lock,folder):
    if not complete(report):return None,'incomplete source review'
    if report['baseline']['candidateSource']!=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip():
        return None,'source review does not match current checkout'
    row=next(r for r in report['checks'] if r['source']=='v2fly')
    if not healthy(row) or report['releaseDecisions']['v2fly']['state']=='block':
        return None,'V2Fly authority / gate requires review'
    signals=row['signals']
    if any(s['kind']!='drift' or s.get('code') not in ('change','byte-change') for s in signals):
        return None,'V2Fly contains higher-risk or unavailable inputs'
    if not any(s.get('code')=='change' for s in signals):
        return None,'no substantive V2Fly input changes'
    changed={s['item']:s['details'] for s in signals}
    if len(changed)!=len(signals) or not set(changed)<=set(lock['hashes']):
        raise ValueError('unexpected V2Fly changed inventory')
    revisions={d['revision'] for d in changed.values()}
    if len(revisions)!=1 or not re.fullmatch('[a-f0-9]{40}',next(iter(revisions))):
        raise ValueError('inconsistent observed revision')
    observed={}
    confirmed={tuple(x) for x in row['confirmed']}
    for path,expected in lock['hashes'].items():
        local=P(path).read_bytes()
        if sha(local)!=expected:raise ValueError('local source no longer matches lock')
        if path in changed:
            d=changed[path]
            if 'LICENSE' in path or d['before']!=expected:raise ValueError('changed authority or baseline mismatch')
            f=folder/sha(path.encode())
            if not f.is_file() or f.stat().st_size>2_000_000:raise ValueError('captured input missing or too large')
            raw=f.read_bytes()
            if sha(raw)!=d['after'] or re.search(SENSITIVE,raw):
                raise ValueError('captured input digest or sensitive-pattern check failed')
            observed[path]=raw
        else:
            if (path,'authority' if 'LICENSE' in path else 'data') not in confirmed:
                raise ValueError('no positive check for '+path)
            observed[path]=local
    return (next(iter(revisions)),observed),'eligible'

def rule_keys(rows):
    return Counter((r['owner'],r['type'],r['value'],tuple(r['options'])) for r in rows)

def export_patch(target,paths,dest):
    """Use a temporary index, never change the real Git index or worktree."""
    base=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    with tempfile.TemporaryDirectory() as tmp:
        env=dict(os.environ,GIT_INDEX_FILE=str(P(tmp)/'index'))
        subprocess.run(['git','read-tree',base],env=env,check=True)
        subprocess.run(['git','--work-tree='+str(target.resolve()),'add','--',*paths],env=env,check=True)
        raw=subprocess.check_output(['git','diff','--cached','--binary',base,'--',*paths],env=env)
    if not raw or len(raw)>8_000_000 or re.search(SENSITIVE,raw):raise ValueError('candidate patch invalid')
    dest.write_bytes(raw)
    subprocess.run(['git','apply','--check',str(dest)],check=True)
    return sha(raw)

def main():
    report=json.loads((ROOT/'checks.json').read_text())
    ledger=json.loads((ROOT/'ledger.json').read_text())
    lock=json.loads(P('sources/lock.json').read_text())
    review=dict(state='not-staged',reason='',automaticAdoption=False)
    # Suppress repeat staging if this precise observation and source tree were
    # already reviewed. A changed observation or expired reference is retried.
    row=next((r for r in report['checks'] if r['source']=='v2fly'),{})
    fingerprint=digest([report.get('baseline',{}).get('candidateSource'),sorted((s['item'],s.get('code','unknown'),s.get('details',{}).get('before',''),s.get('details',{}).get('after','')) for s in row.get('signals',[]))])
    review['fingerprint']=fingerprint
    prior=ledger.get('previousCandidate')
    target=None
    try:
        material,reason=inputs(report,lock,ROOT/'private-v2fly')
        if material is None:
            review['reason']=reason
        elif prior and prior.get('fingerprint')==fingerprint and prior.get('state') in ('tested','verified-no-selection-delta') and int(prior.get('ageDays',99))<7:
            review.update(prior,state=prior['state'],reused=True)
        else:
            revision,observed=material
            # The source was fetched and byte-verified by the immutable upstream
            # observation. Reuse those bytes, never re-read a moving latest URL.
            target=P('.audit')/revision
            from compile import load
            before=rule_keys(load()[2])
            staged=stage(lock['project'],revision,copy.deepcopy(lock),observed=observed)
            if not staged:raise ValueError('observed changes did not reproduce')
            after=rule_keys(json.loads((target/'dist/provenance.json').read_text()))
            review.update(revision=revision,added=sum((after-before).values()),removed=sum((before-after).values()),tests='compile, region membership, full rule checks passed')
            review['risk']=predicate_risk(before,after,set(P('overrides/protect.txt').read_text().splitlines()))
            if review['risk']=='isolate':
                review.update(state='review-failed',reason='protected host in selected rules')
            elif before==after:
                review.update(state='verified-no-selection-delta',reason='no change to selected matching predicates')
            else:
                paths=[p for p,b in observed.items() if sha(b)!=lock['hashes'][p]]+['sources/lock.json','sources/region-classification.json']
                review.update(state='tested',reason='isolated patch requires human inspection and full PR Verify',
                              patchSha256=export_patch(target,paths,ROOT/'candidate.patch'))
    except (Exception,subprocess.SubprocessError) as exc:
        # The stage ran only against an isolated copy; keep this diagnostic, no
        # patch is published unless it has compiled, passed tests and apply --check.
        (ROOT/'candidate.patch').unlink(missing_ok=True)
        review.update(state='review-failed',reason=type(exc).__name__+': '+ ' '.join(str(exc).split())[:200])
    if not review.get('reused'):
        import datetime
        review.update(run=ledger['origin']['run'],attempt=ledger['origin']['attempt'],date=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).date().isoformat())
    checkout=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    plan=route(report,review,checkout)
    print('Intake:',json.dumps(plan,sort_keys=True))
    (ROOT/'candidate-review.json').write_text(json.dumps(dict(review,intake=plan),indent=2)+'\n')
    ledger['candidate']=review
    (ROOT/'ledger.json').write_text(json.dumps(ledger,ensure_ascii=True,indent=2)+'\n')
    print('Isolated candidate review:',review['state'],review.get('reason',''))
    if not ledger['origin']['preview']:
        if review['state']=='review-failed' and (not prior or prior.get('state')!='review-failed' or prior.get('fingerprint')!=fingerprint):
            print('::warning::Isolated candidate failed verification; see candidate-review.json, no adoption')
        if prior and prior.get('state')=='review-failed' and review['state'] in ('tested','verified-no-selection-delta'):
            print('::notice::Isolated candidate tests now pass; still requires human review')
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f:
            counts=Counter(v['action'] for v in plan.get('groups',{}).values())
            print('### Intake',plan['action'],dict(counts),file=f)
            print('### Isolated V2Fly candidate review\n- State: '+review['state']+'\n- No automatic adoption or source-lock writes.',file=f)

if __name__=='__main__':main()
