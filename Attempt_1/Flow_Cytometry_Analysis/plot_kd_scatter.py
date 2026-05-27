#!/usr/bin/env python3
"""
Create a 2D scatter plot from CSV data with columns:
1) Sample Name
2) RLU Average
3) RLU STD
4) Kd(M) (header text can vary; first 4 columns are used by position)
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


WT_COLOR = "#000000"  # black
CDR_COLOR = "#FFB6C1"  # light red
FRAMEWORK_COLOR = "#ADD8E6"  # light blue

X_MIN = 0.5e-9
X_MAX = 1e-7
Y_MIN = 0.0
Y_MAX = 7.5
AB_FREE_RESPONSE_Y = 7.29
TICK_FONT_SCALE = 1.3
AXIS_LABEL_FONT_SCALE = 1.5


def _resolve_font_size(value: object, fallback: float) -> float:
    if isinstance(value, (int, float)):
        return float(value)
    named_sizes = {
        "xx-small": 6.0,
        "x-small": 8.0,
        "small": 10.0,
        "medium": 12.0,
        "large": 14.0,
        "x-large": 16.0,
        "xx-large": 18.0,
    }
    return named_sizes.get(str(value).strip().lower(), fallback)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Plot Kd(M) vs RLU Average as a 2D scatter plot with error bars."
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Path to input CSV (first 4 columns: Sample Name, RLU Average, RLU STD, Kd(M)).",
    )
    parser.add_argument(
        "--output",
        default=None,
        help=(
            "Optional output PNG path. "
            "Defaults to '<input_stem>_kd_vs_rlu_scatter.png' next to the input CSV."
        ),
    )
    return parser.parse_args()


def classify_sample(sample_name: str) -> str:
    name = str(sample_name).strip().lower()
    if "wt" in name:
        return "WT"
    if "cdr" in name:
        return "CDR Mutations"
    if "variant_" in name:
        return "Framework Mutations"
    raise ValueError(
        f"Could not classify sample '{sample_name}'. "
        "Expected 'WT', 'CDR', or 'Variant_' in sample name."
    )


def load_and_validate_data(csv_path: Path) -> pd.DataFrame:
    if not csv_path.exists():
        raise FileNotFoundError(f"Input CSV not found: {csv_path}")

    raw = pd.read_csv(csv_path)
    if raw.shape[1] < 4:
        raise ValueError(
            "Input CSV must have at least 4 columns: "
            "Sample Name, RLU Average, RLU STD, Kd(M)."
        )

    df = raw.iloc[:, :4].copy()
    df.columns = ["sample_name", "rlu_avg", "rlu_std", "kd_m"]

    df["sample_name"] = df["sample_name"].astype(str)
    df["rlu_avg"] = pd.to_numeric(df["rlu_avg"], errors="coerce")
    df["rlu_std"] = pd.to_numeric(df["rlu_std"], errors="coerce")
    df["kd_m"] = pd.to_numeric(df["kd_m"], errors="coerce")

    bad_numeric = df[df[["rlu_avg", "rlu_std", "kd_m"]].isna().any(axis=1)]
    if not bad_numeric.empty:
        bad_names = bad_numeric["sample_name"].tolist()
        raise ValueError(
            "Found non-numeric or missing values in RLU Average, RLU STD, or Kd(M) "
            f"for samples: {bad_names}"
        )

    non_positive_kd = df[df["kd_m"] <= 0]
    if not non_positive_kd.empty:
        bad_names = non_positive_kd["sample_name"].tolist()
        raise ValueError(
            f"Kd(M) must be > 0 for log x-axis. Invalid samples: {bad_names}"
        )

    df["sample_type"] = df["sample_name"].map(classify_sample)
    return df


def plot_kd_vs_rlu(df: pd.DataFrame, output_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(8, 7.8))
    base_tick_font = _resolve_font_size(plt.rcParams.get("xtick.labelsize", "medium"), 12.0)
    base_label_font = _resolve_font_size(plt.rcParams.get("axes.labelsize", "medium"), 12.0)
    tick_font_size = base_tick_font * TICK_FONT_SCALE
    axis_label_font_size = base_label_font * AXIS_LABEL_FONT_SCALE

    wt_df = df[df["sample_type"] == "WT"]
    cdr_df = df[df["sample_type"] == "CDR Mutations"]
    framework_df = df[df["sample_type"] == "Framework Mutations"]

    if not wt_df.empty:
        ax.errorbar(
            wt_df["kd_m"],
            wt_df["rlu_avg"],
            yerr=wt_df["rlu_std"],
            fmt="o",
            color=WT_COLOR,
            ecolor=WT_COLOR,
            markeredgecolor="black",
            markeredgewidth=0.5,
            markersize=7,
            elinewidth=1.0,
            capsize=3,
            label="WT",
            zorder=3,
        )

    if not cdr_df.empty:
        ax.errorbar(
            cdr_df["kd_m"],
            cdr_df["rlu_avg"],
            yerr=cdr_df["rlu_std"],
            fmt="o",
            color=CDR_COLOR,
            ecolor=CDR_COLOR,
            markeredgecolor="black",
            markeredgewidth=0.5,
            markersize=7,
            elinewidth=1.0,
            capsize=3,
            label="CDR Mutations",
            zorder=3,
        )

    if not framework_df.empty:
        ax.errorbar(
            framework_df["kd_m"],
            framework_df["rlu_avg"],
            yerr=framework_df["rlu_std"],
            fmt="o",
            color=FRAMEWORK_COLOR,
            ecolor=FRAMEWORK_COLOR,
            markeredgecolor="black",
            markeredgewidth=0.5,
            markersize=7,
            elinewidth=1.0,
            capsize=3,
            label="Framework Mutations",
            zorder=3,
        )

    ax.axhline(
        y=AB_FREE_RESPONSE_Y,
        color="red",
        linestyle="--",
        linewidth=1.5,
        label="Ab-Free Response",
        zorder=2,
    )

    ax.set_xscale("log")
    ax.set_xlim(X_MIN, X_MAX)
    ax.set_ylim(Y_MIN, Y_MAX)

    ax.set_xlabel("Kd (M)", fontsize=axis_label_font_size)
    ax.set_ylabel("RLU", fontsize=axis_label_font_size)
    ax.tick_params(axis="both", labelsize=tick_font_size)
    ax.grid(True, which="both", linestyle="--", linewidth=0.6, alpha=0.35)

    ax.legend(loc="upper right", bbox_to_anchor=(1.0, 0.9))

    fig.tight_layout()
    fig.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    args = parse_args()
    input_path = Path(args.input).expanduser().resolve()

    if args.output:
        output_path = Path(args.output).expanduser().resolve()
    else:
        output_path = input_path.with_name(f"{input_path.stem}_kd_vs_rlu_scatter.png")

    df = load_and_validate_data(input_path)
    plot_kd_vs_rlu(df, output_path)

    print(f"Input CSV: {input_path}")
    print(f"Saved plot: {output_path}")


if __name__ == "__main__":
    main()
