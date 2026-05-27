"""Plot paired bar graphs using analyze_flow.py visual style.

Expected input columns:
- Sample Name
- Sample Type
- %Parent (or another value column via --value-column)

Rows are plotted in the exact order provided in the CSV, with rows 1&2 paired,
3&4 paired, and so on.
"""

import argparse
import os
import re

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch


COLOR_MAP = {
    "Negative Cnt. + PD-1": "#D3D3D3",  # light gray (matches analyze_flow.py negative control)
    "Negative Cnt. + PD-1 + PD-L1": "#9E9E9E",  # darker gray
    "Positive Cnt. + PD-1": "#FFB6C1",  # light red (matches analyze_flow.py positive control)
    "Positive Cnt. + PD-1 + PD-L1": "#D95C66",  # slightly darker red
    "Variant + PD-1": "#ADD8E6",  # light blue (matches analyze_flow.py experimental sample)
    "Variant + PD-1 + PD-L1": "#4F80C9",  # slightly darker blue
}

LEGEND_ORDER = [
    "Negative Cnt. + PD-1",
    "Negative Cnt. + PD-1 + PD-L1",
    "Positive Cnt. + PD-1",
    "Positive Cnt. + PD-1 + PD-L1",
    "Variant + PD-1",
    "Variant + PD-1 + PD-L1",
]
REQUIRED_SAMPLE_TYPES = {
    "Positive Cnt. + PD-1",
    "Positive Cnt. + PD-1 + PD-L1",
    "Variant + PD-1",
    "Variant + PD-1 + PD-L1",
}
AXIS_LABEL_FONT_SIZE = 15  # 1.5x previous effective label sizing
TICK_FONT_SIZE = 12  # 1.3x previous effective tick sizing
SAMPLE_NAME_FONT_SIZE = TICK_FONT_SIZE * 0.9  # reduce sample-name label size by 10%


def default_output_path(input_csv):
    base_dir = os.path.dirname(os.path.abspath(input_csv))
    base_name = os.path.splitext(os.path.basename(input_csv))[0]
    return os.path.join(base_dir, f"{base_name}_paired_bar_plot.png")


def resolve_input_csv(input_path, sample_type_column):
    """Accept either a CSV file path or directory path containing candidate CSVs."""
    input_path = os.path.abspath(input_path)
    if os.path.isfile(input_path):
        return input_path

    if not os.path.isdir(input_path):
        raise FileNotFoundError(f"Input path does not exist: {input_path}")

    csv_files = []
    for root, _, files in os.walk(input_path):
        for name in files:
            if name.lower().endswith(".csv"):
                csv_files.append(os.path.join(root, name))
    csv_files = sorted(csv_files)
    if not csv_files:
        raise FileNotFoundError(f"No CSV files found in directory: {input_path}")

    # Prefer a CSV that contains all expected sample-type categories.
    for csv_file in csv_files:
        try:
            sample_df = pd.read_csv(csv_file, usecols=[sample_type_column])
            present_types = set(sample_df[sample_type_column].dropna().astype(str).unique().tolist())
            if REQUIRED_SAMPLE_TYPES.issubset(present_types):
                return csv_file
        except Exception:
            continue

    # Fallback: choose first CSV if no file matches all expected sample types.
    return csv_files[0]


def extract_pair_label(sample_name):
    """Extract pair label while preserving intrinsic '+' inside base names."""
    text = str(sample_name).strip()
    # Remove known condition suffixes, leaving the base construct label.
    suffix_patterns = [
        r"\s*\+\s*5uM\s*PD1\s*\+\s*5uM\s*PD-L1\s*$",
        r"\s*\+\s*5uM\s*PD1\s*$",
        r"\s*\+\s*5uM\s*PD-L1\s*$",
    ]
    for pattern in suffix_patterns:
        stripped = re.sub(pattern, "", text, flags=re.IGNORECASE).strip()
        if stripped != text:
            return stripped
    return text


def validate_input(df, sample_col, sample_type_col, value_col):
    required_cols = [sample_col, sample_type_col, value_col]
    missing = [col for col in required_cols if col not in df.columns]
    if missing:
        raise ValueError(
            f"Input is missing required columns: {', '.join(missing)}. "
            f"Available columns: {', '.join(map(str, df.columns))}"
        )

    if len(df) < 2:
        raise ValueError("Input must contain at least 2 rows to form one pair.")

    if len(df) % 2 != 0:
        raise ValueError(
            "Input row count must be even so each pair has exactly two rows."
        )

    present_types = set(df[sample_type_col].dropna().astype(str).unique().tolist())
    missing_types = [t for t in sorted(REQUIRED_SAMPLE_TYPES) if t not in present_types]
    if missing_types:
        raise ValueError(
            "Input does not contain all required sample types for this plot. "
            f"Missing: {', '.join(missing_types)}. "
            f"Present: {', '.join(sorted(present_types))}"
        )


def plot_paired_bars(
    input_csv,
    output_png,
    value_column="%Parent",
    sample_column="Sample Name",
    sample_type_column="Sample Type",
    y_label="%Parent",
    title="Paired Bar Graph",
):
    df = pd.read_csv(input_csv)
    validate_input(df, sample_column, sample_type_column, value_column)

    # Preserve file order exactly as provided.
    df = df.reset_index(drop=True).copy()
    df["pair_idx"] = np.arange(len(df)) // 2
    df["value"] = pd.to_numeric(df[value_column], errors="coerce")
    if df["value"].isna().any():
        bad_rows = (df.index[df["value"].isna()] + 1).tolist()
        raise ValueError(
            f"Found non-numeric values in '{value_column}' at CSV row(s): {bad_rows}"
        )

    # Keep paired bars touching while leaving visible gap between pairs.
    pair_gap = 0.55
    x_positions = []
    for pair_idx in sorted(df["pair_idx"].unique()):
        pair_base = pair_idx * (2.0 + pair_gap)
        x_positions.extend([pair_base, pair_base + 1.0])
    x_positions = np.array(x_positions, dtype=float)

    pair_labels = []
    for pair_idx in sorted(df["pair_idx"].unique()):
        first_in_pair = df[df["pair_idx"] == pair_idx].iloc[0]
        pair_labels.append(extract_pair_label(first_in_pair[sample_column]))

    bar_colors = [
        COLOR_MAP.get(str(sample_type), "#B0B0B0")
        for sample_type in df[sample_type_column]
    ]

    fig, ax = plt.subplots(figsize=(14, 7))
    bars = ax.bar(
        x_positions,
        df["value"].to_numpy(),
        width=1.0,
        color=bar_colors,
        edgecolor="black",
        linewidth=0.5,
        zorder=3,
    )

    ax.set_title(title)
    ax.set_ylabel(y_label, fontsize=AXIS_LABEL_FONT_SIZE)
    ax.set_xlabel("Sample Pair", fontsize=AXIS_LABEL_FONT_SIZE)
    pair_centers = np.arange(len(pair_labels)) * (2.0 + pair_gap) + 0.5
    ax.set_xticks(pair_centers)
    ax.set_xticklabels(pair_labels, rotation=45, ha="right", fontsize=SAMPLE_NAME_FONT_SIZE)
    ax.tick_params(axis="y", labelsize=TICK_FONT_SIZE)

    y_max = float(np.nanmax(df["value"].to_numpy())) if len(df) else 0.0
    ax.set_ylim(0, (y_max * 1.3) if y_max > 0 else 1.0)
    ax.set_axisbelow(True)
    ax.yaxis.grid(
        True,
        linestyle="--",
        linewidth=0.25,
        color="gray",
        alpha=0.7,
        which="major",
    )

    # Match legend look from analyze_flow.py (Patch handles, black edge).
    present_types = df[sample_type_column].dropna().astype(str).unique().tolist()
    legend_handles = [
        Patch(facecolor=COLOR_MAP[sample_type], edgecolor="black", label=sample_type)
        for sample_type in LEGEND_ORDER
        if sample_type in present_types
    ]
    if legend_handles:
        ax.legend(handles=legend_handles, title="Sample Type", loc="upper right")

    # Display each bar's numeric value above the bar.
    ax.bar_label(bars, labels=[f"{v:.2f}" for v in df["value"]], padding=2, fontsize=TICK_FONT_SIZE)

    fig.tight_layout()
    fig.savefig(output_png, dpi=150, bbox_inches="tight")
    plt.close(fig)

    return output_png


def main():
    parser = argparse.ArgumentParser(description="Plot paired bar graph from CSV.")
    parser.add_argument(
        "input_path",
        help="Path to input CSV file OR directory containing CSV files.",
    )
    parser.add_argument(
        "--output-png",
        default=None,
        help="Output PNG path (default: <input_basename>_paired_bar_plot.png).",
    )
    parser.add_argument(
        "--value-column",
        default="%Parent",
        help="Numeric column to plot as bar height (default: %%Parent).",
    )
    parser.add_argument(
        "--sample-column",
        default="Sample Name",
        help="Column containing sample names (default: Sample Name).",
    )
    parser.add_argument(
        "--sample-type-column",
        default="Sample Type",
        help="Column containing sample types for color mapping (default: Sample Type).",
    )
    parser.add_argument(
        "--y-label",
        default="%Parent",
        help="Y-axis label (default: %%Parent).",
    )
    parser.add_argument(
        "--title",
        default="Paired Bar Graph",
        help="Figure title.",
    )
    args = parser.parse_args()

    input_csv = resolve_input_csv(args.input_path, args.sample_type_column)
    output_png = args.output_png or default_output_path(input_csv)
    out_path = plot_paired_bars(
        input_csv=input_csv,
        output_png=output_png,
        value_column=args.value_column,
        sample_column=args.sample_column,
        sample_type_column=args.sample_type_column,
        y_label=args.y_label,
        title=args.title,
    )
    print(f"Input CSV used: {input_csv}")
    print(f"Saved paired bar graph to: {out_path}")


if __name__ == "__main__":
    main()
