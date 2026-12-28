# DS Profile Simulator v1

Use synthetic profiles only. This exploratory tool illustrates how distinct redistributions can yield identical summary scores. It sets no acceptance rules.

## Reproduce the example

1. Run simulator.py as described in DESIGN.md. Reset starts with four equal areas and the first two peaks early. The measured and reference markers coincide at S/R 1 and Overall Similarity 100%.
2. In Space 1 set target RSD to zero. Every draw now matches its input. Try separate counts, per-peak targets from the input grid or synthetic replicate CSV rows. Use ID headers in any order. Input fields commit on blur or Ctrl+Enter.
3. Reset and choose Space 3, then Transfer / compensate. Set End and Step to 0.2. The default transfer moves 0.2 percentage points from P1 to P2 at the endpoint. Change P2's coefficient to 0 and P3's to 1 to shift across the partition. Both give 99.8% similarity. S/R changes from 1 to 50/49.8. Compare with six draws per step and toggle them off and back on.
4. For depletion, use Local factors and enter −1 for each selected peak, zero elsewhere. At amplitude 1 those peaks disappear. Positive slopes enrich. Direct target with one positive entry concentrates all area there. Global tilt in Space 2 follows reference row order.
5. For the PS example choose 12 peaks and Space 2 → PS model. The default four sites map 16 equiprobable states to 12 peaks. To obtain zero independent residual set both input area columns to 12.5 for P1, P4, P7 and P10 and 6.25 elsewhere. Explore other site assumptions and compare the endpoint predictions. Assignment is optional for ordinary analysis.
6. Download the ZIP before changing inputs. Results identify scenario and replicate (zero denotes a baseline or theory). Statistics summarize areas. Settings contain the input table, vector or model, and variation parameters. For replay use the same package versions and enter the settings manually.

Use paired columns for common IDs, including explicit zeros for known absences. Never substitute zero for an unknown. Confirm merged groups only after aggregating the same constituents on both sides. Recheck allocations after every edit. Changing peak count rebuilds the input example. Chart spacing never reassigns peaks.

## Replaying a schema 2 download

Set peak count from ids, copy inputs in columns order and restore merged, common_groups_confirmed and merged_allocation_confirmed. Restore partition and middle. For DS assignment or PS mode, enter sites in order (Rp and Δ), select hypothesis and restore each mapping triple in elution order. Its fields are state, zero-based index into ids and early fraction. Restore mixed_ds_confirmed when present. Check early against the displayed frozen fractions. A null early array means S/R was unavailable.

Select space and mode. Both distribution spaces support Transfer / compensate. Use signed percentage points per unit amplitude with coefficients summing to zero. Set start, end and step and match vector to ids in order when applicable. Global tilt derives its slopes from that order. Check amplitudes against the exported list.

Restore enabled, source and seed where present. For uniform noise use the first target value. For per-peak noise use the RSD input column. For Space 1 restore reference_count and sample_count or use the corresponding whole rows. In reference_replicates and sample_replicates, enter input_ids as the header and input_rows exactly as recorded. The normalized_percent arrays use normalized_ids order and provide a cross-check. Scenario resampling uses only sample_replicates. Restore resolution and overlay_points for the same display. The extreme_points list records the default metric extrema independently of manual selection.

When a peak ID or DS assignment changes, confirm the new common grouping. An allocation change requires a fresh early allocation confirmation. Until then S/R is undefined. Check the per-peak changes even when similarity stays constant. With four equal reference peaks, removing P1 and keeping P2–P4 above 25% caps the three matched contributions at 25% each. Both [0,33,33,34] and [0,28,30,42] yield 75%, while S/R changes from 50/33 to 50/28 for P1 and P2 early.

## Exact transfers in Revision 5

Transfer coefficients are signed percentage points per amplitude unit. The entries must balance exactly. Both profiles are normalized separately from their decimal fields. The exact-reference table shows the fractions used for transfers. For raw weights 1 and 2, moving all of P1 to P2 at amplitude 1 requires -100/3 and 100/3. A finite decimal below the exact amount leaves a real residual. A decimal above it is rejected, even when both look identical at display precision. For raw 23 and 9977 use -0.23 and 0.23.

Use vector_input in ID order for transfer replay. The numeric vector and CSV columns are approximations. Check exact_reference_percent and exact_amplitudes for the rational reference and sweep. Use start, end and step to restore the controls. No extra digits lost by a browser numeric control can be recovered. For precise coefficients use the text fields.

## Numeric and grouping limits

Use input_text_rows with input_ids for lossless replay of whole-row numeric fields. input_rows and normalized_percent remain floating approximations. The application may reject unsupported numeric ranges, including positive early subtotals that produce S/R beyond the floating range. Zero or unconfirmed early area still yields an undefined score. Decimal tokens retain the 128-character bound. Signed integer fractions can use up to 2048 characters so exact normalized references can be copied.

Resampling stops when a selected row has no positive peak in common with its theoretical profile. Check ID alignment and replicate coverage or choose theory only. No redraw is performed. Modeled coelution does not establish an observed merge. Confirm mixed DS allocations, including uniform fractional early assignments, before interpreting S/R. Confirm actual observed common grouping separately.

## v1.1 interaction

Use 2–64 peaks. Paste headerless CSV and click Apply peak inputs, leave the field or use Ctrl+Enter. A submitted invalid peak draft stays editable. Only the stale measured summary may remain, with downloads blocked. A reported zero and confirmed removal have distinct input records but equal numeric area. A missing value stops the comparison.

The joint chart fits defined points on input changes. Reset chart view restores the full range after toolbar zoom. Very wide S/R ranges use a labeled log scale. An open measured ring and reference diamond help distinguish nearby values. Coincident points stay at their actual coordinates. Read each point lists the underlying values. Undefined S/R appears separately. Use Compact peak view on narrow screens.
