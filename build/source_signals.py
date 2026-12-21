"""Machine-readable observation reasons. Never infer release safety from log prose."""
import atexit
import json
import re
import socket
from threading import Lock
from urllib.error import HTTPError, URLError

PREFIX = 'CGC_SOURCE_SIGNAL '
OK_PREFIX = 'CGC_SOURCE_OK '
AREAS = {'data','availability','authority','identity','stale'}
_PROOFS=set()
KINDS = {'drift', 'temporary', 'critical'}
CODES = {'change','byte-change','large-change','protected','withdrawal','stale',
         'availability','authority','identity','unknown','scope-change'}
_LOCK = Lock()

def valid(event):
    """Legacy untyped events remain readable; unknown typed fields fail closed."""
    base={'kind','item','reason'}
    if not isinstance(event,dict) or not base<=set(event) or set(event)-base-{'code','details'}:
        return False
    if not all(isinstance(event[k],str) and 0<len(event[k])<=500 for k in base) or event['kind'] not in KINDS:
        return False
    if not isinstance(event.get('code','unknown'),str) or event.get('code','unknown') not in CODES:
        return False
    details=event.get('details',{})
    return (isinstance(details,dict) and len(details)<=20 and
            all(isinstance(k,str) and re.fullmatch('[A-Za-z][A-Za-z0-9]{0,39}',k) and
                (type(v) is int and 0<=v<=10**12 or isinstance(v,str) and len(v)<=200)
                for k,v in details.items()))

def signal(kind, item, reason, code='unknown', **details):
    event=dict(kind=kind,item=item,reason=reason,code=code,details=details)
    if not valid(event):
        raise ValueError('invalid source signal')
    with _LOCK:
        print(PREFIX + json.dumps(event,ensure_ascii=True,sort_keys=True),flush=True)

def ok(item,*areas):
    if not isinstance(item,str) or not item or len(item)>500 or not set(areas)<=AREAS:
        raise ValueError('invalid positive source evidence')
    with _LOCK:
        _PROOFS.update((item,a) for a in areas)

def emit_ok():
    if _PROOFS:
        print(OK_PREFIX+json.dumps(sorted(_PROOFS),ensure_ascii=True,separators=(',',':')),flush=True)

atexit.register(emit_ok)

def temporary(error):
    """Only positively identified transport failures qualify as transient."""
    while error.__cause__ is not None:
        error = error.__cause__
    if isinstance(error, HTTPError):
        return error.code in (408, 429, 500, 502, 503, 504)
    if isinstance(error, URLError):
        error = error.reason
    return (isinstance(error, (TimeoutError, ConnectionError)) or
            isinstance(error,socket.gaierror) and error.errno==socket.EAI_AGAIN)

def authority(fetch, url, expected, item):
    """Check legal/identity material even if the data endpoint is unavailable."""
    import hashlib
    try:
        raw = fetch(url)
        actual=hashlib.sha256(raw).hexdigest()
        if actual != expected:
            signal('critical', item, 'authority digest changed','authority',before=expected,after=actual)
            return False
        ok(item,'authority','availability')
        return True
    except Exception as exc:
        signal('temporary' if temporary(exc) else 'critical', item,
               'authority unavailable: ' + type(exc).__name__,'availability')
        return False
