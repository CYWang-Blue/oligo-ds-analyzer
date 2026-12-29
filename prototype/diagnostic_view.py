"""Optional session-only reports, independent of build and measured inputs."""

import streamlit as st
import pandas as pd
from prototype import diagnostics as diag, model as m
import ds_core as d


def show(reference, measured):
    st.header("04   Explore diagnostic questions")
    st.caption(
        "Optional. No effect on frozen points, ranges, reference or measured ZIPs."
    )
    if not st.checkbox("Show separate diagnostics"):
        return
    st.subheader("What if the RT boundary moves?")
    st.caption(
        "Enter ±RT in reference RT units. Zero assumes no shift. No method tolerance is inferred. Whole IDs move together. Measured RT drift is not modeled. To adopt another partition, change the reference boundary and rebuild."
    )
    tol = st.number_input("Sensitivity ±RT", 0.0, 2000.0, 0.0, step=0.1, format="%.9f")
    with st.expander("Adjust display flags"):
        st.caption(
            "Illustrative display settings only. No deletion, imputation, filtering or acceptance rule."
        )
        small = st.number_input(
            "Small positive mean ≤ (%)", 0.0, 100.0, 1e-6, format="%.9g"
        )
        high = st.number_input("High row / mean ratio ≥", value=2.0, format="%.9g")
    try:
        r = diag.report(reference, measured, tol, small, high)
        payload = m.canonical(r)
    except (ValueError, ArithmeticError) as exc:
        st.error(
            str(exc)
            if isinstance(exc, d.InputError)
            else "Diagnostic arithmetic outside supported range."
        )
        return
    guide = r["interpretation"]
    st.caption(guide["matching"])
    st.caption(guide["divider"])
    parts = r["partitions"]
    valid = [p for p in parts if not p["invalid"]]
    flips = [
        k for k in m.unpack(reference)[0]["ids"] if any(k in p["flips"] for p in valid)
    ]
    st.write(
        f"{len(valid)} valid partitions · {len(parts)-len(valid)} invalid pool intervals · Flips: "
        + (", ".join(flips) or "none")
    )
    st.caption(
        "Ranges include only defined S/R values from valid partitions. Undefined counts zero Front. Invalid pooled intervals are excluded. The right endpoint is included, so an apex exactly on the line stays in Tail."
    )
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Profile": q["name"],
                    "Kind": q["kind"],
                    "Min S/R": q["min"],
                    "Max S/R": q["max"],
                    "Undefined": q["undefined"],
                    "Overflow": len(q["overflow_indices"]),
                }
                for q in r["ranges"]
            ]
        ),
        hide_index=True,
    )
    st.caption(
        "Swipe wide tables sideways for each profile. The first interval includes its left endpoint. All later left endpoints are excluded."
    )
    table = []
    for i, p in enumerate(parts):
        table.append(
            {
                "Interval": ("[" if p["left_closed"] else "(")
                + f'{p["left"]!r}, {p["right"]!r}]',
                "Front": ", ".join(p["front"]) or "—",
                "Flips": ", ".join(p["flips"]) or "—",
                "Invalid pools": ", ".join(p["invalid"]) or "—",
                **{q["kind"] + " / " + q["name"]: q["values"][i] for q in r["ranges"]},
            }
        )
    st.dataframe(pd.DataFrame(table), hide_index=True)
    st.subheader("Leave one reference row out")
    st.write(f'{r["n"]} original rows · {r["distinct"]} distinct normalized patterns')
    st.caption(
        "Distinct patterns are not an estimate of independent experiments. Compare each row with the mean of the others. S/R always describes the held-out row itself. This descriptive check does not independently validate the spaces."
    )
    st.caption(guide["within_group"])
    if r["n"] == 1:
        st.info(
            "Leave-one-out undefined with one row. Spaces 2 and 3 contain theory only."
        )
    st.dataframe(
        pd.DataFrame(r["loo"]).rename(
            columns={
                "name": "Row",
                "SR": "S/R",
                "mean_similarity": "Mean %",
                "loo_similarity": "LOO %",
            }
        ),
        hide_index=True,
    )
    st.subheader("Where can ratios amplify noise?")
    st.caption(guide["noise"])
    st.caption(
        f"Small positive mean ≤ {small:g}% · High ratio ≥ {high:g}. Zero can be structural or below detection. Zero mean has no ratio. Values are shown even if flagged."
    )
    st.dataframe(
        pd.DataFrame(
            [
                {**p, "mean": format(p["mean"], ".9g"), "flags": ", ".join(p["flags"])}
                for p in r["peaks"]
            ]
        ),
        hide_index=True,
    )
    st.subheader("Imposed change and normalization")
    st.caption(
        "Theory only, in percentage points. Imposed = change before closing to 100%. Closure = extra redistribution from normalization. Net = imposed + closure. A balanced transfer names receivers. Proportional closure does not establish a chemical effect."
    )
    changes = pd.DataFrame(r["changes"])
    for col in ("imposed", "closure", "net"):
        changes[col] = changes[col].map(lambda v: format(v, ".10g"))
    st.dataframe(changes, hide_index=True)
    example = guide["example"]
    st.subheader(example["title"])
    st.caption(example["scope"])
    for label, values in example["exact"].items():
        st.markdown(f"**{label}**  `[{', '.join(values)}]`")
    st.write(example["check"])
    st.download_button(
        "Download diagnostics",
        payload,
        "diagnostics.json",
        "application/json",
        on_click="ignore",
    )
