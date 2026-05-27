"""Generate a presentation-ready bar chart with house plotting style.

Expected input CSV columns (in order):
1) Sample Name
2) Sample Type
3) Metric value (used as y-axis label)
4) Optional error column; used only if header contains "STD"
"""

import argparse
import os
from typing import Optional

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch


COLOR_MAP = {
    "Negative Cnt.": "#D3D3D3",  # light grey
    "Positive Cnt.": "#FFB6C1",  # light red/pink
    "Expt. Samples": "#ADD8E6",  # light blue
}

LEGEND_ORDER = ["Negative Cnt.", "Positive Cnt.", "Expt. Samples"]
ALLOWED_SAMPLE_TYPES = set(LEGEND_ORDER)
SAMPLE_TYPE_ALIASES = {
    "negative cnt.": "Negative Cnt.",
    "negative cnt": "Negative Cnt.",
    "negative control": "Negative Cnt.",
    "positive cnt.": "Positive Cnt.",
    "positive cnt": "Positive Cnt.",
    "positive control": "Positive Cnt.",
    "expt. sample": "Expt. Samples",
    "expt. samples": "Expt. Samples",
    "experimental sample": "Expt. Samples",
    "experimental samples": "Expt. Samples",
}


def parse_args():
    parser = argparse.ArgumentParser(
        description="Generate a styled presentation bar chart from CSV."
    )
    parser.add_argument("input_csv", help="Path to input CSV file")
    parser.add_argument(
        "--output",
        default="final_figure.png",
        help="Output figure filename inside generated folder (default: final_figure.png)",
    )
    parser.add_argument(
        "--title",
        default="",
        help="Optional figure title (default: no title)",
    )
    return parser.parse_args()


def prompt_sort_experimental() -> bool:
    prompt = (
        "Order 'Expt. Samples' from least to greatest value for plotting? [y/N]: "
    )
    while True:
        choice = input(prompt).strip().lower()
        if choice in ("y", "yes"):
            return True
        if choice in ("", "n", "no"):
            return False
        print("Please enter 'y' or 'n'.")


def prompt_data_name() -> str:
    while True:
        data_name = input("Enter a short data name for output folder naming: ").strip()
        if not data_name:
            print("Data name cannot be empty.")
            continue
        return data_name


def sanitize_folder_name(name: str) -> str:
    cleaned = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in name)
    cleaned = "_".join([part for part in cleaned.split("_") if part])
    return cleaned or "dataset"


def canonicalize_sample_type(sample_type: str) -> str:
    key = str(sample_type).strip().lower()
    return SAMPLE_TYPE_ALIASES.get(key, str(sample_type))


def load_and_validate_data(input_csv: str) -> tuple[pd.DataFrame, str, Optional[str]]:
    if not os.path.exists(input_csv):
        raise FileNotFoundError(f"Input CSV not found: {input_csv}")

    df = pd.read_csv(input_csv)
    if df.shape[1] < 3:
        raise ValueError(
            "Input CSV must have at least 3 columns: "
            "'Sample Name', 'Sample Type', and a value column."
        )

    # Use first four columns only; this keeps behavior deterministic.
    cols = list(df.columns[:4])
    sample_name_col = cols[0]
    sample_type_col = cols[1]
    value_col = cols[2]
    std_col = cols[3] if len(cols) >= 4 else None

    required_headers = ("Sample Name", "Sample Type")
    if sample_name_col != required_headers[0] or sample_type_col != required_headers[1]:
        raise ValueError(
            "First two columns must be exactly: 'Sample Name', 'Sample Type'. "
            f"Found: '{sample_name_col}', '{sample_type_col}'."
        )

    df[sample_type_col] = df[sample_type_col].astype(str).map(canonicalize_sample_type)

    invalid_types = sorted(set(df[sample_type_col].dropna().astype(str).unique()) - ALLOWED_SAMPLE_TYPES)
    if invalid_types:
        raise ValueError(
            "Unexpected 'Sample Type' values found: "
            f"{invalid_types}. Allowed values: {sorted(ALLOWED_SAMPLE_TYPES)}."
        )

    df[value_col] = pd.to_numeric(df[value_col], errors="coerce")
    if df[value_col].isna().any():
        bad_rows = df[df[value_col].isna()][sample_name_col].astype(str).tolist()
        raise ValueError(
            f"Non-numeric values found in metric column '{value_col}' for samples: {bad_rows}"
        )

    use_error_bars = std_col is not None and "std" in std_col.lower()
    if use_error_bars:
        df[std_col] = pd.to_numeric(df[std_col], errors="coerce").fillna(0.0)
    else:
        std_col = None

    return df, value_col, std_col


def sort_experimental_by_value(df: pd.DataFrame, value_col: str) -> pd.DataFrame:
    """Sort only Expt. Samples rows by value while preserving all non-expt rows."""
    result = df.copy()
    expt_mask = result["Sample Type"] == "Expt. Samples"
    sorted_expt = result.loc[expt_mask].sort_values(value_col, ascending=True).reset_index(
        drop=True
    )
    expt_indices = result.index[expt_mask].tolist()
    for i, idx in enumerate(expt_indices):
        result.loc[idx, :] = sorted_expt.loc[i, :].values
    return result


def format_value_label(value: float, sample_type: str) -> str:
    if sample_type == "Negative Cnt.":
        return f"{value:.1f}"
    if np.isclose(value, round(value)):
        return str(int(round(value)))
    return f"{value:.2f}".rstrip("0").rstrip(".")


def draw_plot(df: pd.DataFrame, value_col: str, std_col: Optional[str], title: str, output: str):
    x_positions = np.arange(len(df))
    y_values = df[value_col].to_numpy()
    colors = [COLOR_MAP.get(sample_type, "#B0B0B0") for sample_type in df["Sample Type"]]

    fig, ax = plt.subplots(figsize=(14, 7))

    bar_kwargs = {
        "x": x_positions,
        "height": y_values,
        "color": colors,
        "edgecolor": "black",
        "linewidth": 0.5,
        "zorder": 3,
    }
    if std_col is not None:
        bar_kwargs["yerr"] = df[std_col].to_numpy()
        bar_kwargs["capsize"] = 3

    bars = ax.bar(**bar_kwargs)

    # Title intentionally omitted by default for cleaner presentation figures.
    del title
    ax.set_xticks(x_positions)
    ax.set_xticklabels(df["Sample Name"], rotation=45, ha="right", fontsize=11)
    ax.set_ylabel("Normalized Binding MFI", fontsize=20)
    ax.tick_params(axis="y", labelsize=15)

    y_max = float(np.nanmax(y_values)) if len(y_values) else 0.0
    ax.set_ylim(0, (y_max * 1.3) if y_max > 0 else 1.0)
    ax.set_axisbelow(True)
    ax.yaxis.grid(
        True, linestyle="--", linewidth=0.25, color="gray", alpha=0.7, which="major"
    )

    for bar, value, sample_type in zip(bars, y_values, df["Sample Type"]):
        y_offset = max(0.01 * y_max, 0.02) if y_max > 0 else 0.02
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            bar.get_height() + y_offset,
            format_value_label(float(value), str(sample_type)),
            ha="center",
            va="bottom",
            fontsize=16,
        )

    present_types = df["Sample Type"].dropna().astype(str).unique().tolist()
    legend_handles = [
        Patch(facecolor=COLOR_MAP[sample_type], edgecolor="black", label=sample_type)
        for sample_type in LEGEND_ORDER
        if sample_type in present_types
    ]
    if legend_handles:
        ax.legend(
            handles=legend_handles,
            title="Sample Type",
            loc="upper left",
            fontsize=12,
            title_fontsize=12,
        )

    fig.tight_layout()
    fig.savefig(output, dpi=150, bbox_inches="tight")
    plt.close(fig)


def build_output_paths(data_name: str, output_filename: str) -> tuple[str, str, str]:
    project_dir = os.path.dirname(os.path.abspath(__file__))
    folder_name = f"{sanitize_folder_name(data_name)}_presentation_figure"
    output_dir = os.path.join(project_dir, folder_name)
    os.makedirs(output_dir, exist_ok=True)

    png_name = os.path.basename(output_filename) or "final_figure.png"
    png_path = os.path.join(output_dir, png_name)
    markdown_path = os.path.join(output_dir, "figure_report.md")
    return output_dir, png_path, markdown_path


def write_markdown_report(markdown_path: str, data_name: str, png_filename: str, value_col: str):
    report_lines = [
        f"# Figure Report - {data_name}",
        "",
        f"- Metric: `{value_col}`",
        f"- Figure file: `{png_filename}`",
        "",
        f"![Final Figure]({png_filename})",
        "",
    ]
    with open(markdown_path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(report_lines))


def main():
    args = parse_args()
    try:
        df, value_col, std_col = load_and_validate_data(args.input_csv)
        data_name = prompt_data_name()
        output_dir, png_path, markdown_path = build_output_paths(data_name, args.output)

        sort_expt = prompt_sort_experimental()
        if sort_expt:
            df = sort_experimental_by_value(df, value_col)

        draw_plot(df, value_col, std_col, args.title, png_path)
        write_markdown_report(
            markdown_path=markdown_path,
            data_name=data_name,
            png_filename=os.path.basename(png_path),
            value_col=value_col,
        )

        if std_col is None:
            print(
                "Figure generated without error bars "
                "(4th column missing or header does not contain 'STD')."
            )
        else:
            print(f"Figure generated with error bars from column: {std_col}")
        print(f"Saved output folder to: {output_dir}")
        print(f"Saved figure to: {png_path}")
        print(f"Saved markdown to: {markdown_path}")
    except Exception as exc:
        print(f"Error: {exc}")
        raise


if __name__ == "__main__":
    main()
