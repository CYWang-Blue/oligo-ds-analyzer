"""Rock-DS-20261226-01 / R3 independent release checks.
Place beside simulator.py and run python -m pytest -q test_rock_r3.py.
Uses only synthetic data. On R3 expect 3 failures and 3 passes.
"""
import numpy as np
import pytest
from streamlit.testing.v1 import AppTest
import ds_core as d


@pytest.mark.parametrize("amount", [0.23, 0.45])
def test_exhaust_early_peak(amount):
    ref = d.close([amount, 100 - amount])
    x = d.perturb(ref, "Transfer / compensate", [-amount, amount], 1)
    sr, sim = d.scores(ref, x, [1, 0])
    assert np.isnan(sr), (x, sr)
    assert x[0] == 0
    assert sim == pytest.approx(100 - amount)


def test_reconfirm_changed_group():
    u = AppTest.from_file("simulator.py", default_timeout=30).run()
    for i in range(3):
        u.checkbox[i].check().run()
    assert u.dataframe[-1].value["S/R"][0] == 1
    u.number_input[0].set_value(5).run()
    assert not u.exception
    assert not u.checkbox[1].value and not u.checkbox[2].value, "new groups need fresh confirmation"


def test_reject_actual_overdraw():
    with pytest.raises(d.InputError):
        d.perturb([0.23, 99.77], "Transfer / compensate", [-0.230001, 0.230001], 1)


def test_keep_real_small_peak():
    x = d.perturb([0.23, 99.77], "Transfer / compensate", [-0.229999, 0.229999], 1)
    np.testing.assert_allclose(x[0], 1e-6, rtol=1e-8)


def test_independent_metrics_and_saturation():
    rng = np.random.default_rng(30)
    for n in [4, 5, 6, 12, 64]:
        for _ in range(100):
            a, b = rng.dirichlet(np.ones(n), 2) * 100
            sr, sim = d.scores(a, b, np.arange(n) < n // 2)
            assert abs(sim - (100 - abs(a - b).sum() / 2)) < 1e-10
            assert abs(sr - 50 / b[:n // 2].sum()) < 1e-10
    for x in [[0, 33, 33, 34], [0, 28, 30, 42], [0, 26, 26, 48]]:
        assert d.scores([25]*4, x, [1,1,0,0])[1] == pytest.approx(75)

