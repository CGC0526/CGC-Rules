"""Offline regression, including retained old observations."""
import copy
import datetime as dt
import sys
import unittest

sys.path.insert(0, 'build')
import alerts as a
import dispositions as d


class Operations(unittest.TestCase):
    def setUp(self):
        self.start = dt.datetime(2026, 12, 20, tzinfo=dt.timezone.utc)
        self.url = 'https://example.org/old'
        self.key = a.digest(['reference/'+self.url, 'reference'])
        self.doc = dict(source='a'*40, complete=True,
                        baseline=dict(priorStable='b'*40, priorSource='c'*40, candidateSource='a'*40),
                        checks=[dict(source=k, status=0, signals=[], confirmed=[], evidence=[],
                                     invalidSignals=False) for k in a.FAMILIES],
                        releaseDecisions={k:dict(state='pass') for k in a.FAMILIES},
                        releaseGatePassed=True,
                        referenceHealth=dict(complete=True, references=[dict(url=self.url,
                            status='blocked-or-limited', code=429, sources=['svc'])],
                            official=[dict(item='official/test', status='anchors-present', missing=[])]))
        self.raw = self.run_day(0)
        self.event = dict(id=self.key, firstSeen=self.at(0), at=self.at(0), review=self.at(10),
                          binding=d.binding(self.raw['issues'][self.key]), evidence='c'*64,
                          owner='DOT', reason='verified restriction', exit='check official evidence',
                          trace='audit/1', progress=True, state='benign')

    def at(self, days):
        return (self.start + days*a.DAY).isoformat()

    def run_day(self, n, old=None):
        return a.reconcile(self.doc, old, self.at(n),
                           dict(repo=a.REPO, workflow=a.WORKFLOW, preview=False),
                           dict(state='test'), expect_references=True)

    def test_age_change_expiry(self):
        raw = self.run_day(8, self.run_day(2, self.raw))
        before = copy.deepcopy(raw)
        self.assertEqual(raw['issues'][self.key]['priority'], 2)
        self.assertTrue(raw['notices'])
        def view(day):
            return d.evaluate(raw, [self.event], self.start+day*a.DAY)['rows'][self.key]
        self.assertFalse(view(8)['escalate'])
        self.assertEqual(before, raw)
        self.assertEqual(view(10)['status'], 'expired')
        ref = self.doc['referenceHealth']['references'][0]
        ref.update(code=410, status='missing-review')
        raw = self.run_day(9, raw)
        self.assertTrue(view(9)['escalate'])
        ref.update(code=429, status='blocked-or-limited')
        raw = self.run_day(9.5, raw)
        self.assertEqual(view(9.5)['status'], 'changed')

    def test_history_deadline_integrity(self):
        raw = self.raw
        raw['issues'][self.key].pop('signalSince')
        self.assertEqual(d.evaluate(raw, [], self.start+a.DAY)['overdue'], 0)
        now = self.start+2*a.DAY
        self.assertEqual(d.evaluate(raw, [], now)['overdue'], 1)
        event = dict(self.event, at=self.at(2), binding=d.binding(raw['issues'][self.key]))
        self.assertEqual(d.evaluate(raw, [event], now)['lateDecisions'], 1)
        for bad in [dict(event, evidence='bad'), dict(event, review=self.at(1))]:
            with self.assertRaises(ValueError):
                d.evaluate(raw, [bad], now)
        raw['issues'][self.key]['signals'][0]['reason'] = 'tampered'
        with self.assertRaises(ValueError):
            d.evaluate(raw, [], now)

    def test_replacement_reopen_and_stall(self):
        e = dict(self.event, state='replaced', successor='https://example.org/new',
                 successorEvidence='d'*64)
        now = self.start+2*a.DAY
        self.assertEqual(d.evaluate(self.raw, [e], now)['counts'], {'replaced':1})
        self.assertEqual(self.raw['issues'][self.key]['state'], 'open')
        events = [dict(e, state='external', progress=False, at=self.at(n)) for n in (0,1)]
        self.assertTrue(d.evaluate(self.raw, events, now)['rows'][self.key]['escalate'])
        ref = self.doc['referenceHealth']['references'][0]
        ref.update(status='reachable', code=200)
        closed = self.run_day(1, self.raw)
        self.assertEqual(d.evaluate(closed, [e], now)['resolvedRetained'], 1)
        ref.update(status='blocked-or-limited', code=429)
        reopened = self.run_day(2, closed)
        self.assertEqual(d.evaluate(reopened, [e], now)['pending'], 1)
        reopened['origin']['preview'] = True
        with self.assertRaises(ValueError):
            d.evaluate(reopened, [], now)

    def test_unknown_redirect_and_data_not_quiet(self):
        ref = self.doc['referenceHealth']['references'][0]
        ref.update(status='redirect-review', code=301)
        row = self.run_day(1)['issues'][self.key]
        self.assertFalse(d.reviewable(row))
        ref['targetHash'] = 'e'*64
        row = self.run_day(1)['issues'][self.key]
        self.assertTrue(d.reviewable(row))
        for scope in ('data','authority','identity','checker','gate','stale'):
            self.assertFalse(d.reviewable(dict(row, scope=scope)))


if __name__ == '__main__':
    unittest.main()
