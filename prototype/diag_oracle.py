"""Independent specification checks for synthetic DS v2 diagnostics.

With no arguments, exercise specification counterexamples. To verify downloads,
pass a directory containing reference.zip, measured.zip and diagnostics.json.
Defaults assume boundary tolerance 1.5, small positive mean <=1e-6%, max ratio >=2.
Only stdlib; no app imports or RNG assumptions. Float tolerance is relative only.
"""
import argparse
import csv
import hashlib
import io
import json
import math
from fractions import Fraction as F
from pathlib import Path
from zipfile import ZipFile


def close(row):
    vals=tuple(F(x) for x in row)
    assert min(vals)>=0 and sum(vals)>0
    return tuple(v*100/sum(vals) for v in vals)


def average(rows):
    return tuple(sum(col,F(0))/len(rows) for col in zip(*rows))


def similarity(x,y):
    return sum(map(min,x,y))


def sr(x,mask):
    subtotal=sum(v for v,h in zip(x,mask) if h)
    return F(50)/subtotal if subtotal else None


def loo(rows,mask):
    base=average(rows)
    for i,row in enumerate(rows):
        rest=rows[:i]+rows[i+1:]
        yield sr(row,mask),similarity(base,row),similarity(average(rest),row) if rest else None


def peak(col,small=F('1e-6'),high=F(2)):
    avg=sum(col,F(0))/len(col)
    flags=set()
    zeros=col.count(0)
    ratio=None
    if avg:
        ratio=max(col)/avg
        if zeros: flags.add('intermittent zero')
        if avg<=small: flags.add('small mean')
        if ratio>=high: flags.add('high ratio')
    else:
        flags.add('no support')
    return zeros,avg,ratio,flags


def deltas(mean,kind,t,vec):
    if kind=='transfer':
        assert sum(vec)==0
        pre=tuple(x+t*v for x,v in zip(mean,vec))
    elif kind=='target':
        pre=tuple(x+t*(target-x) for x,target in zip(mean,close(vec)))
    else:
        if kind=='tilt':
            n=len(mean)
            vec=[F(2*i,n-1)-1 for i in range(n)]
        pre=tuple(x*(1+t*v) for x,v in zip(mean,vec))
    post=close(pre)
    out=[(y-x,z-y,z-x) for x,y,z in zip(mean,pre,post)]
    assert all(a+b==c for a,b,c in out)
    assert sum(v[2] for v in out)==0
    return out


def partitions(peaks,cut,tol):
    """Right endpoint gives strict < status for the entire interval."""
    low,high=cut-tol,cut+tol
    limits={high}
    for rt,parts in peaks.values():
        all_rt=(rt,)+tuple(parts)
        limits.update(x for x in (min(all_rt),max(all_rt)) if low<=x<=high)
    baseline={k for k,(rt,_) in peaks.items() if rt<cut}
    left=low
    for j,right in enumerate(sorted(limits)):
        invalid={k for k,(rt,parts) in peaks.items()
                 if any((apex<right)!=(rt<right) for apex in parts)}
        front={k for k,(rt,_) in peaks.items() if rt<right}
        yield left,right,j==0,front-invalid,(front^baseline)-invalid,invalid
        left=right


def counterexamples():
    a,b,c=map(close,[(40,30,20,10),(10,20,30,40),(0,0,50,50)])
    front=[1,1,0,0]
    assert list(loo([a,b],front))==[(F(5,7),80,60),(F(5,3),80,60)]
    assert list(loo([a,c],front))==[(F(5,7),65,30),(None,65,30)]
    assert list(loo([a],front))==[(F(5,7),100,None)]
    assert peak([0,0])==(2,0,None,{'no support'})
    assert peak([0,F('0.000002')])==(1,F('1e-6'),2,{'intermittent zero','small mean','high ratio'})
    assert peak([F('1e-40')]*2)==(0,F('1e-40'),1,{'small mean'})
    assert peak([F('0.000001000001')]*2)[-1]==set()
    base=close([1,1,1,1])
    d=deltas(base,'depletion',F(1,2),[-1,0,0,0])
    assert d[0]==(F(-25,2),F(25,14),F(-75,7))
    assert d[1:]==[(0,F(25,7),F(25,7))]*3
    assert all(q==0 for _,q,_ in deltas(base,'transfer',F(1),[-25,0,25,0]))
    assert any(q!=0 for _,q,_ in deltas(a,'tilt',F(1),[]))
    p={i:(float(i),()) for i in range(1,5)}
    s=list(partitions(p,2.5,.5))
    assert [r[:3] for r in s]==[(2,2,True),(2,3,False)]
    assert [r[3] for r in s]==[{1},{1,2}]
    s=list(partitions(p,2.5,1.5))
    assert [r[:3] for r in s]==[(1,1,True),(1,2,False),(2,3,False),(3,4,False)]
    assert [r[4] for r in s]==[{1,2},{2},set(),{3}]
    masks=[[k in r[3] for k in p] for r in s]
    assert [sr(base,u) for u in masks]==[None,2,1,F(2,3)]
    assert [sr(a,u) for u in masks]==[None,F(5,4),F(5,7),F(5,9)]
    assert [sr(c,u) for u in masks]==[None,None,None,1]
    x=2.
    below,above=math.nextafter(x,-math.inf), math.nextafter(x,math.inf)
    p={'a':(below,()),'b':(x,()),'c':(x,()),'d':(above,())}
    s=list(partitions(p,2.,.5))
    assert [r[3] for r in s]==[set(),{'a'},{'a','b','c'},set(p)]
    p={'q':(2.,(1.8,2.2)),'r':(4.,())}
    s=list(partitions(p,2.5,1.5))
    assert [r[1] for r in s]==[1.8,2.2,4.]
    assert [r[5] for r in s]==[set(),{'q'},set()]
    print('Exact spec cases passed: absolute LOO, ratio flag ties/zero, signed deltas, closed cutoff endpoints, adjacent binary64 RTs, ties and pooled conflicts.')


def near(actual,target,where):
    if target is None:
        assert actual is None,(where,actual,target)
        return
    value=F(actual)
    assert abs(value-target)<=abs(target)*F(1,10**12),(where,actual,str(target))


def unique(rows,key):
    by={key(r):r for r in rows}
    assert len(rows)==len(by),'Duplicate diagnostic keys'
    return by


def parse_profiles(raw,ids):
    d={}
    for row in csv.DictReader(io.StringIO(raw)):
        assert row['Name'] not in d
        d[row['Name']]=close(0 if row[k]=='removed' else row[k] for k in ids)
    return d


def inspect(directory,tolerance,small,high):
    diag=json.loads((directory/'diagnostics.json').read_bytes())
    def read(name):
        data=(directory/(name+'.zip')).read_bytes()
        assert hashlib.sha256(data).hexdigest()==diag[name+'_sha256']
        with ZipFile(io.BytesIO(data)) as z:
            meta=json.loads(z.read('manifest.json'))
            assert meta['revision']==diag['revision']
            return meta
    ref,measured=map(read,('reference','measured'))
    ids=ref['ids']
    raw=ref['inputs']
    replicas=parse_profiles(raw['reference'],ids)
    samples=parse_profiles(measured['measured'],ids)
    rows=list(replicas.values())
    base=average(rows)
    assert diag['n']==len(rows) and diag['distinct']==len(set(rows))
    peaks={}
    for row in csv.reader(io.StringIO(raw['peaks'])):
        k,rt=row[:2]
        parts=[float(member.split('@')[1]) for member in row[3].split('|')] if len(row)>3 else []
        peaks[k]=(float(rt),parts)
    assert list(peaks)==ids
    cut=float(raw['cut'])
    mask=[peaks[k][0]<cut for k in ids]
    assert mask==ref['front']
    by_name=unique(diag['loo'],lambda r:r['name'])
    assert by_name.keys()==replicas.keys()
    for name,values in zip(replicas,loo(rows,mask)):
        for key,v in zip(('SR','mean_similarity','loo_similarity'),values):
            near(by_name[name][key],v,(name,key))
    by_peak=unique(diag['peaks'],lambda r:r['id'])
    assert by_peak.keys()==peaks.keys()
    for k,col in zip(ids,zip(*rows)):
        z,mx,ratio,flags=peak(col,small,high)
        r=by_peak[k]
        assert r['zeros']==z and set(r['flags'])==flags,(k,r,flags)
        near(r['mean'],mx,(k,'mean'))
        near(r['max_ratio'],ratio,(k,'max_ratio'))
    vectors={k:tuple(map(F,fields)) for k,*fields in csv.reader(io.StringIO(raw['vectors']))}
    changes=unique(diag['changes'],lambda r:(r['kind'],F(r['t']),r['id']))
    start,end,step=map(F,raw['sweep'].split(','))
    assert step>0 and start<=end
    for col,mode in enumerate((raw['process'],'depletion','transfer')):
        t=start
        while t<=end:
            for k,expected in zip(ids,deltas(base,mode,t,[vectors[j][col] for j in ids])):
                r=changes.pop((mode,t,k))
                for field,val in zip(('imposed','closure','net'),expected):
                    near(r[field],val,(mode,t,k,field))
            t+=step
    assert not changes
    parts=list(partitions(peaks,cut,tolerance))
    assert len(parts)==len(diag['partitions'])
    for p,(l,r,lc,front,flips,invalid) in zip(diag['partitions'],parts):
        assert p['left']==l and p['right']==r and p['left_closed'] is lc,(p,l,r,lc)
        assert set(p['invalid'])==invalid
        assert set(p['front'])==front and set(p['flips'])==flips
    by_range=unique(diag['ranges'],lambda r:(r['kind'],r['name']))
    targets={('mean','Reference'):base,**{('sample',name):x for name,x in samples.items()}}
    assert by_range.keys()==targets.keys()
    for key,x in targets.items():
        r=by_range[key]
        values=[None if p[5] else sr(x,[k in p[3] for k in ids]) for p in parts]
        assert len(values)==len(r['values'])
        assert r['undefined']==sum(not p[5] and v is None for p,v in zip(parts,values))
        for i,(actual,v) in enumerate(zip(r['values'],values)):
            near(actual,v,(key,i))
        valid=[v for v in values if v is not None]
        near(r['min'],min(valid,default=None),(key,'min'))
        near(r['max'],max(valid,default=None),(key,'max'))
    print('PASS linked hashes and revision,',len(rows),'LOO rows,',len(ids),'peak diagnostics,',len(diag['changes']),'signed changes,',len(parts),'partitions,',len(targets),'ranges.')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path,nargs='?')
    parser.add_argument('--tolerance',type=float,default=1.5)
    parser.add_argument('--small',type=F,default=F('1e-6'))
    parser.add_argument('--high',type=F,default=F(2))
    args=parser.parse_args()
    counterexamples()
    if args.directory:
        inspect(args.directory,args.tolerance,args.small,args.high)
