# Verification record

## Scope and reproducibility

- Candidate revision, parent, environment and exact entry point
- Allowed synthetic fixtures and excluded data
- Dependency versions, command, exit code and artifact checksums
- Expected behavior, units, invariants, numerical representation and limits

## Consolidated round

- Last validated SHA, checkout status, relevant diff and reused evidence
- Confirmed findings grouped by scientific assumptions, ordinary defects and urgent release or security blockers
- Immediate containment, reviewer routing, unresolved decisions and expected outcomes
- Development rounds, full verification attempts, elapsed time and timing source
- Collected and passed tests by stage, entry-point coverage, export differences and unverified cases

## Developer regression cycle

1. Record the proposed change and affected requirements.
2. Save the smallest failing input, original test bytes, failing revision and observed output. Keep a separate record for test infrastructure failures.
3. Derive an expected answer from the specification before reading the implementation. Explain any tolerance. Include a case on either side of each boundary.
4. Run focused checks while fixing the batch. Inspect the diff, blind spots and side effects together.
5. Run the full suite once on the consolidated candidate, exercise the user entry point and replay exports. Compare against the prior baseline. Preserve failures and rerun after repairs.

## Independent review record

Default status is pending. An automated run cannot complete this section.

- Reviewer role and independence from implementation
- Exact revision and scope reviewed
- Specification-derived predictions recorded before inspecting code
- Counterexamples, independent commands and results
- Diff findings, missed cases and residual risks
- Separate decision, date and evidence reference

## Decision

- Changes requiring domain review and its outcome
- Milestone decision and remaining blockers
- Unverified environments, concurrency, resource ceilings and security assumptions
- Publication authorization and rollback plan tracked separately

Keep private identifiers, credentials, internal links and real user inputs out of reusable copies.
