"""Continuity rejects every removal outside the two precisely reviewed registries."""
import copy,hashlib,json,sys,tempfile,unittest
from pathlib import Path
from urllib.error import HTTPError
from unittest.mock import patch
sys.path.insert(0,'.')
from build.retire import (verify_transition,verify_regional_coverage,verify_targets,unique_json,
                          validate_release_transition,REGIONAL_IDS,REGIONAL_PATHS,REGIONAL_PRIOR,load_regional)
from continuity import can_restore

from build.verify import absent
P='Loon/combined/example-domains.list'
N='Loon/short/combined/example.list'
C='Loon/combined/example-main.list'
H='d'*64
SOURCE={'client':'Loon','id':'x','format':'combined','sha256':H,'bytes':1}
ALIAS={'aliasOf':C,'sha256':H,'bytes':1}
REL={'replacement':N,'canonical':C,'sha256':H}
def samples():
    prior={'files':{P:ALIAS,N:ALIAS,C:SOURCE},'shortPaths':{C:N}}
    new={'files':{N:ALIAS,C:SOURCE},'shortPaths':{C:N},'retiredPaths':{P:REL},'retirementBaseline':'e'*64}
    return copy.deepcopy(prior),copy.deepcopy(new)
class Retire(unittest.TestCase):
    def test_only_declared(self):
        old,new=samples()
        self.assertEqual(verify_transition(old,new,'e'*64),{P})
        self.assertEqual(verify_transition(new,new,'f'*64),set())
        for mutate in (
            lambda n:n.pop('retiredPaths'),
            lambda n:n['files'].pop(C),
            lambda n:n['files'][N].update(sha256='f'*64),
            lambda n:n['retiredPaths'][P].update(replacement='Surge/domain/example.list'),
            lambda n:n['retiredPaths'][P].update(canonical=N),
            lambda n:n['shortPaths'].update({C:P}),
        ):
            _,bad=samples();mutate(bad)
            with self.assertRaises(ValueError):verify_transition(old,bad,'e'*64)
        with self.assertRaises(ValueError):verify_transition(old,new,'f'*64)
    def test_canonical_or_reinstatement_not_allowed(self):
        old,new=samples()
        old['files'][P]['client']='Loon'
        with self.assertRaises(ValueError):verify_transition(old,new,'e'*64)
        old,new=samples()
        bad=copy.deepcopy(new);bad['files'][P]=ALIAS
        with self.assertRaises(ValueError):verify_transition(new,bad,'f'*64)
    def test_exact_regional_retirement_and_future_continuity(self):
        registry=load_regional()
        if not registry:self.skipTest('regional registry not present')
        paths=registry['paths']
        old,new=samples()
        old['services']={}
        for old_id,new_id in REGIONAL_IDS.items():
            old['services'][old_id]={'bulk':{'scope':'regional-fallback','variant':'remainder'}}
            old['services'][new_id]={'bulk':{'scope':'regional-fallback','variant':'standalone'}}
        new['services']={k:copy.deepcopy(old['services'][k]) for k in REGIONAL_IDS.values()}
        # Alias records already in the released baseline coexist with regional retirements.
        old['files'].pop(P)
        old['retiredPaths']={P:copy.deepcopy(REL)}
        new['retiredPaths'].update(copy.deepcopy(paths))
        new['regionalRetirementBaseline']=REGIONAL_PRIOR
        for p,(old_id,new_id,dest,client,fmt) in REGIONAL_PATHS.items():
            old['files'][p]={'sha256':paths[p]['sha256']}
            old['files'][dest]={'sha256':H}
            if client:
                old['files'][p].update(id=old_id,client=client,format=fmt)
                old['files'][dest].update(id=new_id,client=client,format=fmt)
            new['files'][dest]=copy.deepcopy(old['files'][dest])
            new['files'][dest]['sha256']='a'*64 # semantic subset, not equal payload
        removed,ids=validate_release_transition(old,new,REGIONAL_PRIOR)
        self.assertEqual(removed,set(paths))
        self.assertEqual({k:r['replacement'] for k,r in ids.items()},REGIONAL_IDS)
        self.assertTrue(all(len(r['paths'])==11 for r in ids.values()))
        self.assertFalse(can_restore(old,new),'restoring pre-retirement tree revives retired links/IDs')
        self.assertTrue(can_restore(new,new))
        unrelated=copy.deepcopy(old)
        unrelated['services']['another-published-id']={}
        with self.assertRaisesRegex(ValueError,'lost or misdeclared published ID'):
            validate_release_transition(unrelated,new,REGIONAL_PRIOR)
        for mutate in (
            lambda n:n['files'].pop(C),
            lambda n:n['services'].pop('mainland-regional'),
            lambda n:n['services'].update({'mainland-fallback':{}}),
            lambda n:n['retiredPaths'].pop(P),
        ):
            possible=copy.deepcopy(new); mutate(possible)
            self.assertFalse(can_restore(possible,new))

        self.assertEqual(verify_transition(new,new,'f'*64),set())
        with self.assertRaises(ValueError):verify_transition(old,new,'f'*64)
        path='Loon/combined/mainland-fallback.list'
        dest=REGIONAL_PATHS[path][2]
        for mutation in (
            lambda n:n['retiredPaths'].pop(path),
            lambda n:n['retiredPaths'][path].update(replacement='Loon/combined/overseas-regional.list'),
            lambda n:n['retiredPaths'][path].update(sha256='f'*64),
            lambda n:n['files'][dest].update(client='Surge'),
            lambda n:n['services'].update({'mainland-fallback':{}}),
            lambda n:n['files'].pop(C),
            lambda n:n.pop('regionalRetirementBaseline'),
            lambda n:n['services']['mainland-regional']['bulk'].update(variant='remainder'),
        ):
            bad=copy.deepcopy(new);mutation(bad)
            with self.assertRaises(ValueError):verify_transition(old,bad,REGIONAL_PRIOR)
        bad=copy.deepcopy(new);bad['files'][path]=copy.deepcopy(old['files'][path])
        with self.assertRaises(ValueError):verify_transition(new,bad,'f'*64)
    def test_json_duplicates_and_target_graph_fail_closed(self):
        for text in ('{"files":{},"files":{}}','{"paths":{"rule":{"replacement":"a","replacement":"b"}}}'):
            with self.assertRaisesRegex(ValueError,'duplicate JSON member'):unique_json(text)
        for mapping in (
            {'A':{'replacement':'B'},'B':{'replacement':'A'}},
            {'A':{'replacement':'A'}},
            {P:REL,'second':{'replacement':N}},
            {'A':{'canonical':'B'}},
        ):
            with self.assertRaisesRegex(ValueError,'missing, chained, cyclic or repeated'):
                verify_targets({'paths':mapping},{N:ALIAS,C:SOURCE},{C:N})

    def test_matching_digest_alone_cannot_authorize_lost_coverage(self):
        reg=load_regional()
        if not reg:self.skipTest('regional registry not present')
        p='Loon/combined/mainland-fallback.list'
        row=reg['paths'][p]
        checked={'paths':{p:row,**{s:r for s,r in reg['paths'].items() if s.startswith('sources/') and s.endswith('.list')}}}
        d=row['replacement']
        fake=b'DOMAIN,example.invalid\n'
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp,d)
            dest.parent.mkdir(parents=True)
            dest.write_bytes(fake)
            files={d:{'sha256':hashlib.sha256(fake).hexdigest()}}
            with self.assertRaisesRegex(ValueError,'replacement loses a baseline match'):
                verify_regional_coverage(checked,files,Path(tmp))

    def test_only_404_counts(self):
        class Opener:
            def __init__(self,code):self.code=code
            def open(self,*a,**kw):raise HTTPError('',self.code,'test',None,None)
        with patch('build.verify.build_opener',return_value=Opener(404)):absent('https://example.com/old')
        with patch('build.verify.build_opener',return_value=Opener(403)), patch('build.verify.time.sleep'):
            with self.assertRaises(HTTPError):absent('https://example.com/old')
if __name__=='__main__':unittest.main()
