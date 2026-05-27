"""
analyze_results.py
------------------
Analyzes BindCraft output for a specific run.
All outputs (plots, shortlist CSV) are saved INTO the run folder,
so each run's results are fully self-contained.

Usage:
  python3 analyze_results.py runs/run_01_baseline
  python3 analyze_results.py runs/run_02_focused_hotspot

The run folder must contain a 'bindcraft_output/' subfolder with:
  - final_design_stats.csv  (or design_stats.csv / results.csv)
  - *.pdb files for passing designs
"""

import os
import sys
import glob
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import seaborn as sns

# ─── Configuration ─────────────────────────────────────────────────────────────

PLDDT_MIN = 80.0
IPTM_MIN  = 0.55
PAE_MAX   = 10.0
TOP_N     = 5

# ─── Resolve run directory ────────────────────────────────────────────────────

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

if len(sys.argv) < 2:
    # No argument: list available runs and exit
    runs_dir = os.path.join(SCRIPT_DIR, "runs")
    available = sorted([
        d for d in os.listdir(runs_dir)
        if os.path.isdir(os.path.join(runs_dir, d))
    ]) if os.path.exists(runs_dir) else []

    print("Usage: python3 analyze_results.py runs/<run_folder_name>")
    print()
    if available:
        print("Available runs:")
        for r in available:
            run_path = os.path.join(runs_dir, r)
            has_data = os.path.exists(os.path.join(run_path, "bindcraft_output"))
            status = "ready" if has_data else "no data yet"
            print(f"  {r}  [{status}]")
    else:
        print("No run folders found. Run: python3 new_run.py <run_name>")
    sys.exit(0)

run_dir_arg = sys.argv[1]

# Support both relative (runs/run_01) and absolute paths
if os.path.isabs(run_dir_arg):
    RUN_DIR = run_dir_arg
else:
    RUN_DIR = os.path.join(SCRIPT_DIR, run_dir_arg)

if not os.path.isdir(RUN_DIR):
    print(f"ERROR: Run directory not found: {RUN_DIR}")
    print("Create it with: python3 new_run.py <run_name>")
    sys.exit(1)

RUN_NAME = os.path.basename(RUN_DIR)
OUTPUT_DIR = os.path.join(RUN_DIR, "bindcraft_output")

# ─── Load CSV ─────────────────────────────────────────────────────────────────

csv_candidates = [
    os.path.join(OUTPUT_DIR, "final_design_stats.csv"),
    os.path.join(OUTPUT_DIR, "design_stats.csv"),
    os.path.join(OUTPUT_DIR, "results.csv"),
]

csv_path = None
for candidate in csv_candidates:
    if os.path.exists(candidate):
        csv_path = candidate
        break

is_mock = False
if csv_path is None:
    print("=" * 60)
    print(f"  Run: {RUN_NAME}")
    print(f"  NOTE: No CSV found in {OUTPUT_DIR}/")
    print()
    print("  Generating MOCK data so you can explore the workflow.")
    print("  When your Colab run is done:")
    print(f"  1. Download the results folder from Colab")
    print(f"  2. Place its contents inside:")
    print(f"     {OUTPUT_DIR}/")
    print(f"  3. Re-run this script")
    print("=" * 60)
    print()

    import numpy as np
    np.random.seed(42)
    n = 80
    df = pd.DataFrame({
        "design_name":    [f"design_{i+1:03d}" for i in range(n)],
        "binder_plddt":   np.clip(np.random.normal(76, 10, n), 40, 99),
        "i_ptm":          np.clip(np.random.normal(0.50, 0.12, n), 0.1, 0.95),
        "pae_interaction":np.clip(np.random.normal(12, 4, n), 3, 30),
        "binder_length":  np.random.randint(65, 101, n),
        "interface_sasa": np.clip(np.random.normal(750, 150, n), 300, 1400),
    })
    is_mock = True
else:
    print(f"Loading: {csv_path}")
    df = pd.read_csv(csv_path)

# ─── Standardize column names ─────────────────────────────────────────────────

col_map = {
    "binder_plddt":    ["binder_plddt", "plddt", "pLDDT", "binder_score"],
    "i_ptm":           ["i_ptm", "iptm", "iPTM", "interface_ptm"],
    "pae_interaction": ["pae_interaction", "pae", "PAE", "interface_pae"],
    "binder_length":   ["binder_length", "length", "n_residues"],
}
for standard_name, variants in col_map.items():
    if standard_name not in df.columns:
        for v in variants:
            if v in df.columns:
                df[standard_name] = df[v]
                break

required = ["binder_plddt", "i_ptm", "pae_interaction"]
missing = [c for c in required if c not in df.columns]
if missing:
    print(f"\nERROR: Could not find columns: {missing}")
    print(f"Available columns: {list(df.columns)}")
    sys.exit(1)

# ─── Apply filters ────────────────────────────────────────────────────────────

df["passes_plddt"] = df["binder_plddt"] >= PLDDT_MIN
df["passes_iptm"]  = df["i_ptm"]  >= IPTM_MIN
df["passes_pae"]   = df["pae_interaction"] <= PAE_MAX
df["passes_all"]   = df["passes_plddt"] & df["passes_iptm"] & df["passes_pae"]

n_total = len(df)
n_pass  = df["passes_all"].sum()
pass_rate = 100 * n_pass / n_total

# ─── Summary ──────────────────────────────────────────────────────────────────

print()
print("=" * 60)
print(f"  RESULTS: {RUN_NAME}" + (" [MOCK]" if is_mock else ""))
print("=" * 60)
print(f"  Total candidates:   {n_total}")
print(f"  Passed all filters: {n_pass} ({pass_rate:.1f}%)")
print(f"  Failed pLDDT ≥ {PLDDT_MIN}: {(~df['passes_plddt']).sum()}")
print(f"  Failed iPTM ≥ {IPTM_MIN}:  {(~df['passes_iptm']).sum()}")
print(f"  Failed PAE ≤ {PAE_MAX}:   {(~df['passes_pae']).sum()}")
print()

# ─── Failure diagnosis ────────────────────────────────────────────────────────

failed = df[~df["passes_all"]]
if len(failed) > 0:
    plddt_only = failed[~failed["passes_plddt"] & failed["passes_iptm"] & failed["passes_pae"]]
    iptm_only  = failed[failed["passes_plddt"] & ~failed["passes_iptm"] & failed["passes_pae"]]
    pae_only   = failed[failed["passes_plddt"] & failed["passes_iptm"] & ~failed["passes_pae"]]

    print("  FAILURE DIAGNOSIS:")
    if len(plddt_only):
        print(f"    → {len(plddt_only)} failed pLDDT only → binder not folding → try longer binder or different hotspots")
    if len(iptm_only):
        print(f"    → {len(iptm_only)} failed iPTM only  → not binding → try focused hotspot subset")
    if len(pae_only):
        print(f"    → {len(pae_only)} failed PAE only   → interface uncertain → increase num_seqs or lower sampling_temp")
    multi = len(failed) - len(plddt_only) - len(iptm_only) - len(pae_only)
    if multi:
        print(f"    → {multi} failed multiple filters")
    print()

# ─── Rank passing designs ─────────────────────────────────────────────────────

passing = df[df["passes_all"]].copy()
if len(passing) > 0:
    passing["composite_score"] = (
        (passing["binder_plddt"] / 100) * 0.35 +
        passing["i_ptm"] * 0.45 +
        (1 - passing["pae_interaction"] / 30) * 0.20
    )
    passing = passing.sort_values("composite_score", ascending=False)

    print(f"  TOP {min(TOP_N, len(passing))} CANDIDATES:")
    print(f"  {'Rank':<5} {'Design':<15} {'pLDDT':<8} {'iPTM':<8} {'PAE':<8} {'Score'}")
    print(f"  {'-'*55}")
    for i, (_, row) in enumerate(passing.head(TOP_N).iterrows()):
        name = row.get("design_name", f"design_{i+1}")
        print(f"  {i+1:<5} {str(name):<15} {row['binder_plddt']:<8.1f} "
              f"{row['i_ptm']:<8.3f} {row['pae_interaction']:<8.1f} {row['composite_score']:.3f}")

    shortlist_path = os.path.join(RUN_DIR, "top_candidates.csv")
    passing.head(TOP_N).to_csv(shortlist_path, index=False)
    print(f"\n  Saved shortlist to: {RUN_NAME}/top_candidates.csv")
else:
    print("  No designs passed all filters.")
    print("  Consult parameter_iteration_guide.md for next steps.")

# ─── Metric distribution plots ───────────────────────────────────────────────

print("\n  Generating plots...")
fig, axes = plt.subplots(1, 3, figsize=(15, 5))
fig.suptitle(f"BindCraft Results — {RUN_NAME}" + (" [MOCK]" if is_mock else ""),
             fontsize=13, fontweight="bold")

plot_configs = [
    ("binder_plddt",    "pLDDT (Binder Folding Confidence)", PLDDT_MIN, "≥", "Blues",   [40, 100]),
    ("i_ptm",           "iPTM (Interface Confidence)",        IPTM_MIN,  "≥", "Greens",  [0, 1]),
    ("pae_interaction", "PAE at Interface (Å)",               PAE_MAX,   "≤", "Oranges", [0, 30]),
]
for ax, (col, title, threshold, direction, cmap, xlim) in zip(axes, plot_configs):
    values = df[col].dropna()
    mask = values >= threshold if direction == "≥" else values <= threshold
    ax.hist(values[mask],  bins=15, alpha=0.8, color=sns.color_palette(cmap, 3)[2], label=f"Pass ({mask.sum()})")
    ax.hist(values[~mask], bins=15, alpha=0.8, color="lightcoral",                  label=f"Fail ({(~mask).sum()})")
    ax.axvline(threshold, color="red", linestyle="--", linewidth=1.5, label=f"Threshold ({direction}{threshold})")
    ax.set_xlabel(title); ax.set_ylabel("Count"); ax.set_xlim(xlim); ax.legend(fontsize=9)

plt.tight_layout()
dist_path = os.path.join(RUN_DIR, "metric_distributions.png")
plt.savefig(dist_path, dpi=150, bbox_inches="tight")
print(f"  Saved: {RUN_NAME}/metric_distributions.png")

# ─── iPTM vs pLDDT scatter ───────────────────────────────────────────────────

fig2, ax2 = plt.subplots(figsize=(8, 6))
colors = df["passes_all"].map({True: "steelblue", False: "lightcoral"})
ax2.scatter(df["binder_plddt"], df["i_ptm"], c=colors, alpha=0.7, s=60,
            edgecolors="white", linewidth=0.5)
ax2.axvline(PLDDT_MIN, color="red",    linestyle="--", alpha=0.5)
ax2.axhline(IPTM_MIN,  color="orange", linestyle="--", alpha=0.5)
ax2.fill_betweenx([IPTM_MIN, 1], PLDDT_MIN, 100, alpha=0.05, color="steelblue")

pass_patch = mpatches.Patch(color="steelblue",  label=f"Pass ({n_pass})")
fail_patch = mpatches.Patch(color="lightcoral", label=f"Fail ({n_total - n_pass})")
ax2.legend(handles=[pass_patch, fail_patch], fontsize=9)
ax2.set_xlabel("pLDDT — Binder Folding Confidence", fontsize=12)
ax2.set_ylabel("iPTM — Interface Confidence", fontsize=12)
ax2.set_title(f"Candidate Landscape: {RUN_NAME}" + (" [MOCK]" if is_mock else ""), fontsize=12)
ax2.set_xlim(40, 100); ax2.set_ylim(0, 1)

scatter_path = os.path.join(RUN_DIR, "iptm_vs_plddt.png")
fig2.savefig(scatter_path, dpi=150, bbox_inches="tight")
print(f"  Saved: {RUN_NAME}/iptm_vs_plddt.png")

print()
print("=" * 60)
print(f"  Done. All outputs saved inside: runs/{RUN_NAME}/")
print("=" * 60)
