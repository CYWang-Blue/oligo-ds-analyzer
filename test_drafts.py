"""Synthetic draft recovery through the standalone entry point."""

import io
import json
import zipfile
from pathlib import Path
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest


@pytest.fixture
def app(monkeypatch):
    exports = []

    def save(label, buf, *args):
        with zipfile.ZipFile(io.BytesIO(buf)) as z:
            exports.append({k: z.read(k) for k in z.namelist()})

    monkeypatch.setattr(st, "download_button", save)
    a = AppTest.from_file(
        str(Path(__file__).resolve().parent / "standalone/simulator.py"),
        default_timeout=30,
    ).run()
    return a, exports


def select(a, option):
    next(w for w in a.selectbox if option in w.options).select(option).run()


def edit(a, col, value):
    rows = a.text_area[0].value.splitlines()
    row = rows[1].split(",")
    row[col] = value
    rows[1] = ",".join(row)
    a.text_area[0].set_value("\n".join(rows)).run()


def blocked(a, exports, field):
    assert not a.exception and not exports and not a.get("plotly_chart")
    assert f"Row 2 · {field}" in a.error[0].value
    assert not any("Export ready" in c.value for c in a.caption)


@pytest.mark.parametrize(
    "mode", ["Uniform RSD", "Whole rows", "Count halves", "Undefined", "DS assignment"]
)
def test_switch(app, mode):
    a, exports = app
    select(a, mode)
    rsd = mode in ("Uniform RSD", "Whole rows")
    col = 6 if rsd else 3
    for token in ["", "bad", "101"]:
        exports.clear()
        edit(a, col, token)
        assert (
            not a.error
            and json.loads(exports[-1]["settings.json"])["inputs"][1][col] == token
        )
        if mode == "Undefined":
            assert len(a.get("plotly_chart")) == 1
            assert any(
                list(t.value.columns) == ["Point", "Similarity %"]
                and t.value.Point.nunique() == 14
                for t in a.dataframe
            )
        before = exports.pop()
        select(a, "Per-peak RSD" if rsd else "Manual")
        blocked(a, exports, "RSD" if rsd else "Early")
        select(a, mode)
        assert exports[-1] == before


@pytest.mark.parametrize("case", ["sweep", "theory", "merged"])
def test_recover(app, case):
    a, exports = app
    if case == "merged":
        for i in range(3):
            a.checkbox[i].check().run()
    else:
        select(a, "Count halves")
    a.radio[0].set_value(a.radio[0].options[2]).run()
    select(a, "Transfer / compensate")
    a.text_area[1].set_value("P1,-2\nP2,0\nP3,2\nP4,0").run()
    select(a, "Per-peak RSD")
    next(w for w in a.number_input if w.label == "Seed").set_value(87).run()
    active = exports[-1]
    if case == "theory":
        a.toggle[0].set_value(False).run()
    assert not a.error and not a.exception
    before = exports[-1]
    text = a.text_area[0].value
    exports.clear()
    for bad in ["-1", "unknown"]:
        edit(a, 2, bad)
        blocked(a, exports, "Measured")
    a.text_area[0].set_value(text).run()
    assert exports[-1] == before
    if case == "theory":
        a.toggle[0].set_value(True).run()
        assert exports[-1] == active
        a.toggle[0].set_value(False).run()
        edit(a, 6, "bad")
        assert not a.error
        exports.clear()
        a.toggle[0].set_value(True).run()
        blocked(a, exports, "RSD")
    if case == "merged":
        edit(a, 2, "-1")
        a.text_area[0].set_value(text.replace(",1,1,", ",0.5,1,")).run()
        cfg = json.loads(exports[-1]["settings.json"])
        assert (
            cfg["common_groups_confirmed"]
            and not cfg["merged_allocation_confirmed"]
            and cfg["early"] is None
        )
        a.checkbox[2].check().run()
        exports.clear()
        edit(a, 2, "-1")
        a.text_area[0].set_value(text.replace("P1,", "New,")).run()
        assert not exports and not a.checkbox[1].value and not a.checkbox[2].value


@pytest.mark.parametrize(
    "col,field", [(0, "ID"), (1, "Reference"), (2, "Measured"), (4, "RT"), (5, "Width")]
)
def test_required(app, col, field):
    a, exports = app
    select(a, "Undefined")
    exports.clear()
    edit(a, col, "")
    blocked(a, exports, field)
