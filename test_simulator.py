import numpy as np
import pytest
from streamlit.testing.v1 import AppTest
import ds_core as d

a = np.full(4, 25.0)
e = [1, 1, 0, 0]


@pytest.mark.parametrize(
    "delta,sr,sim",
    [
        ([0] * 4, 1, 100),
        ([-0.2, 0.2, 0, 0], 1, 99.8),
        ([-0.2, 0, 0.2, 0], 50 / 49.8, 99.8),
        ([-0.2, 0.2, 0.2, -0.2], 1, 99.6),
        ([-0.4, 0.4, 0, 0], 1, 99.6),
    ],
)
def test_transfer(delta, sr, sim):
    x = d.perturb(a, "Transfer / compensate", delta, 1)
    np.testing.assert_allclose(x, a + delta)
    np.testing.assert_allclose(d.scores(a, x, e), [sr, sim])


def test_loss():
    ref = [10, 40, 25, 25]
    x = d.perturb(ref, "Local factors", [-1, 0, 0, 0], 1)
    np.testing.assert_allclose(d.scores(ref, x, e), [1.125, 90])
    assert np.isnan(d.scores(a, [0, 0, 1, 1], e)[0])
    assert np.isnan(d.scores(a, a, None)[0])
    for bad in [[1, -1], [0, 0], [None, 1], [1, np.inf]]:
        with pytest.raises(ValueError):
            d.close(bad)
    with pytest.raises(ValueError):
        d.perturb(a, "Local factors", [-1] * 4, 1)
    for merged in [True, False]:
        with pytest.raises(ValueError):
            d.partition("Count halves", [1] * 3, None, merged)
    assert d.partition("Count halves", [1] * 3, "Late", False).tolist() == [1, 0, 0]


def test_display():
    for spacing, width, rt in [
        (1, [0.2] * 4, [1, 2, 3, 4]),
        (0.2, [0.1, 0.4, 0.5, 0.8], [1, 1, 3, 5]),
    ]:
        x, y = d.trace(a, rt, width, spacing)
        assert np.trapezoid(y, x) == pytest.approx(100, abs=0.01)
        assert d.scores(a, a, e) == (1, 100)


def test_noise():
    rows = d.draw(a, [1] * 4, 30, np.random.default_rng(11))
    np.testing.assert_allclose(rows.sum(1), 100)
    assert (rows >= 0).all()
    assert np.isnan(d.summary(rows[:1])["SD"]).all()
    assert np.isnan(d.summary(np.array([[0.0, 1.0], [0.0, 1.0]]))["RSD"][0])
    assert len(list(d.scenarios([a], False, 1, 2))) == 1
    for actual in [None, rows]:

        def run():
            return np.array([x for _, _, x in d.scenarios([a], True, 1, 2, actual)])

        assert run().shape == (7, 4)
        np.testing.assert_array_equal(run(), run())
    for _, _, x in d.scenarios([a], True, 0, 2):
        np.testing.assert_allclose(a, x)


def test_ps():
    m = [(s, i * 12 // 16, int(i < 8)) for i, s in enumerate(d.states(4))]
    ref = np.bincount([k for _, k, _ in m]) * 100 / 16
    for model in ["Independent", "Prior split", "Equal split"]:
        x, p, w = d.chemistry(ref, [0.5] * 4, [0] * 4, 0, m, model)
        np.testing.assert_allclose(x, ref)
        np.testing.assert_allclose(p, ref)
        assert w @ ref == 50
    with pytest.raises(ValueError):
        d.chemistry(ref, [0.5] * 4, [0] * 4, 0, m[:-1], model)
    wrong = m.copy()
    wrong[1] = (m[1][0], 1, 1)
    assert not np.allclose(
        d.chemistry(ref, [0.5] * 4, [0] * 4, 0, wrong, "Independent")[0], ref
    )


def app():
    return AppTest.from_file("simulator.py", default_timeout=30).run()


def test_entry():
    ui = app()
    assert not ui.exception and len(ui.dataframe[-1].value) == 14
    for space in ui.radio[0].options[1:]:
        ui.radio[0].set_value(space).run()
        ui.number_input[-2].set_value(77).run()
        before = ui.dataframe[-1].value
        assert len(before) == 37
        ui.toggle[0].set_value(False).run()
        assert len(ui.dataframe[-1].value) == 7
        ui.toggle[0].set_value(True).run()
        assert before.equals(ui.dataframe[-1].value)
    ui.button[0].click().run()
    assert len(ui.dataframe[-1].value) == 14


def test_groups():
    ui = app()
    ui.checkbox[0].check().run()
    assert ui.error
    ui.checkbox[1].check().run()
    assert ui.dataframe[-1].value["S/R"].isna().all()
    ui.checkbox[2].check().run()
    assert ui.dataframe[-1].value["S/R"][0] == 1


def test_ps_entry():
    ui = app()
    ui.number_input[0].set_value(12).run()
    ui.radio[0].set_value(ui.radio[0].options[1]).run()
    ui.selectbox[1].select("PS model").run()
    assert not ui.error and not ui.exception
    assert any("Nonzero independent residual" in item.value for item in ui.warning)
    assert any("No unique inverse" in item.value for item in ui.warning)
    assert len(ui.dataframe[-1].value) == 37
    ui.selectbox[0].select("DS assignment").run()
    assert not ui.exception and not ui.error


def test_actual():
    ui = app()
    ui.selectbox[-1].select("Whole rows").run()
    ui.text_area[-1].set_value("P2,P1,P3,P4\n30,20,25,25\n10,40,20,30").run()
    assert not ui.exception
    assert ui.dataframe[-1].value.Area_P1.tolist() == [25, 25, 25, 20, 40]
    ui.text_area[-1].set_value("P1,P3,P4\n10,20,30").run()
    assert ui.error


def test_unknown():
    ui = app()
    raw = ui.text_area[0].value
    ui.text_area[0].set_value(raw.replace("25.0,25.0", "25.0,unknown", 1)).run()
    assert ui.error
    ui.text_area[0].set_value(raw.replace("25.0,25.0", "25.0,removed", 1)).run()
    assert ui.dataframe[-1].value.Area_P1[1] == 0


@pytest.mark.parametrize(
    "mode,expected",
    [
        ("Direct target", [100, 0, 0, 0]),
        ("Global tilt", [0, 100 / 6, 100 / 3, 50]),
        ("Local factors", [0, 100 / 3, 100 / 3, 100 / 3]),
        ("Transfer / compensate", [24, 26, 25, 25]),
    ],
)
def test_space_two(mode, expected):
    ui = app()
    ui.radio[0].set_value(ui.radio[0].options[1]).run()
    ui.selectbox[1].select(mode).run()
    assert not ui.exception and not ui.error
    rows = ui.dataframe[-1].value
    np.testing.assert_allclose(
        rows[rows.Series == "Theory"].filter(regex="^Area_").iloc[-1], expected
    )
    if mode == "Transfer / compensate":
        ui.text_area[-1].set_value("P4,-0.2\nP1,-0.2\nP3,0.2\nP2,0.2").run()
        rows = ui.dataframe[-1].value
        np.testing.assert_allclose(
            rows[rows.Series == "Theory"].filter(regex="^Area_").iloc[-1],
            [24.8, 25.2, 25.2, 24.8],
        )
        ui.text_area[-1].set_value("P4,0\nP1,-1\nP3,0\nP2,0").run()
        assert ui.error


@pytest.mark.parametrize("source", ["Uniform RSD", "Per-peak RSD", "Whole rows"])
def test_sweep(source):
    ui = app()
    ui.radio[0].set_value(ui.radio[0].options[2]).run()
    for control, value in zip(ui.number_input[1:5], [0.1, 0.7, 0.2, 197]):
        control.set_value(value)
    ui.selectbox[-1].select(source).run()
    if source == "Whole rows":
        ui.text_area[-1].set_value("P1,P2,P3,P4\n10,20,30,40\n40,30,20,10").run()
    if source == "Uniform RSD":
        ui.number_input[-1].set_value(2.5).run()
    if source == "Per-peak RSD":
        ui.text_area[0].set_value(
            "\n".join(
                row.rsplit(",", 1)[0] + "," + str(i)
                for i, row in enumerate(ui.text_area[0].value.splitlines())
            )
        ).run()
    assert not ui.error and not ui.exception
    rows = ui.dataframe[-1].value
    assert rows.Amplitude.dropna().unique().tolist() == [0.1, 0.3, 0.5, 0.7]
    if source == "Per-peak RSD":
        np.testing.assert_allclose(
            rows.filter(regex="^Area_").iloc[3:9],
            d.draw([0.9, 1, 1, 1], [0, 1, 2, 3], 6, np.random.default_rng(197)),
        )
    ui.toggle[0].set_value(False).run()
    assert len(ui.dataframe[-1].value) == 6
    ui.toggle[0].set_value(True).run()
    assert ui.selectbox[-1].value == source
    assert ui.dataframe[-1].value.equals(rows)


@pytest.mark.parametrize(
    "rt,width,spacing",
    [
        ([-1000, 1000], [0.001, 100], 3),
        ([0, 0.01], [1, 0.09], 1),
        ([1000, 1000], [0.001, 100], 0.1),
    ],
)
def test_extreme_display(rt, width, spacing):
    for weights in ([100, 0], [0, 100], [99, 1]):
        grid, signal = d.trace(weights, rt, width, spacing)
        assert np.trapezoid(signal, grid) == pytest.approx(100, abs=1e-9)


def test_mixed_ds_allocation():
    ui = app()
    ui.selectbox[0].select("DS assignment").run()
    mapping = ui.text_area[-1]
    mapping.set_value(mapping.value.replace("RRRR,P1,1", "RRRR,P1,0")).run()
    assert ui.dataframe[-1].value["S/R"].isna().all()
    ui.checkbox[-1].check().run()
    assert ui.dataframe[-1].value["S/R"].iloc[0] == pytest.approx(50 / 43.75)
    ui.checkbox[-1].uncheck().run()
    assert ui.dataframe[-1].value["S/R"].isna().all()


def test_pending_group_keeps_variation():
    ui = app()
    ui.selectbox[-1].select("Whole rows").run()
    ui.text_area[-1].set_value("P1,P2,P3,P4\n1,2,3,4\n4,3,2,1").run()
    ui.checkbox[0].check().run()
    assert ui.error
    ui.checkbox[1].check().run()
    assert ui.selectbox[-1].value == "Whole rows"
    assert len(ui.dataframe[-1].value) == 5


def test_standalone_dependencies():
    from pathlib import Path

    root = Path(__file__).resolve().parent
    assert (root / "standalone/requirements.txt").read_bytes() == (
        root / "requirements-simulator.txt"
    ).read_bytes()


def test_standalone_session():
    ui = AppTest.from_file("standalone/simulator.py", default_timeout=60).run()
    assert not ui.exception and len(ui.dataframe[-1].value) == 14
    ui.radio[0].set_value(ui.radio[0].options[2]).run()
    assert not ui.exception and len(ui.dataframe[-1].value) == 37
    ui.button[0].click().run()
    assert not ui.exception and len(ui.dataframe[-1].value) == 14


def test_conditional_export_notes():
    from export_notes import interpretation, readme

    run = dict(mode="PS model", mapping=[], early=None, enabled=False, merged=True)
    off = interpretation(run)
    assert "Theory only" in readme(off)
    assert {"chemistry", "unallocated", "grouping"} <= off["cautions"].keys()
    assert "six_draws" not in off["cautions"]
    run.update(enabled=True, source="Whole rows", early=[1, 0])
    on = interpretation(run)
    assert "resampled with replacement" in on["assumptions"]["noise"]
    assert "six_draws" in on["cautions"] and "unallocated" not in on["cautions"]
    run.update(mode="Analytical", source="Per-peak RSD", merged=False)
    analytical = interpretation(run)
    assert "six_draws" not in analytical["cautions"]
    assert "lognormal" in analytical["assumptions"]["noise"]


@pytest.mark.parametrize("amount", [1e-200, 1e-30, 1e-12, 0.23, 0.45, 25.0, 99.0])
@pytest.mark.parametrize("sign", [-1, 1])
def test_transfer_adjacent_amounts(amount, sign):
    ref = d.close([amount, 100 - amount])

    def move(v):
        return d.perturb(ref, "Transfer / compensate", [-sign * v, sign * v], sign)

    np.testing.assert_array_equal(move(amount), [0, 100])
    assert 0 < move(np.nextafter(amount, 0.0))[0] < amount
    with pytest.raises(d.InputError):
        move(np.nextafter(amount, np.inf))


def test_decimal_step_and_trace_peak():
    out = d.perturb([0.3, 99.7, 1e-80], "Transfer / compensate", [-0.1, 0.1, 0], 3)
    assert out[0] == 0 and out[2] == 1e-80
    assert np.isfinite(d.scores(out, out, [0, 0, 1])[0])


def test_edit_confirmation_scope():
    ui = app()
    for i in range(3):
        ui.checkbox[i].check().run()
    original = ui.text_area[0].value
    ui.text_area[0].set_value(original.replace("0.22", "0.32")).run()
    assert all(c.value for c in ui.checkbox)
    changed = original.replace("25.0,1,1,", "25.0,0.5,1,")
    assert changed != original
    ui.text_area[0].set_value(changed).run()
    assert ui.checkbox[1].value and not ui.checkbox[2].value
    assert ui.dataframe[-1].value["S/R"].isna().all()
    ui.checkbox[2].check().run()
    assert ui.dataframe[-1].value["S/R"][0] == pytest.approx(50 / 37.5)
    ui.text_area[0].set_value(changed.replace("P1,", "Other,")).run()
    assert ui.error and not ui.checkbox[1].value and not ui.checkbox[2].value
    ui.text_area[0].set_value(changed).run()
    assert ui.error and not ui.checkbox[1].value


def test_mapping_reconfirmation():
    ui = app()
    ui.selectbox[0].select("DS assignment").run()
    raw = ui.text_area[-1].value.replace("RRRR,P1,1", "RRRR,P1,0")
    ui.text_area[-1].set_value(raw).run()
    for i in range(4):
        ui.checkbox[i].check().run()
    assert ui.dataframe[-1].value["S/R"].notna().all()
    ui.text_area[-1].set_value(raw.replace("RRRS,P1,1", "RRRS,P1,0")).run()
    assert (
        ui.checkbox[1].value and not ui.checkbox[2].value and not ui.checkbox[3].value
    )
    assert ui.dataframe[-1].value["S/R"].isna().all()
    ui.checkbox[2].check().run()
    ui.checkbox[3].check().run()
    ui.text_area[-1].set_value(raw.replace("RRRR,P1,0", "RRRR,P2,0")).run()
    assert ui.error and not ui.checkbox[1].value and not ui.checkbox[2].value


@pytest.mark.parametrize(
    "raw,pp",
    [
        ([".2300", "64.180", "35.59"], ".23"),
        (["23", "9977"], ".23"),
        ([".02", "64.07", "35.91"], ".02"),
        (["1", "2"], "100/3"),
        (["1.000"] * 12, "25/3"),
        (["1e-2", "2.00", "0.99"], "1/3"),
    ],
)
@pytest.mark.parametrize("sign", [-1, 1])
def test_exact_normalization(raw, pp, sign):
    percent = d.exact_percent(raw)
    assert percent[0] == d.number(pp)
    for _ in range(10):
        assert percent == d.exact_percent(percent)
    amount = sign * percent[0]
    out = d.transfer(percent, [-amount, amount] + [0] * (len(raw) - 2), sign)
    assert out[0] == 0
    sr, sim = d.scores(d.as_percent_float(percent), out, [1] + [0] * (len(raw) - 1))
    assert np.isnan(sr) and sim == pytest.approx(100 - float(percent[0]))


def test_literal_precision():
    p = d.exact_percent(["1", "2"])
    low = d.number("33.33333333333333333333")
    assert d.transfer(p, [-low, low], 1)[0] > 0
    high = d.number("33.33333333333333333334")
    with pytest.raises(d.InputError):
        d.transfer(p, [-high, high], 1)
    with pytest.raises(d.InputError):
        d.transfer(p, [-low, high], 1)
    assert d.transfer_steps(-0.3, 0.3, 0.1)[3] == 0
    assert d.transfer_steps(0.1, 0.3, 0.1)[-1] == d.number(".3")
    for bad in ("1/0", "nan", "1e999999"):
        with pytest.raises(d.InputError):
            d.number(bad)


def test_exact_fraction_entry():
    ui = AppTest.from_file("standalone/simulator.py", default_timeout=60).run()
    ui.number_input[0].set_value(2).run()
    ui.text_area[0].set_value("P1,1,2,1,1,.2,1\nP2,2,5,0,2,.2,1").run()
    ui.radio[0].set_value(ui.radio[0].options[2]).run()
    ui.selectbox[1].select("Transfer / compensate").run()
    ui.text_area[-1].set_value("P2,100/3\nP1,-100/3").run()
    assert not ui.exception and not ui.error
    row = ui.dataframe[-1].value.iloc[-7]
    assert row.Area_P1 == 0 and np.isnan(row["S/R"])
