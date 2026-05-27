# BindCraft on Google Colab — Cell-by-Cell Instructions

## Before You Start

You need:
- A Google account (free Gmail is fine)
- The `pd1_chain_A.pdb` file from `01_target_preparation/` uploaded to Colab (see Step 0 below)

Run `python3 prerun_check.py` first to confirm everything is ready locally.

---

## Step 0: Set Up GPU and Upload PDB

1. Go to: https://colab.research.google.com/github/martinpacesa/BindCraft/blob/main/notebooks/BindCraft.ipynb
2. Sign in with your Google account if prompted
3. **Runtime → Change runtime type → T4 GPU → Save**
4. In the left sidebar, click the **folder icon**, then the **upload icon (↑)**
5. Upload `01_target_preparation/pd1_chain_A.pdb`
   - It lands at `/content/pd1_chain_A.pdb` — this is the path you'll use below

---

## Cell 1 — Installation

**Action**: Click Run (▶). No changes needed.

Wait for: `"BindCraft installation is finished, ready to run!"`

This takes **5–10 minutes**. Do not run the next cell until you see this message.

---

## Cell 2 — Mount Your Google Drive

**Action**: Click Run. A popup will ask you to sign in and grant permission — do it.

**Why this matters**: BindCraft saves results to Google Drive as it runs. If your Colab session times out mid-run (free tier has ~2hr limit), your results are safe and you can reconnect and resume. Without this, a timeout means losing everything.

Wait for: `"BindCraft folder successfully created in your drive!"`

---

## Cell 3 — Binder Design Settings

**Action**: Fill in the form fields, then click Run.

```
design_path:               /content/drive/MyDrive/BindCraft/PD1/
binder_name:               PD1
starting_pdb:              /content/pd1_chain_A.pdb
chains:                    A
target_hotspot_residues:   A18,A19,A20,A23,A26,A54,A56,A58,A63,A66,A76,A113,A115,A117,A119,A120,A121,A122,A123,A124,A125,A126
lengths:                   65,100
number_of_final_designs:   5
```

### What each field means

| Field | Value | Why |
|---|---|---|
| `design_path` | Google Drive folder | Where all results are saved |
| `binder_name` | PD1 | Prefix for all output file names |
| `starting_pdb` | your uploaded file | The protein you want to bind |
| `chains` | A | Which chain(s) of the PDB to target |
| `target_hotspot_residues` | see above | PD-1 residues at the PD-L1 interface (computed from structure) |
| `lengths` | 65,100 | Min and max binder length in amino acids |
| `number_of_final_designs` | 5 | **Stop after this many designs PASS all filters** |

**Important about `number_of_final_designs`**: This is NOT how many total attempts to make. The pipeline runs continuously until this many designs *pass all quality filters*. Set to `5` for a first learning run. A real design campaign would use `50-100`.

`load_previous_target_settings`: Leave blank.

---

## Cell 4 — Advanced Settings

**Action**: Leave all dropdowns at **Default**. Click Run.

What the options mean (for reference — don't change yet):
- `design_protocol`: Default uses helical bundle design. "Beta-sheet" exists but needs more compute.
- `prediction_protocol`: Default is fine. "HardTarget" is for difficult targets where AF2 struggles.
- `interface_protocol`: AlphaFold2 is the standard choice.
- `template_protocol`: Default allows limited backbone flexibility.

---

## Cell 5 — Filters

**Action**: Leave at **Default**. Click Run.

Filter options for reference:
- **Default**: Recommended for miniprotein binders
- **Relaxed**: More permissive — higher pass rate but lower experimental success rate
- **Peptide**: For helical peptide binders specifically
- **None**: Benchmarking only — no filtering

---

## Cell 6 — Import Functions and Settings

**Action**: Click Run. No input needed.

This cell checks that your GPU is connected and loads all settings. If it fails with a GPU error, go to Runtime → Change runtime type → T4 GPU.

Wait for: `"Loaded design functions and settings at: [timestamp]"`

---

## Cell 7 — Initialise PyRosetta

**Action**: Click Run. No input needed.

PyRosetta is the molecular modeling library used to calculate interface scores. This takes ~1 minute.

---

## Cell 8 — Run BindCraft!

**Action**: Click Run. This is the main loop.

You will see output like:
```
Starting trajectory: PD1_l78_s482910
Starting trajectory took: 0 hours, 4 minutes, 12 seconds

PD1_l78_s482910_mpnn1 passed all filters
Found 1 MPNN designs passing filters

Starting trajectory: PD1_l91_s109283
...
```

A live counter at the top shows:
- **Sampled Trajectories**: total backbone attempts made
- **Accepted Designs**: designs that passed all filters so far

**Expected runtime**: 1–3 hours for 5 passing designs on a free T4.

You can leave the browser tab open in the background. If the session disconnects, re-run cells 6, 7, and 8 — it will pick up where it left off because results are on Google Drive.

---

## After the Run Completes

### Cell — Consolidate & Rank Designs
Run this. It generates `final_design_stats.csv` ranked by iPTM score.

### Cell — Top 20 Designs
Run this to see your results as a table directly in the notebook.

### Cell — Top Design Display
Run this to see a 3D visualization of your #1 ranked binder inside the notebook (blue = PD-1, pink = binder).

### Cell — Display Animation
Optional. Shows the RFdiffusion trajectory animation for the top design.

---

## Downloading Your Results

Your results are already saved to Google Drive automatically at:
`My Drive/BindCraft/PD1/`

To download:
1. Go to [drive.google.com](https://drive.google.com)
2. Navigate to `BindCraft/PD1/`
3. Right-click → Download (downloads as a zip)
4. Extract and place the contents into:
   `03_results_analysis/runs/run_01_baseline/bindcraft_output/`

The key file is `final_design_stats.csv`. Then run locally:
```bash
python3 analyze_results.py runs/run_01_baseline
```

---

## Troubleshooting

| Problem | Fix |
|---|---|
| "No GPU available" error in Cell 6 | Runtime → Change runtime type → T4 GPU, then re-run from Cell 6 |
| Session disconnects during run | Re-run Cells 6, 7, 8 — Drive saves progress automatically |
| No designs pass filters | Lower `number_of_final_designs` to 3 and try Relaxed filters, or see `parameter_iteration_guide.md` |
| "Could not find BindCraft.ipynb" error | Make sure you're using the updated link (with `/notebooks/` in the path) |
| Installation hangs > 20 min | Runtime → Restart session, then re-run from Cell 1 |
