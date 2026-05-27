"""
new_run.py
----------
Scaffolds a new run folder so each Colab experiment is self-contained.
Run this BEFORE starting a new Colab session.

Usage:
  python3 new_run.py run_02_focused_hotspot
  python3 new_run.py run_03_shorter_binder

What it creates:
  runs/<run_name>/
  ├── bindcraft_output/   ← paste your Colab download here
  ├── notes.md            ← pre-filled with space for your observations
  └── params.json         ← copy of the last run's params for you to edit
"""

import os
import sys
import json
import shutil
from datetime import date

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
RUNS_DIR   = os.path.join(SCRIPT_DIR, "runs")

# ─── Parse argument ───────────────────────────────────────────────────────────

if len(sys.argv) < 2:
    print("Usage: python3 new_run.py <run_name>")
    print()
    print("Examples:")
    print("  python3 new_run.py run_02_focused_hotspot")
    print("  python3 new_run.py run_03_shorter_binder")
    print()
    print("Run names should be descriptive — they become folder names.")
    sys.exit(0)

run_name = sys.argv[1].strip().replace(" ", "_")
run_dir  = os.path.join(RUNS_DIR, run_name)

if os.path.exists(run_dir):
    print(f"ERROR: Run folder already exists: {run_dir}")
    print("Choose a different name or delete the existing folder.")
    sys.exit(1)

# ─── Find the most recent previous run ───────────────────────────────────────

existing_runs = sorted([
    d for d in os.listdir(RUNS_DIR)
    if os.path.isdir(os.path.join(RUNS_DIR, d))
]) if os.path.exists(RUNS_DIR) else []

prev_params = None
prev_run_name = None
for r in reversed(existing_runs):
    candidate = os.path.join(RUNS_DIR, r, "params.json")
    if os.path.exists(candidate):
        with open(candidate) as f:
            prev_params = json.load(f)
        prev_run_name = r
        break

# Fall back to the template params in 02_bindcraft_colab/
if prev_params is None:
    template = os.path.join(
        os.path.dirname(SCRIPT_DIR), "02_bindcraft_colab", "bindcraft_pd1_params.json"
    )
    if os.path.exists(template):
        with open(template) as f:
            prev_params = json.load(f)

# ─── Determine run number ─────────────────────────────────────────────────────

run_number = len(existing_runs) + 1

# ─── Create folder structure ──────────────────────────────────────────────────

os.makedirs(os.path.join(run_dir, "bindcraft_output"), exist_ok=True)

# ─── Write params.json ────────────────────────────────────────────────────────

new_params = prev_params.copy() if prev_params else {}
new_params["_run"] = run_name
new_params["_date"] = str(date.today())
new_params["_copied_from"] = prev_run_name or "template"
new_params["_note"] = "Edit the parameters below before running Colab"

params_path = os.path.join(run_dir, "params.json")
with open(params_path, "w") as f:
    json.dump(new_params, f, indent=2)

# ─── Write notes.md ───────────────────────────────────────────────────────────

notes_content = f"""# {run_name.replace("_", " ").title()}

**Date**: {date.today()}
**Run number**: {run_number}
**Based on**: {prev_run_name or "baseline template"}

---

## What I Changed and Why

(Fill in before running Colab)

| Parameter | Previous Value | New Value | Reason |
|---|---|---|---|
| hotspot_res | | | |
| binder_length | | | |
| num_designs | | | |

---

## Hypothesis

What do I expect to happen differently from the last run?

---

## Results

(Fill in after running analyze_results.py)

- Total candidates: 
- Pass rate: 
- Top pLDDT: 
- Top iPTM: 
- Top PAE: 

---

## Observations

(What patterns do you see in the plots?)

---

## Conclusion and Next Run

Based on these results, the next experiment should:
"""

notes_path = os.path.join(run_dir, "notes.md")
with open(notes_path, "w") as f:
    f.write(notes_content)

# ─── Print summary ────────────────────────────────────────────────────────────

print()
print("=" * 60)
print(f"  Created: runs/{run_name}/")
print("=" * 60)
print()
print("  Folder contents:")
print(f"    bindcraft_output/  ← paste Colab download here")
print(f"    notes.md           ← fill in your changes and observations")
print(f"    params.json        ← edit before Colab run")
print()
if prev_params:
    print(f"  Current parameters (copied from {prev_run_name or 'template'}):")
    for k, v in new_params.items():
        if not k.startswith("_"):
            print(f"    {k}: {v}")
print()
print("  Steps:")
print(f"  1. Edit runs/{run_name}/params.json with your new settings")
print(f"  2. Fill in runs/{run_name}/notes.md (what you're testing and why)")
print(f"  3. Run Colab with the new parameters")
print(f"  4. Download results into runs/{run_name}/bindcraft_output/")
print(f"  5. Run: python3 analyze_results.py runs/{run_name}")
print(f"  6. Run: python3 compare_runs.py  (to compare with previous runs)")
print("=" * 60)
