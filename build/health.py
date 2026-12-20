"""Probe public distribution using a pinned Stable checkout."""
import json, subprocess, sys, tempfile
from pathlib import Path
from verify import get, verify, sha256

REPO='https://github.com/CGC0526/CGC-Rules.git'
RAW='https://raw.githubusercontent.com/CGC0526/CGC-Rules/'
SITE='https://cgc-rules.pristinegenet1.chatgpt.site/'

def git(*args):
    return subprocess.check_output(['git',*args],text=True).strip()

def check(folder,full):
    git('clone','--quiet','--depth=1','--single-branch','-b','stable',REPO,folder)
    ref=git('-C',folder,'rev-parse','HEAD')
    data=Path(folder,'manifest.json').read_bytes()
    manifest=json.loads(data)
    digest=sha256(data).hexdigest()
    tag='refs/tags/v'+manifest['version']
    if git('ls-remote',REPO,tag).split()[0]!=ref:
        raise ValueError('tag/Stable mismatch')
    for name in (ref,'stable'):
        if full:
            verify(name,folder)
        else:
            get(RAW+name+'/manifest.json',expected=digest)
            for client in ('Surge','Loon','Shadowrocket','Stash','mihomo'):
                path=next(p for p,d in manifest['files'].items() if d.get('client')==client)
                get(RAW+name+'/'+path,expected=manifest['files'][path]['sha256'])
    site=json.loads(get(SITE+'release.json'))
    if site['ref']!=ref or site['hash']!=digest:
        raise ValueError('site snapshot is stale')
    get(SITE+'fallback.json',expected=digest)
    get(SITE+'ai/catalog.json',expected=manifest['files']['ai/catalog.json']['sha256'])
    if git('ls-remote',REPO,'refs/heads/stable').split()[0]!=ref:
        raise ValueError('baseline changed during checks; repeat')
    print('Verified',ref,digest)

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as folder:
        check(folder,'--full' in sys.argv)
