"""Alert lifecycle, safe artifact restore and isolated candidate boundaries."""
import copy,datetime,hashlib,io,json,os,subprocess,sys,tempfile,unittest,zipfile
from pathlib import Path
from contextlib import redirect_stdout
from unittest.mock import patch
sys.path.insert(0,'build')
import alerts as a,prepare_review as c,review_diff as d,upstream

DAY='2026-12-21T20:17:00+00:00'
ORIGIN=dict(repo=a.REPO,workflow=a.WORKFLOW,run=1,attempt=1,sha='a'*40,preview=False)
def sig(item='x',code='change',kind='drift',**details):
    return dict(item=item,code=code,kind=kind,reason='observed',details=details)
def report(events=None,confirmed=None,block=(),bad=(),partial=False):
    events=events or {};confirmed=confirmed or {}
    rows=[]
    for k in sorted(a.FAMILIES):
        ss=events.get(k,[])
        rows.append(dict(source=k,status=124 if k in bad else int(bool(ss)),signals=ss,
                         confirmed=confirmed.get(k,[]),evidence=[],invalidSignals=False))
    decisions={k:dict(state='block' if k in block or k in bad else 'retain' if events.get(k) else 'pass') for k in a.FAMILIES}
    return dict(source='a'*40,baseline=dict(priorStable='b'*40,priorSource='c'*40,candidateSource='a'*40),
                complete=not partial,checks=rows,releaseDecisions=decisions,releaseGatePassed=not (block or bad))
def recon(r,old=None,day=DAY,expect_references=False):
    return a.reconcile(r,old,day,ORIGIN,dict(state='test'),expect_references=expect_references)
def active(state):
    return [r for r in state['issues'].values() if r['state']=='open']
def next_day(n):
    return (a.timestamp(DAY)+datetime.timedelta(days=n)).isoformat()

class Lifecycle(unittest.TestCase):
    def test_group_by_explicit_ancestry_and_priorities(self):
        doc=report({'bulk':[sig('hagezi','protected',protected=1,protectedDigest='a'*64)],
                    'compat':[sig('equivalent-ads-hagezi-light-hagezi','scope-change'),sig('compat-loon-ai-non-cn','scope-change')],
                    'geox':[sig('compat-loon-ai-non-cn','scope-change')],
                    'network':[sig('cn-bgp-ip','scope-change')],'v2fly':[sig('sources/data/test')],
                    'native':[sig('sukka','stale')]})
        start=recon(doc)
        self.assertEqual(len(active(start)),5)
        self.assertEqual(sorted(r['priority'] for r in active(start)),[1,2,2,2,2])
        self.assertEqual(len(start['notices']),5)
        repeat=recon(doc,start,next_day(1))
        self.assertFalse(repeat['notices'])
        self.assertEqual(set(start['issues']),set(repeat['issues']))
        self.assertTrue(all(r['firstSeen']==DAY for r in active(repeat)))
        self.assertTrue(all(r['transition']=='unchanged' for r in active(repeat)))

    def test_moving_content_dedup_and_protected_scope(self):
        first=recon(report({'bulk':[sig('hagezi','protected',after='a'*64,protectedDigest='c'*64)]}))
        later=recon(report({'bulk':[sig('hagezi','protected',after='b'*64,protectedDigest='c'*64)]}),first,next_day(1))
        self.assertFalse(later['notices'])
        self.assertEqual(active(later)[0]['transition'],'updated')
        changed=recon(report({'bulk':[sig('hagezi','protected',after='d'*64,protectedDigest='e'*64)]}),later,next_day(2))
        self.assertEqual(changed['notices'][0][1],'protected-scope-changed')

    def test_escalate_elapsed_days_not_same_day_runs(self):
        doc=report({'v2fly':[sig()]})
        st=recon(doc)
        for _ in range(8):st=recon(doc,st,DAY)
        self.assertEqual(active(st)[0]['priority'],1)
        for n in (1,4,7):st=recon(doc,st,next_day(n))
        self.assertEqual(active(st)[0]['priority'],2)
        self.assertEqual(st['notices'][0][1],'escalated')
        self.assertFalse(recon(doc,st,next_day(8))['notices'])

    def test_no_false_recovery_on_missing_or_partial_evidence(self):
        st=recon(report({'bulk':[sig('hagezi','protected')],'compat':[sig('equivalent-ads-hagezi-light-hagezi','scope-change')]}))
        oldkey=next(iter(st['issues']))
        for r in [report(partial=True),report(bad=('bulk',)),report(),report(confirmed={'bulk':[['hagezi','data']]})]:
            updated=recon(r,st,next_day(1))
            self.assertEqual(updated['issues'][oldkey]['state'],'open')
        resolved=recon(report({'compat':[sig('other')]},confirmed={'bulk':[['hagezi','data']],
                             'compat':[['equivalent-ads-hagezi-light-hagezi','data']]}),st,next_day(1))
        self.assertEqual(resolved['issues'][oldkey]['state'],'resolved')
        reopened=recon(report({'bulk':[sig('hagezi','protected')]}),resolved,next_day(2))
        self.assertEqual(reopened['issues'][oldkey]['reopenCount'],1)
        self.assertTrue(any(e=='reopened' for _,e,_ in reopened['notices']))

    def test_critical_cannot_downgrade_on_unavailability(self):
        old=recon(report({'bulk':[sig('hagezi/license','authority','critical')]}))
        new=recon(report({'bulk':[sig('hagezi/license','availability','temporary')]}),old,next_day(1))
        self.assertEqual(active(new)[0]['priority'],3)
        self.assertEqual(len(active(new)),1)
        recovered=recon(report(confirmed={'bulk':[['hagezi/license','authority']]}),new,next_day(2))
        self.assertFalse(active(recovered))

    def test_gate_and_checker_failures_and_info(self):
        st=recon(report({'v2fly':[sig('file','byte-change')]},block=('network',),bad=('regional',)))
        self.assertEqual(sorted(r['priority'] for r in active(st)),[0,3,3])
        self.assertEqual(len(st['notices']),2)
        self.assertTrue(any(r['scope']=='gate' for r in active(st)))

    def test_sharded_reference_recovery_requires_recheck(self):
        r=report();r['referenceHealth']=dict(complete=True,references=[dict(url='https://example.org/',status='missing-review',code=404,sources=['service'])],official=[dict(item='official/test',status='anchors-present',missing=[])])
        st=recon(r);key=next(iter(st['issues']))
        self.assertEqual(active(st)[0]['priority'],1)
        self.assertEqual(recon(report(),st,next_day(7))['issues'][key]['state'],'open')
        r['referenceHealth']['references'][0]['status']='reachable'
        self.assertEqual(recon(r,st,next_day(7))['issues'][key]['state'],'resolved')

    def test_daily_reference_failure_is_not_success_or_recovery(self):
        incomplete=report()
        previous=recon(incomplete,expect_references=True)
        self.assertFalse(previous['complete'])
        issue=next(iter(previous['issues']))
        self.assertEqual(previous['issues'][issue]['priority'],3)
        self.assertEqual(previous['issues'][issue]['topic'],'reference/observation')
        for invalid in ({},dict(complete=True),dict(complete=True,references=[{}],official=[])):
            r=report();r['referenceHealth']=invalid
            current=recon(r,previous,next_day(1),expect_references=True)
            self.assertFalse(current['complete'])
            self.assertEqual(current['issues'][issue]['state'],'open')
            self.assertFalse(current['notices'])
        good=report()
        good['referenceHealth']=dict(complete=True,references=[dict(url='https://example.org/',status='reachable',sources=['service'])],official=[dict(item='official/test',status='anchors-present',missing=[])])
        recovered=recon(good,previous,next_day(2),expect_references=True)
        self.assertTrue(recovered['complete'])
        self.assertEqual(recovered['issues'][issue]['state'],'resolved')
        self.assertFalse(recon(report())['issues']) # PR preview is intentionally not the daily reference scan

    def test_cli_preserves_failure_ledger_and_rejects_stale_references(self):
        env=dict(GITHUB_REPOSITORY=a.REPO,GITHUB_REF='refs/heads/main',GITHUB_SHA='a'*40,
                 GITHUB_RUN_ID='1',GITHUB_RUN_ATTEMPT='1',GITHUB_STEP_SUMMARY='')
        with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,env),patch.object(a,'load_history',return_value=(None,dict(state='bootstrap'))):
            root=Path(tmp);current=root/'checks.json';refs=root/'reference.json';out=root/'ledger.json'
            current.write_text(json.dumps(report()))
            good=dict(source='a'*40,complete=True,references=[],official=[dict(item='official/test',status='anchors-present',missing=[])])
            args=['alerts','--report',str(current),'--references',str(refs),'--output',str(out)]
            with patch.object(sys,'argv',args):
                for payload in ('malformed',json.dumps(dict(good,source='d'*40))):
                    refs.write_text(payload)
                    # Real P3 annotations remain mandatory in production;
                    # these synthetic malformed fixtures must not annotate CI.
                    with redirect_stdout(io.StringIO()) as captured:
                        self.assertEqual(a.main(),1)
                    self.assertIn('::error::',captured.getvalue())
                    self.assertIn('P3',captured.getvalue())
                    self.assertFalse(json.loads(out.read_text())['complete'])
                refs.write_text(json.dumps(good))
                with redirect_stdout(io.StringIO()) as captured:
                    self.assertEqual(a.main(),0)
                self.assertNotIn('::error::',captured.getvalue())
                self.assertTrue(json.loads(out.read_text())['complete'])

    def test_complete_report_must_bind_to_source_and_stable(self):
        self.assertTrue(a.complete(report()))
        for bad in (dict(source='d'*40),dict(baseline={}),dict(baseline=dict(priorStable='invalid',priorSource='c'*40,candidateSource='a'*40))):
            self.assertFalse(a.complete(dict(report(),**bad)))
        previous=recon(report({'v2fly':[sig()]}))
        wrong=dict(report(confirmed={'v2fly':[['x','data']]}),source='d'*40)
        self.assertEqual(next(r for r in active(recon(wrong,previous,next_day(1))) if r['topic']=='v2fly/x')['state'],'open')

class ReferenceDigest(unittest.TestCase):
    def ref_report(self, events=None):
        doc=report(events or {})
        doc['referenceHealth']=dict(complete=True,references=[
            dict(url=f'https://example.org/{status}',status=reason,code=status,sources=['service'])
            for status,reason in [(301,'redirect-review'),(302,'redirect-review'),(403,'blocked-or-limited'),
                                  (429,'blocked-or-limited'),(401,'blocked-or-limited'),(404,'missing-review'),
                                  (503,'temporary-error'),(0,'invalid-reference')]],
            official=[dict(item='official/test',status='missing-anchors',missing=['anchor'])])
        return doc

    def capture(self,ledger,notify=True):
        with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{'GITHUB_STEP_SUMMARY':str(Path(tmp)/'summary')}):
            text=io.StringIO()
            with redirect_stdout(text):a.summary(ledger,notify=notify)
            return text.getvalue(),(Path(tmp)/'summary').read_text()

    def test_only_reference_delivery_changes_and_raw_stays_exact(self):
        doc=self.ref_report({'v2fly':[sig('data')],'bulk':[sig('block','protected')],'native':[sig('stale','stale')]})
        ledger=recon(doc)
        pristine=json.dumps(ledger,sort_keys=True)
        out,summary=self.capture(ledger)
        self.assertEqual(pristine,json.dumps(ledger,sort_keys=True))
        self.assertEqual(len(ledger['notices']),12)
        self.assertIn('"notices": 12',out.splitlines()[0])
        self.assertIn('New / escalation / recovery notifications: 12',summary)
        self.assertEqual(out.count('Reference maintenance digest:'),1)
        self.assertIn('5 routine P1 reference redirect/access observation(s)',out)
        self.assertIn('evidence review pending, not evidence of a rule fault',out)
        self.assertIn('::notice::3 source alert(s) new P1; see ledger',out)
        self.assertIn('::warning::4 source alert(s) new P2; see ledger',out)
        self.assertTrue(doc['releaseGatePassed'])
        self.assertTrue(ledger['complete'])

    def test_escalated_reopened_and_recovery_stay_visible(self):
        doc=self.ref_report();first=recon(doc)
        later=first
        for n in (1,4,7):later=recon(doc,later,next_day(n))
        out,_=self.capture(later)
        self.assertNotIn('Reference maintenance digest:',out)
        self.assertIn('::warning::',out)
        for ref in doc['referenceHealth']['references']:ref['status']='reachable'
        recovered=recon(doc,later,next_day(8))
        out,_=self.capture(recovered)
        self.assertIn('resolved P2',out)
        doc=self.ref_report()
        reopened=recon(doc,recovered,next_day(9))
        out,_=self.capture(reopened)
        self.assertIn('reopened P1',out)
        self.assertNotIn('Reference maintenance digest:',out)

    def test_check_failure_and_preview_still_visible(self):
        broken=report(block=('regional',),bad=('bulk',))
        broken['referenceHealth']=self.ref_report()['referenceHealth']
        ledger=recon(broken)
        ledger['history']=dict(state='history-expired')
        out,_=self.capture(ledger)
        self.assertIn('::error::2 source alert(s) new P3; see ledger',out)
        self.assertIn('::warning::Previous alert ledger expired;',out)
        self.assertFalse(broken['releaseGatePassed'])
        preview,_=self.capture(ledger,notify=False)
        self.assertNotIn('::',preview)
        self.assertNotIn('Reference maintenance digest:',preview)

    def test_scope_restrictions(self):
        ledger=recon(self.ref_report())
        row=next(r for r in ledger['issues'].values() if r['signals'][0]['reason']=='redirect-review')
        self.assertTrue(a.routine_reference_notice(row,'new',1))
        for mutation in (dict(scope='stale'),dict(priority=2),dict(basePriority=2),dict(riskCodes=['protected']),
                         dict(state='resolved'),dict(members=[['reference','http://example.org/','reference']]),
                         dict(members=[['reference','https://user@example.org/','reference']]),
                         dict(members=[['reference','https://:example@example.org/','reference']]),
                         dict(members=[['reference','https://example.org/','reference'],['reference','https://example.net/','reference']])):
            self.assertFalse(a.routine_reference_notice(dict(row,**mutation),'new',1))
        self.assertFalse(a.routine_reference_notice(row,'reopened',1))
        self.assertFalse(a.routine_reference_notice(row,'resolved',1))
        self.assertFalse(a.routine_reference_notice(row,'new',2))
        self.assertFalse(a.routine_reference_notice(row,'overdue',1))
        self.assertFalse(a.routine_reference_notice(row,'escalated',1))
        self.assertFalse(a.routine_reference_notice(dict(row,members=[['reference']]),'new',1))
        for invalid in ({'httpStatus':302,'owners':0},{'httpStatus':302,'owners':None},{'httpStatus':'302','owners':1},None):
            signal=dict(row['signals'][0],details=invalid)
            self.assertFalse(a.routine_reference_notice(dict(row,signals=[signal]),'new',1))

class Artifacts(unittest.TestCase):
    def blob(self,doc,name='ledger.json'):
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w') as z:z.writestr(name,json.dumps(doc))
        return buf.getvalue()

    def test_trusted_history_and_no_pr_state(self):
        old=recon(report())
        runs={'workflow_runs':[dict(id=4,run_attempt=1,head_branch='main',event='pull_request',path=a.WORKFLOW,head_repository={'full_name':a.REPO}),
                               dict(id=1,run_attempt=1,head_sha='a'*40,head_branch='main',event='schedule',path=a.WORKFLOW,head_repository={'full_name':a.REPO})]}
        artifact=dict(id=8,name='alert-ledger-1-1',expired=False,size_in_bytes=500,workflow_run={'id':1})
        with patch.object(a,'obj',side_effect=[runs,{'artifacts':[artifact]}]),patch.object(a,'gh',return_value=self.blob(old)):
            state,history=a.load_history(2)
        self.assertEqual(state,old)
        self.assertEqual(history['state'],'restored')
        self.assertEqual(history['run'],1)
        run=runs['workflow_runs'][1]
        for buf in (self.blob(old,'../ledger.json'),self.blob(dict(old,origin=dict(ORIGIN,preview=True)))):
            with self.assertRaises(ValueError):a.unpack_state(buf,artifact,run)
        with patch.object(a,'obj',side_effect=OSError('transport')):
            with self.assertRaises(OSError):a.load_history(2)

    def test_proof_parser_keeps_complete_list(self):
        from source_signals import OK_PREFIX,PREFIX
        points=[[f'long-source-{i}','data'] for i in range(1200)]
        result=subprocess.CompletedProcess([],1,PREFIX+json.dumps(sig())+'\n'+OK_PREFIX+json.dumps(points),'')
        with patch.object(upstream.subprocess,'run',return_value=result):
            row=upstream.inspect('v2fly',[])
        self.assertEqual(len(row['confirmed']),1200)
        self.assertFalse(row['invalidSignals'])
        self.assertTrue(a.healthy(row))

    def test_same_run_retry_restores_prior_attempt(self):
        old=recon(report({'v2fly':[sig()]}))
        run=dict(id=1,run_attempt=2,head_sha='a'*40,head_branch='main',event='schedule',path=a.WORKFLOW,
                 head_repository={'full_name':a.REPO})
        art=dict(id=8,name='alert-ledger-1-1',expired=False,size_in_bytes=500,workflow_run={'id':1})
        with patch.object(a,'obj',side_effect=[run,{'artifacts':[art]},{'workflow_runs':[]}]),patch.object(a,'gh',return_value=self.blob(old)):
            restored,history=a.load_history(1,2)
        self.assertEqual(restored,old)
        self.assertEqual(history['attempt'],1)
        self.assertFalse(recon(report({'v2fly':[sig()]}),restored,DAY)['notices'])

    def test_failed_rerun_preserves_prior_attempt_and_newer_observation(self):
        def run(i,attempt,day):
            return dict(id=i,run_attempt=attempt,head_sha='a'*40,head_branch='main',event='schedule',path=a.WORKFLOW,
                        head_repository={'full_name':a.REPO},updated_at=next_day(day))
        old=recon(report({'v2fly':[sig()]}))
        latest=recon(report({'bulk':[sig('hagezi')]}),old,next_day(1))
        one,two=run(1,2,3),run(2,1,2)
        def reader(row,attempt):
            if row['id']==1 and attempt==1:return old,dict(state='restored',run=1,attempt=1)
            if row['id']==2 and attempt==1:return latest,dict(state='restored',run=2,attempt=1)
            return None,None
        with patch.object(a,'obj',return_value={'workflow_runs':[one]}),patch.object(a,'read_attempt',side_effect=reader):
            state,history=a.load_history(3)
            self.assertEqual((state,history['attempt']),(old,1))
        with patch.object(a,'obj',return_value={'workflow_runs':[one,two]}),patch.object(a,'read_attempt',side_effect=reader):
            state,history=a.load_history(3)
            self.assertEqual((state,history['run']),(latest,2))

    def test_large_replacement_and_range_expansion(self):
        sys.path.insert(0,'.')
        from build.compat_watch import change_risk
        from build.network_watch import expands_substantially
        row=dict(reusePath=None,types={'DOMAIN':100})
        result=dict(state='selector-changed',types={'DOMAIN':100})
        old={f'old{i}.example' for i in range(100)}
        new={f'new{i}.example' for i in range(100)}
        self.assertEqual(change_risk(row,result,old,new),('large-change',dict(added=100,removed=100)))
        self.assertEqual(change_risk(row,result,old,old)[0],'scope-change')
        self.assertEqual(change_risk(row,dict(result,state='byte-only'),old,old)[0],'byte-change')
        self.assertTrue(expands_substantially(['8.8.8.0/24'],['9.0.0.0/8']))
        self.assertFalse(expands_substantially(['8.0.0.0/8'],['9.9.9.0/24']))
        self.assertTrue(expands_substantially(['8.8.8.0/24'],['2001:4860::/32']))

    def test_review_report_bounds_and_sample_filter(self):
        with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{'CGC_REVIEW_DIFF_DIR':tmp}):
            old={'a.example'}
            new={f'x{i}.example' for i in range(350)}|{'https://bad.invalid/private'}
            d.evidence('bulk','test','a','b',old,new)
            payload=json.loads(next(Path(tmp).glob('bulk/*.json')).read_text())
            self.assertEqual(payload['added']['count'],351)
            self.assertEqual(len(payload['added']['examples']),256)
            self.assertFalse(payload['added']['complete'])
            self.assertNotIn('https://bad.invalid/private',payload['added']['examples'])

class Candidate(unittest.TestCase):
    def test_captured_input_binding_and_no_implicit_adoption(self):
        base=Path.cwd()
        with tempfile.TemporaryDirectory() as tmp:
            try:
                os.chdir(tmp);p=Path('sources/data/test');p.parent.mkdir(parents=True);p.write_bytes(b'one\n')
                old=c.sha(p.read_bytes());new=b'one\ntwo\n';newhash=c.sha(new)
                lock=dict(hashes={str(p):old})
                folder=Path('capture');folder.mkdir();(folder/c.sha(str(p).encode())).write_bytes(new)
                ev=sig(str(p),'change',before=old,after=newhash,revision='a'*40)
                r=report({'v2fly':[ev]})
                with patch.object(c.subprocess,'check_output',return_value='a'*40+'\n'):
                    material,reason=c.inputs(r,lock,folder)
                    self.assertEqual((reason,material),('eligible',('a'*40,{str(p):new})))
                    self.assertEqual(c.inputs(report({'v2fly':[dict(ev,code='large-change')]}),lock,folder)[0],None)
                    self.assertEqual(c.inputs(report({'v2fly':[ev]},block=('v2fly',)),lock,folder)[0],None)
                    (folder/c.sha(str(p).encode())).write_bytes(b'other')
                    with self.assertRaisesRegex(ValueError,'digest'):c.inputs(r,lock,folder)
                with patch.object(c.subprocess,'check_output',return_value='d'*40+'\n'):
                    self.assertEqual(c.inputs(r,lock,folder),(None,'source review does not match current checkout'))
                self.assertEqual(p.read_bytes(),b'one\n')
            finally:os.chdir(base)

    def test_patch_temp_index(self):
        base=Path.cwd()
        with tempfile.TemporaryDirectory() as tmp:
            try:
                os.chdir(tmp);subprocess.run(['git','init','-q'],check=True)
                subprocess.run(['git','config','user.name','Test'],check=True);subprocess.run(['git','config','user.email','test@example.org'],check=True)
                Path('sources').mkdir();Path('sources/file').write_text('old\n')
                subprocess.run(['git','add','.'],check=True);subprocess.run(['git','commit','-qm','base'],check=True)
                t=Path('.audit/stage/sources');t.mkdir(parents=True);(t/'file').write_text('new\n')
                path=Path('.audit/patch');result=c.export_patch(t.parent,['sources/file'],path)
                self.assertEqual(result,c.sha(path.read_bytes()))
                self.assertEqual(Path('sources/file').read_text(),'old\n')
                self.assertFalse(subprocess.check_output(['git','diff','--cached']))
            finally:os.chdir(base)

class Intake(unittest.TestCase):
    def test_effective_predicates(self):
        from collections import Counter
        row=('one','DOMAIN','a.example.org',())
        new=Counter([row])
        risk=c.predicate_risk
        self.assertEqual(risk(new,new,set()),'no-selection-delta')
        self.assertEqual(risk(Counter(),new,set()),'exact-candidate')
        self.assertEqual(risk(Counter(),new,{'a.example.org'}),'isolate')
        old=Counter([('two','DOMAIN-SUFFIX','example.org',())])
        for before,after in [(old,old+new),(new,old),(Counter(),old),(new,Counter()),
                            (Counter(),Counter([('one','DOMAIN',str(i)+'.org',()) for i in range(6)]))]:
            self.assertEqual(risk(before,after,set()),'review')

    def test_shared_protection_and_scope(self):
        r=report({'bulk':[sig('hagezi','protected')],
                  'compat':[sig('equivalent-ads-hagezi-light-hagezi','scope-change'),sig('compat-loon-ai-non-cn')],
                  'geox':[sig('compat-loon-ai-non-cn','scope-change')],
                  'native':[sig('sukka','stale')]})
        groups=c.route(r,{},r['source'])['groups']
        self.assertEqual(len(groups),3)
        self.assertEqual(groups['hagezi-light']['action'],'isolate')
        self.assertEqual(groups['loon-ai-geosite']['action'],'review')
        self.assertEqual(groups['native/sukka']['action'],'retry')
        self.assertEqual(c.route(r,{},'c'*40)['action'],'stop')

    def test_fresh_patch_required(self):
        review=dict(state='tested',risk='exact-candidate',patchSha256='d'*64)
        for blocked,reused,expected in [(False,False,'exact-candidate'),(True,False,'review'),(False,True,'review')]:
            r=report({'v2fly':[sig('x')]},block=['network'] if blocked else [])
            plan=c.route(r,dict(review,reused=reused),r['source'])
            self.assertEqual(plan['groups']['v2fly/x']['action'],expected)

from dispositions_tests import Operations

if __name__=='__main__':unittest.main()
