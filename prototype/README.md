# DS Profile Simulator • v2 local prototype

Use synthetic, non-confidential profiles only. No product-quality judgment. Nothing is published by running the tests. Use the existing environment pinned by standalone/requirements.txt from v1.1. From the repository root run

    python -m streamlit run standalone/simulator.py --server.address 127.0.0.1 --browser.gatherUsageStats false

The deployed entry standalone/simulator.py runs prototype/app.py. Run the separate v1.1 workflow with python -m streamlit run standalone/v1_1.py. Both share ds_core.py. No login, external chart service, uploaded production records or shared data cache. The only persistent results intended for the operator are explicit ZIP downloads. Use a fresh server after code changes.

## Walkthrough

1. Enter 2–64 unique peak IDs, apex RT and Gaussian width. Replicate CSV starts with Name and all peak IDs. Names and IDs start with an ASCII letter, followed by letters, digits, hyphens or underscores, at most 32 characters. Name, series and metric headers are reserved. Enter 1–100 replicate rows of the same material. Every row is independently normalized. Its weight in the baseline is 1/n regardless of total signal. Reported zero is valid. Missing, unknown, negative or all-zero rows cannot substitute for a replicate.
2. Drag the orange line on the reference chromatogram or edit the numeric boundary. Front contains the full area for each reference apex strictly before the boundary. All exact ties go to Tail. Binary64 determines RT comparisons. Drag events use six decimal places. Check the numeric boundary and frozen IDs for close or coincident peaks. Curves use the v1.1 sampled unit-area Gaussian on an adaptive grid. Spacing scales centers and the boundary together. Display width and spacing do not change areas. The schematic is not an observed trace. At extreme scales a narrow peak can be visually unresolved.
3. Enter an optional fourth field for a merged ID, for example A@1.1|B@1.3. List all constituent apex RTs, use a separate group ID and explicitly confirm the same aggregation in every row. This is a declared mapping. The app cannot detect undisclosed coelution. Mixed boundary membership or conflict with the pooled apex prevents freezing. Resolve components or choose a defensible boundary. No unobserved allocation is inferred.
4. Specify a shared increasing start,end,step sweep with positive step and at most 100 entries. The upper endpoint is included only if reached. Reset vectors to the current IDs after changing the peak list and supply values by ID. A zero slope or transfer is unchanged before closure. Process tilt uses list order, independent of RT order. Local factors and direct target are additional alternatives. Depletion slopes and balanced transfers produce separate scenarios. A slope of -1 at amplitude 1 removes a peak with proportional closure. A transfer names explicit recipients. Copy exact mean fractions for complete transfers, including nonterminating percentages. Decimal approximations are interpreted literally. The optional PS inverse hypothesis editor remains available only in v1.1.
5. Build once. Space 1 contains the normalized reference observations and their mean. Space 2 contains the selected process scenarios. Space 3 contains both depletion/enrichment and explicit transfers. Freeze records all three together, including raw inputs, declarations, seed, PCG64 version context, draw count, assumptions, exact mean and frozen Front mask. The SHA-256 revision covers canonical JSON of manifest without revision plus ordered point arrays. A change to even raw text or width may require rebuilding. Spacing alone is view-only. The frozen reference ZIP is immutable session data. Changes to submitted reference settings immediately drop the evaluation and require a new build.
6. Paste measured rows only after freezing. Header order may vary. Unknown, duplicate, absent or extra IDs block results. Use removed only for confirmed absence. Samples have no effect on the reference. Delete a row to remove a sample, or clear the field to remove all. Submit with Ctrl+Enter or leave the field and wait for the update before downloading. Each measured score is identical across panels because all panels use the same baseline. The measured ZIP stores each sample once and links to the reference revision. Obtain both ZIPs.

    Name,P1,P2,P3,P4
    A,40,30,20,10
    B,0,0,50,50

## Interpretation and limits

Only S/R = 50 divided by normalized Front percentage and Overall Similarity = sum of paired minimum percentages are calculated. S/R is undefined when Front is zero. If all peaks are Front, S/R is 0.5 for every profile. Undefined points remain in tables. Observed or simulated ranges are conditional, not acceptance limits or population maxima. Column extrema do not constitute a chromatogram. The reference includes each replicate being compared and can overstate similarity. Sample SD and RSD require at least two observations. A zero mean leaves RSD undefined. Constant observations cannot establish absence of uncertainty.

The prototype tests one explicit scientific design. With n≥2 and noise enabled each theory gets six draws with replacement using the same reference material. The complete row of ratios relative to the mean is applied to the theoretical profile, then closed. Covariation within the selected row is retained before transformation, but transformed covariance may differ. This assumes relative variation transfers across scenarios. Ratios for all-zero columns are never computed. A positive theoretical area there blocks simulation. Incompatible selected support blocks the build without redrawing. Disable variability to inspect theory. At n=1 both scenario spaces are theory-only. No uncertainty comes from measured samples. Finite observations do not identify a process mechanism or future distribution.

Inputs are bounded for a local prototype. Each CSV allows 150000 characters. Decimal tokens follow v1.1 length and exponent limits. Long rational components are bounded to 7000 bits, including the exact reference mean. Extreme combinatorial inputs can be slow. Unsupported numeric ranges are errors. Scores and final areas use binary64, so very small score changes can round away even when the remaining area is positive. The CSV is a display-precision record. Replay exact changes from the manifest.

## Verification

Use a Python environment with the pinned application packages and pytest plus a browser interpreter with Playwright and system Chromium. Set BROWSER_PYTHON if separate. From the project root run

    bash prototype/verify.sh NEW_DIRECTORY
    python prototype/replay.py NEW_DIRECTORY
    python prototype/v2oracle.py NEW_DIRECTORY

The first command opens a temporary loopback server on port 8534 and stops it on exit. The default example is used for the independent oracle. The replay script rebuilds both trusted ZIPs in the same runtime. The oracle uses rational arithmetic and source-row indices without importing the app or independently implementing PCG64. The counterexample script covers additional profiles. Re-running these scripts is deterministic verification. Independent assessment is recorded separately in the review bundle. Chromium touch emulation does not establish iPhone Safari behavior.

## Diagnostics 1 • separate from the v2 scientific outputs

After freezing, open **Show separate diagnostics**. The analysis is optional. The three-space and measured ZIPs retain their original v2 schema, points, interpretation text and revision. Keep diagnostics.json with those files for the additional cautions. The diagnostics version, source ZIP SHA-256 digests, reference revision, controls and explanatory notes link the outputs. No results are added to the observed or simulated envelopes.

Normalization discards total signal, including loading information. Equal weighting assumes equally reliable closed rows. Distinct patterns count exact normalized vectors, including proportional duplicates only once. This count says nothing about experimental independence. Space 1 is a descriptive self-comparison. For n≥2, the separate LOO column compares each row with the arithmetic mean of the other normalized rows. S/R always refers to the held-out row, regardless of the comparator. n=1 has no LOO value or variability estimate. This check is not independent validation.

Six conditional draws recycle existing rows. Their density cannot establish a sampling distribution or confidence interval. Relative noise transfer can fail for additive errors, detection limits and detector saturation. A reported zero alone cannot identify structural absence versus non-detection. Display flags count zero rows, indicate unsupported or intermittent columns and compare positive mean ≤ 0.000001 percent and maximum row/mean ≥ 2 by default. These adjustable examples are neither scientific thresholds nor filters. A zero denominator has no ratio. Changes show pre-closure imposed percentage points, normalization contribution and net difference from the baseline. Targets interpolate between closed vectors. Balanced transfers have zero closure term. The table concerns theory only, with no attribution of chemical effects. Diagnostic arithmetic that would turn nonzero changes into floating zero stops that separate report. The original ZIPs remain available.

Sensitivity starts at ±0 RT. Enter a symmetric tolerance with both endpoints inside [−1000,1000]. It tests the frozen mean and each measured profile under alternative whole-ID assignments. It neither fits measured RT drift nor modifies IDs or Gaussian curves. Front uses strict apex < boundary with binary64 RT. The lower endpoint is included. Subsequent intervals are left open and right closed. Each interval uses its right endpoint, avoiding midpoint rounding. A pool is invalid on (minimum apex,maximum apex] including its nominal and all constituent RTs. A single sweep over these extremes yields at most 2×64+1 intervals, without enumerating ID subsets. Only valid defined S/R values enter ranges. Nulls follow interval order. Zero Front and numeric overflow have distinct zero-based index lists. Each invalid pool interval is listed separately. Moving the actual boundary to adopt a different grouping requires rebuilding.

At most 101 profiles contribute to sensitivity. The 100-step sweep and 64 IDs bound the theory decomposition at 19,200 rows. Wide tables scroll horizontally. Treat tiny differences below displayed precision with care and use the JSON values for numerical review. The app does not estimate a method tolerance or any acceptance threshold.

For trusted downloads run python prototype/diagnostic_replay.py DIRECTORY. The --fixture option additionally requires both original v2 synthetic ZIP digests. The verify script also runs the independent diagnostic oracle and edge cases. The v1.1 PS editor remains available in standalone/v1_1.py only.

### Reading the diagnostic examples

S/R misses redistribution within Front or within Tail. Normalized R1 [24, 26, 25, 25] and R2 [26, 24, 25, 25] each have Front = 50% across P1 and P2 and S/R = 1. Each overlaps the inclusive mean by 99% and the other row by 98%. For two rows, leave-one-out describes one pair. It provides no independent validation.

An extreme synthetic scan at 2.5 ± 1.5 covers all four apex RTs 1, 2, 3, 4. At 1 no peak is Front and S/R is undefined. At 4 P4 stays Tail by the tie rule. S/R changes in steps. This example establishes no validated method tolerance. The divider moves while individual apex RTs stay fixed. Measured peaks retain their reference ID assignments regardless of measured elution order. Individual RT drift, uncertain matches, new peaks and missing IDs are outside scope.

The multiplicative whole-row ratio assumption remains in place. Diagnostics neither model nor correct additive noise, limits of detection (LOD) or saturation. No acceptance threshold is implied.

#### Synthetic example only · complete P1 depletion

This fixed illustration lives under interpretation.example in diagnostics.json. Its rational strings are exact. It adds no study point or range. Closing the surviving 75% to 100% multiplies each survivor by 4/3.

| Quantity | P1 | P2 | P3 | P4 | Total |
|---|---:|---:|---:|---:|---:|
| Reference (%) | 25 | 25 | 25 | 25 | 100 |
| Before closure (%) | 0 | 25 | 25 | 25 | 75 |
| Normalized (%) | 0 | 100/3 | 100/3 | 100/3 | 100 |
| Imposed (pp) | −25 | 0 | 0 | 0 | −25 |
| Closure (pp) | 0 | 25/3 | 25/3 | 25/3 | +25 |
| Net (pp) | −25 | 25/3 | 25/3 | 25/3 | 0 |

For each peak, imposed + closure = net in percentage points. Proportional normalization identifies no specific receiver. The diagnostics-1 format adds the interpretation-1 guide. Use the original review checkout for byte replay of earlier diagnostic JSON without this guide. Both scientific ZIPs keep their existing format.
