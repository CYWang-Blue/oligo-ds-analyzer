"""Run streamlit run prototype/app.py from the project root."""

import sys, io, hashlib, csv
from pathlib import Path

root = Path(__file__).resolve().parents[1]
if str(root) not in sys.path:
    sys.path.insert(0, str(root))
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import ds_core as d
from prototype import model as m, diagnostic_view

st.set_page_config(page_title="DS • Reference spaces", layout="wide")
chart = st.components.v2.component(
    "reference_boundary",
    html="""<svg aria-label="Reference chromatogram" width="100%" height="228" style="display:block;background:#eef6f7;border-radius:14px">
<path stroke="#11686b" fill="none" stroke-width="2.5"/>
<text y="18" text-anchor="middle" fill="#a03410" font-size="13"/>
<g style="cursor:ew-resize;touch-action:none"><line y1="26" y2="196" stroke="#cc4b1b" stroke-width="3"/><circle cy="35" r="9" fill="#cc4b1b"/><rect y="20" x="-21" width="42" height="180" fill="transparent"/></g>
<text x="12" y="217" fill="#155257" font-size="12">FRONT</text><text x="97%" y="217" text-anchor="end" fill="#155257" font-size="12">TAIL</text></svg>""",
    js=Path(__file__).with_name("boundary.js").read_text(),
)
s = st.session_state


def clear():
    for key in ("frozen", "measured", "sample_csv", "same_pool"):
        s.pop(key, None)


def reset():
    s.clear()


def drag():
    value = s["trace"]["boundary"]
    if value is not None and value != s.cut:
        clear()
        s.cut = float(value)


def config_input(label, value, key):
    return st.text_area(label, value, key=key, on_change=clear)


def frame(payload):
    df = pd.DataFrame(csv.DictReader(io.StringIO(payload.decode())))
    for col in ["draw", "SR", "Similarity", *df.columns[8:]]:
        df[col] = df[col].map(lambda v: float(v) if v else np.nan)
    if df.space.iloc[0] != "M":
        df["space"] = df.space.astype(int)
    return df


def display(meta, raw, samples):
    df = frame(raw)
    ids = meta["ids"]
    for i, title in enumerate(
        ["Analytical variation", "Distribution shifts", "Depletion and transfer"], 1
    ):
        st.subheader(f"{i}   {title}")
        sub = df[df.space == i].copy()
        sub["series"] = np.where(sub.draw > 0, sub.kind + " draw", sub.kind)
        if samples is not None:
            sub = pd.concat([sub, samples.assign(series="Measured")], ignore_index=True)
        defined = sub.dropna(subset=["SR"])
        if len(defined):
            fig = px.scatter(
                defined,
                x="SR",
                y="Similarity",
                color="series",
                symbol="series",
                hover_name="name",
                hover_data=["kind", "amplitude", "draw", "source"],
                labels={"SR": "S/R", "Similarity": "Similarity %"},
            )
            for trace in fig.data:
                if trace.name == "Measured":
                    trace.update(
                        marker=dict(
                            symbol="circle-open",
                            size=18,
                            color="#de5524",
                            line=dict(width=3),
                        )
                    )
            if max(defined.SR) / min(defined.SR) > 100:
                fig.update_xaxes(type="log")
            fig.update_layout(
                height=355,
                margin=dict(l=10, r=15, b=10, t=18),
                legend=dict(orientation="h", y=-0.24, title_text=""),
                dragmode=False,
            )
            st.plotly_chart(
                fig,
                key=f"scatter{i}",
                config={"scrollZoom": False, "displayModeBar": False},
            )
        missing = sub[sub.SR.isna()]
        if len(missing):
            st.info(
                f"Undefined S/R · {len(missing)} rows omitted from chart. See profiles below."
            )
        st.caption(
            "Coincident markers can overlap. Every row is one complete profile. Source = reference row number."
        )
        st.dataframe(sub.drop(columns=["series", "space"]), hide_index=True)
        with st.expander("Frozen ranges · excluding measured samples"):
            values = df[df.space == i][["SR", "Similarity"] + ids]
            st.dataframe(values.agg(["min", "max"]).T)
            st.caption(
                "Marginal extrema can come from different rows. They do not form a profile."
            )


def main():
    st.title("DS Profile Simulator · v2 prototype")
    st.caption("REFERENCE   /   THREE SPACES   /   MEASURED SAMPLES")
    st.warning(
        "Synthetic, non-confidential data only. No acceptance or product-quality judgment."
    )
    st.button("Reset example", on_click=reset)
    st.header("01   Build the reference")
    st.write(
        "Reference sample = one material analyzed repeatedly to establish analytical variation. Each row closes to 100% before averaging."
    )
    st.caption(
        "Normalization discards total signal and loading information. Equal weighting assumes equally reliable rows regardless of signal intensity. A reported zero cannot distinguish structural absence from below-detection signal. The PS hypothesis editor remains in v1.1 only."
    )
    left, right = st.columns(2)
    with left:
        peaks = config_input(
            "Peaks · ID, apex RT, width (σ)",
            "P1,1,0.22\nP2,2,0.22\nP3,3,0.22\nP4,4,0.22",
            "peaks",
        )
        st.caption(
            "Optional fourth field for a pooled peak: A@1.1|B@1.3. List every constituent apex. Cross-boundary pools are blocked."
        )
    with right:
        raw = config_input(
            "Reference replicates · raw areas",
            "Name,P1,P2,P3,P4\nR1,24,26,25,25\nR2,52,48,50,50",
            "reference",
        )
        st.caption(
            "Use 2–64 peak IDs and 1–100 named rows. Start IDs and names with a letter, then letters, numbers, _ or -. Keep zeros explicit."
        )
    design = m.design(peaks)
    ids = list(design)
    ref = m.profiles(raw, ids)
    mean = m.baseline(ref)
    st.subheader(f"Reference chromatogram   ·   n = {len(ref)}")
    st.caption(
        "Drag the orange handle or edit the boundary below. Front = apex strictly before the line. Ties go to Tail. Whole peak area follows its ID, even across overlapping curves."
    )
    if "cut" not in s:
        s.cut = 2.5
    scale = st.slider("Display spacing · widths unchanged", 0.25, 4.0, 1.0, 0.25)
    x, y = d.trace(
        d.as_percent_float(mean),
        [r for r, w, p in design.values()],
        [w for r, w, p in design.values()],
        scale,
    )
    x = x / scale
    chart(
        data=dict(
            apices=[[k, r] for k, (r, _, _) in design.items()],
            x=x.tolist(),
            y=y.tolist(),
            lo=min(float(x.min()), s.cut),
            hi=max(float(x.max()), s.cut),
            cut=s.cut,
        ),
        key="trace",
        on_boundary_change=drag,
    )
    cut = st.number_input(
        "Front / Tail boundary · reference RT",
        -1000.0,
        1000.0,
        step=0.1,
        format="%.6f",
        key="cut",
        on_change=clear,
    )
    st.caption(
        f"Boundary used: {cut!r} RT. RT uses floating-point precision. Changing peak width requires rebuilding. Display spacing only rescales the view."
    )
    front = m.partition(design, cut)
    st.write(
        "Front · "
        + (", ".join(k for k, f in zip(ids, front) if f) or "none")
        + "   /   Tail · "
        + (", ".join(k for k, f in zip(ids, front) if not f) or "none")
    )
    st.dataframe(pd.DataFrame(m.stats(ref), index=ids))
    st.caption(
        "Areas in %. Sample SD in percentage points. RSD in %. SD and RSD undefined for n=1, RSD also undefined at zero mean."
    )
    with st.expander("Normalized replicates and exact mean %"):
        st.dataframe(
            pd.DataFrame({k: list(map(float, r)) for k, r in ref.items()}, index=ids).T
        )
        st.dataframe(pd.DataFrame({"Exact mean": list(map(str, mean))}, index=ids))
    pooled = any(len(v[2]) > 1 for v in design.values())
    fingerprint = hashlib.sha256(m.canonical([peaks, raw, cut])).hexdigest()
    confirmed = pooled and st.checkbox(
        "I confirm common constituent identities in all reference rows",
        key="ref" + fingerprint,
        on_change=clear,
    )
    st.header("02   Freeze all three spaces")
    st.write(
        "1 · Observed reference replicates, each compared to the mean that includes it. 2 · Process scenarios. 3 · Depletion and a separate balanced transfer."
    )
    st.caption(
        "Theoretical scenarios start at the reference mean. Finite ranges describe only selected scenarios and observations. No population maxima or confidence intervals."
    )
    mode = st.selectbox("Process model", ["tilt", "local", "target"], on_change=clear)
    sweep = st.text_input("Amplitude · start,end,step", "0,1,0.5", on_change=clear)
    st.caption(
        "Tilt uses slopes −1 to +1 in ID order and ignores process entries. Local and depletion multiply by 1 + amplitude × slope then normalize. Target interpolates toward a normalized profile. Signed transfers are percentage points per unit amplitude and must balance exactly."
    )

    def reset_vectors():
        clear()
        s.vectors = "\n".join(f"{k},1,0,0" for k in ids)

    st.button("Reset vectors to current IDs", on_click=reset_vectors)
    vectors = config_input(
        "ID, process value, depletion slope, signed transfer",
        "P1,1,-1,-0.2\nP2,1,0,0\nP3,1,0,0.2\nP4,1,0,0",
        "vectors",
    )
    noise = st.checkbox(
        "Six whole-row draws per theory in spaces 2 and 3", True, on_change=clear
    )
    seed = st.number_input("Seed", 0, 2147483647, 42, on_change=clear)
    st.caption(
        "Each draw uses all ratios from one randomly selected reference row divided by the reference mean, then closes the result to 100%. Shared selection retains joint patterns. Closure may change covariance. No inference for unsupported new peaks."
    )
    if len(ref) == 1:
        st.warning(
            "One row cannot estimate variation. Only theory will be generated for spaces 2 and 3."
        )
    c = dict(
        peaks=peaks,
        reference=raw,
        cut=cut,
        confirmed=confirmed,
        process=mode,
        sweep=sweep,
        vectors=vectors,
        noise=noise,
        seed=seed,
    )
    if "frozen" in s and m.unpack(s.frozen)[0]["inputs"] != c:
        clear()
    if "frozen" not in s:
        if not st.button("Build and freeze", type="primary"):
            return
        s.frozen = m.build(c)
    meta, points = m.unpack(s.frozen)
    st.write(
        f"{len(ref)} original rows · {len(set(ref.values()))} distinct normalized patterns. Space 1 includes each observation in its own baseline and is descriptive only."
    )
    st.caption(
        "Observed rows may be dependent. Theory is imposed on the mean. Six draws per theory, when enabled, reuse reference rows and add no new experiments. Point density is neither a sampling distribution nor a confidence interval. Relative noise transfer may fail with additive noise, detection limits or saturation."
    )
    st.success("Frozen revision · " + meta["revision"][:16])
    st.download_button(
        "Download reference spaces",
        s.frozen,
        "reference.zip",
        "application/zip",
        on_click="ignore",
    )
    st.header("03   Evaluate measured samples")
    st.write(
        "Measured samples are independent profiles added after freezing. Editing this table cannot change the spaces."
    )
    st.caption(
        "Enter a Name column and the same IDs in any order. 0 = measured zero. removed = confirmed absence. Blank or unknown blocks evaluation. Clear the field to remove all measured results."
    )
    text = st.text_area(
        "Measured samples · raw areas",
        "",
        key="sample_csv",
        placeholder="Name,P1,P2,P3,P4\nA,40,30,20,10\nB,0,0,50,50",
    )
    same = pooled and st.checkbox(
        "I confirm identical measured pools",
        key="sample"
        + hashlib.sha256(m.canonical([meta["revision"], text])).hexdigest(),
    )
    samples = None
    if text.strip():
        try:
            result = m.evaluate(s.frozen, text, same)
            samples = frame(m.unpack(result)[1])
            st.dataframe(samples[["name", "SR", "Similarity"] + ids], hide_index=True)
            st.download_button(
                "Download measured results",
                result,
                "measured.zip",
                "application/zip",
                on_click="ignore",
            )
        except (ValueError, OverflowError, FloatingPointError) as e:
            st.error(
                str(e)
                if isinstance(e, d.InputError)
                else "Check measured values and numeric range."
            )
    st.caption(
        "S/R = 50 / Front %. Zero Front gives undefined S/R. Similarity = sum of matched minimum percentages. Different profiles can share both indices. With four equal reference peaks, zero P1 and all others above 25% give 75% similarity. Inspect peak areas."
    )
    display(meta, points, samples)
    if not text.strip() or samples is not None:
        diagnostic_view.show(s.frozen, result if samples is not None else None)


try:
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        main()
except (ValueError, OverflowError, FloatingPointError, ZeroDivisionError) as e:
    clear()
    st.error(
        str(e)
        if isinstance(e, d.InputError)
        else "Check the numeric range, RT, width, mapping and sweep fields."
    )
