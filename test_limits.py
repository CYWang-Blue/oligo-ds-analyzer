"""External counterexamples, kept as synthetic regression cases."""

import numpy as np
import pytest
from streamlit.testing.v1 import AppTest
import ds_core as d


def test_unrepresentable_ratio():
    x = d.as_percent_float(d.exact_percent(["1e-310", "1"]))
    assert x[0] > 0
    with pytest.raises(d.InputError, match="supported numeric range"):
        d.scores(x, x, [1, 0])
    assert x[0] > 0


@pytest.mark.parametrize("seed", [0, 1, 42])
def test_incompatible_support(seed):
    rows = np.array([[0.0, 100.0], [100.0, 0.0]])
    with pytest.raises(d.InputError, match="incompatible with the theoretical profile"):
        list(d.scenarios([np.array([100.0, 0.0])], True, None, seed, rows))


@pytest.mark.parametrize("trace", ["1e-20", "1e-40"])
def test_representable_ratio(trace):
    x = d.as_percent_float(d.exact_percent([trace, "1"]))
    assert d.scores(x, x, [1, 0])[0] == pytest.approx(0.5 / float(trace))


def test_zero_and_unknown():
    x = [0, 100]
    for partition in ([1, 0], None):
        assert np.isnan(d.scores(x, x, partition)[0])


def test_standalone_range_error():
    ui = AppTest.from_file("standalone/simulator.py", default_timeout=60).run()
    ui.number_input[0].set_value(2).run()
    ui.text_area[0].set_value("P1,1e-310,1e-310,1,1,0.22,1\nP2,1,1,0,2,0.22,1").run()
    assert not ui.exception
    assert any("supported numeric range" in item.value for item in ui.error)
    assert not ui.get("download_button")


@pytest.mark.parametrize("weight", ["1e-129", "1e-310"])
def test_copy_exact(weight):
    p = d.exact_percent([weight, "1"])
    text = str(p[0])
    assert len(text) > 128
    assert d.transfer(p, [d.number("-" + text), d.number(text)], 1)[0] == 0


def test_hypothesis_only():
    ui = AppTest.from_file("standalone/simulator.py", default_timeout=60).run()
    ui.selectbox[0].select("DS assignment").run()
    assert ui.dataframe[-1].value["S/R"].iloc[0] == 1
    box = ui.text_area[-1]
    box.set_value(
        "\n".join(row.rsplit(",", 1)[0] + ",0.5" for row in box.value.splitlines())
    ).run()
    assert ui.dataframe[-1].value["S/R"].isna().all()
    ui.checkbox[-1].check().run()
    assert ui.dataframe[-1].value["S/R"].iloc[0] == 1
    assert not ui.checkbox[0].value


def test_whole_text(monkeypatch):
    import streamlit as st
    from io import BytesIO
    from zipfile import ZipFile
    import json

    captured = []
    monkeypatch.setattr(
        st, "download_button", lambda label, data, *args: captured.append(data)
    )
    ui = AppTest.from_file("standalone/simulator.py", default_timeout=60).run()
    ui.selectbox[-1].select("Whole rows").run()
    ui.text_area[-1].set_value("P2,P1,P3,P4\n9007199254740993,1.00,2,3").run()
    assert not ui.exception and not ui.error
    with ZipFile(BytesIO(captured[-1])) as z:
        entry = json.loads(z.read("settings.json"))["sample_replicates"]
    assert entry.get("input_text_rows") == [
        ["9007199254740993", "1.00", "2", "3"]
    ], entry


def test_fraction_limits():
    for text in ["1" * 129, "1/" + "9" * 2047]:
        with pytest.raises(d.InputError):
            d.number(text)
    p = d.exact_percent(["1e-129", "1"] + ["1e-200"] * 62)
    assert d.number("-" + str(p[0])) == -p[0]


def test_long_fraction_standalone():
    ui = AppTest.from_file("standalone/simulator.py", default_timeout=60).run()
    ui.number_input[0].set_value(2).run()
    ui.radio[0].set_value(ui.radio[0].options[2]).run()
    ui.selectbox[1].select("Transfer / compensate").run()
    ui.toggle[0].set_value(False).run()
    ui.text_area[0].set_value("P1,1e-129,1e-129,1,1,.2,1\nP2,1,1,0,2,.2,1").run()
    token = next(
        frame.value.iloc[0]["Exact reference %"]
        for frame in ui.dataframe
        if "Exact reference %" in frame.value
    )
    ui.text_area[-1].set_value(f"P1,-{token}\nP2,{token}").run()
    assert not ui.error and not ui.exception
    row = ui.dataframe[-1].value.iloc[-1]
    assert row.Area_P1 == 0 and np.isnan(row["S/R"])


def test_whole_support_standalone():
    ui = AppTest.from_file("standalone/simulator.py", default_timeout=60).run()
    ui.number_input[0].set_value(2).run()
    ui.radio[0].set_value(ui.radio[0].options[2]).run()
    ui.selectbox[1].select("Direct target").run()
    ui.selectbox[-1].select("Whole rows").run()
    ui.text_area[-1].set_value("P1,P2\n0,100\n100,0").run()
    assert not ui.exception
    assert any(
        "incompatible with the theoretical profile" in item.value for item in ui.error
    )
    assert not ui.get("download_button")
