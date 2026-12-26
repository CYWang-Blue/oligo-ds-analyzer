"""Synthetic release checks. Run python -m pytest -q beside ds_core.py.
Expected values use integer mass balance and total variation, independently
of the simulator's normalization and overlap calculations.
"""
from fractions import Fraction as F
import math
import random
import pytest
import ds_core as d

@pytest.mark.parametrize("n", [2, 3, 5, 6, 12, 16, 64])
def test_rescaled_complete_transfer(n):
    rng = random.Random(268+n)
    for _ in range(10):
        a = [rng.randint(1, 99999) for _ in range(n)]
        total = sum(a)
        loss = F(100*a[0], total)
        expected = [0, a[0]+a[1], *a[2:]]
        for scale in (1, 10000, 10000000):
            raw = [str(k*scale) for k in a]
            baseline = d.exact_percent(raw)
            for sign in (1, -1):
                def move(amount):
                    v = [-sign*amount, sign*amount] + [0]*(n-2)
                    return d.transfer(baseline, v, sign)
                x = move(loss)
                assert x[0] == 0
                assert list(x) == pytest.approx([100*k/total for k in expected], abs=1e-12)
                assert abs(sum(x)-100)<1e-10
                sr, sim = d.scores(a,x,[1]+[0]*(n-1))
                assert math.isnan(sr)
                assert abs(sim-(100-float(loss)))<1e-10
                trace = F(1,10**20)
                assert move(loss-trace)[0] == 1e-20
                with pytest.raises(d.InputError):
                    move(loss+trace)

def test_12_peak_overlap_and_partition():
    rng = random.Random(126)
    for _ in range(100):
        a,b = [[rng.randint(1,999) for _ in range(12)] for _ in range(2)]
        sr, sim = d.scores(a,b,[1]*6+[0]*6)
        tv = sum(abs(x*sum(b)-y*sum(a)) for x,y in zip(a,b))/(2*sum(a)*sum(b))
        assert abs(sim-100*(1-tv))<1e-10
        assert abs(sr-sum(b)/(2*sum(b[:6])))<1e-10
