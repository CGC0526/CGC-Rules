"""Independent evidence for the exact, one-time 5.0.3 joint tree.

Only local temporary archives, builds, test receipts and Git objects. No
source refresh, production writes, release creation or approval. CI invokes
this for the fingerprint-bound tree; other trees retain the ordinary gate.
"""
import copy
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

import source_gate as gate
import promotion
from build.hagezi import validate_lock, validate_alias

KEY = 'ads-hagezi-light'


def need(condition, message):
    if not condition:
        raise AssertionError(message)


def raw(ref, path):
    return subprocess.check_output(['git', 'show', ref + ':' + path])


def load(path):
    return json.loads(path.read_bytes())


def digest(data):
    return hashlib.sha256(data).hexdigest()


def archive(ref, dest):
    dest.mkdir()
    with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git', 'archive', ref]))) as tar:
        tar.extractall(dest, filter='data')


def compile_tree(path, ref):
    subprocess.run([sys.executable, 'build/compile.py', ref], cwd=path, check=True)
    doc=load(path/'dist/manifest.json')
    need(len(doc['services'])==2041 and len(doc['files'])==18608 and len(doc['retiredPaths'])==300,
         'joint inventory / retirement mismatch')
    # Independently hash all 18,608 actual files; don't infer payloads from ids.
    actual={p.relative_to(path/'dist').as_posix() for p in (path/'dist').rglob('*') if p.is_file()}
    need(actual==set(doc['files'])|{'manifest.json'}, 'manifest inventory mismatch')
    for name, entry in doc['files'].items():
        b=(path/'dist'/name).read_bytes()
        need(len(b)==entry['bytes'] and digest(b)==entry['sha256'], 'manifest payload mismatch: '+name)
    return doc


def compare_rotation(on, off, a, b):
    need(set(a['files'])==set(b['files']) and set(a['services'])==set(b['services']),
         'source rotation changed paths or ids')
    need({k for k in a['services'] if a['services'][k]!=b['services'][k]}=={KEY},
         'source rotation changed another service')
    for k in ('shortPaths','retiredPaths','retirementBaseline','regionalRetirementBaseline'):
        need(a.get(k)==b.get(k), 'source rotation changed '+k)
    canonical={p for p,e in a['files'].items() if e.get('id')==KEY}
    aliases={p for p,e in a['files'].items() if e.get('aliasOf') in canonical}
    need(len(canonical)==len(aliases)==9 and
         {a['files'][p]['client'] for p in canonical}=={'Surge','Loon','Shadowrocket','Stash','mihomo'},
         'bulk output/alias inventory')
    for m in (a,b):
        row=m['services'][KEY]['bulk']
        need(row['defaultEnabled'] is False and row['scope']=='exact' and row['requiresReview'] is True,
             'bulk not isolated/exact/optional')
        for p in aliases:
            need(m['files'][p]['sha256']==m['files'][m['files'][p]['aliasOf']]['sha256'], 'short alias bytes')
    metadata={'ai/catalog.json','ai/details/h.json','sources/bulk/hagezi-light.txt',
              'sources/bulk/lock.json','sources/compat/lock.json','sources/compat/source-projects.json'}
    changed={p for p in a['files'] if a['files'][p]!=b['files'][p]}
    need(changed==canonical|aliases|metadata, 'rotation changed unexpected bytes: '+str(changed^(canonical|aliases|metadata)))
    for p in ('ai/catalog.json','ai/details/h.json'):
        x,y=load(on/'dist'/p),load(off/'dist'/p)
        need(set(x['ids'])==set(y['ids']) and {k for k in x['ids'] if x['ids'][k]!=y['ids'][k]}=={KEY},
             'other AI consumer changed')
        del x['ids'][KEY],y['ids'][KEY]
        need(x==y, 'AI graph changed')
    for p in ('profiles/order.json','profiles/groups.json','profiles/overlaps.json','overrides/protect.txt'):
        need((on/p).read_bytes()==(off/p).read_bytes(), 'scope changed: '+p)
    need(KEY not in load(on/'profiles/order.json') and
         all(KEY not in v for v in load(on/'profiles/groups.json').values()), 'optional filter in core')
    for d in (on,off):
        hosts={x for x in (d/'dist/sources/bulk/hagezi-light.txt').read_text().splitlines() if x and not x.startswith('#')}
        need(not hosts&set((d/'overrides/protect.txt').read_text().splitlines()), 'protected exact collision')
    print('JOINT rotation contrast:',len(canonical),'canonical +',len(aliases),'identical short aliases; 6 source/AI metadata; only',KEY)


def compare_candidate(a,b,base,candidate):
    need(a['version']=='5.0.2' and b['version']=='5.0.3','unexpected version transition')
    for k in ('services','shortPaths','retiredPaths','retirementBaseline','regionalRetirementBaseline'):
        need(a.get(k)==b.get(k),'versioned candidate changed '+k)
    need(set(a['files'])==set(b['files']),'candidate path change')
    changed={p for p in a['files'] if a['files'][p]!=b['files'][p]}
    need(all(p.startswith('ai/') for p in changed),'versioned candidate changed non-AI bytes: '+str(changed))
    for p in changed:
        x,y=load(base/'dist'/p),load(candidate/'dist'/p)
        need(x.pop('releaseVersion',None)=='5.0.2' and y.pop('releaseVersion',None)=='5.0.3' and x==y,
             'AI change beyond release version: '+p)
    print('JOINT versioned control vs main: 0 rule bytes, 0 source bytes, 0 new/removed paths; version-only AI metadata:',len(changed))


def mutation_commits(ref, workspace):
    # Each negative uses original Git blob bytes and a fresh temporary index.
    # Test mutations are benign markers, never executed, never published.
    reg=json.loads(raw(ref,gate.COMPAT_LOCK))
    other=next(k for k in reg if k!=gate.BULK_ALIAS)
    alias=reg[gate.BULK_ALIAS]
    lock=json.loads(raw(ref,gate.BULK_LOCK))
    projects=json.loads(raw(ref,gate.DUAL_PROJECTS))
    pkey=next(k for k in projects if k!=gate.DUAL_PROJECT)
    def encoded(v):return json.dumps(v,sort_keys=True).encode()
    def changed(obj,key,value):
        obj=copy.deepcopy(obj);obj[key]=value;return encoded(obj)
    badlock=copy.deepcopy(lock);badlock.pop('authority')
    badalias=copy.deepcopy(reg);badalias[gate.BULK_ALIAS]['reusePath']='Surge/domain/other.list'
    badother=copy.deepcopy(reg);badother[other]['sha256']='0'*64
    badproject=copy.deepcopy(projects);badproject[pkey]['repository']='https://invalid.example'
    badsha=changed(lock,'sha256','0'*64)
    vals=gzip.decompress(raw(ref,gate.BULK_DATA))
    from build.bulk import parse
    hosts,_=parse(vals)
    mutations=[
        ('unknown-new-dependency','build/unreviewed_consumer.py',b'raise RuntimeError("negative fixture only")\n','100644'),
        ('compiler-consumer','build/compile.py',raw(ref,'build/compile.py')+b'\n# negative fixture\n','100644'),
        ('proof-code-tamper','build/source_gate.py',raw(ref,'build/source_gate.py')+b'\n# unexpected fixture\n','100644'),
        ('protect-conflict','overrides/protect.txt',raw(ref,'overrides/protect.txt')+hosts[0].encode()+b'\n','100644'),
        ('route-scope','rules/services.tsv',raw(ref,'rules/services.tsv')+b'\n# negative fixture\n','100644'),
        ('missing-authority',gate.BULK_LOCK,encoded(badlock),'100644'),
        ('bad-data-hash',gate.BULK_LOCK,badsha,'100644'),
        ('bad-raw-gzip',gate.BULK_DATA,gzip.compress(vals+b'fixture.invalid\n'),'100644'),
        ('bad-alias-scope',gate.COMPAT_LOCK,encoded(badalias),'100644'),
        ('other-compat-lock',gate.COMPAT_LOCK,encoded(badother),'100644'),
        ('other-project-lock',gate.DUAL_PROJECTS,encoded(badproject),'100644'),
        ('geox-consumer','sources/compat/geox-primary.json',raw(ref,'sources/compat/geox-primary.json')+b'\n','100644'),
        ('unexpected-mode','rules/services.tsv',raw(ref,'rules/services.tsv'),'100755'),
        ('unexpected-symlink','docs/coverage-audit-20270102.md',b'../VERSION','120000'),
        ('unexpected-version','VERSION',b'5.0.4\n','100644'),
        ('unexpected-doc','README.md',raw(ref,'README.md')+b'\n# unreviewed fixture\n','100644'),
    ]
    env=dict(os.environ,GIT_INDEX_FILE=str(workspace/'negative.index'),GIT_AUTHOR_NAME='Joint proof test',
             GIT_AUTHOR_EMAIL='test@example.invalid',GIT_COMMITTER_NAME='Joint proof test',GIT_COMMITTER_EMAIL='test@example.invalid')
    def obj(*args, data=None):
        return subprocess.check_output(['git',*args],input=data,env=env).decode().strip()
    for name,path,data,mode in mutations:
        obj('read-tree',ref)
        blob=obj('hash-object','-w','--stdin',data=data)
        obj('update-index','--add','--cacheinfo',mode+','+blob+','+path)
        tree=obj('write-tree')
        bad=obj('commit-tree',tree,'-p',ref,'-m','negative '+name)
        need(not gate.dual_tree(gate.BULK_GRAPH,bad,gate.DUAL_PRIOR,gate.DUAL_PATHS,True),
             'joint tree accepted '+name)
        print('JOINT rejected:',name)
    # Independently exercise semantic checks, not only the full-tree gate.
    new=lock;old=json.loads(raw(gate.BULK_GRAPH,gate.BULK_LOCK))
    oldreg=json.loads(raw(gate.BULK_GRAPH,gate.COMPAT_LOCK))
    oldraw=gzip.decompress(raw(gate.BULK_GRAPH,gate.BULK_DATA))
    canonical=lambda r:{k:v for k,v in r.items() if k not in ('authority','transport')}
    p=set(raw(ref,'overrides/protect.txt').decode().splitlines())
    args=(canonical(old),canonical(new),oldreg,reg,oldraw,vals,p)
    need(gate.bulk_rotation(*args),'real rotation semantic failure')
    mainrow=json.loads(raw(gate.JOINT_MAIN,gate.BULK_LOCK))
    mainreg=json.loads(raw(gate.JOINT_MAIN,gate.COMPAT_LOCK))
    mainraw=gzip.decompress(raw(gate.JOINT_MAIN,gate.BULK_DATA))
    need(gate.bulk_rotation(canonical(mainrow),canonical(new),mainreg,reg,mainraw,vals,p),
         'separate observed source rotation semantic failure')
    oldhosts,_=parse(mainraw)
    need(len(set(hosts)-set(oldhosts))==790 and len(set(oldhosts)-set(hosts))==429,
         'unexpected refreshed source selector changes')
    print('JOINT alternate exact source rotation vs main: +790/-429, protected 0')
    need(not gate.bulk_rotation(*args[:-1],p|{hosts[0]}),'actual protected host accepted')
    need(not gate.bulk_rotation(*args[:-2],vals+b'fixture.invalid\n',p),'actual raw corruption accepted')
    need(not gate.bulk_rotation(canonical(old),canonical(new),oldreg,badother,oldraw,vals,p),'actual other lock accepted')
    for label,fn in [('authority',lambda:validate_lock(badlock)),
                     ('alias scope',lambda:validate_alias(new,badalias[gate.BULK_ALIAS],projects[gate.DUAL_PROJECT]))]:
        try:fn()
        except (ValueError,KeyError):print('JOINT semantic rejected:',label)
        else:raise AssertionError('semantic accepted '+label)
    print('JOINT semantic rejected: real protected host, raw corruption, other lock')


def receipt_negative(candidate, ref, workspace):
    # Binding tests use real compiled manifest/catalog bytes and a LOCAL
    # synthetic receipt. These are not release receipts or promotion approval.
    m=candidate/'dist/manifest.json'
    catalog=candidate/'dist/ai/catalog.json'
    receipt=dict(schema=1,source=ref,prior_stable=gate.DUAL_PRIOR,version='5.0.3',
                 tree='a'*40,product='b'*40,manifest_sha256=digest(m.read_bytes()),
                 catalog_sha256=digest(catalog.read_bytes()),package_sha256='c'*64)
    f=workspace/'test-receipt.json'
    f.write_text(json.dumps(receipt))
    promotion.verify_files(candidate/'dist',promotion.parse_receipt(f),catalog)
    for k,v in [('version','5.0.2'),('source',gate.JOINT_MAIN),('manifest_sha256','0'*64),('catalog_sha256','0'*64)]:
        f.write_text(json.dumps(dict(receipt,**{k:v})))
        try:promotion.verify_files(candidate/'dist',promotion.parse_receipt(f),catalog)
        except ValueError:print('JOINT receipt rejected:',k)
        else:raise AssertionError('mismatched receipt accepted: '+k)


def run():
    head=gate.git('rev-parse','HEAD')
    need(gate.joint_tree_digest(head)==gate.JOINT_TREE_SHA256,'not the exact reviewed joint tree')
    for ref in (gate.BULK_GRAPH,gate.DUAL_GRAPH,gate.JOINT_ROTATION,gate.JOINT_MAIN,gate.DUAL_PRIOR,gate.JOINT_REFRESH_FROM):
        gate.ensure_commit(ref)
    need(gate.baseline(gate.DUAL_PRIOR)['changedFamilies']==['bulk'],'joint structure did not isolate bulk')
    proof=gate.baseline(gate.DUAL_PRIOR)['dualSourceProof']
    need(proof['jointProof']['main']==gate.JOINT_MAIN and proof['otherCompat']==86 and
         proof['geoSite']==55 and proof['geoIp']==2,'joint structure proof mismatch')
    need(not gate.dual_tree(gate.BULK_GRAPH,gate.JOINT_MAIN,gate.DUAL_PRIOR,gate.DUAL_PATHS,True),
         'old unversioned joint tree incorrectly accepted')
    need(not gate.dual_tree(gate.BULK_GRAPH,head,'0'*40,gate.DUAL_PATHS,True),'wrong Stable accepted')
    with tempfile.TemporaryDirectory(prefix='cgc-joint-') as tmp:
        root=Path(tmp)
        on,off,candidate,versioned=(root/k for k in ('rotated','control','candidate','versioned-control'))
        archive(gate.JOINT_MAIN,on)
        archive(gate.JOINT_MAIN,off)
        archive(head,candidate)
        archive(head,versioned)
        for p in gate.DUAL_PATHS:
            (off/p).write_bytes(raw(gate.BULK_GRAPH,p))
            (versioned/p).write_bytes(raw(gate.JOINT_MAIN,p))
        a=compile_tree(on,gate.JOINT_MAIN)
        b=compile_tree(off,gate.JOINT_MAIN)
        c=compile_tree(candidate,head)
        d=compile_tree(versioned,head)
        compare_rotation(on,off,a,b)
        compare_candidate(a,d,on,versioned)
        compare_rotation(candidate,versioned,c,d)
        print('JOINT actual alternate vs versioned control: only optional HaGeZi 18 rule/short paths + 6 metadata')
        mutation_commits(head,root)
        receipt_negative(candidate,head,root)
    print('JOINT exact 5.0.3 dependency and independent rebuild proof passed')


if __name__=='__main__':run()
