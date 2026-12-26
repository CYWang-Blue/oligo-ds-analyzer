"""Deterministic developer checks. Expected values are in ORACLE.md."""

from fractions import Fraction as F
import numpy as np
import pytest
from streamlit.testing.v1 import AppTest
import ds_core as core


@pytest.mark.parametrize("n", [2, 3, 5, 12, 17, 64])
@pytest.mark.parametrize(
    "weight", ["0.00000000000000000001", "1.000", "9999999999999999"]
)
def test_scaled_boundary(n, weight):
    cap = F(100, n)
    epsilon = F(1, 10**27)
    areas = core.exact_percent([weight] * n)
    assert list(areas) == [cap] * n
    for sign in [-1, 1]:

        def apply(amount):
            change = sign * amount
            return core.transfer(areas, [-change, change] + [0] * (n - 2), sign)

        assert apply(cap)[0] == 0
        assert apply(cap - epsilon)[0] == float(epsilon)
        with pytest.raises(core.InputError):
            apply(cap + epsilon)


@pytest.mark.parametrize("n", [3, 12])
def test_group_and_noise_transitions(n):
    ui = AppTest.from_file("../standalone/simulator.py", default_timeout=60).run()
    ui.number_input[0].set_value(n).run()
    ui.radio[0].set_value(ui.radio[0].options[2]).run()
    for i in range(3):
        ui.checkbox[i].check().run()
    assert not ui.error and not ui.exception
    before = ui.dataframe[-1].value
    assert len(before) == 37
    ui.toggle[0].set_value(False).run()
    assert len(ui.dataframe[-1].value) == 7
    ui.toggle[0].set_value(True).run()
    assert ui.dataframe[-1].value.equals(before)
    lines = ui.text_area[0].value.splitlines()

    def edit(index, value):
        fields = lines[0].split(",")
        fields[index] = value
        lines[0] = ",".join(fields)
        ui.text_area[0].set_value("\n".join(lines)).run()
        assert not ui.exception

    edit(5, "0.17")
    assert all(c.value for c in ui.checkbox)
    edit(3, "0.25")
    assert ui.checkbox[1].value and not ui.checkbox[2].value
    assert ui.dataframe[-1].value["S/R"].isna().all()
    ui.checkbox[2].check().run()
    assert np.isfinite(ui.dataframe[-1].value["S/R"].iloc[0])
    edit(0, "newID")
    assert ui.error and not ui.checkbox[1].value and not ui.checkbox[2].value
