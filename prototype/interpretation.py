"""Explanatory content only. The fixed example never enters a space or a range."""


def guide():
    return {
        "edition": "interpretation-1",
        "within_group": (
            "S/R misses redistribution within Front or within Tail. In the synthetic example, "
            "normalized R1 [24, 26, 25, 25] and R2 [26, 24, 25, 25] both have 50% Front "
            "in P1 and P2, so both have S/R = 1. Each has 99% Similarity to the inclusive "
            "mean and 98% to the other row. With n = 2, leave-one-out is one descriptive "
            "pairwise comparison. It provides no independent validation."
        ),
        "divider": (
            "Extreme synthetic scan only. For apex RTs 1, 2, 3, 4, a divider at 2.5 ± 1.5 "
            "covers the entire apex range. At 1 no peak is Front and S/R is undefined. "
            "At 4 P4 stays Tail because ties go to Tail. S/R changes in steps as the divider "
            "passes whole peaks. This example establishes no method tolerance."
        ),
        "matching": (
            "Only the divider moves. Individual peak RT drift is outside this scan. "
            "Measured peaks keep their reference ID assignments regardless of measured "
            "elution order. Uncertain matches, new peaks and missing IDs are outside scope."
        ),
        "noise": (
            "Whole-row ratios assume multiplicative variation across compositions. "
            "These diagnostics neither model nor correct additive noise, limits of detection "
            "(LOD) or saturation. Flags set no acceptance threshold."
        ),
        "example": {
            "title": "Synthetic example only · complete P1 depletion",
            "scope": "Separate from all study points and ranges. Read vectors in P1, P2, P3, P4 order.",
            "exact": {
                "Reference (%)": ["25", "25", "25", "25"],
                "Before closure (%)": ["0", "25", "25", "25"],
                "Normalized (%)": ["0", "100/3", "100/3", "100/3"],
                "Imposed (pp)": ["-25", "0", "0", "0"],
                "Closure (pp)": ["0", "25/3", "25/3", "25/3"],
                "Net (pp)": ["-25", "25/3", "25/3", "25/3"],
            },
            "check": (
                "Closing the remaining 75% to 100% multiplies each survivor by 4/3. "
                "For every peak, imposed + closure = net. The respective totals are "
                "−25, +25 and 0 percentage points (pp). No receiver was specified."
            ),
        },
    }
