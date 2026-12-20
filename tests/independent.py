"""Exhaustively check indexed conflict discovery against the pairwise reference."""
import sys
sys.path.insert(0,'.')
from build.compile import load,covers,combinations,need
s,_,_,indexed=load()
flat=[(k,r) for k,items in s.items() for r in items]
import json
order=json.load(open('profiles/order.json'))
def tie(a,b,value):
    first,last=sorted((a,b),key=order.index)
    return [first,value,last,value]
found=[]
# Independent exhaustive reference: all domain-domain pairs and all same-family
# network pairs; cross-type pairs are provably disjoint. Preparse network
# bounds once so the full comparison remains feasible for thousands of CIDRs.
domains=[(k,r) for k,r in flat if r[0].startswith('DOMAIN')]
for (a,x),(b,y) in combinations(domains,2):
    if x==y:found.append(tie(a,b,x[1]))
    elif covers(x,y):found.append([b,y[1],a,x[1]])
    elif covers(y,x):found.append([a,x[1],b,y[1]])
import ipaddress
for typ in ('IP-CIDR','IP-CIDR6'):
    nets=[(k,v,int(n.network_address),int(n.broadcast_address)) for k,(t,v) in flat if t==typ for n in [ipaddress.ip_network(v)]]
    for (a,x,x0,x1),(b,y,y0,y1) in combinations(nets,2):
        if x==y:found.append(tie(a,b,x))
        elif x0<=y0 and x1>=y1:found.append([b,y,a,x])
        elif y0<=x0 and y1>=x1:found.append([a,x,b,y])
need(sorted(found)==indexed,'cross-check failed')
print(len(flat)*(len(flat)-1)//2,'pairs',len(found),'reviewed overlaps')
