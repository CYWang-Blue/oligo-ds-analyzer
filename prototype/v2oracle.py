"""Independent synthetic v2 oracle. Standard library only, no application imports.

Run python v2oracle.py for exact specification examples. Supply a directory
containing reference.zip and measured.zip for a default-fixture replay.
Validates the recorded replicate choices, not the generator's seed algorithm.
"""
import argparse
import csv
import io
import hashlib
import json
from fractions import Fraction as F
from pathlib import Path
from zipfile import ZipFile

IDS = ('P1', 'P2', 'P3', 'P4')
RT = (1, 2, 3, 4)
RAW = ((24,26,25,25), (52,48,50,50))
SAMPLE = (40,30,20,10)
LEVELS = (F(0), F(1,2), F(1))
MODES = {'tilt': 2, 'depletion': 3, 'transfer': 3}


def close(row):
    weights = tuple(map(F, row))
    if min(weights) < 0 or not sum(weights):
        raise ValueError('Invalid compositional vector')
    return tuple(100*w/sum(weights) for w in weights)


REPS = tuple(map(close, RAW))
REF = tuple(sum(c)/len(c) for c in zip(*REPS))


def scores(x, boundary=F('2.5')):
    early = sum(v for v,t in zip(x,RT) if t < boundary)
    return (F(50)/early if early else None, sum(map(min, REF, x)))


def theory(mode,t):
    if mode=='tilt':
        return close(r*(1 + t*F(2*i-3,3)) for i,r in enumerate(REF))
    if mode=='depletion':
        return close((REF[0]*(1-t), *REF[1:]))
    if mode=='transfer':
        return close((REF[0]-t/5, REF[1], REF[2]+t/5, REF[3]))
    raise ValueError(mode)


def perturb(x, source):
    return close(a*b/c for a,b,c in zip(x, REPS[source-1], REF))


def exact_examples():
    assert REF==(25,)*4 and close(map(sum,zip(*RAW)))!=REF
    assert [sum((x-m)**2 for x in col)/(len(REPS)-1)
            for col,m in zip(zip(*REPS),REF)]==[2,2,0,0]
    assert all(scores(x)==(1,99) for x in REPS)
    assert scores(close(SAMPLE))==(F(5,7),80)
    assert scores(close(SAMPLE),2)==(F(5,4),80)
    assert scores(REF,2)==(2,100)
    assert scores(REF,1)==(None,100)
    assert scores(close([0,0,50,50]))==(None,50)
    assert scores(close([0,30,30,40]))==(F(5,3),75)
    assert scores(close([0,40,30,30]))==(F(5,4),75)
    trace = F('1e-40')
    assert scores(close([trace,0,50-trace,50]))[0]==50/trace
    expected={
        'tilt': [(1,100),(F(3,2),F(250,3)),(3,F(200,3))],
        'depletion': [(1,100),(F(7,6),F(625,7)),(F(3,2),75)],
        'transfer': [(1,100),(F(500,499),F('99.9')),(F(250,249),F('99.8'))],
    }
    for mode, answers in expected.items():
        for t, pair in zip(LEVELS,answers):
            x=theory(mode,t)
            assert scores(x)==pair
            print(mode, str(t), tuple(map(str,x)), *map(str,pair))
            for source in (1,2):
                y=perturb(x,source)
                assert sum(y)==100 and min(y)>=0
    print('Exact cases passed: closure, sample variance, cutoff tie, zero, trace, saturation, 9 theories and 18 conditional profiles.')


def read(path):
    with ZipFile(path) as z:
        assert z.testzip() is None
        assert len(set(z.namelist()))==len(z.namelist())
        manifest=json.loads(z.read('manifest.json'))
        reader=csv.DictReader(io.StringIO(z.read('points.csv').decode('utf-8-sig')))
        assert reader.fieldnames == ['space','kind','name','amplitude','draw','source','SR','Similarity',*IDS], reader.fieldnames
        return manifest,list(reader)


def near(actual,expected,label):
    if expected is None:
        assert actual=='', (label,actual,'undefined')
        return
    # Compare floating exports to exact rationals, never accept accidental zero.
    value=F(actual)
    assert abs(value-expected)<=abs(expected)/10**12,(label,actual,str(expected))


def check(r,x):
    label=tuple(r[k] for k in ('kind','amplitude','draw','name'))
    assert sum(x)==100
    for key,target in zip(IDS+('SR','Similarity'),x+scores(x)):
        near(r[key],target,(label,key))
    near(str(sum(F(r[k]) for k in IDS)),F(100),label)


def replay(directory):
    mr,rows=read(directory/'reference.zip')
    ms,samples=read(directory/'measured.zip')
    assert mr['revision'] and mr['revision']==ms['revision']
    assert mr['ids']==ms['ids']==list(IDS)
    assert mr['front']==[1,1,0,0] and mr['inputs']['cut']==2.5
    assert mr['n']==2 and mr['draws']==6
    assert tuple(map(F,mr['mean_exact']))==REF
    assert mr['assumptions'] and mr['version']==ms['version']
    assert len(mr['statistics'])==4
    for i,entry in enumerate(mr['statistics']):
        near(entry['mean'],REF[i],('mean',i))
        near(F(entry['SD'])**2,F(2 if i<2 else 0),('variance',i))
        near(F(entry['RSD'])**2,F(32 if i<2 else 0),('squared RSD',i))
        near(entry['minimum'],min(r[i] for r in REPS),('minimum',i))
        near(entry['maximum'],max(r[i] for r in REPS),('maximum',i))
    def raw(table):
        parsed=csv.DictReader(io.StringIO(table))
        assert len(parsed.fieldnames)==5 and set(parsed.fieldnames)==set(('Name',*IDS))
        out={}
        for row in parsed:
            assert row['Name'] not in out
            out[row['Name']]=close(0 if row[k]=='removed' else row[k] for k in IDS)
        return out
    refs=raw(mr['inputs']['reference'])
    assert tuple(refs.values())==REPS
    expected_samples={'A':close(SAMPLE),'B':close([0,0,50,50])}
    assert raw(ms['measured'])==expected_samples
    assert 'measured' not in mr and 'measured' not in mr['inputs']
    records=[]
    seen=set()
    required={('mean',),('observed',1),('observed',2)}
    required.update((m,t,d) for m in MODES for t in LEVELS for d in range(7))
    for r in rows:
        mode=r['kind']
        space=int(F(r['space']))
        src=F(r['source'] or '0')
        if mode=='mean':
            assert space==1
            key=(mode,)
            x=REF
        elif mode=='observed':
            assert space==1 and src in (1,2)
            assert refs[r["name"]]==REPS[int(src)-1]
            key=(mode,src)
            x=REPS[int(src)-1]
        else:
            t,draw=map(F,(r['amplitude'],r['draw']))
            assert MODES[mode]==space
            key=(mode,t,draw)
            x=theory(mode,t)
            if draw:
                assert src in (1,2)
                x=perturb(x,int(src))
            else:
                assert src==0
        assert key in required and key not in seen,key
        seen.add(key)
        check(r,x)
        records.append([space,mode,r['name'],r['amplitude'],int(r['draw']),int(src) if src else '',
                        float(r['SR']) if r['SR'] else None,float(r['Similarity']),*[float(r[k]) for k in IDS]])
    revision=mr.pop('revision')
    payload=json.dumps([mr,records],sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    assert hashlib.sha256(payload).hexdigest()==revision
    assert required==seen,required-seen
    assert samples and all(s['space']=='M' and s['kind']=='sample' for s in samples)
    assert len(set(s['name'] for s in samples))==len(samples)
    assert {r['name'] for r in samples}==set(expected_samples)
    for r in samples:
        check(r,expected_samples[r['name']])
    print('PASS linked exports:',len(rows),'reference points,',len(samples),'sample points. Recomputed revision, reference statistics, all profiles, scores and conditional draws by recorded source.')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Execute without optimization to enable checks')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path,nargs='?')
    args=parser.parse_args()
    exact_examples()
    if args.directory:
        replay(args.directory)
