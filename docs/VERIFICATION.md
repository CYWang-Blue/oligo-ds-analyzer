# Local development and verification

## v1 and v1.1 runner

Run from a clean Linux checkout with Python 3.11, uv, curl, sha256sum and Chromium at /usr/bin/chromium. Install the standalone requirements, pytest 9.2.0 and Playwright 1.66.1 in an isolated environment. BROWSER_PYTHON can point to a separate interpreter with Playwright. Keep port 8501 free.

```sh
python -m pip install -r standalone/requirements.txt pytest==9.2.0 playwright==1.66.1
bash verify.sh ../evidence-new
```

Use a new evidence directory each time. Check status.txt, including overall exit code. Missing stages or a nonzero exit mean incomplete verification. Keep failure logs private until sanitized. The script validates immutable review tests and pinned dependencies, runs the regression suite and developer oracle separately, starts the standalone launcher on loopback, tests Chromium at 1366 and 390 pixels, exercises full and trace transfers and checks seven synthetic exports. It stops its own server. Raw ZIP timestamps can differ. The R5 manifest checks each decompressed member. Update a baseline only after explaining the differences and reviewing the change. Do not regenerate it from an unexplained failure.

## Development cycle

Use [the verification record](REVIEW_TEMPLATE.md) for one batch of confirmed feedback. Before another Codex run, combine related scientific and technical findings, remove duplicates and record each requested outcome, owner, counterexample and unresolved decision. Keep urgent blockers out of the queue.

| Finding | Action |
| --- | --- |
| Scientific assumption or interpretation | Separate the proposed change from reproducible defects. Send major changes to Muse for domain review before adopting them. Record unresolved assumptions explicitly. |
| Ordinary defect under an agreed specification | Reproduce the failure, retain its original case, fix locally and test adjacent inputs in the same round. No milestone review is needed for each fix. |
| Release or security blocker | Stop the affected release immediately, preserve sanitized evidence, notify the responsible reviewer and triage without waiting for a batch. Require a verified resolution before release. |

1. Resume the existing checkout. Check status, HEAD, pending edits, the last validated commit and its evidence. Inspect the relevant diff and dependencies. Reuse unchanged fixtures and environments. After interruption, check stage status and hashes before repeating work.
2. Derive expected results from the specification before inspecting implementation details. Where practical, have an independent reviewer develop counterexamples in the same round. Inspect test code as data before execution. Preserve original bytes, expected results, failed attempts and reviewer evidence separately.
3. Run focused checks while fixing the batch. Compare the changed behavior against the last accepted baseline. Review the diff and blind spots together.
4. Run one complete regression on the consolidated executable candidate, including the actual user entry point and export replay. A failed run or subsequent executable change requires another full check after repair. For documentation-only follow-ups, verify the exact executable and test tree is unchanged and link the prior run to its tested SHA.
5. Record batch count, full attempts, elapsed time and its measurement basis, collected and passed cases, coverage gaps, replay differences and unresolved risks. Use observed results, never estimated token costs. Keep one evidence set per distinct run and share only the necessary delta when earlier evidence is unchanged.

Rock reviews major technical milestones. Scientific review and automated verification do not grant release authority. Publication requires explicit owner approval for the version and destination.

## v2 prototype runner

Use the existing pinned environment described in [the prototype guide](../prototype/README.md). Run from the repository root with loopback port 8534 free. Use a new output path. The runner exercises `standalone/simulator.py` loading `prototype/app.py` through desktop and touch-emulated Chromium, then replays the reference and measured ZIPs and separate diagnostics.

```sh
python -m pytest --collect-only -q -p no:cacheprovider
time bash prototype/verify.sh ../v2-evidence-new
```

Compare discovery against the runner's explicit file lists and per-stage totals. Include each file once. Preserve the separate `interpretation` stage for `prototype/test_interpretation.py` and `rock_v2` stage for `test_rock_v2_diagnostics.py`. The latter checks 84 rows and 1,700 divider positions within two tests. Keep external test hashes in `verification/external.sha256`. Verify every exit code and `overall 0` in `status.txt`. Preserve `version.txt`, `source.sha256`, logs and synthetic downloads. A local replay of reviewer-supplied cases is developer regression evidence.

## Prior regression coverage

Retain the R3 transfer and confirmation failures in test_rock_r3.py, R4 normalization failures in test_rock_r4.py and scaled transfers and independent overlap checks in test_rock_r5.py. Preserve test_simulator.py for reset, missing values, grouping, covariance and toggle regressions. Add tests in separate files and include them in the runner. Extend peak counts, raw totals, decimal precision, cross-group assignments, irrelevant edits, repeated toggles and replay.

## Independent counterexample review

A different reviewer derives their own oracle from requirements before inspecting the implementation, diff and existing tests. Record their identity by role, revision, separate evidence, coverage, open cases and decision. A green script is developer evidence only. Route scientific assumption changes for domain review before adoption. Request milestone review only at major checkpoints. Never infer publication approval from either result.

The static screen checks a small set of direct calls and the trusted launcher. Review the fixed exec target and all imported code manually. This is no vulnerability scan. Peak resident memory covers one local server process, excluding browsers and other processes. No shared-host capacity, deployment, authentication, retention or physical-device assurance follows.

## Baseline and failure records

The preserved R5 manifest covers 28 members in seven archives. Verify the original settings after checking the additive input_text_rows against numeric input_rows and removing only that field for comparison. All CSV and README bytes must match. The replay also derives both metrics from exported rows. The separate raw-text test uses an integer above the binary64 exact integer range.

Run test_limits.py for the numeric-range, incompatible-support, long fraction, input fidelity and cross-boundary cases. Retain the original tests and attach pre-fix and post-fix logs to the review record. Run verification/test_contract.py separately when changing the harness. Its Streamlit paths resolve from the test file directory. A missing script is a harness failure. Keep reviewer statements and developer-generated logs in separate sections, each scoped to its tested revision.

## v1.1 visibility checks

The visibility stage runs Chromium at 390, 768 and 1366 CSS pixels against the standalone entry. It compares each defined CSV point by ID and both metrics with an SVG path, checks marker bounds and projection error below two pixels, and captures PNG and JSON evidence. It exercises overlaps, toolbar zoom, changed input and reset. At 390 and 1366 it also checks extreme S/R, undefined rows, zero versus removal, invalid drafts and identical seed 42 results after recovery. SVG presence cannot guarantee visual separation of coincident points. Viewport emulation does not test native touch gestures or hosted service behavior.

## Conditional inputs and recovery

The drafts stage exercises inactive Early and RSD cells, changes to active modes, required columns, all-undefined points, theory-only toggling and merged assumptions. The recovery stage uses desktop Chromium to compare all ZIP members after changing modes and correcting a negative area in a nondefault transfer. It checks that submitted invalid drafts have no current charts or download. Only accepted comparisons can be exported. Original CSV cells retain their trimmed strings. Leave unused columns in place.

The pinned Streamlit version supports page-scoped widget retention. A stopped draft may unmount downstream controls. On a successful run the app retires inactive controls, except intentionally hidden variation settings. Confirmation generations still follow the grouping and allocation fingerprints. These controls stay in the current Streamlit session only.
