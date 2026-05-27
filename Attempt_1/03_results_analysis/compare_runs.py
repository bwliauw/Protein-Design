"""
compare_runs.py
---------------
Loads results from ALL completed runs and compares them side by side.
Run this after you have two or more completed runs.

Usage:
  python3 compare_runs.py

Outputs (saved to 03_results_analysis/):
  - run_comparison.png   : side-by-side metric plots across runs
  - run_summary.csv      : one row per run with key statistics
"""

import os
import sys
import json
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import seaborn as sns

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
RUNS_DIR   = os.path.join(SCRIPT_DIR, "runs")

PLDDT_MIN = 80.0
IPTM_MIN  = 0.55
PAE_MAX   = 10.0

# ─── Discover completed runs ──────────────────────────────────────────────────

if not os.path.exists(RUNS_DIR):
    print("No runs/ folder found. Create runs with: python3 new_run.py <name>")
    sys.exit(0)

all_runs = sorted([
    d for d in os.listdir(RUNS_DIR)
    if os.path.isdir(os.path.join(RUNS_DIR, d))
])

completed_runs = []  # (run_name, dataframe, params_dict)

for run_name in all_runs:
    run_dir    = os.path.join(RUNS_DIR, run_name)
    output_dir = os.path.join(run_dir, "bindcraft_output")

    # Find CSV
    csv_path = None
    for fname in ["final_design_stats.csv", "design_stats.csv", "results.csv"]:
        candidate = os.path.join(output_dir, fname)
        if os.path.exists(candidate):
            csv_path = candidate
            break

    if csv_path is None:
        print(f"  Skipping {run_name}: no CSV in bindcraft_output/ (run not yet complete)")
        continue

    df = pd.read_csv(csv_path)

    # Standardize columns
    col_map = {
        "binder_plddt":    ["binder_plddt", "plddt", "pLDDT", "binder_score"],
        "i_ptm":           ["i_ptm", "iptm", "iPTM", "interface_ptm"],
        "pae_interaction": ["pae_interaction", "pae", "PAE", "interface_pae"],
    }
    for std, variants in col_map.items():
        if std not in df.columns:
            for v in variants:
                if v in df.columns:
                    df[std] = df[v]
                    break

    required = ["binder_plddt", "i_ptm", "pae_interaction"]
    if any(c not in df.columns for c in required):
        print(f"  Skipping {run_name}: missing required columns")
        continue

    df["passes_all"] = (
        (df["binder_plddt"] >= PLDDT_MIN) &
        (df["i_ptm"]        >= IPTM_MIN)  &
        (df["pae_interaction"] <= PAE_MAX)
    )

    # Load params if available
    params = {}
    params_path = os.path.join(run_dir, "params.json")
    if os.path.exists(params_path):
        with open(params_path) as f:
            params = json.load(f)

    completed_runs.append((run_name, df, params))
    print(f"  Loaded: {run_name} ({len(df)} candidates, {df['passes_all'].sum()} passed)")

print()

if len(completed_runs) == 0:
    print("No completed runs found (runs with bindcraft_output/final_design_stats.csv).")
    print("Complete at least one Colab run first.")
    sys.exit(0)

if len(completed_runs) == 1:
    print("Only one completed run found. Run analyze_results.py for single-run analysis.")
    print("Complete a second run to enable comparison.")
    sys.exit(0)

# ─── Build summary table ─────────────────────────────────────────────────────

rows = []
for run_name, df, params in completed_runs:
    n_total = len(df)
    n_pass  = df["passes_all"].sum()
    rows.append({
        "run":            run_name,
        "n_candidates":   n_total,
        "n_passing":      int(n_pass),
        "pass_rate_%":    round(100 * n_pass / n_total, 1),
        "median_plddt":   round(df["binder_plddt"].median(), 1),
        "median_iptm":    round(df["i_ptm"].median(), 3),
        "median_pae":     round(df["pae_interaction"].median(), 1),
        "top_plddt":      round(df["binder_plddt"].max(), 1),
        "top_iptm":       round(df["i_ptm"].max(), 3),
        "best_pae":       round(df["pae_interaction"].min(), 1),
        "hotspot_res":    params.get("hotspot_res", "unknown")[:40],
        "binder_length":  params.get("binder_length", "unknown"),
        "num_designs":    params.get("num_designs", "unknown"),
    })

summary_df = pd.DataFrame(rows)

print("=" * 70)
print("  RUN COMPARISON SUMMARY")
print("=" * 70)
display_cols = ["run", "n_candidates", "n_passing", "pass_rate_%",
                "median_plddt", "median_iptm", "median_pae"]
print(summary_df[display_cols].to_string(index=False))
print()

summary_path = os.path.join(SCRIPT_DIR, "run_summary.csv")
summary_df.to_csv(summary_path, index=False)
print(f"  Saved summary to: run_summary.csv")

# ─── Comparison plots ─────────────────────────────────────────────────────────

n_runs = len(completed_runs)
palette = sns.color_palette("tab10", n_runs)

fig, axes = plt.subplots(2, 3, figsize=(16, 10))
fig.suptitle("Run Comparison — PD-1 Minibinder Campaigns", fontsize=14, fontweight="bold")

metrics = [
    ("binder_plddt",    "pLDDT (Binder Folding)",    PLDDT_MIN, "≥", [40, 100]),
    ("i_ptm",           "iPTM (Interface Confidence)",IPTM_MIN,  "≥", [0, 1]),
    ("pae_interaction", "PAE at Interface (Å)",       PAE_MAX,   "≤", [0, 30]),
]

# Row 1: overlapping histograms per metric
for ax, (col, title, threshold, direction, xlim) in zip(axes[0], metrics):
    for (run_name, df, _), color in zip(completed_runs, palette):
        ax.hist(df[col].dropna(), bins=20, alpha=0.5,
                label=run_name.replace("_", " "), color=color, density=True)
    ax.axvline(threshold, color="black", linestyle="--", linewidth=1.5,
               label=f"Threshold ({direction}{threshold})")
    ax.set_xlabel(title); ax.set_ylabel("Density"); ax.set_xlim(xlim)
    ax.legend(fontsize=7)

# Row 2: pass rates bar chart + iPTM vs pLDDT scatter + PAE vs pLDDT scatter
ax_bar = axes[1][0]
run_labels = [r.replace("_", "\n") for r, _, _ in completed_runs]
pass_rates  = [100 * df["passes_all"].sum() / len(df) for _, df, _ in completed_runs]
bars = ax_bar.bar(run_labels, pass_rates, color=palette[:n_runs], edgecolor="white", width=0.6)
ax_bar.set_ylabel("Pass Rate (%)")
ax_bar.set_title("Pass Rate by Run")
ax_bar.set_ylim(0, max(pass_rates) * 1.3 + 2)
for bar, pct in zip(bars, pass_rates):
    ax_bar.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.5,
                f"{pct:.1f}%", ha="center", va="bottom", fontsize=9)
ax_bar.tick_params(axis="x", labelsize=7)

ax_scatter1 = axes[1][1]
for (run_name, df, _), color in zip(completed_runs, palette):
    ax_scatter1.scatter(df["binder_plddt"], df["i_ptm"],
                        alpha=0.4, s=30, color=color, label=run_name.replace("_", " "))
ax_scatter1.axvline(PLDDT_MIN, color="red",    linestyle="--", alpha=0.4)
ax_scatter1.axhline(IPTM_MIN,  color="orange", linestyle="--", alpha=0.4)
ax_scatter1.fill_betweenx([IPTM_MIN, 1], PLDDT_MIN, 100, alpha=0.04, color="green")
ax_scatter1.set_xlabel("pLDDT"); ax_scatter1.set_ylabel("iPTM")
ax_scatter1.set_title("pLDDT vs iPTM (all runs)")
ax_scatter1.set_xlim(40, 100); ax_scatter1.set_ylim(0, 1)
ax_scatter1.legend(fontsize=7)

ax_scatter2 = axes[1][2]
for (run_name, df, _), color in zip(completed_runs, palette):
    ax_scatter2.scatter(df["binder_plddt"], df["pae_interaction"],
                        alpha=0.4, s=30, color=color, label=run_name.replace("_", " "))
ax_scatter2.axvline(PLDDT_MIN, color="red",   linestyle="--", alpha=0.4)
ax_scatter2.axhline(PAE_MAX,   color="orange",linestyle="--", alpha=0.4)
ax_scatter2.set_xlabel("pLDDT"); ax_scatter2.set_ylabel("PAE at Interface (Å)")
ax_scatter2.set_title("pLDDT vs PAE (all runs)")
ax_scatter2.set_xlim(40, 100); ax_scatter2.invert_yaxis()
ax_scatter2.legend(fontsize=7)

plt.tight_layout()
comparison_path = os.path.join(SCRIPT_DIR, "run_comparison.png")
plt.savefig(comparison_path, dpi=150, bbox_inches="tight")
print(f"  Saved comparison plot to: run_comparison.png")

print()
print("=" * 70)
print("  KEY QUESTIONS TO ASK WHEN COMPARING RUNS:")
print()
print("  1. Which run had the highest pass rate?")
print("     → That parameter combination is worth scaling up")
print()
print("  2. Did pLDDT or iPTM drive the improvement?")
print("     → pLDDT = folding quality (affected by binder_length, hotspot count)")
print("     → iPTM  = binding quality (affected by hotspot_res selection)")
print()
print("  3. Do the scatter plots show distinct clusters per run?")
print("     → Clusters = different backbone topologies landing in different parts")
print("       of metric space. You want the run that pushes the cloud toward")
print("       the upper-right (high pLDDT + high iPTM).")
print("=" * 70)
