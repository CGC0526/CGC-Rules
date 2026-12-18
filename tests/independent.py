"""Exhaustively check indexed conflict discovery against the pairwise reference."""
import sys
sys.path.insert(0,'.')
from build.compile import load,covers,combinations,need
s,_,_,indexed=load()
flat=[(k,r) for k,items in s.items() for r in items]
found=[]
for (a,x),(b,y) in combinations(flat,2):
    if covers(x,y):found.append([b,y[1],a,x[1]])
    elif covers(y,x):found.append([a,x[1],b,y[1]])
need(sorted(found)==indexed,'cross-check failed')
print(len(flat)*(len(flat)-1)//2,'pairs',len(found),'reviewed overlaps')
