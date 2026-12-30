"""Offline DOT view. No writes to the GitHub ledger, locks or release decisions."""
import datetime as dt
import json
import sys
from urllib.parse import urlsplit
from collections import Counter
from pathlib import Path

import alerts as a

STATES = {'benign', 'replaced', 'isolated', 'external', 'repair', 'candidate', 'merged'}


def binding(row):
    return a.digest([row['firstSeen'], row.get('signalSince'), row.get('reopenCount', 0), row['basePriority'],
                     row['members'], row['signals']])


def safe_url(url):
    p = urlsplit(url)
    return (p.scheme == 'https' and bool(p.hostname) and p.username is None
            and p.password is None and p.port in (None, 443))


def reviewable(row):
    if row['scope'] != 'reference' or row['basePriority'] != 1 or row['riskCodes']:
        return False
    if len(row['members']) != 1 or len(row['signals']) != 1:
        return False
    family, url, scope = row['members'][0]
    signal = row['signals'][0]
    details = signal.get('details', {})
    if (family != 'reference' or scope != 'reference' or not safe_url(url)
            or signal.get('code') != 'reference-review' or not details.get('ownersHash') or not details.get('owners')):
        return False
    code = details.get('httpStatus')
    return code in (401, 403, 429, 404, 405) or (
        code in (301, 302, 303, 307, 308) and bool(a.HEX.fullmatch(details.get('targetHash', ''))))


def evaluate(ledger, events, now):
    a.validate(ledger)
    origin = ledger['origin']
    if (origin['repo'] != a.REPO or origin['workflow'] != a.WORKFLOW
            or origin['preview'] is not False or ledger['complete'] is not True
            or a.timestamp(ledger['observedAt']) > now):
        raise ValueError('require complete formal ledger')
    last, first, stalled = {}, {}, Counter()
    late = set()
    earliest = {}
    for e in events:
        k = e['id']
        start = a.timestamp(e['firstSeen'])
        at = a.timestamp(e['at'])
        due = a.timestamp(e['review'])
        token = (k, e['firstSeen'])
        observed = a.timestamp(e.get('earliestObserved', e['firstSeen']))
        if observed > start:
            raise ValueError('cannot postpone first observation')
        earliest[token] = min(observed, earliest.get(token, start))
        if e['state'] == 'seen':
            if not a.HEX.fullmatch(k) or not a.HEX.fullmatch(e['evidence']) or observed > at or at > now:
                raise ValueError('invalid discovery')
            continue
        if (not all(a.HEX.fullmatch(e[f]) for f in ('id', 'binding', 'evidence'))
                or not all(e[f].strip() for f in ('owner', 'reason', 'exit', 'trace'))
                or e['state'] not in STATES or type(e['progress']) is not bool
                or not start <= at <= now or due <= at
                or token in last and at <= a.timestamp(last[token]['at'])):
            raise ValueError('invalid or unordered decision')
        first.setdefault(token, at)
        if first[token] > earliest[token] + a.DAY:
            late.add(token)
        stalled[token] = 0 if e['progress'] else stalled[token] + 1
        last[token] = e
    rows = {}
    for k, r in ledger['issues'].items():
        if k != a.digest([r['topic'], r['scope']]) or r['fingerprint'] != a.digest(r['signals']):
            raise ValueError('corrupt observation')
        if r['state'] != 'open':
            continue
        token = (k, r['firstSeen'])
        deadline = earliest.get(token, a.timestamp(r['firstSeen'])) + a.DAY
        e = last.get(token)
        status = 'pending'
        if e:
            status = e['state']
            if e['binding'] != binding(r) or a.timestamp(e['at']) < a.timestamp(r.get('signalSince', r['firstSeen'])):
                status = 'changed'
            elif a.timestamp(e['review']) <= now:
                status = 'expired'
            elif status == 'benign' and not reviewable(r):
                status = 'unsafe'
            elif status == 'replaced' and (r['scope'] != 'reference' or r['basePriority'] != 1
                    or not a.HEX.fullmatch(e.get('successorEvidence', ''))
                    or not safe_url(e.get('successor', ''))
                    or e['successor'] == r['members'][0][1]
                    or a.timestamp(r['lastSeen']) > a.timestamp(e['at'])):
                status = 'unsafe'
        pending = status in ('pending', 'changed', 'unsafe')
        rows[k] = dict(status=status, binding=binding(r), firstSeen=r['firstSeen'],
                       deadline=deadline.isoformat(), priority=r['priority'], topic=r['topic'],
                       pending=pending, overdue=pending and now > deadline,
                       escalate=stalled[token] >= 2 or status in ('changed', 'expired', 'unsafe')
                       or r['basePriority'] >= 2 or r['priority'] >= 3, review=e['review'] if e else None)
    late.update(t for t in first if first[t] > earliest[t] + a.DAY)
    return dict(stale=now-a.timestamp(ledger['observedAt']) > a.DAY, open=len(rows), counts=dict(Counter(v['status'] for v in rows.values())),
                resolvedRetained=len(ledger['issues'])-len(rows),
                lateDecisions=len(late), pending=sum(v['pending'] for v in rows.values()),
                overdue=sum(v['overdue'] for v in rows.values()), rows=rows)


if __name__ == '__main__':
    ledger, journal = map(Path, sys.argv[1:])
    data = json.loads(ledger.read_text(encoding='utf-8'))
    events = [json.loads(line) for line in journal.read_text(encoding='utf-8').splitlines()]
    result = evaluate(data, events, dt.datetime.now(dt.timezone.utc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(2 if result['stale'] or result['overdue'] or any(x['escalate'] for x in result['rows'].values()) else 0)
