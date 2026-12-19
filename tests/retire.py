"""Continuity still rejects every removal outside the explicitly reviewed alias."""
import copy,hashlib,json,sys,unittest
from urllib.error import HTTPError
from unittest.mock import patch
sys.path.insert(0,'.')
from build.retire import verify_transition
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
    def test_only_404_counts(self):
        class Opener:
            def __init__(self,code):self.code=code
            def open(self,*a,**kw):raise HTTPError('',self.code,'test',None,None)
        with patch('build.verify.build_opener',return_value=Opener(404)):absent('https://example.com/old')
        with patch('build.verify.build_opener',return_value=Opener(403)), patch('build.verify.time.sleep'):
            with self.assertRaises(HTTPError):absent('https://example.com/old')
if __name__=='__main__':unittest.main()
