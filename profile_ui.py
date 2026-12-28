"""Display and draft validation only. All metrics come from ds_core."""

import csv
import io
import re
from hashlib import sha256

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

import ds_core as d


class DraftError(d.InputError):
    pass


def validate_peaks(data, count):
    if len(data) != count:
        raise DraftError(
            f"Peak inputs · expected {count} rows, found {len(data)}. Check Peak count."
        )
    validate_cells(data[["ID", "Reference", "Measured", "RT", "Width"]])
    for col in ("Reference", "Measured"):
        if not any(d.number(v) > 0 for v in data[col] if v != "removed"):
            raise DraftError(
                f"{col} · all {count} rows are zero. At least one area must be positive."
            )


def validate_cells(data):
    """Validate only the supplied columns, retaining the original CSV strings."""
    seen = set()
    for i, row in enumerate(data.to_dict("records"), 1):
        for col, value in row.items():
            label = f"Row {i} · {col}"
            if col == "ID":
                if (
                    not re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,23}", value)
                    or value in seen
                ):
                    raise DraftError(
                        f"{label} · use a unique ID of 1–24 characters starting with a letter. Use letters, digits, underscores or hyphens."
                    )
                seen.add(value)
                continue
            if col == "Measured" and value == "removed":
                continue
            if not value or value.lower() == "unknown":
                raise DraftError(
                    f"{label} · missing or unknown. Enter a known value. Never infer zero from a blank."
                )
            try:
                number = float(value)
                if not np.isfinite(number):
                    raise ValueError
                if col in ("Reference", "Measured"):
                    amount = d.number(value)
                    if amount < 0:
                        raise DraftError(f"{label} · area cannot be negative.")
            except DraftError:
                raise
            except (ValueError, OverflowError):
                raise DraftError(f"{label} · enter a finite decimal.") from None
            bounds = {
                "Early": (0, 1),
                "RT": (-1000, 1000),
                "Width": (0.001, 100),
                "RSD": (0, 100),
            }
            if col in bounds:
                lo, hi = bounds[col]
                if not lo <= number <= hi:
                    raise DraftError(f"{label} · enter a value from {lo} to {hi}.")


def read_table(label, columns, default, key):
    peak = label == "Peak inputs"
    if peak:
        st.caption(
            "Paste CSV without a header, one peak per line. Apply with the button, Ctrl+Enter or by leaving the field. Results reflect the last submitted text."
        )
    text = st.text_area(
        label + " · " + ", ".join(columns), default, key=key, persist_state="page"
    )
    if peak:
        st.button("Apply peak inputs", key="apply" + key)
    reader = csv.reader(io.StringIO(text), strict=True)
    error = DraftError if peak else d.InputError
    try:
        rows = list(reader)
    except csv.Error:
        raise error(
            f"{label} · row {reader.line_num} · check CSV quotation marks."
        ) from None
    for i, row in enumerate(rows, 1):
        if len(row) != len(columns):
            raise error(
                f"{label} · row {i} · expected {len(columns)} columns ({', '.join(columns)}), found {len(row)}."
            )
    if not rows:
        raise error(f"{label} · row 1 is missing.")
    return pd.DataFrame(rows, columns=columns).map(str.strip)


def label(row):
    sr = row["S/R"]
    ratio = "undefined" if pd.isna(sr) else f"{sr:.6g}"
    return f"{row['Point']} · S/R {ratio} · Similarity {row['Similarity %']:.6g}%"


def axis(values, log=False):
    ticks = np.log10(values) if log else values
    lo, hi = float(min(ticks)), float(max(ticks))
    pad = max(0.12 * (hi - lo), 0.05 if log else max(0.01, abs(lo) * 0.015))
    return dict(
        type="log" if log else "linear",
        range=[lo - pad, hi + pad],
        autorange=False,
        automargin=True,
    )


def joint(results):
    for _, row in results.iloc[:2].iterrows():
        st.write(label(row))
    defined = results[results["S/R"].notna()].copy()
    missing = results[results["S/R"].isna()]
    if len(missing):
        st.info(
            f"Undefined S/R · {len(missing)} points excluded from the scatter. Similarity remains available."
        )
        st.dataframe(missing[["Point", "Similarity %"]], hide_index=True)
    if defined.empty:
        return
    x = defined["S/R"]
    log = x.max() > 100 * x.min() if x.min() < 1e305 else True
    if log:
        st.caption(
            "S/R uses a logarithmic axis to show widely separated positive values."
        )
    defined["At coordinate"] = defined.groupby(["S/R", "Similarity %"])[
        "Point"
    ].transform("size")
    defined["Order"] = defined.Series.map({"Reference": 1, "Measured": 2}).fillna(0)
    ordered = defined.sort_values("Order", kind="stable")
    fig = px.scatter(
        ordered,
        x="S/R",
        y="Similarity %",
        color="Series",
        symbol="Series",
        hover_name="Point",
        hover_data=["Amplitude", "Replicate", "At coordinate"],
        render_mode="svg",
    )
    for trace in fig.data:
        if trace.name == "Measured":
            trace.update(
                marker=dict(
                    symbol="circle-open", size=20, color="#e05221", line=dict(width=3)
                )
            )
        elif trace.name == "Reference":
            trace.update(marker=dict(symbol="diamond", size=11, color="#147a71"))
        else:
            trace.update(marker=dict(size=7, opacity=0.72))
    if st.button("Reset chart view"):
        st.session_state["view"] = st.session_state.get("view", 0) + 1
    revision = sha256(defined.to_csv(index=False).encode()).hexdigest()[:20] + str(
        st.session_state.get("view", 0)
    )
    fig.update_layout(
        xaxis=axis(x, log),
        yaxis=axis(defined["Similarity %"]),
        uirevision=revision,
        dragmode=False,
        legend=dict(orientation="h", y=-0.23, x=0),
        margin=dict(l=10, r=12, t=18, b=12),
        height=475,
    )
    st.caption(
        f"{len(defined)} points · {defined['At coordinate'].gt(1).sum()} share exact coordinates. Orange ring = Measured. Green diamond = Reference. Nearby points may overlap. Drag and wheel zoom are off."
    )
    st.plotly_chart(
        fig,
        key="joint" + revision,
        config={
            "scrollZoom": False,
            "displaylogo": False,
            "modeBarButtonsToRemove": ["select2d", "lasso2d"],
        },
    )
    with st.expander("Read each point · including overlaps"):
        st.text("\n".join(label(r) for _, r in results.iterrows()), width="stretch")
