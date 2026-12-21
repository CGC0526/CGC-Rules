"""Daily source alert lifecycle. Only reads audit evidence and writes ignored artifacts."""
import argparse
import datetime as dt
import hashlib
import io
import json
import os
import re
import subprocess
import zipfile
from pathlib import Path
from source_signals import valid,AREAS
from source_gate import FAMILIES

REPO='CGC0526/CGC-Rules'
WORKFLOW='.github/workflows/upstream.yml'
LIMIT=4_000_000
CHINA=dt.timezone(dt.timedelta(hours=8))
SCHEMA=1
HEX=re.compile('[a-f0-9]{64}')
DAY=dt.timedelta(days=1)

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode()).hexdigest()

def timestamp(value):
    value=dt.datetime.fromisoformat(value.replace('Z','+00:00'))
    if value.tzinfo is None:raise ValueError('timestamp lacks timezone')
    return value.astimezone(dt.timezone.utc)

def observed_day(value):
    return timestamp(value).astimezone(CHINA).date().isoformat()

def healthy(row):
    return (row.get('status') in (0,1) and not row.get('invalidSignals') and
            not any('Traceback (most recent call last)' in line for line in row.get('evidence',[])) and
            all(valid(s) for s in row.get('signals',[])) and
            not (row.get('status')==1 and not row.get('signals')) and
            not (row.get('status')==0 and row.get('signals')))

def topic(family,item,area):
    # Only explicitly known shared derivation paths are grouped. Authority
    # failures remain separate per check type and item.
    if area=='data':
        if item in ('hagezi','equivalent-ads-hagezi-light-hagezi'):return 'hagezi-light'
        if family in ('compat','geox') and item=='compat-loon-ai-non-cn':return 'loon-ai-geosite'
    return family+'/'+item

def area(signal):
    c=signal.get('code','unknown')
    if c=='identity':return 'identity'
    if c=='authority' or signal['item'].lower().endswith(('/license','/license-pin','/pin','/documentation','license.v2fly')):return 'authority'
    if c in ('availability','stale'):return c
    return 'data'

def priority(s):
    if s['kind']=='critical':return 3
    c=s.get('code','unknown')
    if c=='byte-change':return 0
    if c=='change' and s['kind']=='drift':return 1
    return 2

def collect(report):
    """Structured signals plus explicit failures. Do not hide risk under a green observer."""
    groups={}
    def add(family,item,scope,level,event):
        key=digest([topic(family,item,scope),scope])
        row=groups.setdefault(key,dict(topic=topic(family,item,scope),scope=scope,basePriority=0,members=[],signals=[]))
        row['basePriority']=max(row['basePriority'],level)
        member=[family,item,scope]
        if member not in row['members']:row['members'].append(member)
        row['signals'].append(dict(family=family,**event))
    if not complete(report):
        add('system','observation','checker',3,dict(reason='incomplete or missing baseline-bound observation'))
    for row in (report or {}).get('checks',[]):
        family=row.get('source')
        if family not in FAMILIES:continue
        if not healthy(row):
            add(family,'observation','checker',3,dict(reason='checker failed or unclassified result'))
        for s in row.get('signals',[]):
            if valid(s):add(family,s['item'],area(s),priority(s),s)
        state=(report or {}).get('releaseDecisions',{}).get(family,{}).get('state')
        if state=='block' and healthy(row) and not any(s['kind']=='critical' for s in row.get('signals',[])):
            add(family,'release gate','gate',3,dict(reason='scoped source gate blocked'))
    references=(report or {}).get('referenceHealth',{})
    if references.get('complete') is True:
        for row in references.get('references',[]):
            if row['status']!='reachable':
                add('reference',row['url'],'reference',2 if row['status']=='invalid-reference' else 1,
                    dict(reason=row['status'],code='reference-review',details=dict(httpStatus=row.get('code') or 0,owners=len(row['sources']))))
        for row in references.get('official',[]):
            if row['status']!='anchors-present':
                add('reference',row['item'],'reference',2,
                    dict(reason=row['status'],code='reference-review',details=dict(missingAnchors=len(row['missing']))))
    for row in groups.values():
        row['members'].sort()
        row['signals'].sort(key=digest)
        row['fingerprint']=digest(row['signals'])
        # Exclude positive counters or moving upstream version from notification identity.
        row['riskFingerprint']=digest(sorted([s.get('details',{}).get('protectedDigest','') for s in row['signals']
                                             if s.get('code')=='protected']))
        row['riskCodes']=sorted({s.get('code') for s in row['signals'] if s.get('code') in ('large-change','protected','withdrawal','scope-change')})
    return groups

def complete(report):
    checks=(report or {}).get('checks',[])
    return (bool(report) and report.get('complete') is True and len(checks)==len(FAMILIES)
            and {r.get('source') for r in checks}==FAMILIES and set(report.get('releaseDecisions',{}))==FAMILIES
            and all(r.get('state') in ('pass','retain','block') for r in report['releaseDecisions'].values())
            and type(report.get('releaseGatePassed')) is bool
            and report['releaseGatePassed']==all(r['state']!='block' for r in report['releaseDecisions'].values()))

def cleared(issue,report):
    checks={r['source']:r for r in (report or {}).get('checks',[])}
    references=(report or {}).get('referenceHealth',{})
    for family,item,scope in issue['members']:
        if family=='reference':
            if not references.get('complete'):return False
            verified={r['url'] for r in references.get('references',[]) if r['status']=='reachable'}
            verified.update(r['item'] for r in references.get('official',[]) if r['status']=='anchors-present')
            if item not in verified:return False
            continue
        if not complete(report):return False
        if family=='system':
            if not all(healthy(r) for r in checks.values()):return False
            continue
        row=checks.get(family)
        if not row or not healthy(row):return False
        if scope=='checker':continue
        if scope=='gate':
            if report['releaseDecisions'][family]['state']=='block':return False
        elif [item,scope] not in row.get('confirmed',[]):return False
    return True

def validate(previous):
    if previous is None:return
    if not isinstance(previous,dict) or previous.get('schema')!=SCHEMA or not isinstance(previous.get('issues'),dict):
        raise ValueError('unexpected alert ledger schema')
    timestamp(previous['observedAt'])
    if len(previous['issues'])>10000:raise ValueError('too many recorded issues')
    for key,r in previous['issues'].items():
        if not HEX.fullmatch(key) or not isinstance(r,dict) or r.get('state') not in ('open','resolved'):
            raise ValueError('invalid issue identity')
        if not all(type(r.get(k)) is int and 0<=r[k]<=3 for k in ('priority','basePriority')):
            raise ValueError('invalid prior priority')
        if not all(isinstance(r.get(k),str) and len(r[k])<=1000 for k in ('topic','scope','fingerprint','riskFingerprint')):
            raise ValueError('invalid prior issue fields')
        for k in ('firstSeen','lastSeen'):timestamp(r[k])
        if r['state']=='resolved':timestamp(r['resolvedAt'])
        if not isinstance(r.get('days'),list) or len(r['days'])>32 or not all(re.fullmatch('[0-9]{4}-[0-9]{2}-[0-9]{2}',d) for d in r['days']):
            raise ValueError('invalid day tracking')
        if not isinstance(r.get('members'),list) or any(not isinstance(m,list) or len(m)!=3 or m[0] not in FAMILIES|{'system','reference'} or not isinstance(m[1],str) or m[2] not in AREAS|{'checker','gate','reference'} for m in r['members']):
            raise ValueError('invalid issue membership')

def reconcile(report,previous,now,origin,history):
    validate(previous)
    when=timestamp(now)
    if previous and timestamp(previous['observedAt'])>when:raise ValueError('alert history is from the future')
    day=observed_day(now)
    old=(previous or {}).get('issues',{})
    seen=collect(report)
    issues={}
    notices=[]
    for key,new in seen.items():
        prior=old.get(key)
        reopen=bool(prior and prior['state']=='resolved')
        active=bool(prior and not reopen)
        first=prior['firstSeen'] if active else now
        days=sorted(set((prior['days'] if active else [])+[day]))[-32:]
        overdue=(when-timestamp(first)>=7*DAY and len(days)>=3)
        level=max(new['basePriority'],prior['priority'] if active else 0,2 if overdue and new['basePriority']==1 else 0)
        # Never close individual contributions due to a partial check. Keep the
        # outstanding member until it has positively cleared on this run.
        if active:
            for member in prior['members']:
                if member not in new['members'] and not cleared(dict(members=[member]),report):
                    new['members'].append(member)
        status='new' if not prior else 'reopened' if reopen else 'updated' if prior['fingerprint']!=new['fingerprint'] else 'unchanged'
        row=dict(new,firstSeen=first,firstEver=(prior or {}).get('firstEver',first),lastSeen=now,days=days,priority=level,state='open',transition=status,overdue=overdue,
                 reopenCount=(prior or {}).get('reopenCount',0)+int(reopen))
        if not active and level>=1:notices.append([key,status,level])
        elif active:
            if level>prior['priority']:notices.append([key,'escalated',level])
            elif level>=2 and new['riskFingerprint']!=prior['riskFingerprint'] and any(s.get('code')=='protected' for s in new['signals']):
                notices.append([key,'protected-scope-changed',level])
            elif set(new['riskCodes'])-set(prior.get('riskCodes',[])):notices.append([key,'risk-increased',level])
            elif level>=2 and overdue and not prior.get('overdue'):notices.append([key,'overdue',level])
        issues[key]=row
    for key,prior in old.items():
        if key in issues:continue
        row=dict(prior,transition='unchanged')
        if prior['state']=='open':
            if cleared(prior,report):
                row.update(state='resolved',resolvedAt=now,transition='resolved')
                if prior['priority']>=1:notices.append([key,'resolved',prior['priority']])
            else:row['transition']='awaiting-positive-check'
        elif when-timestamp(prior['resolvedAt'])>90*DAY:continue
        issues[key]=row
    ledger=dict(schema=SCHEMA,origin=origin,history=history,observedAt=now,
                complete=complete(report),issues=issues,notices=notices)
    candidate=(previous or {}).get('candidate')
    if candidate and candidate.get('date'):
        age=(when.astimezone(CHINA).date()-dt.date.fromisoformat(candidate['date'])).days
        if age>=0:ledger['previousCandidate']=dict(candidate,ageDays=age)
    return ledger

def gh(args):
    return subprocess.check_output(['gh','api',*args],timeout=60)

def obj(args):
    raw=gh(args)
    if len(raw)>8_000_000:raise ValueError('GitHub metadata too large')
    doc=json.loads(raw)
    if not isinstance(doc,dict):raise ValueError('invalid GitHub response')
    return doc

def unpack_state(blob,artifact,run):
    if len(blob)>LIMIT:raise ValueError('alert artifact compressed size')
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        entries=archive.infolist()
        if len(entries)!=1 or entries[0].filename!='ledger.json' or entries[0].file_size>LIMIT:
            raise ValueError('unexpected alert artifact members')
        with archive.open(entries[0]) as src:payload=src.read(LIMIT+1)
    if len(payload)>LIMIT:raise ValueError('alert ledger too large')
    doc=json.loads(payload);validate(doc)
    expected=dict(repo=REPO,workflow=WORKFLOW,run=run['id'],attempt=run['run_attempt'],sha=run['head_sha'],preview=False)
    if doc['origin']!=expected:raise ValueError('alert artifact provenance mismatch')
    if artifact.get('workflow_run') and artifact['workflow_run'].get('id')!=run['id']:
        raise ValueError('artifact/run mismatch')
    return doc

def trusted_main(run):
    return (run.get('head_branch')=='main' and run.get('event') in ('schedule','workflow_dispatch')
            and run.get('path','').split('@')[0]==WORKFLOW
            and (run.get('head_repository') or {}).get('full_name')==REPO)

def read_attempt(run,attempt=None):
    expected=f"alert-ledger-{run['id']}-{attempt or run['run_attempt']}"
    artifacts=obj([f"repos/{REPO}/actions/runs/{run['id']}/artifacts?per_page=100"])
    matches=[a for a in artifacts['artifacts'] if a['name']==expected]
    if not matches:return None,None
    if len(matches)==1 and matches[0]['expired']:
        return None,dict(state='history-expired',run=run['id'],reason='previous ledger unavailable; no implied recovery')
    if len(matches)!=1 or not 0<matches[0]['size_in_bytes']<=LIMIT:raise ValueError('previous ledger artifact invalid')
    art=matches[0]
    bound=dict(run,run_attempt=attempt or run['run_attempt'])
    state=unpack_state(gh([f"repos/{REPO}/actions/artifacts/{art['id']}/zip"]),art,bound)
    return state,dict(state='restored',run=run['id'],attempt=bound['run_attempt'])

def load_history(current,attempt=1):
    """Read only trusted completed main daily ledgers. Previous attempts of a
    rerun remain eligible; preview artifacts and transport failures are excluded."""
    prior=None;prior_history=None
    if attempt>1:
        run=obj([f'repos/{REPO}/actions/runs/{current}'])
        if trusted_main(run):
            if run['id']!=current or run['run_attempt']!=attempt:raise ValueError('current run identity mismatch')
            # Retry the immediately preceding attempt; if it did not emit a
            # ledger, inspect the other completed attempts, bounded to 10.
            for earlier in range(attempt-1,max(0,attempt-11),-1):
                prior,prior_history=read_attempt(run,earlier)
                if prior or prior_history:break
    doc=obj([f'repos/{REPO}/actions/workflows/upstream.yml/runs?branch=main&status=completed&per_page=30'])
    skipped=0
    for run in sorted(doc['workflow_runs'],key=lambda r:r.get('updated_at',''),reverse=True):
        if run['id']==current or not trusted_main(run):continue
        old,history=read_attempt(run)
        if history is None:
            skipped+=1
            continue
        if prior and (not old or timestamp(prior['observedAt'])>=timestamp(old['observedAt'])):
            return prior,dict(prior_history,skippedRuns=skipped)
        return old,dict(history,skippedRuns=skipped)
    if prior or prior_history:return prior,dict(prior_history,skippedRuns=skipped)
    return None,dict(state='bootstrap',reason='no previous main alert ledger found in last 30 completed runs')

def summary(ledger,notify=True):
    rows=ledger['issues']
    active=[(k,r) for k,r in rows.items() if r['state']=='open']
    counts={f'P{i}':sum(r['priority']==i for _,r in active) for i in range(4)}
    print('Alert ledger',json.dumps(dict(active=counts,history=ledger['history'],notices=len(ledger['notices'])),ensure_ascii=True))
    output=os.getenv('GITHUB_STEP_SUMMARY')
    lines=['## Daily source alerts','- History: '+ledger['history']['state']+(' (skipped '+str(ledger['history'].get('skippedRuns'))+' run(s) with no ledger)' if ledger['history'].get('skippedRuns') else ''),
           '- Active: '+', '.join(f'{k}: {v}' for k,v in counts.items()),
           '- New / escalation / recovery notifications: '+str(len(ledger['notices'])),
           '| Priority | Topic / scope | First observed | Status |','| --- | --- | --- | --- |']
    for key,row in sorted(active,key=lambda it:(-it[1]['priority'],it[1]['topic']))[:60]:
        safe=lambda s:re.sub(r'[^A-Za-z0-9_./@ -]','?',s)[:180]
        lines.append(f"| P{row['priority']} | {safe(row['topic'])} / {row['scope']} | {row['firstSeen'][:10]} | {row['transition']} |")
    if len(active)>60:lines.append(f'Full ledger includes {len(active)} open alerts.')
    if output:
        with open(output,'a',encoding='utf-8') as f:print('\n'.join(lines),file=f)
    if notify:
        from collections import Counter
        for (event,level),count in sorted(Counter((e,l) for _,e,l in ledger['notices']).items()):
            cmd='notice' if event=='resolved' or level==1 else 'warning' if level==2 else 'error'
            print(f'::{cmd}::{count} source alert(s) {event} P{level}; see ledger')
        if ledger['history']['state']=='history-expired':
            print('::warning::Previous alert ledger expired; history gap is explicit, no issues inferred resolved')

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--preview',action='store_true')
    p.add_argument('--report',type=Path,default=Path('.audit/upstream/checks.json'))
    p.add_argument('--output',type=Path,default=Path('.audit/upstream/ledger.json'))
    p.add_argument('--references',type=Path,default=Path('.audit/upstream/reference-health.json'))
    args=p.parse_args()
    origin=dict(repo=os.environ.get('GITHUB_REPOSITORY'),workflow=WORKFLOW,
                run=int(os.environ.get('GITHUB_RUN_ID','0')),attempt=int(os.environ.get('GITHUB_RUN_ATTEMPT','1')),
                sha=os.environ.get('GITHUB_SHA'),preview=args.preview)
    daily=not args.preview
    if origin['repo']!=REPO or (daily and os.getenv('GITHUB_REF')!='refs/heads/main'):
        raise ValueError('alert workflow must use repository main, or explicit preview')
    report=json.loads(args.report.read_text()) if args.report.exists() else {}
    if args.references.exists():report['referenceHealth']=json.loads(args.references.read_text())
    # A failed history lookup must fail visibly. Do not create a replacement
    # empty ledger that would erase the prior records on the next run.
    previous,history=load_history(origin['run'],origin['attempt'] if daily else 1)
    now=dt.datetime.now(dt.timezone.utc).isoformat()
    ledger=reconcile(report,previous,now,origin,history)
    payload=json.dumps(ledger,ensure_ascii=True,indent=2)+'\n'
    if len(payload.encode())>LIMIT:raise ValueError('alert ledger exceeds limit')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(payload,encoding='utf-8')
    summary(ledger,notify=daily)
    return 0

if __name__=='__main__':raise SystemExit(main())
