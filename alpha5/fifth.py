"""Fixed B5 evidence replay plus independent immutable upstream compare."""
import csv,io,json,sys,zipfile
from pathlib import Path
from .trace import b,trace
from .impact import closure
from .intake import roster

def source_delta(services,lock,compare):
    b.check(compare['repository_full_name']==lock['project'] and compare['base']==lock['commit']
        and compare['status'] in ('ahead','identical') and not compare.get('too_large')
        and compare['merge_base_commit']['sha']==lock['commit'] and compare['behind_by']==0,
        'upstream compare scope')
    files=compare['files']
    b.check(isinstance(files,list) and len(files)<300,'compare incomplete or oversized')
    if compare['status']=='ahead':
        b.check(files and compare['ahead_by']>0,'missing compare changes')
    changed={x[k] for x in files for k in ('filename','previous_filename') if x.get(k)}
    direct={k for k,v in services.items() if any('data/'+s in changed
        for s in v.get('profile',{}).get('sources',{}))}
    return dict(base=compare['base'],head=compare['head'],changed=sorted(changed),
                direct=sorted(direct),licenseChanged='LICENSE' in changed,
                scope='direct recorded sources only; includes, special sources and indirect dependencies require separate review')

def run(root,archive,compare,out,batch_name="fifth",candidate_count=17,expected_alias_count=18):
    b.run(root,archive,Path(__file__).with_name(batch_name+'.txt'),out)
    m=b.replay(root)[0]
    services=m['services']
    lock=json.loads((root/'sources/lock.json').read_bytes())
    order=json.loads(Path('profiles/order.json').read_bytes())
    delta=source_delta(services,lock,json.loads(compare.read_bytes()))
    ids=set(roster()) if batch_name=="fifth" else set(Path(__file__).with_name(batch_name+".txt").read_text().splitlines())
    with zipfile.ZipFile(archive) as z:
        rows=list(csv.DictReader(io.StringIO(z.read('09-上游与候选.csv').decode('utf-8-sig'))))
        qa=json.loads(z.read('08-QA.json'))
    ref={x['证据ID']:x for x in b.read_tables(archive.read_bytes())[1]}
    observed=[x for x in rows if not x['候选主机']]
    proposals=[x for x in rows if x['候选主机']]
    b.check(len(observed)==20 and {x['ID'] for x in observed}==ids and len(proposals)==candidate_count,'09 inventory')
    b.check(not delta['licenseChanged'] and not ids.intersection(delta['direct']),'B5 source changed')
    for x in observed:
        k=x['ID']
        p='sources/data/'+k
        b.check(set(services[k]['profile']['sources'])=={k} and
            x['锁定提交']==lock['commit'] and x['观察提交']==delta['head'] and
            x['锁定摘要']==x['观察摘要']==lock['hashes'][p] and
            x['新增']==x['删除']=='0' and 'data/'+k not in delta['changed'],k)
    pairs=m['shortPaths']
    b.check(len(pairs)==qa['shortPaths_total_equal']==453,'alias total')
    targets=set().union(*(closure(services,k) for k in ids))
    aliases={(p,q) for p,q in pairs.items() if m['files'][p]['id'] in targets}
    b.check(aliases=={tuple(a) for a in qa['shortPaths_scope_pairs']} and len(aliases)==expected_alias_count,'scope aliases')
    hosts={x['候选主机'] for x in proposals}
    b.check(len(hosts)==candidate_count,'duplicate candidate')
    idx=b.index(root,m,{t for h in hosts for t in b.tails(h)})
    client_order=['Surge','Loon','Shadowrocket','Stash','mihomo']
    result=[]
    for r in proposals:
        k,h,i=r['ID'],r['候选主机'],r['证据ID']
        b.check(k in ids and all(ref[j]['服务ID']==k for j in i.split(';')),(k,i))
        groups=closure(services,k)-{k}
        b.check(groups==set(r['关联聚合'].split('；')[0].split('|')),k)
        expected={p+'→'+q for p,q in pairs.items() if m['files'][p]['id'] in groups|{k}}
        observed_aliases=set(r['shortPaths与别名'].split(';')) if '→' in r['shortPaths与别名'] else set()
        b.check(expected==observed_aliases,(k,h,'aliases'))
        actual=[]; before_after=[]
        for c in client_order:
            t=trace(idx,c,h,order); a=trace(idx,c,h,order,{h:k})
            hits=sorted(t['ranked']+t['outside'])
            actual.append(c+' 单集='+('命中' if k in hits else '未命中')+'；全库='+('|'.join(hits)))
            before_after.append(c+':'+(t['first'] or '无参考顺序命中')+'→'+(a['first'] or '无参考顺序命中'))
        b.check(r['现有五端单集及全仓可比'].replace('全库=无可比域名命中','全库=')=='；'.join(actual),(k,h,'hits'))
        b.check(r['参考顺序冲突（仅静态假设）'].split('；')[:5]==before_after,(k,h,'order'))
        result.append(dict(id=k,host=h,evidence=i,source=ref[i]['来源URL'] if i in ref else [ref[j]['来源URL'] for j in i.split(';')],order=before_after,
                    groups=sorted(groups),aliases=sorted(expected),claim=r['决策、状态'],publish=False))
    data=dict(upstream=delta,aliasPairs=len(aliases),candidates=result)
    (out/'review.json').write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
    print(len(result),len(aliases),delta)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
