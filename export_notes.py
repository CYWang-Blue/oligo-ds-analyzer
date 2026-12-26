"""Interpretation shared by the machine-readable and plain-text exports."""

TRANSFER = (
    "Decimal transfers mean exactly the typed percentage points per amplitude unit. "
    "Displayed percentages and CSV numbers are floating approximations. For full transfer at t=1, "
    "copy the exact reference fraction with opposite signs, e.g. -100/3 and 100/3. "
    "Use vector_input for replay. A rounded decimal may leave a trace or exceed the available area."
)


SATURATION = (
    "Check each peak change. Against four 25% peaks with P1/P2 early, "
    "[0,33,33,34] and [0,28,30,42] both give 75% Similarity because each "
    "matched minimum is capped at 25%. S/R changes from 50/33 to 50/28."
)


def interpretation(settings):
    cautions = {
        "saturation": SATURATION,
        "scope": "Synthetic, non-confidential data only. Session calculations and downloads are exploratory. No product-quality inference.",
        "decision": "No acceptance criteria or comparability judgement. Different profiles can have identical scores.",
        "missing": "Unknown areas cannot be treated as zero. Only confirmed removal or known absence justifies assigning zero to a missing peak.",
        "partition": "S/R undefined without a confirmed reference partition. Zero early area also makes S/R undefined.",
        "range": "Observed minima and maxima are descriptive. Never assemble a profile from independent peak extremes.",
        "statistics": "Sample SD and RSD are undefined for one observation. RSD and relative changes require nonzero denominators.",
    }
    assumptions = {
        "closure": "Each profile is scaled to 100%. Closure couples peak percentages and can alter correlations and covariance.",
        "scores": "Overall Similarity sums matched minimum percentages. S/R divides 50 by the early percentage using frozen reference fractions.",
    }
    if settings["early"] is None:
        cautions["unallocated"] = (
            "This run has no confirmed partition. S/R is unavailable throughout."
        )
    if settings["merged"]:
        cautions["grouping"] = (
            "Common grouping was confirmed for both profiles. Individual peak information is lost."
        )
    if "mapping" in settings:
        cautions["chemistry"] = (
            "Site and mapping assumptions are hypotheses. A residual cannot identify a unique cause. Coelution hides individual state contributions."
        )
    if settings["mode"] == "Transfer / compensate":
        assumptions["transfer"] = TRANSFER
    if settings["mode"] == "Local factors":
        assumptions["redistribution"] = (
            "Factors scale areas before closure. Removal does not identify a receiver."
        )
    sweep = settings["mode"] != "Analytical"
    if not settings["enabled"]:
        assumptions["noise"] = "Theory only. No analytical variability was generated."
    elif settings["source"] == "Whole rows":
        assumptions["noise"] = (
            "Whole sample rows are resampled with replacement. Ratios to column means scale scenario areas before closure. Shared row selection preserves pairing but covariance may change."
            if sweep
            else "Supplied replicate rows are normalized intact in ID order. No independent peak resampling."
        )
    else:
        assumptions["noise"] = (
            "Independent mean-one lognormal multipliers use target RSD before closure. Realized RSD may differ."
        )
    if sweep and settings["enabled"]:
        cautions["six_draws"] = (
            "Six observations describe this draw only. They are neither population bounds nor confidence intervals."
        )
    return {"cautions": cautions, "assumptions": assumptions}


def readme(notes):
    lines = [
        "DS Profile Simulator v1",
        "Keep this file and settings.json with both CSV files.",
    ]
    for section, entries in notes.items():
        lines.extend(["", section.upper(), *("- " + text for text in entries.values())])
    return "\n".join(lines) + "\n"
