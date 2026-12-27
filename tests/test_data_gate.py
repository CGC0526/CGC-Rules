import unittest
from e18_native_isolation import readiness,route,post_ready_ok
from unittest.mock import patch,MagicMock
import io,queue
class GateTests(unittest.TestCase):
    def run_gate(self,seq):
        seen=[]
        def probe(side):
            seen.append(side)
            kind=seq[(len(seen)-1)%len(seq)]
            return {'pass':kind=='ok','transient':kind=='empty'}
        return readiness(probe,10,lambda:len(seen))
    def test_never_ready(self):
        self.assertFalse(self.run_gate(['empty'])['pass'])
    def test_one_side(self):
        for seq in (['ok','empty'],['empty','ok']):
            self.assertFalse(self.run_gate(seq)['pass'])
    def test_two_pairs(self):
        r=self.run_gate(['empty','ok','ok','ok','ok','ok'])
        self.assertTrue(r['pass']);self.assertEqual(len(r['probes']),6)
        self.assertFalse(r['probes'][0]['pass'])
    def test_hard_failure(self):
        for k in ('wrong','timeout'):
            self.assertFalse(self.run_gate(['ok','ok',k,'ok'])['pass'])
    def test_protocol(self):
        for payload in [b'',b'MARK-MISS a.cn:443 CGC-n\n',b'MARK-HIT a.cn:443 CGC-wrong\n',b'MARK-HIT b.cn:443 CGC-n\n']:
            q=queue.Queue()
            if payload:q.put(('CGC-n','MARK-HIT','a.cn:443'))
            with patch('socket.create_connection') as con,patch('secrets.token_hex',return_value='n'):
                sock=con.return_value.__enter__.return_value
                sock.makefile.return_value=io.BytesIO(b'HTTP/1.1 200 OK\r\n\r\n'+payload)
                rec=route(1,q,'a.cn','MARK-HIT')
                self.assertFalse(rec['pass']);self.assertEqual(bool(rec.get('transient')),not payload)
    def test_drop_after_ready(self):
        r={key:[{'pass':True}] for key in ('cases','updates','warmOffline','warmRecovered','afterUpdate')}
        r.update(warm_restart={'pass':True},match_benchmark={'passed':12,'runs':12})
        self.assertTrue(post_ready_ok(r))
        for key in ('cases','warmOffline','warmRecovered','afterUpdate'):
            r[key].append({'pass':False,'transient':True})
            self.assertFalse(post_ready_ok(r))
            r[key].pop()
    def test_late_success(self):
        self.assertFalse(readiness(lambda side:{'pass':True},4,iter(range(20)).__next__)['pass'])
if __name__=='__main__':unittest.main()
