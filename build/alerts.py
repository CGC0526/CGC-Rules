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

def reference_complete(report):
    refs=(report or {}).get('referenceHealth',{})
    return (isinstance(refs,dict) and refs.get('complete') is True
            and isinstance(refs.get('references'),list) and isinstance(refs.get('official'),list) and bool(refs['official'])
            and all(isinstance(r,dict) and isinstance(r.get('url'),str) and isinstance(r.get('status'),str)
                    and isinstance(r.get('sources'),list) and all(isinstance(x,str) for x in r['sources'])
                    for r in refs['references'])
            and all(isinstance(r,dict) and isinstance(r.get('item'),str) and isinstance(r.get('status'),str)
                    and isinstance(r.get('missing'),list) for r in refs['official']))

def collect(report,expect_references=False):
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
    if expect_references and not reference_complete(report):
        add('reference','observation','checker',3,dict(reason='missing or incomplete first-party reference observation'))
    if reference_complete(report):
        for row in references.get('references',[]):
            if row['status']!='reachable':
                add('reference',row['url'],'reference',2 if row['status']=='invalid-reference' else 1,
                    dict(reason=row['status'],code='reference-review',details=dict(httpStatus=row.get('code') or 0,owners=len(row['sources']),ownersHash=digest(sorted(row['sources'])),targetHash=row.get('targetHash',''))))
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
    baseline=(report or {}).get('baseline',{})
    sha_pattern=re.compile('[a-f0-9]{40}')
    return (bool(report) and isinstance(baseline,dict)
            and all(isinstance(baseline.get(k),str) and sha_pattern.fullmatch(baseline[k])
                    for k in ('priorStable','priorSource','candidateSource'))
            and report.get('source')==baseline['candidateSource'] and report.get('complete') is True and len(checks)==len(FAMILIES)
            and {r.get('source') for r in checks}==FAMILIES and set(report.get('releaseDecisions',{}))==FAMILIES
            and all(r.get('state') in ('pass','retain','block') for r in report['releaseDecisions'].values())
            and type(report.get('releaseGatePassed')) is bool
            and report['releaseGatePassed']==all(r['state']!='block' for r in report['releaseDecisions'].values()))

def cleared(issue,report):
    checks={r['source']:r for r in (report or {}).get('checks',[])}
    references=(report or {}).get('referenceHealth',{})
    for family,item,scope in issue['members']:
        if family=='reference':
            if not reference_complete(report):return False
            if scope=='checker':continue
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

def reconcile(report,previous,now,origin,history,expect_references=False):
    validate(previous)
    when=timestamp(now)
    if previous and timestamp(previous['observedAt'])>when:raise ValueError('alert history is from the future')
    day=observed_day(now)
    old=(previous or {}).get('issues',{})
    seen=collect(report,expect_references)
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
        row['signalSince'] = (prior.get('signalSince', first) if active and
                              prior['fingerprint'] == new['fingerprint'] else now)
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
                complete=complete(report) and (not expect_references or reference_complete(report)),issues=issues,notices=notices)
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

def recent_attempt(run,limit):
    """A failed later attempt must not discard an earlier valid ledger."""
    expired=None
    for attempt in range(limit,max(0,limit-11),-1):
        state,history=read_attempt(run,attempt)
        if state:return state,history
        if history and expired is None:expired=history
    return None,expired

def load_history(current,attempt=1):
    """Restore the latest actual observation, not merely the latest rerun.
    Search prior attempts of trusted completed runs if an attempt has no ledger.
    Transport and integrity errors remain fatal.
    """
    prior=None;prior_history=None;expired=None
    if attempt>1:
        run=obj([f'repos/{REPO}/actions/runs/{current}'])
        if trusted_main(run):
            if run['id']!=current or run['run_attempt']!=attempt:raise ValueError('current run identity mismatch')
            prior,prior_history=recent_attempt(run,attempt-1)
            if prior is None:expired=prior_history
    doc=obj([f'repos/{REPO}/actions/workflows/upstream.yml/runs?branch=main&status=completed&per_page=30'])
    skipped=0;expired_runs=int(expired is not None)
    for run in sorted(doc['workflow_runs'],key=lambda r:r.get('updated_at',''),reverse=True):
        if run['id']==current or not trusted_main(run):continue
        # updated_at bounds observation time. A valid older attempt in a
        # recently rerun workflow must not supersede a newer observation.
        if prior and run.get('updated_at') and timestamp(run['updated_at'])<=timestamp(prior['observedAt']):
            break
        old,history=recent_attempt(run,run['run_attempt'])
        if old:
            if not prior or timestamp(old['observedAt'])>timestamp(prior['observedAt']):
                prior,prior_history=old,history
        elif history:
            expired_runs+=1
            if expired is None:expired=history
        else:skipped+=1
    if prior:
        return prior,dict(prior_history,skippedRuns=skipped,expiredRuns=expired_runs)
    if expired:return None,dict(expired,skippedRuns=skipped)
    return None,dict(state='bootstrap',reason='no previous main alert ledger found in last 30 completed runs',skippedRuns=skipped)

def routine_reference_notice(row,event,level):
    """Route routine evidence-link observations to a digest, not a rule fault."""
    if (event!='new' or level!=1 or
            row.get('state')!='open' or row.get('scope')!='reference' or
            row.get('priority')!=1 or row.get('basePriority')!=1 or row.get('riskCodes')):
        return False
    members=row.get('members',[])
    signals=row.get('signals',[])
    if (not isinstance(members,list) or not isinstance(signals,list) or
            len(members)!=1 or len(signals)!=1 or
            not isinstance(members[0],(list,tuple)) or len(members[0])!=3 or
            not isinstance(signals[0],dict)):
        return False
    family,url,scope=members[0]
    if family!='reference' or scope!='reference':return False
    try:
        from urllib.parse import urlsplit
        p=urlsplit(url)
        if p.scheme!='https' or not p.hostname or p.username or p.password or p.port not in (None,443):
            return False
    except (TypeError,ValueError):
        return False
    signal=signals[0]
    details=signal.get('details',{})
    if not isinstance(details,dict):return False
    status=details.get('httpStatus')
    owners=details.get('owners')
    if type(status) is not int or type(owners) is not int or owners<1:return False
    return signal.get('family')=='reference' and signal.get('code')=='reference-review' and (
        (signal.get('reason')=='redirect-review' and 300<=status<400) or
        (signal.get('reason')=='blocked-or-limited' and status in (401,403,429)))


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
        lines.append(f"| P{row['priority']} | {safe(row['topic'])} / {row['scope']} | {observed_day(row['firstSeen'])} | {row['transition']} |")
    if ledger['history'].get('expiredRuns'):
        lines.append(f"History: {ledger['history']['expiredRuns']} run(s) with expired ledgers; no inferred recovery.")
    if len(active)>60:lines.append(f'Full ledger includes {len(active)} open alerts.')
    # Keep raw ledger and summary counts intact; only route annotation output.
    routine=[n for n in ledger['notices'] if routine_reference_notice(rows[n[0]],n[1],n[2])]
    if routine:
        digest_line=f"{len(routine)} routine P1 reference redirect/access observation(s); evidence review pending, not evidence of a rule fault."
        lines.append('- Reference maintenance digest: '+digest_line)
    if output:
        with open(output,'a',encoding='utf-8') as f:print('\n'.join(lines),file=f)
    if notify:
        if routine:print('Reference maintenance digest: '+digest_line+' See ledger.')
        from collections import Counter
        for (event,level),count in sorted(Counter((e,l) for k,e,l in ledger['notices']
                                                 if not routine_reference_notice(rows[k],e,l)).items()):
            cmd='notice' if event=='resolved' or level==1 else 'warning' if level==2 else 'error'
            print(f'::{cmd}::{count} source alert(s) {event} P{level}; see ledger')
        if ledger['history']['state']=='history-expired' or ledger['history'].get('expiredRuns'):
            print('::warning::Previous alert ledger expired; history gap is explicit, no issues inferred resolved')

def read_report(path):
    """Malformed/missing current evidence is a failed check, not an empty success."""
    try:
        doc=json.loads(path.read_text())
        return doc if isinstance(doc,dict) else {}
    except (OSError,ValueError):
        return {}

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
    report=read_report(args.report)
    if report and report.get('source')!=origin['sha']:
        # A report from a different checkout cannot clear prior alerts.
        report={}
    if args.references.exists():
        refs=read_report(args.references)
        if isinstance(refs,dict) and refs.get('source')==origin['sha']:
            report['referenceHealth']=refs
    # A failed history lookup must fail visibly. Do not create a replacement
    # empty ledger that would erase the prior records on the next run.
    previous,history=load_history(origin['run'],origin['attempt'] if daily else 1)
    now=dt.datetime.now(dt.timezone.utc).isoformat()
    ledger=reconcile(report,previous,now,origin,history,expect_references=daily)
    payload=json.dumps(ledger,ensure_ascii=True,indent=2)+'\n'
    if len(payload.encode())>LIMIT:raise ValueError('alert ledger exceeds limit')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(payload,encoding='utf-8')
    summary(ledger,notify=daily)
    return int(not ledger['complete'])

if __name__=='__main__':raise SystemExit(main())
