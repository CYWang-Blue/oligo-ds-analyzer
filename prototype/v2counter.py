"""Exercise the local v2 model with independently calculated rational checks."""
import sys, os, zipfile, io, csv
from fractions import Fraction as F
from random import Random
sys.path.insert(0,os.getcwd())
import prototype.model as m
from v2oracle import near
rnd=Random(20261229)
count=0
for size in (2,3,4,12,17,64):
    ids=[f'P{i+1}' for i in range(size)]
    rt=list(range(size))[::-1];rt[0]=rt[1] if size>2 else rt[0]
    split=size//2
    for mode in ('tilt','target','local'):
        for noise in (False,True):
            raw=[[rnd.randrange(1,80) for _ in ids] for _ in range(3)]
            rows=[[F(100*v,sum(r)) for v in r] for r in raw]
            mean=[sum(c)/3 for c in zip(*rows)]
            factors=[F(i,size) for i in range(size)]
            c=dict(peaks='\n'.join(f'{k},{t},{100 if j%2 else ".001"}' for j,(k,t) in enumerate(zip(ids,rt))),confirmed=False,cut=float(split),reference='Name,'+','.join(ids[::-1])+'\n'+'\n'.join('R'+str(j)+','+','.join(map(str,r[::-1])) for j,r in enumerate(raw)),noise=noise,seed=rnd.randrange(1_000_000),sweep='0,1,1/2',process=mode,vectors='\n'.join(f'{k},{f},{-f},{-mean[0] if i==0 else mean[0] if i==1 else 0}' for i,(k,f) in enumerate(zip(ids,factors))))
            blob=m.build(c)
            assert m.build(c)==blob
            with zipfile.ZipFile(io.BytesIO(blob)) as z:
                records=list(csv.DictReader(io.StringIO(z.read('points.csv').decode())))
            assert len(records)==4+9*(7 if noise else 1)
            for r in records:
                t=F(r['amplitude'] or '0')
                kind=r['kind']
                if kind=='mean': exact=mean
                elif kind=='observed': exact=rows[int(r['source'])-1]
                elif kind=='transfer': exact=[mean[0]*(1-t),mean[1]+t*mean[0],*mean[2:]]
                elif kind=='target': exact=[a*(1-t)+100*t*v/sum(factors) for a,v in zip(mean,factors)]
                elif kind=='depletion': exact=[a*(1-t*v) for a,v in zip(mean,factors)]
                elif kind=='local': exact=[a*(1+t*v) for a,v in zip(mean,factors)]
                elif kind=='tilt': exact=[a*((1-t)+t*F(2*j,size-1)) for j,a in enumerate(mean)]
                else: raise AssertionError(kind)
                if int(r['draw']): exact=[x*obs/base for x,obs,base in zip(exact,rows[int(r['source'])-1],mean)]
                expected=[x*100/sum(exact) for x in exact]
                for k,x in zip(ids,expected): near(r[k],x,k)
                early=sum(x for x,b in zip(expected,rt) if b<split)
                near(r['SR'],50/early if early else None,'SR')
                near(r['Similarity'],sum(map(min,mean,expected)),'Similarity')
                count+=1
print('PASS 36 builds plus rebuilds, 2/3/4/12/17/64 peaks, three process modes, reversed reference headers, reverse RT order, apex ties, widths .001/100, variable raw row totals, nonterminating full transfers, noise off/on. Exact profiles and metrics replayed:',count)
