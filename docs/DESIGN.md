# Design and verification

Use a separate Python 3.11 environment from the repository root.

```sh
python3.11 -m venv /tmp/profile-env
. /tmp/profile-env/bin/activate
python -m pip install -r requirements-simulator.txt pytest==9.2.0
python -m pytest -q test_simulator.py
python -m streamlit run simulator.py --server.address 127.0.0.1 --server.headless true --browser.gatherUsageStats false
```

In a second shell with that environment activated and Chromium installed at /usr/bin/chromium, install playwright==1.66.1 and run `python verify_browser.py`. It exercises the local server on port 8501 at two viewport widths, downloads the example, checks closure and resets. Times include browser rendering and are diagnostic only.

For release, review the diff against the current development head, check for intervening edits, run the tests in a fresh environment and complete independent scientific review. Publish only after authorization, selecting simulator.py and installing requirements-simulator.txt explicitly on a separate service. Hosts that only read requirements.txt will need separate build configuration. Roll back by withdrawing that service. Existing entry points and dependencies are independent.

## Calculation contract

ds_core.py receives vectors in stable reference order. Each nonnegative vector is divided by its positive total and multiplied by 100. Overall Similarity sums elementwise minima against the fixed reference. S/R is 50 divided by the normalized early subtotal. Fractions are frozen at the initial reference hypothesis, even when a shift would change the hidden composition within a peak. Undefined values propagate to metric summaries. Manual allocations and common groups are user assumptions. Count halves uses reference order and requires an explicit odd middle choice. Display traces sum area times unit Gaussian densities over a shared grid spanning nine standard deviations per peak. Metrics use the original vectors directly.

For target CV c, independent multiplicative lognormal factors have log variance log(1+c²) and log mean minus half that variance. Closure changes realized CV and covariance. Whole-row input preserves supplied normalized observations. Scenario resampling applies one intact vector of ratios to sample column means per draw before closure. A zero column cannot supply noise for a positive scenario. SD uses n−1 and RSD is 100 SD / mean. One observation has undefined SD and RSD. A zero mean has undefined RSD. Six draws are descriptive only.

A sweep includes start and steps through end without forcing an off-grid endpoint. Local and global factors use 100 Aᵢ fᵢ / Σ Aⱼ fⱼ. Explicit transfers add a balanced signed vector in percentage points. Direct targets interpolate closed profiles. Limits are 2–64 peaks, 100 scenarios, 500 rows per analytical series and 1–10 binary sites.

Independent state weights multiply the selected Rp or Sp probabilities. Mapping pools them by peak. User order records elution and peak RT determines displayed location. Independent residual is predicted minus reference in percentage points. Alternative hypotheses split each observed area equally or proportional to initial state probabilities within that peak. They multiply those latent areas by shifted / initial independent state probabilities and close. These are sensitivity hypotheses, with site probabilities serving as tilt parameters in the anchored models. Their resulting marginal probabilities need not equal those parameters. The spread across hypotheses illustrates structural uncertainty without estimating confidence limits. No mapping or site probabilities are inferred.

## Verification details

The tested environment uses Python 3.11 and the pinned simulator dependencies. NumPy 2 or newer supplies trapezoid. Each sampled unit Gaussian is divided by its trapezoidal integral on the combined display grid before multiplication by area. This corrects quadrature drift from unequal spacing where different widths overlap. The discrete integral is a display invariant. The drawing can still hide narrow peaks when zoomed out.

The browser script also verifies default metric extrema by reading complete downloaded rows, then exercises merged whole-row replay on desktop. Set EVIDENCE_DIR to an existing empty local directory to retain the synthetic downloads only during verification. Run the browser script after the server health endpoint returns ok. A nonzero independent residual above numerical roundoff (absolute 1e-10 pp) prompts inspection. This is a floating-point display tolerance.

## Revision 3 standalone verification

For the v2 service select standalone/simulator.py and Python 3.11. This launcher executes prototype/app.py. Run v1.1 separately via standalone/v1_1.py. The adjacent standalone/requirements.txt must match requirements-simulator.txt byte for byte. The launcher executes the fixed repository script in Streamlit's namespace on each rerun. Keep the root simulator.py, ds_core.py and export_notes.py together. Repeat the browser verification above against the standalone entry point by substituting standalone/v1_1.py for v1.1. To restore the previous hosted launcher, revert the entry switch with a normal commit. The last v1.1 release was 0dc9c71345432a4aec1f5f54f9d34b95a2e2c0f7.

Downloads retain schema 2 with an additive interpretation object containing named cautions and assumptions. README.txt renders the same messages. Keep all four ZIP members together. CSV columns and numeric definitions are unchanged.

## Revision 4 verification

Run python -m pytest -q test_simulator.py test_rock_r3.py with the independent synthetic checks beside simulator.py. Run the standalone browser check as above. The desktop flow also changes an early fraction, downloads pending and reconfirmed profiles, revokes grouping and changes an ID.

Closure preserves inputs if their floating-point total is exactly 100. Transfers interpret each normalized area, coefficient and amplitude through its shortest round-trip decimal representation and evaluate the signed sum as an exact rational before converting back to floating point. Negative final amounts are rejected before conversion. No global peak cutoff is used. The separate coefficient-balance check is unchanged. Inputs are still parsed as binary floats, so decimal distinctions already lost during parsing cannot be recovered.

Common grouping confirmation follows the ordered IDs and DS-to-peak assignments. Frozen allocation additionally follows the partition, early fractions, DS early labels, initial site probabilities and hypothesis. Withdrawing common confirmation invalidates its allocation. Display spacing, widths and noise settings do not enter these identities.

## Revision 5 precision contract

This supersedes the R4 transfer and coefficient-balance rules. Raw reference and measured text fields are converted to exact rational numbers via Decimal before normalizing each profile by its own sum. The UI carries the exact reference tuple through every transfer scenario. Exact signed changes must sum to zero. The UI takes sweep bounds from the shortest round-trip decimal representation of the numeric controls and generates the transfer steps by rational addition. Fractional vector entries use integer numerator/denominator syntax. Numeric tokens are limited to 128 characters and decimal tuple exponents to ±400. The input table also requires finite floating values.

Exact zero, positive residue and negative excess are distinguished before casting. A positive residue that underflows to zero is rejected. Display, scores, noise, plots and CSVs still use binary floating point. For programmatic exact replay pass exact_percent(raw) and rational changes into transfer. Reapply exact_percent to the rational tuple if necessary. A previously rounded array cannot encode its original input provenance. The perturb convenience API treats numeric vectors with floating total exactly 100 as given percentages. Other weights use exact_percent. Use the text or rational path for precise raw normalization.

Run python -m pytest -q test_simulator.py test_rock_r3.py test_rock_r4.py. With the standalone server running, execute python verify_browser.py and python verify_transfer.py. Set EVIDENCE_DIR to retain synthetic exports.
