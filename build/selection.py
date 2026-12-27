"""Public, per-ID selection contracts. An alias is a search, never a decision."""
import argparse
import json
import unicodedata
from pathlib import Path


def enrich(index, manifest_services, files):
    catalog = index['ai/catalog.json']
    catalog['selection'].update(
        exactIdFirst=False, explicitId='Only explicit ID mode selects one record.',
        ambiguousAlias='Return all matching IDs and contracts. Never pick the first.',
        standalone='One complete recommended format per supported client. Do not subtract overlaps.',
        ordering='Use stages in ascending order. Only combine groups for identical intended policies. Respect before, exclusions and client-specific pre-matching.')
    for key, item in catalog['ids'].items():
        detail = index[item['detail']]['ids'][key]
        b = detail.get('bulk', {})
        scope = b.get('scope')
        region = scope == 'regional-fallback'
        if region and b['variant'] != 'standalone':
            raise ValueError('each published regional ruleset must be independently usable: '+key)
        native = scope in ('surge-native','loon-native','native-ip-asn')
        kind = ('regional-standalone' if region
                else 'native' if native else item['kind'])
        fmt = {c:sorted(f) for c,f in detail['formats'].items()}
        if set(fmt) != set(detail['recommended']) or any(f not in fmt[c] for c,f in detail['recommended'].items()):
            raise ValueError('incomplete recommendations: '+key)
        # Only whole, lossless providers can replace a combined recommendation.
        if not native:
            for client in ('Stash','mihomo'):
                for form in ('domain','ipcidr'):
                    path=detail['formats'].get(client,{}).get(form)
                    if path and files[path]['count']==item['count']:
                        detail['recommended'][client]=form
                        break
        manifest_services[key]['recommended']=detail['recommended']
        contract = dict(
            purpose=item['displayName']+' · '+detail['classification']['role'],
            variant=kind, standalone=True, optionalDerivative=False,
            supported=fmt, recommended=detail['recommended'],
            exclusiveWith=b.get('exclusiveWith',[]), stage=20 if region else 10,
            priority=detail.get('priority'), before=detail.get('before',[]),
            placement=b.get('precedence','review native precedence' if native else 'explicit policy'),
            syntax=scope or 'standard', ruleTypes=b.get('types',[]),
            device='unverified')
        if key=='apple-update':
            targets={'download-cn-selected','download-vendor-selected'}
            if not targets.issubset(detail['groups']):
                raise ValueError('Apple update aggregation changed; review order')
            contract['before']=sorted(set(contract['before']) | targets)
            manifest_services[key]['beforeBundles']=sorted(targets)
        if key=='translate' and 'policyIntent' in detail:
            intent=detail['policyIntent']
            # Selection hint is an explicit owner policy, not an implicit
            # universal route. Existing neutral rule provider remains intact.
            contract['policyIntent']=intent
            contract['before']=sorted(set(contract['before']) | set(intent['before']))
        if 'portalProof' in detail:
            contract['documentedEndpoints']=len(detail['portalProof']['endpoints'])
        if region:
            contract['defaultEnabled']=False
        item['selection']=contract
        detail['selection']=contract
    for key,item in catalog['ids'].items():
        for other in item['selection']['exclusiveWith']:
            if key not in catalog['ids'][other]['selection']['exclusiveWith']:
                raise ValueError('asymmetric exclusion: '+key)


def lookup(catalog, query, explicit=False):
    name=unicodedata.normalize('NFKC',query).casefold().strip()
    ids=([query] if query in catalog['ids'] else []) if explicit else catalog['aliases'].get(name,[])
    return dict(ambiguous=len(ids)>1, candidates=[
        dict(id=k,detail=catalog['ids'][k]['detail'],**catalog['ids'][k]['selection']) for k in ids])


def validate_order(catalog, keys, client):
    seen=set()
    stage=0
    for key in keys:
        spec=catalog['ids'][key]['selection']
        if client not in spec['supported']:
            raise ValueError('unsupported client: '+key)
        if key in seen or seen.intersection(spec['exclusiveWith']):
            raise ValueError('duplicate or mutually exclusive: '+key)
        if spec['stage']<stage or seen.intersection(spec['before']):
            raise ValueError('specialist must precede broader match: '+key)
        seen.add(key)
        stage=spec['stage']


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('query')
    p.add_argument('--id',action='store_true')
    p.add_argument('--order',nargs='+')
    p.add_argument('--client',default='Surge')
    args=p.parse_args()
    catalog=json.loads(Path('dist/ai/catalog.json').read_bytes())
    if args.order:
        validate_order(catalog,args.order,args.client)
    print(json.dumps(lookup(catalog,args.query,args.id),ensure_ascii=False,indent=2))
