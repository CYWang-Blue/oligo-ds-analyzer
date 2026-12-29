"""Synthetic regression checks. Run from the v2 root with python -m pytest."""
from prototype import diagnostics as diag
from fractions import Fraction as F
from random import Random


def test_leave_one_out_independent():
    r=Random(29)
    count=0
    for n in [2,4,12,64]:
     for m in [1,2,3,6,9]:
      raw=[[r.randrange(1,10000) for _ in range(n)] for _ in range(m)]
      rows=[[F(100*x,sum(a)) for x in a] for a in raw]
      mean=[sum(col)/m for col in zip(*rows)]
      out=diag.loo(dict(enumerate(rows)),mean,[int(i<n//2) for i in range(n)])
      for j,row in enumerate(rows):
       def overlap(ref):
        return float(100-sum(abs(x-y) for x,y in zip(row,ref))/2)
       assert abs(out[j]['mean_similarity']-overlap(mean))<1e-10
       assert abs(out[j]['SR']-float(50/sum(row[:n//2])))<1e-10
       if m==1:assert out[j]['loo_similarity'] is None
       else:
        rest=rows[:j]+rows[j+1:]
        assert abs(out[j]['loo_similarity']-overlap([sum(c)/(m-1) for c in zip(*rest)]))<1e-10
       count+=1
    assert count == 84


def test_divider_and_pooled_groups():
    r=Random(29)
    count=0
    for trial in range(100):
     peaks={k:(r.randrange(1,6),1,{'pool':r.randrange(1,6)} if k%5==0 else {}) for k in range(12)}
     parts=diag.partitions(peaks,3,2)
     for i in range(17):
      cut=1+i/4
      matches=[p for p in parts if (p['left']<cut or (p['left']==cut and p['left_closed'])) and cut<=p['right']]
      assert len(matches)==1
      for k,(x,_,pool) in peaks.items():
       side=[t<cut for t in (x,*pool.values())]
       assert (k in matches[0]['front'])==all(side)
       assert (k in matches[0]['invalid'])==(any(side) and not all(side))
      count+=1
    assert count == 1700
