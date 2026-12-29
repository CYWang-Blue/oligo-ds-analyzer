"""Counterexamples through the unchanged v2 builder and the separate diagnostics."""

from fractions import Fraction as F
import math
import pytest
from prototype import model as m, diagnostics as g
from prototype.test_v2 import config


def asymmetric(**changes):
    return config(
        **{
            **dict(
                peaks="P1,2,.1\nP2,1,.001\nP3,3,100",
                cut=1.5,
                reference="Name,P1,P2,P3\nA,2,6,2\nB,40,20,40\nC,20,10,70",
                vectors="P1,1,-1,-.2\nP2,1,0,.2\nP3,1,0,0",
            ),
            **changes,
        }
    )


def test_absolute_and_uneven():
    r = g.report(m.build(asymmetric()))
    assert r["n"] == r["distinct"] == 3 and r["partitions"][0]["front"] == ["P2"]
    assert [q["SR"] for q in r["loo"]] == pytest.approx([5 / 6, 2.5, 5])
    assert [q["loo_similarity"] for q in r["loo"]] == pytest.approx([55, 80, 60])
    assert r["ranges"][0]["min"] == pytest.approx(5 / 3)
    assert r["peaks"][1]["flags"] == ["high ratio"]


def test_one_and_duplicates():
    r = g.report(m.build(config(reference="Name,P1,P2\nX,1,2")))
    assert r["loo"][0]["loo_similarity"] is None and r["n"] == 1
    r = g.report(m.build(config(reference="Name,P1,P2\nX,1,2\nY,2,4")))
    assert r["distinct"] == 1 and r["n"] == 2


def test_only_heldout_zero():
    r = g.report(m.build(config(reference="Name,P1,P2\nX,0,1\nY,3,1", noise=False)))
    assert [q["SR"] for q in r["loo"]] == [None, pytest.approx(2 / 3)]
    assert all(q["loo_similarity"] == 25 for q in r["loo"])


def test_trace_and_amplification():
    raw = "Name,P1,P2,P3\nX,0,0,100\nY,1e-40,0,100\nZ,0,0,100"
    blob = m.build(asymmetric(reference=raw, noise=False, sweep="0,0,1"))
    r = g.report(blob)
    p = r["peaks"]
    assert p[0]["mean"] > 0 and p[0]["mean"] == pytest.approx(1e-40 / 3, abs=0)
    assert p[0]["max_ratio"] == 3 and set(p[0]["flags"]) == {
        "small mean",
        "high ratio",
        "intermittent zero",
    }
    assert p[1]["max_ratio"] is None and p[1]["flags"] == ["no support"]
    assert g.report(blob, small=0, high=4)["peaks"][0]["flags"] == ["intermittent zero"]


def test_equal_threshold():
    r = list(g.support(["X"], {"A": (F(0),), "B": (F("2e-6"),)}, [F("1e-6")], 1e-6, 2))
    assert len(r[0]["flags"]) == 3


def test_ties_adjacent():
    rt = math.nextafter(2.0, math.inf)
    p = m.design(f"A,2,1\nB,2,2\nC,{rt!r},1")
    parts = g.partitions(p, 2.0, 0.5)
    assert [q["front"] for q in parts] == [[], ["A", "B"], ["A", "B", "C"]]
    assert parts[1]["left"] == 2 and parts[1]["right"] == rt
    assert parts[1]["left_closed"] is False


def test_endpoints():
    p = m.design("A,1,1\nB,2,1")
    assert [row["front"] for row in g.partitions(p, 1.5, 0.5)] == [[], ["A"]]
    with pytest.raises(ValueError):
        g.partitions(p, 999, 2)


def test_mixed_pool_and_missing():
    c = config(peaks="P1,1,.1,A@.9|B@1.2\nP2,2,.1", confirmed=True)
    blob = m.build(c)
    measured = m.evaluate(blob, "Name,P2,P1\nY,1,removed\nZ,1,0", True)
    r = g.report(blob, measured, 1)
    assert [q["invalid"] for q in r["partitions"]] == [[], ["P1"], [], []]
    assert r["ranges"][0]["values"] == [None, None, 1, 0.5]
    assert r["ranges"][0]["undefined"] == 1
    assert (
        r["ranges"][1]["values"] == r["ranges"][2]["values"] == [None, None, None, 0.5]
    )
    assert r["ranges"][1]["undefined"] == 2


@pytest.mark.parametrize(
    "text",
    [
        "Name,P1,P3\nS,0,1",
        "Name,P1\nS,1",
        "Name,P1,P2,P3\nS,0,1,2",
        "Name,P1,P2\nS,1,unknown",
    ],
)
def test_wrong_ids_and_unknown(text):
    with pytest.raises(ValueError):
        m.evaluate(m.build(config()), text)


def test_unchanged_and_link():
    c = asymmetric()
    blob = m.build(c)
    sample = m.evaluate(blob, "Name,P3,P1,P2\nX,3,1,2")
    first = g.report(blob, sample, 0.6)
    other = g.report(blob, m.evaluate(blob, "Name,P1,P2,P3\nY,5,3,2"), 0.6)
    for field in [
        "revision",
        "reference_sha256",
        "peaks",
        "loo",
        "changes",
        "partitions",
    ]:
        assert first[field] == other[field]
    assert first["measured_sha256"] != other["measured_sha256"]
    assert blob == m.build(c)
    with pytest.raises(ValueError):
        g.report(m.build({**c, "seed": 100}), sample)


def test_asymmetric_theory_changes():
    r = g.report(m.build(asymmetric()))
    at_one = [row for row in r["changes"] if row["t"] == "1"]
    assert any(v["closure"] for v in at_one if v["kind"] == "tilt")
    assert [v["imposed"] for v in at_one if v["kind"] == "transfer"] == [-0.2, 0.2, 0]
    for v in at_one:
        assert v["net"] == pytest.approx(v["imposed"] + v["closure"])
        if v["kind"] == "transfer":
            assert v["closure"] == 0


def test_overflow_separate_from_zero():
    parts = g.partitions(m.design("X,1,.1\nY,2,.1"), 1.5, 1.0)
    r = g.sensitivity(parts, ["X", "Y"], "Trace", "sample", [F("1e-308"), F(100)])
    assert r["overflow_indices"] == [1] and r["undefined"] == 1 and r["min"] == 0.5


def test_underflow_diagnostics_only():
    c = config(process="local", noise=False, vectors="P1,1e-400,0,0\nP2,0,0,0")
    blob = m.build(c)
    with pytest.raises(ValueError, match="precision"):
        g.report(blob)
    assert blob == m.build(c)
    c["vectors"] = c["vectors"].replace("1e-400", "1e-40")
    assert g.report(m.build(c))["changes"][2]["imposed"] == pytest.approx(
        2.5e-39, abs=0
    )


def test_all_undefined_valid_ranges():
    blob = m.build(config())
    sample = m.evaluate(blob, "Name,P1,P2\nX,0,1")
    q = g.report(blob, sample, 0.5)["ranges"][1]
    assert q["undefined"] == 2 and q["min"] is None and q["max"] is None
