"""Offline release invariant and monitoring regressions."""
import copy,json,sys,unittest,tempfile,os
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,'build')
import promotion,verify,upstream,metrics

class Architecture(unittest.TestCase):
    def test_retirement_scope(self):
        before=dict(files={'a':{},'b':{}},services={'x':{},'y':{}},source='old')
        now=copy.deepcopy(before)
        digest=promotion.retirement_digest
        self.assertFalse(digest(before,now))
        del now['files']['a']
        first=digest(before,now)
        self.assertEqual(len(first),64)
        del now['services']['x']
        second=digest(before,now)
        self.assertNotEqual(first,second)
        now['source']='different'
        self.assertNotEqual(second,digest(before,now))

    def test_observe_does_not_approve(self):
        def result(name,args):
            return dict(source=name,status=int(name=='bulk'),fingerprint='deadbeef',evidence=[])
        start=os.getcwd()
        with tempfile.TemporaryDirectory() as tmp,patch.object(upstream,'inspect',side_effect=result),patch.dict(os.environ,{'GITHUB_STEP_SUMMARY':''}):
            try:
                os.chdir(tmp)
                for args,status in [(['--observe'],0),([],1)]:
                    with patch.object(sys,'argv',['upstream',*args]):
                        self.assertEqual(upstream.main(),status)
                    report=json.loads(Path('.audit/upstream/checks.json').read_bytes())
                    self.assertTrue(report['complete'])
                    self.assertEqual(len(report['checks']),7)
            finally:
                os.chdir(start)

    def test_retry_after(self):
        with patch.object(verify,'_resume',0),patch.object(verify,'_interval',1/32):
            now=verify.time.monotonic()
            verify.cooldown('45',0)
            self.assertGreaterEqual(verify._resume,now+45)
            self.assertGreater(verify._interval,1/32)
            verify.cooldown('invalid',1)
            self.assertGreaterEqual(verify._resume,now+45)

    def test_metrics(self):
        row=dict(client='Stash',format='domain',bytes=10)
        self.assertEqual(metrics.sizes(dict(files=dict(a=row,b=row,c={}))),
                         {'Stash/domain':dict(files=2,bytes=20)})

    def test_review_groups(self):
        queue=[dict(source=k,status=1,evidence=signals,fingerprint='test') for k,signals in
               [('bulk',['HaGeZi Light']),('compat',['hagezi','compat-loon-ai-non-cn','unknown']),
                ('geox',['compat-loon-ai-non-cn'])]]
        groups=upstream.review_groups(queue)
        self.assertEqual(set(groups),{'hagezi','loon-ai-geosite','compat'})
        self.assertEqual(sum(map(len,groups.values())),5)

    def test_partial_readback(self):
        checked=[]
        def flaky(p):
            checked.append(p)
            if p=='b' and checked.count('b')==1:
                raise RuntimeError('timeout') from TimeoutError()
        with patch.object(verify.time,'sleep'):
            verify.read_all(['a','b','c'],flaky,1)
        self.assertEqual(checked,['a','b','c','b'])
        def bad(p):
            raise RuntimeError('bad bytes') from ValueError('digest differs')
        with self.assertRaisesRegex(RuntimeError,'bad bytes'):
            verify.read_all(['a'],bad,1)
        def unavailable(p):
            raise RuntimeError(p) from TimeoutError()
        with patch.object(verify.time,'sleep'),self.assertRaisesRegex(RuntimeError,'unverified public paths'):
            verify.read_all(['b'],unavailable,1)

    def test_mrs_boundaries(self):
        from mrs import normalized
        self.assertNotEqual(normalized('domain',['+.example.org']),normalized('domain',['example.org']))
        ips=['192.0.2.0/25','192.0.2.128/25','2001:db8::/48']
        self.assertEqual(normalized('ipcidr',ips),normalized('ipcidr',['192.0.2.0/24',ips[-1]]))
        self.assertNotEqual(normalized('ipcidr',ips),normalized('ipcidr',ips[:2]))

    def test_schedule_boundaries(self):
        self.assertNotIn('weekday()',Path('build/monitor.py').read_text())
        workflows=Path('.github/workflows')
        verify_job=(workflows/'check.yml').read_text()
        self.assertNotIn('schedule:',verify_job)
        self.assertIn('bash tests/core.sh',verify_job)
        self.assertIn('build/health.py --full',(workflows/'audit.yml').read_text())
        self.assertIn('build/upstream.py --observe',(workflows/'upstream.yml').read_text())

if __name__=='__main__':
    unittest.main()
