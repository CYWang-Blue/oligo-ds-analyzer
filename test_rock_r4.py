"""Synthetic R4 review. Run beside simulator.py with pytest."""
import numpy as np
import pytest
from streamlit.testing.v1 import AppTest

@pytest.mark.parametrize("raw,pp", [
    ([0.23, 64.18, 35.59], 0.23),
    ([0.02, 64.07, 35.91], 0.02),
    ([23, 9977], 0.23),
    ([0.23, 99.77], 0.23),
])
def test_exact_transfer_from_input(raw, pp):
    u = AppTest.from_file("simulator.py", default_timeout=45).run()
    u.number_input[0].set_value(len(raw)).run()
    u.text_area[0].set_value("\n".join(
        f"P{i+1},{x},{x},{int(i==0)},{i+1},0.22,1"
        for i,x in enumerate(raw))).run()
    u.radio[0].set_value(u.radio[0].options[2]).run()
    u.selectbox[1].select("Transfer / compensate").run()
    u.toggle[0].set_value(False).run()
    u.text_area[-1].set_value("\n".join(
        f"P{i+1},{x}" for i,x in enumerate([-pp,pp]+[0]*(len(raw)-2)))).run()
    assert not u.exception
    assert not u.error, [e.value for e in u.error]
    row = u.dataframe[-1].value.iloc[-1]
    assert row["Amplitude"] == 1
    assert np.isnan(row["S/R"]), (row["Area_P1"],row["S/R"])
    assert row["Area_P1"] == 0
    assert row["Similarity %"] == pytest.approx(100-pp)
