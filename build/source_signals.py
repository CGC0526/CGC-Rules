"""Machine-readable observation reasons. Never infer release safety from log prose."""
import json
from threading import Lock
from urllib.error import HTTPError, URLError

PREFIX = 'CGC_SOURCE_SIGNAL '
KINDS = {'drift', 'temporary', 'critical'}
_LOCK = Lock()

def signal(kind, item, reason):
    if kind not in KINDS:
        raise ValueError('unknown source signal')
    with _LOCK:
        print(PREFIX + json.dumps(dict(kind=kind, item=item, reason=reason), ensure_ascii=True), flush=True)

def temporary(error):
    """Only positively identified transport failures qualify as transient."""
    while error.__cause__ is not None:
        error = error.__cause__
    if isinstance(error, HTTPError):
        return error.code in (408, 429, 500, 502, 503, 504)
    if isinstance(error, URLError):
        error = error.reason
    return isinstance(error, (TimeoutError, ConnectionError))

def authority(fetch, url, expected, item):
    """Check legal/identity material even if the data endpoint is unavailable."""
    import hashlib
    try:
        raw = fetch(url)
        if hashlib.sha256(raw).hexdigest() != expected:
            signal('critical', item, 'authority digest changed')
            return False
        return True
    except Exception as exc:
        signal('temporary' if temporary(exc) else 'critical', item,
               'authority unavailable: ' + type(exc).__name__)
        return False
