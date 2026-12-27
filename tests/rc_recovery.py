"""Synthetic restoration boundary regressions; full real tree drill is in Verify."""
import copy,hashlib,json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,'.')
from build import recovery_plan as r
def meta(b,**x):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),**x)
A='Loon/combined/a.list';B='Loon/combined/b.list';C='Loon/combined/alias.list'
def build(root,version,rows,services,source):
    m=dict(schema=3,version=version,source=source,services={x:{} for x in services},files={},shortPaths={},retiredPaths={})
    for p,(b,attrs) in rows.items():
        f=root/p;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b);m['files'][p]=meta(b,**attrs)
    (root/'manifest.json').write_text(json.dumps(m))
    return m
def fixture(tmp):
    old=Path(tmp)/'old';new=Path(tmp)/'new'
    a=dict(id='a',format='combined',client='Loon',count=1);b=dict(id='b',format='combined',client='Loon',count=1)
    old_m=build(old,'4.2.0',{A:(b'DOMAIN,old.example\n',a)},['a'],'a'*40)
    new_m=build(new,'5.0.0',{A:(b'DOMAIN,new.example\n',a),B:(b'DOMAIN,b.example\n',b),C:(b'DOMAIN,new.example\n',{'aliasOf':A})},['a','b'],'b'*40)
    return old,new,old_m,new_m

class Recovery(unittest.TestCase):
    def test_actual_restore_alias_new_link_and_damage(self):
        with tempfile.TemporaryDirectory() as tmp:
            old,new,a,b=fixture(tmp)
            _,ah=r.inspect(old);_,bh=r.inspect(new)
            p=r.plan(a,b,ah,bh)
            self.assertEqual(p['summary']['retainedNew'],2)
            self.assertEqual(p['entries'][C]['payload']['sha256'],p['entries'][A]['payload']['sha256'])
            self.assertEqual(r.materialize_drill(old,new,p)['actualRestoredRulePaths'],3)
            f=Path(tmp)/'forward'
            build(f,'5.0.1',{A:((old/A).read_bytes(),dict(id='a',client='Loon',format='combined',count=1)),
                B:((new/B).read_bytes(),dict(id='b',client='Loon',format='combined',count=1)),
                C:((old/A).read_bytes(),dict(aliasOf=A))},['a','b'],'c'*40)
            self.assertEqual(r.verify_forward(f,p),3)
            with self.assertRaisesRegex(ValueError,'increase version'):r.verify_forward(new,p)
    def test_reject_unapproved_loss_and_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            old,new,a,b=fixture(tmp)
            bad=copy.deepcopy(b);del bad['files'][A]
            with self.assertRaises(ValueError):r.plan(a,bad,'a'*64,'b'*64)
            bad=copy.deepcopy(b);bad['files'][A]['id']='b'
            with self.assertRaises(ValueError):r.plan(a,bad,'a'*64,'b'*64)
            (new/A).write_bytes(b'wrong')
            with self.assertRaisesRegex(ValueError,'content mismatch'):r.inspect(new)
if __name__=='__main__':unittest.main()
