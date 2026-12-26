# Expected behavior from the specification

Write expected values before reading implementation details or accepting a new baseline. These derivations are developer self-checks. Another reviewer must independently derive their own answers.

For positive raw weights w, a normalized component equals 100wᵢ / Σw. Scaling every weight by the same positive decimal leaves all components invariant. With donor weight 1 and n−1 other weights all 1, the exact available amount is 100/n percentage points. Removing that amount leaves zero. One exact increment less leaves the increment. One more is invalid. Repeat in both amplitude directions. The residual test needs exact arithmetic, never an epsilon.

For two equal-total profiles each unit of mismatched mass counts once on each side. Thus the overlap is 100 minus half the absolute differences summed. For the early proportion p, S/R is 1/(2p), undefined for zero or unavailable p. Read p from frozen reference membership. Compare these derivations with the exported values for every row. A percentage formatted for display cannot decide exhaustion.

A new ID invalidates common grouping. An early fraction change invalidates allocation while preserving unchanged group membership. A width change does neither. Disabling analytical variation removes draws only. Re-enabling it with unchanged seed and settings restores the original rows. The five-step synthetic sweep must have five theories plus thirty draws plus two baselines.

For a new counterexample, record the raw inputs, prediction, precision rule and failing revision before inspecting code. Examine the diff for untested representations, transitions and export boundaries. Never update stored expectations solely to match new output.
