from fractions import Fraction as F
import csv, io, random
import pytest
import numpy as np
from prototype import model as m
import ds_core as d


def config(**changes):
    c = dict(
        peaks="P1,1,.22\nP2,2,.22",
        reference="Name,P1,P2\nX,1,3\nY,6,2",
        confirmed=False,
        cut=1.5,
        seed=42,
        noise=True,
        process="tilt",
        sweep="0,1,.5",
        vectors="P1,1,-1,-.2\nP2,1,0,.2",
    )
    return {**c, **changes}


def read(blob):
    return list(csv.DictReader(io.StringIO(m.unpack(blob)[1].decode())))


def test_mean_and_order():
    meta, _ = m.unpack(m.build(config()))
    assert meta["mean_exact"] == ["50", "50"] and meta["n"] == 2
    assert meta["statistics"][0]["SD"] == pytest.approx(25 * 2**0.5)
    assert meta["statistics"][1]["RSD"] == pytest.approx(50 * 2**0.5)
    assert read(m.evaluate(m.build(config()), "Name,P2,P1\nA,1,3"))[0]["P1"] == "75.0"


def test_zeros():
    c = config(reference="Name,P1,P2\nX,0,1", noise=True, sweep="0,0,1")
    meta, _ = m.unpack(m.build(c))
    assert meta["draws"] == 0 and meta["statistics"][0]["SD"] is None
    c["reference"] += "\nY,0,2"
    meta, _ = m.unpack(m.build(c))
    assert meta["statistics"][0]["RSD"] is None and meta["statistics"][1]["SD"] == 0
    with pytest.raises(ValueError, match="support"):
        m.build({**c, "sweep": "0,1,1", "vectors": "P1,0,0,1\nP2,0,0,-1"})
    with pytest.raises(ValueError, match="incompatible"):
        m.build(config(reference="Name,P1,P2\nX,1,0\nY,0,1", seed=0))
    assert m.build(config(reference="Name,P1,P2\nX,1,0\nY,0,1", noise=False))


@pytest.mark.parametrize(
    "token", ["0.23", "23/100", "0.22999999999999999999", "0.230001"]
)
def test_precision(token):
    c = config(
        reference="Name,P1,P2\nX,23,9977", vectors=f"P1,1,0,-{token}\nP2,1,0,{token}"
    )
    if F(token) > F("0.23"):
        with pytest.raises(ValueError, match="exceeds"):
            m.build(c)
        return
    row = read(m.build(c))[-1]
    assert float(row["P1"]) == float(F("0.23") - F(token))
    assert row["SR"] == ("" if F(token) == F("0.23") else "5e+21")


def test_long_token():
    r = random.Random(42)
    raw = "Name,P1,P2\n" + "\n".join(
        f"R{i},{r.randrange(10**11,10**12)},{r.randrange(10**11,10**12)}"
        for i in range(100)
    )
    full = str(m.baseline(m.profiles(raw, ["P1", "P2"]))[0])
    assert len(full) > 2048
    row = read(
        m.build(
            config(noise=False, reference=raw, vectors=f"P1,1,0,-{full}\nP2,1,0,{full}")
        )
    )[-1]
    assert row["P1"] == "0.0" and row["SR"] == ""


@pytest.mark.parametrize(
    "text",
    [
        "Name,P1\nA,1",
        "Name,P1,P1\nA,1,2",
        "Name,P1,P3\nA,1,2",
        "Name,P1,P2\nA,,1",
        "Name,P1,P2\nA,1,unknown",
        "Name,P1,P2\nA,-1,2",
        "Name,P1,P2\nA,0,0",
        "Name,P1,P2\nA,1,2\nA,2,3",
        "Name,P1,P2,P3\nA,1,2,3",
    ],
)
def test_missing(text):
    with pytest.raises(ValueError):
        m.evaluate(m.build(config()), text)


@pytest.mark.parametrize("name", ["Name", "series", "SR"])
def test_reserved(name):
    with pytest.raises(ValueError):
        m.design(f"{name},1,.2\nP2,2,.2")


def test_merged():
    c = config(peaks="P1,1,.22,A@.8|B@1.2\nP2,2,.22")
    with pytest.raises(ValueError, match="Confirm"):
        m.build(c)
    c["confirmed"] = True
    blob = m.build(c)
    with pytest.raises(ValueError, match="Confirm"):
        m.evaluate(blob, "Name,P1,P2\nA,1,1")
    assert m.evaluate(blob, "Name,P1,P2\nA,1,1", True)
    with pytest.raises(ValueError, match="pool spans"):
        m.build({**c, "cut": 1.2})
    with pytest.raises(ValueError):
        m.design("P1,1,.2,A@1|B@1\nB,2,.2")


def test_ties_width_display():
    assert m.partition(m.design("X,1,.1\nY,1,1"), 1) == [0, 0]
    a = m.build(config(peaks="P1,-1000,.001\nP2,1000,100"))
    b = m.build(config(peaks="P1,-1000,100\nP2,1000,.001"))
    assert m.unpack(a)[1] == m.unpack(b)[1]
    for spacing in (0.25, 4):
        x, y = d.trace([50, 50], [-1000, 1000], [0.001, 100], spacing)
        assert np.trapezoid(y, x) == pytest.approx(100)


def test_independence():
    blob = m.build(config())
    for x in ("removed", "0", "1e-40"):
        sample = m.evaluate(blob, f"Name,P2,P1\nA,1,{x}")
        assert m.unpack(sample)[0]["measured"].endswith(x)
        assert bool(read(sample)[0]["SR"]) == (x == "1e-40")
        assert blob == m.build(config())
    assert m.build(config(seed=88)) != blob
    assert m.build(config(cut=1)) != blob
    assert m.build(config(reference="Name,P1,P2\nX,2,3\nY,6,2")) != blob
