# Verification record

## Scope and reproducibility

- Candidate revision, parent, environment and exact entry point
- Allowed synthetic fixtures and excluded data
- Dependency versions, command, exit code and artifact checksums
- Expected behavior, units, invariants, numerical representation and limits

## Developer regression cycle

1. Record the proposed change and affected requirements.
2. Save the smallest failing input, original test bytes, failing revision and observed output. Keep a separate record for test infrastructure failures.
3. Derive an expected answer from the specification before reading the implementation. Explain any tolerance. Include a case on either side of each boundary.
4. Run the existing suite, deterministic checks and user-entry smoke tests. Replay exports from recorded inputs. Compare against the previous baseline and explain differences.
5. Inspect the diff, untested cases and side effects. Repair the cause, add neighboring cases and rerun the full suite from a clean state. Retain both outcomes.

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
