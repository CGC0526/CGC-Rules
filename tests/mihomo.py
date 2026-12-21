"""Verify every published Mihomo provider with both config and live Unix controller checks."""
import argparse
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import time

BATCH = 32
STARTUP_SECONDS = 6
REQUEST_SECONDS = .75
POLL_INTERVAL = .075
LOG_LIMIT = 32 * 1024
RESPONSE_LIMIT = 2 * 1024 * 1024
CONFIG_ERRORS = re.compile(r'level=(error|fatal|warning)|failed|invalid', re.I)


def path_state(path):
    path = Path(path)
    try:
        st = path.stat()
    except OSError as e:
        return dict(path=str(path), errno=e.errno, error=e.strerror)
    return dict(path=str(path), uid=st.st_uid, gid=st.st_gid, mode=stat.filemode(st.st_mode),
                bytes=st.st_size, read=os.access(path, os.R_OK), write=os.access(path, os.W_OK),
                search_or_exec=os.access(path, os.X_OK))


def preflight_unix(root, result):
    """Distinguish a prohibited syscall/path from a valid runner where Mihomo later fails."""
    address = root / 'probe.sock'
    result.update(socket_directory=path_state(root), probe_path=str(address),
                  probe_path_bytes=len(os.fsencode(address)), uid=os.geteuid(), gid=os.getegid())
    step = 'socket(AF_UNIX, SOCK_STREAM)'
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
            server.settimeout(1)
            step = 'bind(probe.sock)'
            server.bind(str(address))
            step = 'listen(probe.sock)'
            server.listen(1)
            step = 'socket(AF_UNIX) for client'
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
                client.settimeout(1)
                step = 'connect(probe.sock)'
                client.connect(str(address))
                step = 'accept(probe.sock)'
                conn, _ = server.accept()
                conn.close()
    except OSError as e:
        result.update(preflight='failed', syscall=step, errno=e.errno, error=str(e))
        raise RuntimeError(f'Unix controller preflight failed at {step}: {e}; runtime counts were not tested') from e
    else:
        result.update(preflight='passed', probe_socket=path_state(address))
    finally:
        address.unlink(missing_ok=True)


def select_provider_meta(files, key, raw):
    item = files[key]
    canonical_key = item.get('aliasOf', key)
    canonical = files[canonical_key]
    behavior = Path(key).parent.name
    if canonical.get('aliasOf') or canonical.get('client') != 'mihomo' or canonical.get('format') != behavior:
        raise ValueError(('provider behavior differs from canonical format', key, canonical_key))
    if canonical.get('bytes') != item.get('bytes') or canonical.get('sha256') != item.get('sha256'):
        raise ValueError(('alias bytes differ from canonical metadata', key, canonical_key))
    if item['bytes'] != len(raw) or item['sha256'] != hashlib.sha256(raw).hexdigest():
        raise ValueError(('provider bytes differ from manifest', key))
    count = canonical.get('count')
    if type(count) is not int or count < 1:
        raise ValueError(('invalid canonical manifest rule count', key, count))
    return dict(path=key, canonical=canonical_key, behavior=behavior, count=count, bytes=len(raw))


def provider_state(observed, expected):
    """Runtime JSON metadata only; expected counts always come from the compiled manifest."""
    extra = sorted(observed.keys() - expected.keys())
    if extra:
        raise RuntimeError(('unexpected live provider IDs', extra))
    state = {}
    for key, spec in expected.items():
        if key not in observed:
            state[key] = dict(status='missing', expected=spec['count'], path=spec['path'])
            continue
        data = observed[key]
        if not isinstance(data, dict):
            raise RuntimeError(('invalid live provider metadata', key, type(data).__name__))
        count = data.get('ruleCount', None)
        if type(count) is not int or count < 0:
            raise RuntimeError(('invalid live provider ruleCount', key, count))
        info = dict(path=spec['path'], expected=spec['count'], actual=count,
                    status=('empty' if count == 0 else 'match' if count == spec['count'] else 'mismatch'))
        for field in ('behavior', 'vehicleType', 'updatedAt'):
            if field in data and isinstance(data[field], str):
                info[field] = data[field][:100]
        state[key] = info
    return state


class UnixHTTP(http.client.HTTPConnection):
    def __init__(self, path, timeout):
        super().__init__('localhost', timeout=timeout)
        self.path = str(path)

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(self.path)


def query(path, timeout):
    conn = UnixHTTP(path, timeout)
    try:
        conn.request('GET', '/providers/rules')
        response = conn.getresponse()
        if response.status != 200:
            raise RuntimeError(f'controller returned HTTP {response.status}')
        raw = response.read(RESPONSE_LIMIT + 1)
        if len(raw) > RESPONSE_LIMIT:
            raise RuntimeError('oversize controller response')
        doc = json.loads(raw)
        if not isinstance(doc, dict) or not isinstance(doc.get('providers'), dict):
            raise RuntimeError('controller did not return a providers object')
        return doc['providers']
    finally:
        conn.close()


def await_counts(proc, sock, expected, diag, *, clock=time.monotonic, pause=time.sleep, request=query):
    start = clock()
    deadline = start + STARTUP_SECONDS
    events = diag.setdefault('progress', [])
    status = set()
    attempts = 0
    while clock() < deadline:
        diag['elapsed_s'] = round(clock()-start, 3)
        diag['core_exit_before_cleanup'] = proc.poll()
        if proc.returncode is not None:
            raise RuntimeError(f'Mihomo exited before the live count check (code {proc.returncode})')
        if sock.exists():
            if 'socket' not in status:
                diag['socket'] = path_state(sock)
                if not stat.S_ISSOCK(sock.stat().st_mode):
                    raise RuntimeError('controller path exists but is not a Unix socket')
                events.append(dict(at=diag['elapsed_s'], milestone='controller_socket'))
                status.add('socket')
            attempts += 1
            diag['controller_attempts'] = attempts
            try:
                observed = request(sock, min(REQUEST_SECONDS, max(.01, deadline-clock())))
            except (OSError, http.client.HTTPException) as e:
                diag['last_controller_transport_error'] = f'{type(e).__name__}: {e}'[:600]
            else:
                state = provider_state(observed, expected)
                diag['providers'] = state
                positive = {k for k, v in state.items() if v['status'] in ('match', 'mismatch')}
                new = positive - status
                if new:
                    events.append(dict(at=round(clock()-start, 3), initialized=sorted(new)))
                    status.update(new)
                if all(v['status'] == 'match' for v in state.values()):
                    if proc.poll() is not None:
                        diag['core_exit_before_cleanup'] = proc.returncode
                        raise RuntimeError(f'Mihomo exited during the live count check (code {proc.returncode})')
                    diag['elapsed_s'] = round(clock()-start, 3)
                    return
                if len(positive) == len(expected):
                    mismatch = {k: v for k, v in state.items() if v['status'] == 'mismatch'}
                    raise RuntimeError(('live ruleCount mismatch against manifest', mismatch))
        pause(min(POLL_INTERVAL, max(0, deadline-clock())))
    diag['elapsed_s'] = round(clock()-start, 3)
    diag['socket'] = path_state(sock)
    raise RuntimeError(f'Mihomo initialization timeout after {diag["elapsed_s"]:.3f}s; live counts not verified')


def tail(handle):
    handle.flush()
    handle.seek(0, os.SEEK_END)
    size = handle.tell()
    handle.seek(max(0, size-LOG_LIMIT))
    return handle.read(LOG_LIMIT), size


def save_failure(dest, diag, stdout=b'', stderr=b''):
    if not dest:
        return
    dest.mkdir(parents=True, exist_ok=True)
    (dest/'runtime-status.json').write_text(json.dumps(diag, ensure_ascii=False, indent=2, default=str)+'\n')
    (dest/'stdout-tail.log').write_bytes(stdout[-LOG_LIMIT:])
    (dest/'stderr-tail.log').write_bytes(stderr[-LOG_LIMIT:])


def runtime_batch(core, root, diag, expected, dest):
    sock = root / 'ctl.sock'
    sock.unlink(missing_ok=True)
    cmd = [str(core), '-d', str(root), '-ext-ctl-unix', str(sock)]
    diag.update(command=cmd, socket_before_launch=path_state(sock), providers={}, progress=[])
    with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
        proc = None
        try:
            proc = subprocess.Popen(cmd, stdout=stdout, stderr=stderr)
            diag['core_pid'] = proc.pid
            await_counts(proc, sock, expected, diag)
        except Exception as e:
            diag.update(error=str(e), error_type=type(e).__name__)
            if isinstance(e, OSError):
                diag.update(launch_errno=e.errno, launch_error=e.strerror)
            raise
        finally:
            if proc is not None:
                diag['core_exit_before_cleanup'] = proc.poll()
                diag['cleanup'] = 'already_exited' if proc.returncode is not None else 'terminate'
                if proc.returncode is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        diag['cleanup'] = 'kill_after_terminate_timeout'
                        proc.kill()
                        proc.wait(timeout=5)
                diag['core_exit_after_cleanup'] = proc.returncode
            if 'error' in diag:
                out, diag['stdout_bytes'] = tail(stdout)
                err, diag['stderr_bytes'] = tail(stderr)
                save_failure(dest, diag, out, err)
                print(json.dumps(diag, ensure_ascii=False, default=str), file=sys.stderr)
                for label, content in [('stdout', out), ('stderr', err)]:
                    if content:
                        print(f'Mihomo {label} tail:\n'+content.decode(errors='replace'), file=sys.stderr)


def run(core, config_only, preflight_only, dest):
    with tempfile.TemporaryDirectory(prefix='cgc-mihomo-') as tmp:
        root = Path(tmp)
        startup = {}
        if not config_only:
            try:
                preflight_unix(root, startup)
            except Exception:
                save_failure(dest, startup)
                print(json.dumps(startup, ensure_ascii=False), file=sys.stderr)
                raise
        if preflight_only:
            print('Unix controller preflight passed; no provider counts tested')
            return
        startup['core_binary'] = path_state(core)
        try:
            version = subprocess.run([str(core), '-v'], capture_output=True, check=True, timeout=10)
        except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
            startup.update(error=str(e), errno=getattr(e,'errno',None), core_exit=getattr(e,'returncode',None))
            save_failure(dest, startup, getattr(e,'stdout',None) or b'', getattr(e,'stderr',None) or b'')
            raise
        startup['core_version'] = version.stdout.decode(errors='replace').strip()
        print(startup['core_version'], flush=True)
        if os.environ.get('CGC_TEST_ASN_DB'):
            shutil.copyfile(os.environ['CGC_TEST_ASN_DB'], root/'ASN.mmdb')
        shutil.copytree('dist/mihomo', root/'lists')
        files = sorted((root/'lists').rglob('*.yaml'))
        manifest = json.loads(Path('dist/manifest.json').read_bytes())['files']
        actual = {'mihomo/'+p.relative_to(root/'lists').as_posix() for p in files}
        if not files or actual != {p for p in manifest if p.startswith('mihomo/')}:
            raise ValueError('provider inventory mismatch')
        meta = {}
        use = dict.fromkeys(('IP-ASN', 'GEOIP', 'GEOSITE'), 0)
        for p in files:
            raw = p.read_bytes()
            meta[p] = select_provider_meta(manifest, 'mihomo/'+p.relative_to(root/'lists').as_posix(), raw)
            for dep in use:
                use[dep] += raw.count(f'"{dep},'.encode())
        startup['geodata'] = dict(rule_types=use, files={name:path_state(root/name)
            for name in ('ASN.mmdb', 'GeoIP.dat', 'geoip.metadb', 'GeoSite.dat', 'Country.mmdb')})
        if use['IP-ASN'] and not (root/'ASN.mmdb').is_file():
            startup['error'] = 'required ASN fixture missing'
            save_failure(dest, startup)
            raise RuntimeError(startup['error'])
        batches=[]
        for start in range(0, len(files), BATCH):
            batch = files[start:start+BATCH]
            expected = {f'p{i}':meta[p] for i,p in enumerate(batch)}
            providers = {f'p{i}':dict(type='file', behavior=meta[p]['behavior'],
                         path=str(p.relative_to(root))) for i,p in enumerate(batch)}
            cfg = {'port':0, 'socks-port':0, 'mixed-port':0, 'redir-port':0, 'tproxy-port':0,
                   'rule-providers':providers, 'rules':[f'RULE-SET,{k},DIRECT' for k in providers]+['MATCH,REJECT']}
            config = root/'config.yaml'
            config.write_text(json.dumps(cfg))
            diag = dict(startup, batch_first=start, batch_size=len(batch), config=path_state(config),
                        expected=expected)
            start_time = time.monotonic()
            try:
                r = subprocess.run([str(core), '-d', str(root), '-t'], capture_output=True, timeout=40)
                diag['config_check'] = dict(exit=r.returncode, elapsed_s=round(time.monotonic()-start_time, 3))
            except (OSError, subprocess.TimeoutExpired) as e:
                diag['config_check'] = dict(error=str(e), errno=getattr(e,'errno',None),
                                            elapsed_s=round(time.monotonic()-start_time, 3))
                save_failure(dest, diag, getattr(e,'stdout',None) or b'', getattr(e,'stderr',None) or b'')
                raise
            if r.returncode or CONFIG_ERRORS.search((r.stdout+r.stderr).decode(errors='replace')):
                save_failure(dest, diag, r.stdout, r.stderr)
                raise RuntimeError('Mihomo config check failed: '+(r.stdout+r.stderr)[-1300:].decode(errors='replace'))
            if not config_only:
                runtime_batch(core, root, diag, expected, dest)
                batches.append(dict(providers=len(batch),readySeconds=diag['elapsed_s'],
                                    configSeconds=diag['config_check']['elapsed_s']))
                print(f'mihomo runtime batch {start//BATCH+1}: {len(batch)} providers, '
                      f'{diag["elapsed_s"]:.3f}s, exact counts', flush=True)
        if not config_only:
            metrics=Path('.audit/mihomo-ready.json')
            metrics.parent.mkdir(exist_ok=True)
            metrics.write_text(json.dumps(dict(providers=len(files),batches=batches)))
            print('runtime ruleCount matches manifest')
            from mrs import verify as verify_mrs
            verify_mrs(core, runtime_batch, dest)
        print('mihomo -t: clean configuration,', len(files), 'file providers')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('core', type=Path, nargs='?')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--config-only', action='store_true')
    mode.add_argument('--preflight-only', action='store_true')
    args = parser.parse_args()
    if not args.preflight_only and not args.core:
        parser.error('core executable required')
    dest = os.environ.get('CGC_MIHOMO_DIAGNOSTICS_DIR')
    run(args.core.resolve() if args.core else None, args.config_only, args.preflight_only, Path(dest) if dest else None)


if __name__ == '__main__':
    main()
