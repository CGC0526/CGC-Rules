"""Bounded read-only candidate evidence, distinct from accepted source snapshots."""
import hashlib,json,os,re
from pathlib import Path
from threading import Lock
_LOCK=Lock()
_USED=0
LIMIT=8_000_000

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def evidence(family,item,before,after,old,new,**extra):
    """Store digest + exact set difference after parsing, never download page bodies.
    Bound lists to 256 entries; hashes/counts still cover their entire difference.
    """
    root=os.environ.get('CGC_REVIEW_DIFF_DIR')
    if not root:return
    if not re.fullmatch(r'[a-z0-9-]+',family):
        raise ValueError('invalid family')
    a,b=set(old),set(new)
    def encode(lines):
        rows=sorted(lines)
        canonical=json.dumps(rows,ensure_ascii=True,separators=(',',':')).encode()
        # Individual selectors are public data, but unparsed URL / process / regex
        # text can carry unsafe content. Only store conservative host/IP examples.
        safe=[x for x in rows if len(x)<=300 and re.fullmatch(r'[A-Za-z0-9._:*+!@, /-]+',x)
              and '://' not in x and not re.search(r'(?i)(?:gh[pousr]_|github_pat_|private.key|password|access.token|api.key)',x)]
        return dict(count=len(rows),sha256=digest(canonical),examples=safe[:256],complete=len(safe)==len(rows)<=256)
    row=dict(family=family,item=item,before=before,after=after,
             oldCount=len(a),newCount=len(b),added=encode(b-a),removed=encode(a-b),**extra)
    folder=Path(root)/family
    folder.mkdir(parents=True,exist_ok=True)
    dst=folder/(digest(item.encode())+'.json')
    tmp=dst.with_suffix('.tmp')
    global _USED
    with _LOCK:
        raw=json.dumps(row,ensure_ascii=True,indent=2)+'\n'
        if _USED+len(raw.encode())>LIMIT:
            for k in ('added','removed'):
                row[k].update(examples=[],complete=False)
            for k in ('lostRanges','gainedRanges'):
                if k in row:row[k]=[]
            row['samplesOmitted']='run evidence size budget'
            raw=json.dumps(row,ensure_ascii=True,indent=2)+'\n'
        _USED+=len(raw.encode())
        tmp.write_text(raw,encoding='utf-8')
        tmp.replace(dst)
