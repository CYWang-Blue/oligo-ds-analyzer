"""Streamlit entry point. No file or network I/O for profile data."""

import csv
import io
import zipfile
import json
import streamlit as st
import pandas as pd
import numpy as np
import profile_ui as ui
import plotly.graph_objects as go
import ds_core as d
import export_notes

st.set_page_config(page_title="DS Profile Simulator", layout="wide")
st.title("DS Profile Simulator · v1.1")
st.warning(
    "Synthetic, non-confidential data only. Session calculations and downloads are exploratory. No product-quality inference."
)


def reset():
    generation = st.session_state.get("generation", 0) + 1
    st.session_state.clear()
    st.session_state.generation = generation


epoch = "_" + str(st.session_state.get("generation", 0))
st.button("Reset synthetic example", on_click=reset)


rendered = set()


def control(name):
    key = name + epoch
    rendered.add(key)
    return key


def table(label, columns, default, key):
    return ui.read_table(label, columns, default, control(key))


def actual_rows(label, ids, base):
    raw = st.text_area(
        label + " · CSV with ID header, one whole replicate per row",
        ",".join(ids) + "\n" + ",".join(map(str, base)),
        persist_state="page",
        key=control("var_" + label + str(ids)),
    )
    header, *rows = csv.reader(io.StringIO(raw), strict=True)
    d.require(
        sorted(header) == sorted(ids)
        and 1 <= len(rows) <= 500
        and all((len(r) == len(ids) for r in rows)),
        "Match all IDs once and supply 1–500 complete rows.",
    )
    data = d.finite(pd.DataFrame(rows, columns=header)[ids])
    st.caption(f"Input totals before closure · {data.sum(1).round(5).tolist()}")
    closed = d.close(data)
    return closed, dict(
        input_ids=header,
        input_rows=d.finite(rows).tolist(),
        input_text_rows=rows,
        normalized_ids=ids,
        normalized_percent=closed.tolist(),
    )


def preserve_variation():
    """Retain hidden widgets through toggle and pending grouping confirmation."""
    for key in list(st.session_state):
        if key.startswith("var_"):
            rendered.add(key)


def confirm(label, name, assumptions):
    # Compare immutable contents and rotate the widget even on A -> B -> A.
    previous, generation = st.session_state.get(name, (None, 0))
    generation += int(previous != assumptions)
    st.session_state[name] = (assumptions, generation)
    return st.checkbox(label, persist_state="page", key=control(f"{name}_{generation}"))


def run():
    n = st.number_input(
        "Peak count (2–64)", 2, 64, 4, persist_state="page", key=control("Peak count")
    )
    ids = [f"P{i + 1}" for i in range(n)]
    with st.expander("01   Reference & measured sample", expanded=True):
        st.caption(
            "Keep stable IDs in reference order. In Measured, 0 means a reported zero. Type removed only for confirmed removal. Blank or unknown blocks comparison. Early is the share counted in the early group (1 = all, 0 = none). Width = Gaussian σ."
        )
        merged = st.checkbox(
            "Contains merged or coeluting peaks",
            persist_state="page",
            key=control("Contains merged or coeluting peaks"),
        )
        if merged:
            st.warning(
                "Aggregate both profiles to identical groups first. Individual peak information is lost."
            )
        data = table(
            "Peak inputs",
            ["ID", "Reference", "Measured", "Early", "RT", "Width", "RSD"],
            "\n".join(
                (
                    f"{k},{100 / n},{100 / n},{int(i < n // 2)},{i + 1},0.22,1"
                    for i, k in enumerate(ids)
                )
            ),
            f"inputs{n}",
        )
        ids = data.ID.tolist()
        ui.validate_peaks(data, n)
        st.caption(
            "Frozen reference partition keeps the same early group for every comparison, even when RT changes. Only Manual uses the Early column. RSD is used only with Per-peak RSD and variability enabled. Keep both columns in the CSV even when blank."
        )
        a = d.finite(data.Reference)
        b = d.finite(data.Measured.replace("removed", "0"))
        reference_exact = d.exact_percent(data.Reference)
        ref = d.as_percent_float(reference_exact)
        sample = d.as_percent_float(
            d.exact_percent(data.Measured.replace("removed", "0"))
        )
        st.caption(
            f"Raw totals · reference {a.sum():.8g}, measured {b.sum():.8g}. Each row vector is scaled by 100 / total."
        )
        partition = st.selectbox(
            "Frozen reference partition",
            ["Manual", "Count halves", "DS assignment", "Undefined"],
            persist_state="page",
            key=control("Frozen reference partition"),
        )
        middle = (
            st.selectbox(
                "Middle peak",
                ["Choose", "Early", "Late"],
                persist_state="page",
                key=control("Middle peak"),
            )
            if n % 2 and partition == "Count halves"
            else None
        )
        if partition == "Manual":
            ui.validate_cells(data[["Early"]])
        early = d.partition(partition, data.Early, middle, merged)
        resolution = st.slider(
            "Schematic RT spacing multiplier",
            0.1,
            3.0,
            1.0,
            persist_state="page",
            key=control("Schematic RT spacing multiplier"),
        )
        rt, width = (d.finite(data.RT), d.finite(data.Width))
        d.require(
            (abs(rt) <= 1000).all() and ((width >= 0.001) & (width <= 100)).all(),
            "Use |RT| ≤ 1000 and σ between .001 and 100.",
        )
        st.caption(
            "Display only. Reference order and areas remain fixed as curves overlap."
        )
    space = st.radio(
        "Experiment",
        [
            "1 · Analytical variation",
            "2 · Distribution shifts",
            "3 · Depletion & transfer",
        ],
        horizontal=True,
        persist_state="page",
        key=control("Experiment"),
    )
    one = space.startswith("1")
    mode = "Analytical"
    enabled = True
    if not one:
        mode = st.selectbox(
            "Change",
            (
                [
                    "Direct target",
                    "Global tilt",
                    "Local factors",
                    "Transfer / compensate",
                    "PS model",
                ]
                if space.startswith("2")
                else ["Local factors", "Transfer / compensate", "Direct target"]
            ),
            persist_state="page",
            key=control("Change" + space),
        )
        c = st.columns(3)
        start, end, step = [
            col.number_input(
                label,
                -100.0,
                100.0,
                value,
                format="%.5f",
                persist_state="page",
                key=control(label),
            )
            for col, label, value in zip(c, ["Start", "End", "Step"], [0.0, 1.0, 0.25])
        ]
        if mode == "Transfer / compensate":
            steps = d.transfer_steps(start, end, step)
            ts = list(map(float, steps))
        else:
            ts = d.amplitudes(start, end, step)
        enabled = st.toggle(
            "Add analytical variability · six observations per scenario",
            True,
            persist_state="page",
            key=control("noise"),
        )
        st.caption(
            "Six observations describe this draw only. They are neither population bounds nor confidence intervals."
        )
    params = dict(
        space=space,
        mode=mode,
        partition=partition,
        middle=middle,
        resolution=resolution,
        merged=merged,
        common_groups_confirmed=None,
        merged_allocation_confirmed=None,
        mixed_ds_confirmed=None,
        schema=2,
        ids=ids,
    )
    if not one:
        params.update(start=start, end=end, step=step, amplitudes=ts)
    mapping = []
    mixed = False
    site_assumptions = None
    if mode == "PS model" or partition == "DS assignment":
        st.warning(
            "Assumed mapping may be wrong. Coelution and alternative site models can give the same profile. No unique inverse or assumed reagent effect."
        )
        sites = st.number_input(
            "PS sites", 1, 10, 4, persist_state="page", key=control("PS sites")
        )
        names = d.states(sites)
        st.caption(
            "R = Rp, S = Sp. Order mapping rows by elution. Repeat a peak ID for coelution. Use site Δ for global, local or opposing changes. Rp(t) = Rp + t × Δ, Sp = 1 − Rp(t)."
        )
        site = table(
            "Sites in bit order",
            ["Rp", "Δ"],
            "\n".join(["0.5,0.05"] + ["0.5,0"] * (sites - 1)),
            f"sites{sites}",
        )
        d.require(len(site) == sites, "Supply one row per site.")
        ds = table(
            "DS map",
            ["State", "Peak", "Early"],
            "\n".join(
                (
                    f"{s},{ids[i * n // len(names)]},{int(i < len(names) // 2)}"
                    for i, s in enumerate(names)
                )
            ),
            str((sites, ids)),
        )
        mapping = [(s, ids.index(k), float(e)) for s, k, e in ds.values]
        model = st.selectbox(
            "Initial hypothesis",
            ["Independent", "Prior split", "Equal split"],
            persist_state="page",
            key=control("Initial hypothesis"),
        )

        def chem(t, which=model):
            return d.chemistry(ref, site.Rp, site["Δ"], t, mapping, which)

        _, pred, w = chem(0)
        params["independent_residual_pp"] = (pred - ref).tolist()
        if not np.allclose(pred, ref, rtol=0, atol=1e-10):
            st.warning(
                "Nonzero independent residual. The assumed probabilities, mapping or independence may differ from the reference. This does not identify a unique cause."
            )
        if partition == "DS assignment":
            early = w
        mixed = any(0 < fraction < 1 for _, _, fraction in mapping) or any(
            (len(set((e for _, j, e in mapping if j == i))) > 1 for i in range(n))
        )
        if len(names) > n:
            st.warning(
                "DS states share modeled peaks. Within-peak detail is lost. This hypothesis does not establish observed common grouping."
            )
        site_assumptions = (model, tuple(d.finite(site.Rp)))
    group = (tuple(ids), tuple((state, index) for state, index, _ in mapping))
    allocation = (
        group,
        partition,
        tuple(early) if early is not None else None,
        tuple(mapping),
        site_assumptions,
    )
    if merged:
        confirmed = confirm("I confirm common grouping", "groups", group)
        allocated = confirm(
            "I confirm fixed early allocations for all mixed groups",
            "allocation",
            (allocation, confirmed),
        )
        params.update(
            common_groups_confirmed=confirmed, merged_allocation_confirmed=allocated
        )
        if not confirmed:
            preserve_variation()
            raise d.InputError("Confirm common groups before comparison.")
        if not allocated:
            early = None
    if mixed:
        params["mixed_ds_confirmed"] = confirm(
            "Confirm frozen allocation for mixed DS groups",
            "ds_allocation",
            (allocation, merged),
        )
        if not params["mixed_ds_confirmed"]:
            early = None
    if mapping:
        st.caption(
            "Independent multiplies site probabilities. Split models anchor to the reference and reweight by shifted / initial DS probability. Compare hypotheses below to inspect assumption sensitivity."
        )
        probe = ts[-1] if mode == "PS model" else 0
        st.dataframe(
            pd.DataFrame(
                {
                    "Independent initial": pred,
                    "Residual pp": pred - ref,
                    **{
                        m + " at " + str(probe): chem(probe, m)[0]
                        for m in ["Independent", "Prior split", "Equal split"]
                    },
                },
                index=ids,
            )
        )
        params.update(mapping=mapping, sites=site.values.tolist(), hypothesis=model)
    if early is None:
        st.info("S/R undefined without a confirmed reference partition.")
    st.caption(
        "S/R = total / (2 × early subtotal), undefined at zero early area. Overall Similarity = sum of matched minima in %. All comparisons use the fixed normalized reference. Empty statistics are undefined."
    )
    st.dataframe(
        pd.DataFrame(
            {
                "Reference %": ref,
                "Measured %": sample,
                "Frozen early fraction": early if early is not None else np.nan,
            },
            index=ids,
        )
    )
    if not one:
        if mode == "PS model":
            profiles = [chem(t)[0] for t in ts]
        elif mode == "Global tilt":
            st.caption(
                "Factors = 1 + t × evenly spaced slopes from −1 to +1 in reference order."
            )
            profiles = [d.perturb(ref, mode, [], t) for t in ts]
        else:
            helptext = {
                "Direct target": "Interpolate to a normalized target, t from 0 to 1. A single positive target gives an extreme profile.",
                "Local factors": "Factors = 1 + t × slope. −1 removes at t=1, positive slopes enrich. Closure redistributes proportionally without specifying a receiver.",
                "Transfer / compensate": "Signed percentage points per t. Balance donors and receivers to zero.",
            }[mode]
            st.caption(helptext)
            v = table(
                "Change vector",
                ["ID", "Value"],
                "\n".join(
                    (
                        f"{k},{(int(i == 0) if mode == 'Direct target' else -int(i == 0) + int(i == 1 and mode == 'Transfer / compensate'))}"
                        for i, k in enumerate(ids)
                    )
                ),
                str((mode, ids)),
            )
            d.require(sorted(v.ID) == sorted(ids), "Match every ID once.")
            values = v.set_index("ID").loc[ids, "Value"].tolist()
            if mode == "Transfer / compensate":
                st.info(export_notes.TRANSFER)
                st.dataframe(
                    pd.DataFrame(
                        {"Exact reference %": list(map(str, reference_exact))},
                        index=ids,
                    )
                )
                changes = tuple(map(d.number, values))
                profiles = [d.transfer(reference_exact, changes, t) for t in steps]
                params.update(
                    vector=list(map(float, changes)),
                    vector_input=values,
                    exact_amplitudes=list(map(str, steps)),
                    exact_reference_percent=list(map(str, reference_exact)),
                )
            else:
                vals = d.finite(values)
                profiles = [d.perturb(ref, mode, vals, t) for t in ts]
                params["vector"] = vals.tolist()
    if not enabled:
        preserve_variation()
    seed = 0
    actual = None
    rsd = np.zeros(n)
    if enabled:
        seed = st.number_input(
            "Seed", 0, 2147483647, 42, persist_state="page", key=control("var_seed")
        )
        source = st.selectbox(
            "Variation source",
            ["Uniform RSD", "Per-peak RSD", "Whole rows"],
            persist_state="page",
            key=control("var_source"),
        )
        if source == "Per-peak RSD":
            ui.validate_cells(data[["RSD"]])
        if source == "Whole rows":
            st.caption(
                "Space 1 uses supplied rows intact. Scenarios resample whole sample rows with replacement and apply their ratios to column means before closure. Dependence is retained through shared row selection, covariance can change after scaling."
            )
            if one:
                refs, params["reference_replicates"] = actual_rows(
                    "Reference replicates", ids, ref
                )
            actual, params["sample_replicates"] = actual_rows(
                "Sample replicates", ids, sample
            )
            samples = actual
        else:
            st.caption(
                "Independent mean-one lognormal factors before closure. Target RSD (%) applies before normalization. Shared closure induces dependence and realized RSD can differ."
            )
            rsd = (
                np.full(
                    n,
                    st.number_input(
                        "Target RSD %",
                        0.0,
                        100.0,
                        1.0,
                        persist_state="page",
                        key=control("var_target"),
                    ),
                )
                if source == "Uniform RSD"
                else d.finite(data.RSD)
            )
            if one:
                rng = np.random.default_rng(seed)
                refs = d.draw(
                    ref,
                    rsd,
                    st.number_input(
                        "Reference count",
                        1,
                        500,
                        6,
                        persist_state="page",
                        key=control("Reference count"),
                    ),
                    rng,
                )
                samples = d.draw(
                    sample,
                    rsd,
                    st.number_input(
                        "Sample count",
                        1,
                        500,
                        6,
                        persist_state="page",
                        key=control("Sample count"),
                    ),
                    rng,
                )
        params.update(
            seed=seed, source=source, target=rsd.tolist() if actual is None else None
        )
    if one:
        params.update(reference_count=len(refs), sample_count=len(samples))
    records = []
    areas = []

    def add(kind, scenario, rep, x, t=None):
        sr, sim = d.scores(ref, x, early)
        records.append([f"{kind} {scenario}.{rep}", kind, scenario, rep, t, sr, sim])
        areas.append(x)

    add("Reference", 0, 0, ref)
    add("Measured", 0, 0, sample)
    if one:
        for kind, rows in [("Reference draw", refs), ("Sample draw", samples)]:
            for j, x in enumerate(rows, 1):
                add(kind, 0, j, x)
    else:
        for i, j, x in d.scenarios(profiles, enabled, rsd, seed, actual):
            add("Draw" if j else "Theory", i + 1, j, x, ts[i])
    results = pd.DataFrame(
        records,
        columns=[
            "Point",
            "Series",
            "Scenario",
            "Replicate",
            "Amplitude",
            "S/R",
            "Similarity %",
        ],
    )
    areas = np.array(areas)
    st.caption(export_notes.SATURATION)
    st.subheader("Joint response")
    st.caption(
        "Sample draw means one measured-sample replicate, supplied or simulated. It is compared with the original reference."
    )
    ui.joint(results)
    st.subheader("Observed ranges")
    summaries = []
    for col, kind in zip(
        st.columns(results.Series[2:].nunique()), results.Series[2:].unique()
    ):
        idx = results.Series == kind
        stats = pd.DataFrame(d.summary(areas[idx]), index=ids)
        if one and actual is None:
            stats.insert(0, "Target RSD", rsd)
        col.write(f"{kind} · n={idx.sum()}")
        col.dataframe(stats)
        col.dataframe(
            pd.DataFrame(
                d.summary(results.loc[idx, ["S/R", "Similarity %"]].to_numpy()),
                index=["S/R", "Similarity %"],
            )
        )
        summaries.append(stats.assign(series=kind))
    if not one and enabled:
        st.caption(
            "Pooled ranges include the sweep. Inspect realized RSD within each scenario below."
        )
        for i in range(len(ts)):
            stats = pd.DataFrame(
                d.summary(
                    areas[(results.Series == "Draw") & (results.Scenario == i + 1)]
                ),
                index=ids,
            )
            if actual is None:
                stats.insert(0, "Target RSD", rsd)
            summaries.append(stats.assign(series=f"Scenario {i + 1}"))
        st.dataframe(pd.concat(summaries[2:]))
    if not one and enabled:
        st.caption(
            "Theory and draw means by scenario · a missing S/R propagates to its scenario mean."
        )
        comparison = []
        for scenario, block in results.iloc[2:].groupby("Scenario"):
            values = block[["S/R", "Similarity %"]].to_numpy()
            comparison.append(
                [scenario, block.Amplitude.iloc[0], *values[0], *values[1:].mean(0)]
            )
        st.dataframe(
            pd.DataFrame(
                comparison,
                columns=[
                    "Scenario",
                    "Amplitude",
                    "Theory S/R",
                    "Theory similarity %",
                    "Draw mean S/R",
                    "Draw mean similarity %",
                ],
            ),
            hide_index=True,
        )
    st.subheader("Chromatogram overlay")
    extremes = []
    for metric in ["Similarity %", "S/R"]:
        y = results[metric].iloc[2:].dropna()
        if len(y):
            extremes.extend([int(y.idxmin()), int(y.idxmax())])
    st.caption(
        "Defaults show complete observed profiles at metric minima and maxima, first tie retained. Choose any rows to inspect."
    )
    selected = st.multiselect(
        "Overlay points",
        list(range(len(results))),
        default=list(dict.fromkeys(extremes)),
        format_func=lambda i: results.Point[i],
        max_selections=8,
        persist_state="page",
        key=control("overlay" + str((extremes, len(results), mode))),
    )
    fig = go.Figure()
    for i in dict.fromkeys([0, 1] + selected):
        x, y = d.trace(areas[i], rt, width, resolution)
        fig.add_scatter(
            x=x,
            y=y,
            name=results.Point[i],
            mode="lines",
            line=dict(dash="dash" if i == 1 else "solid"),
        )
    fig.update_layout(
        xaxis_title="Schematic retention time", yaxis_title="Area density"
    )
    fig.update_layout(
        dragmode=False,
        legend=dict(orientation="h", y=-0.3),
        margin=dict(l=8, r=8, t=12, b=8),
    )
    st.plotly_chart(fig, config={"scrollZoom": False})
    delta = areas - ref
    rel = np.divide(100 * delta, ref, out=np.full_like(delta, np.nan), where=ref > 0)
    full = pd.concat(
        [results]
        + [
            pd.DataFrame(arr, columns=[prefix + k for k in ids])
            for prefix, arr in [
                ("Area_", areas),
                ("Change_pp_", delta),
                ("Relative_%_", rel),
            ]
        ],
        axis=1,
    )
    st.caption(
        "Signed percentage-point and relative changes vs reference. Relative change undefined at reference zero."
    )
    st.caption("Swipe wide tables sideways or use the compact peak view below.")
    with st.expander("Compact peak view"):
        lookup = {name: i for i, name in enumerate(results.Point)}
        point = st.select_slider(
            "Inspect point", options=list(lookup), value=results.Point[1]
        )
        i = lookup[point]
        st.write(ui.label(results.iloc[i]))
        st.dataframe(
            pd.DataFrame({"ID": ids, "Area %": areas[i], "Δ pp": delta[i]}),
            hide_index=True,
        )
    st.dataframe(full, hide_index=True)
    params.update(enabled=enabled, early=None if early is None else early.tolist())
    params["interpretation"] = export_notes.interpretation(params)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("README.txt", export_notes.readme(params["interpretation"]))
        z.writestr("results.csv", full.to_csv(index=False))
        z.writestr("statistics.csv", pd.concat(summaries).to_csv(index_label="Peak"))
        z.writestr(
            "settings.json",
            json.dumps(
                dict(
                    params,
                    inputs=data.values.tolist(),
                    columns=list(data.columns),
                    overlay_points=[results.Point[i] for i in selected],
                    extreme_points=[results.Point[i] for i in dict.fromkeys(extremes)],
                ),
                indent=2,
                allow_nan=False,
            ),
        )
    st.session_state["previous_measured"] = ui.label(results.iloc[1])
    st.download_button(
        "Download run",
        buf.getvalue(),
        "synthetic-run.zip",
        "application/zip",
    )
    st.caption("Export ready · " + ui.label(results.iloc[0]))


try:
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        run()
    # Retire inactive keys after a completed run, including superseded
    # confirmation generations. Invalid drafts may temporarily hide controls.
    for key in st.session_state.get("controls", set()) - rendered:
        st.session_state.pop(key, None)
    st.session_state["controls"] = rendered
except ui.DraftError as exc:
    st.session_state["controls"] = st.session_state.get("controls", set()) | rendered
    st.error(str(exc))
    st.warning(
        "Invalid draft · edit the peak inputs above. Current results and download are blocked."
    )
    if "previous_measured" in st.session_state:
        st.caption(
            "Previous valid run only · stale · " + st.session_state["previous_measured"]
        )
except (FloatingPointError, OverflowError):
    st.error(
        "Calculation outside the supported numeric range. Check input magnitudes and allocations."
    )
except (ValueError, csv.Error) as exc:
    st.error(
        str(exc)
        if isinstance(exc, d.InputError)
        else "Check numeric entries, IDs and CSV layout. Unknown areas cannot be treated as zero."
    )
