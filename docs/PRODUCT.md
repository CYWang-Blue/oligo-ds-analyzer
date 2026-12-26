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
