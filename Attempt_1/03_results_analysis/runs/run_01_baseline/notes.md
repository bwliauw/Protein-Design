# Run 01 — Baseline

## Purpose
First learning run. All 22 hotspot residues at the full PD-1:PD-L1 interface.
Conservative settings to establish a baseline pass rate.

## Parameters Used
See `params.json` in this folder.

| Parameter | Value | Rationale |
|---|---|---|
| hotspot_res | All 22 interface residues | Full interface, no filtering |
| binder_length | 65-100 | Standard miniprotein range |
| num_designs | 10 | Small run for learning |
| num_seqs | 8 | Default |
| sampling_temp | 0.1 | Conservative sequence design |

## Results
- Total candidates: 
- Pass rate: 
- Top pLDDT: 
- Top iPTM: 

## Observations
(Fill in after running analyze_results.py)

## Next Run
Based on these results, try: (see parameter_iteration_guide.md)
