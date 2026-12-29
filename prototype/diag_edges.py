"""Diagnostic model counterexamples against independent stdlib functions. Run from project root."""
from fractions import Fraction as F
from math import nextafter, inf
import os,sys
sys.path.insert(0,os.getcwd())
import diag_oracle as o
from prototype import diagnostics as diag, model


def check_rows(raw):
    ref={f"r{i}":o.close(row) for i,row in enumerate(raw)}
    rows=list(ref.values())
    mean=o.average(rows)
    mask=[1,1,0,0]
    for actual,expected in zip(diag.loo(ref,mean,mask),o.loo(rows,mask)):
        for k,x in zip(("SR","mean_similarity","loo_similarity"),expected):o.near(actual[k],x,k)
    peaks=list(diag.support(["A","B","C","D"],ref,mean,1e-6,2))
    for col,r in zip(zip(*rows),peaks):
        zeros,m,ratio,flags=o.peak(col)
        assert zeros==r["zeros"] and set(r["flags"])==flags
        o.near(r["mean"],m,"mean")
        o.near(r["max_ratio"],ratio,"max_ratio")


def check_partition(raw,cut,tol):
    peaks=model.design(raw)
    simple={k:(rt,tuple(parts.values())) for k,(rt,w,parts) in peaks.items()}
    expected=list(o.partitions(simple,cut,tol))
    actual=diag.partitions(peaks,cut,tol)
    assert len(actual)==len(expected)
    for got,(left,right,closed,front,flips,invalid) in zip(actual,expected):
        assert (got["left"],got["right"],got["left_closed"])==(left,right,closed)
        assert (set(got["front"]),set(got["flips"]),set(got["invalid"]))==(front,flips,invalid)
    row=o.close(range(1,len(peaks)+1))
    results=diag.sensitivity(actual,list(peaks),"Reference","mean",row)
    for i,(_,_,_,front,flips,invalid) in enumerate(expected):
        expected_sr=None if invalid else o.sr(row,[k in front for k in peaks])
        o.near(results["values"][i],expected_sr,"SR")
        assert (i in results["zero_front_indices"]) == (expected_sr is None and not invalid)


for raw in [[[40,30,20,10]],[[40,30,20,10],[10,20,30,40]],[[40,30,20,10],[0,0,50,50]],
            [[0,0,F("1e-40"),100-F("1e-40")],[0,F("0.000002"),F("1e-40"),100-F("0.000002")-F("1e-40")]]]:
    check_rows(raw)
for t in [0,.5,1.5]:
    check_partition("P1,1,.1\nP2,2,.1\nP3,3,.1\nP4,4,.1",2.5,t)
check_partition(f"A,{nextafter(2.,-inf)},.1\nB,2,.1\nC,2,.1\nD,{nextafter(2.,inf)},.1",2.,.5)
check_partition("P,2,.2,x@1.8|y@2.2\nQ,4,.1",2.5,1.5)
check_partition("P,1.5,.2,x@1.8|y@2.2\nQ,4,.1",2.5,1.5)
mean=o.close([40,30,20,10])
ids=["A","B","C","D"]
for process in ["tilt","local","target"]:
    c=dict(process=process,sweep="0,1,0.5",vectors="A,1,-1,-40\nB,2,0,0\nC,3,0,40\nD,4,0,0")
    for r in diag.changes(c,ids,mean):
        v={"tilt":[],"local":[1,2,3,4],"target":[1,2,3,4],"depletion":[-1,0,0,0],"transfer":[-40,0,40,0]}[r["kind"]]
        expected=o.deltas(mean,r["kind"],F(r["t"]),v)[ids.index(r["id"])]
        for k,x in zip(("imposed","closure","net"),expected):o.near(r[k],x,k)
print("PASS 4 LOO/support fixtures, 6 RT fixtures with pool/adjacent/tie checks, 108 theory changes from asymmetric baseline.")
