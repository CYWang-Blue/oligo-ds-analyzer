"""Check the isolated example against exact arithmetic and existing theory."""

from fractions import Fraction as F
import pytest
from prototype import diagnostics as diag, model
from prototype.test_v2 import config
from prototype.interpretation import guide


def test_guide_is_separate():
    ref = model.build(config())
    data = diag.report(ref)
    assert data["interpretation"] == guide()
    assert len(data["changes"]) == 18
    assert {r["id"] for r in data["changes"]} == {"P1", "P2"}
    assert "interpretation" not in model.unpack(ref)[0]
    assert ref == model.build(config())


def test_explanatory_limits():
    g = guide()
    for k, terms in {
        "within_group": [
            "S/R = 1",
            "99%",
            "98%",
            "pairwise",
            "no independent validation",
        ],
        "divider": [
            "2.5 ± 1.5",
            "no peak is Front",
            "P4 stays Tail",
            "steps",
            "no method tolerance",
        ],
        "matching": [
            "divider",
            "RT drift",
            "reference ID",
            "elution order",
            "Uncertain matches",
            "missing IDs",
        ],
        "noise": [
            "multiplicative",
            "neither model nor correct",
            "additive",
            "LOD",
            "saturation",
            "no acceptance threshold",
        ],
    }.items():
        assert all(term in g[k] for term in terms)


def test_exact_example_and_balanced_transfer():
    q = {k: list(map(F, v)) for k, v in guide()["example"]["exact"].items()}
    base = q["Reference (%)"]
    raw = q["Before closure (%)"]
    norm = q["Normalized (%)"]
    assert base == [25] * 4 and raw == [0, 25, 25, 25]
    assert norm == [100 * x / sum(raw) for x in raw]
    a, b, c = [q[k + " (pp)"] for k in ("Imposed", "Closure", "Net")]
    assert [sum(x) for x in [a, b, c]] == [-25, 25, 0]
    for i in range(4):
        assert a[i] == raw[i] - base[i]
        assert b[i] == norm[i] - raw[i]
        assert a[i] + b[i] == c[i] == norm[i] - base[i]
    settings = dict(
        process="tilt",
        sweep="1,1,1",
        vectors="P1,1,-1,-.2\nP2,1,0,0\nP3,1,0,.2\nP4,1,0,0",
    )
    actual = list(diag.changes(settings, ["P1", "P2", "P3", "P4"], base))
    for field, expected in zip(["imposed", "closure", "net"], [a, b, c]):
        assert [v[field] for v in actual if v["kind"] == "depletion"] == pytest.approx(
            list(map(float, expected))
        )
    transfer = [v for v in actual if v["kind"] == "transfer"]
    assert [v["net"] for v in transfer] == [-0.2, 0, 0.2, 0]
    assert all(v["closure"] == 0 and v["net"] == v["imposed"] for v in transfer)
