"""Exercise live gate state transitions with a deterministic clock and controller."""
import errno
import hashlib
from pathlib import Path
import stat
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import mihomo


class Time:
    now = 0

    def __call__(self):
        return self.now

    def pause(self, amount):
        self.now += amount


class Core:
    returncode = None

    def poll(self):
        return self.returncode


def socket_path():
    return SimpleNamespace(exists=lambda: True, stat=lambda: SimpleNamespace(st_mode=stat.S_IFSOCK))


def spec(n=2):
    return {'p0': dict(count=n, path='mihomo/domain/example.yaml')}


class Runtime(unittest.TestCase):
    def harness(self, replies, expected=None, proc=None):
        diag = {}
        clock = Time()
        request = Mock(side_effect=replies)
        return diag, request, lambda: mihomo.await_counts(
            proc or Core(), socket_path(), expected or spec(), diag,
            clock=clock, pause=clock.pause, request=request)

    def test_transport_not_ready_and_zero_can_be_followed_by_valid_count(self):
        diag, req, call = self.harness([ConnectionRefusedError('not ready'),
            {'p0': {'ruleCount':0}}, {'p0': {'ruleCount':2}}])
        with patch.object(mihomo, 'path_state', return_value={}):
            call()
        self.assertEqual(req.call_count, 3)
        self.assertEqual(diag['providers']['p0']['actual'], 2)
        self.assertEqual(diag['progress'][-1]['initialized'], ['p0'])

    def test_count_mismatch_is_a_failure_not_readiness_retry(self):
        diag, req, call = self.harness([{'p0': {'ruleCount':1}}])
        with patch.object(mihomo, 'path_state', return_value={}):
            with self.assertRaisesRegex(RuntimeError, 'ruleCount mismatch against manifest'):
                call()
        self.assertEqual(req.call_count, 1)
        self.assertEqual(diag['providers']['p0']['actual'], 1)
        self.assertEqual(diag['providers']['p0']['expected'], 2)

    def test_never_initialized_controller_fails_with_bounded_time(self):
        diag, req, call = self.harness(lambda *_: {'p0': {'ruleCount':0}})
        with patch.object(mihomo, 'path_state', return_value={}):
            with self.assertRaisesRegex(RuntimeError, 'initialization timeout'):
                call()
        self.assertLessEqual(req.call_count, 81)
        self.assertEqual(diag['elapsed_s'], mihomo.STARTUP_SECONDS)
        self.assertEqual(diag['providers']['p0']['status'], 'empty')

    def test_nonzero_exit_preserved(self):
        proc = Core()
        proc.returncode = 77
        diag, req, call = self.harness([], proc=proc)
        with self.assertRaisesRegex(RuntimeError, 'code 77'):
            call()
        self.assertEqual(diag['core_exit_before_cleanup'], 77)
        req.assert_not_called()

    def test_preflight_reports_unsupported_syscall(self):
        detail = {}
        with patch.object(mihomo.socket, 'socket', side_effect=PermissionError(errno.EPERM,'denied')), \
                patch.object(Path, 'unlink'):
            with self.assertRaisesRegex(RuntimeError, 'socket.*runtime counts were not tested'):
                mihomo.preflight_unix(Path('/tmp/no-real-probe'), detail)
        self.assertEqual(detail['errno'], errno.EPERM)

    def test_expected_is_canonical_manifest_count_not_line_count(self):
        # Intentionally one payload line: only the live reported count of 2 can pass.
        raw = b'payload:\n  - "example.com"\n'
        key = 'mihomo/domain/alias.yaml'
        canonical = 'mihomo/domain/example.yaml'
        content = dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
        files = {key:dict(content, aliasOf=canonical),
                 canonical:dict(content, count=2, client='mihomo', format='domain')}
        chosen = mihomo.select_provider_meta(files, key, raw)
        self.assertEqual(chosen['count'], 2)
        self.assertEqual(chosen['canonical'], canonical)
        with self.assertRaisesRegex(ValueError, 'manifest'):
            mihomo.select_provider_meta(files, key, raw+b'\n')

    def test_unknown_ids_or_noninteger_count_are_not_accepted(self):
        with self.assertRaisesRegex(RuntimeError, 'unexpected'):
            mihomo.provider_state({'p1': {'ruleCount':1}}, spec())
        with self.assertRaisesRegex(RuntimeError, 'invalid'):
            mihomo.provider_state({'p0': {'ruleCount':True}}, spec())


if __name__ == '__main__':
    unittest.main()
