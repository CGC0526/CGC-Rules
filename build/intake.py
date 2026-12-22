"""Advisory intake from the same observation. Never mutate pins or release decisions."""
from collections import defaultdict
from alerts import area, topic, complete, healthy

def predicate_risk(before, after, protected, limit=5):
    added = after - before
    removed = before - after
    if not added and not removed:
        return 'no-selection-delta'
    if removed or sum(added.values()) > limit:
        return 'review'
    owners = set()
    for (owner, kind, host, options), count in added.items():
        if kind != 'DOMAIN' or options or count != 1:
            return 'review'
        if host in protected:
            return 'isolate'
        owners.add(owner)
    if len(owners) != 1:
        return 'review'
    hosts = {k[2] for k in added}
    suffixes = {'.'.join(h.split('.')[i:]) for h in hosts for i in range(h.count('.')+1)}
    for _, kind, value, _ in before:
        if (kind == 'DOMAIN' and value in hosts) or (kind == 'DOMAIN-SUFFIX' and value in suffixes):
            return 'review'
    return 'exact-candidate'

def route(report, review, checkout):
    if not complete(report) or report['source'] != checkout:
        return {'action':'stop', 'reason':'incomplete or mismatched evidence'}
    groups = defaultdict(list)
    blocked = not report['releaseGatePassed']
    for row in report['checks']:
        family = row['source']
        if not healthy(row):
            return {'action':'stop','reason':'invalid observation'}
        for signal in row['signals']:
            key = topic(family,signal['item'],area(signal))
            groups[key].append((family,signal))
    actions = {}
    for key, entries in sorted(groups.items()):
        codes = {s.get('code','unknown') for _,s in entries}
        families = sorted({f for f,_ in entries})
        action = 'review'
        if (any(report['releaseDecisions'][f]['state']=='block' for f in families)
                or any(s['kind']=='critical' for _,s in entries)
                or codes & {'protected','identity','authority','unknown','withdrawal'}
                or any(s.get('details',{}).get('protected',0) for _,s in entries)):
            action = 'isolate'
        elif codes <= {'availability','stale'}:
            action = 'retry'
        elif families == ['v2fly'] and codes <= {'change','byte-change'}:
            if review.get('state') == 'verified-no-selection-delta':
                action = 'no-selection-delta'
            elif (not blocked and review.get('state')=='tested' and not review.get('reused')
                  and review.get('risk')=='exact-candidate' and review.get('patchSha256')):
                action = 'exact-candidate'
            elif review.get('state')=='review-failed':
                action = 'isolate'
        actions[key] = dict(action=action, families=families, codes=sorted(codes))
    return dict(action='stop' if blocked else 'review-only', source=checkout,
                priorStable=report['baseline']['priorStable'], groups=actions)
