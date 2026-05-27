#!/usr/bin/env python3
"""
plot_dose_response.py

A simple, heavily-commented script for:
1) Reading ligand titration data from a CSV with 3 columns:
   - Sample Name
   - Treatment concentration in micromolar (uM)
   - Measured response (e.g., %Parent)
2) Fitting a 4-parameter logistic (4PL) dose-response curve per sample
3) Calculating EC50 for each sample from the fitted curve
4) Plotting all sample curves in distinct colors with:
   - Legend in the top-left
   - EC50 summary box to the right of the legend

Usage example:
    python plot_dose_response.py --input "/path/to/data.csv"
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import curve_fit


def four_param_logistic(
    concentration_um: np.ndarray,
    bottom: float,
    top: float,
    ec50_um: float,
    hill_slope: float,
) -> np.ndarray:
    """
    4-parameter logistic (4PL) model:

        y = bottom + (top - bottom) / (1 + (EC50 / x)^HillSlope)

    Where:
    - x is concentration (uM), must be > 0
    - bottom is the lower asymptote (response at very low concentration)
    - top is the upper asymptote (response at very high concentration)
    - EC50 is concentration producing half-maximal response
    - hill_slope controls steepness of the transition
    """
    # Avoid division by zero if any concentration is 0 or extremely small.
    # Here, we clip x to a tiny positive value so the model remains defined.
    safe_x = np.clip(concentration_um, 1e-12, None)
    return bottom + (top - bottom) / (1.0 + (ec50_um / safe_x) ** hill_slope)


def normalize_input_columns(raw_df: pd.DataFrame) -> pd.DataFrame:
    """
    Convert the first 3 columns into a canonical schema:
    - sample_name
    - concentration_um
    - response

    This keeps the script robust even if input headers vary slightly
    (as long as the first three columns are sample, concentration, response).
    """
    if raw_df.shape[1] < 3:
        raise ValueError(
            "Input file must have at least 3 columns: Sample, Micromolar(uM), Response."
        )

    # Keep only the first three columns exactly as requested by the user.
    df = raw_df.iloc[:, :3].copy()
    df.columns = ["sample_name", "concentration_um", "response"]

    # Force concentration and response to numeric values.
    # Invalid strings become NaN and are dropped below.
    df["concentration_um"] = pd.to_numeric(df["concentration_um"], errors="coerce")
    df["response"] = pd.to_numeric(df["response"], errors="coerce")

    # Remove rows with missing values in required columns.
    df = df.dropna(subset=["sample_name", "concentration_um", "response"]).copy()

    # Concentrations should be positive for log-scale x-axis and 4PL fitting.
    df = df[df["concentration_um"] > 0].copy()

    if df.empty:
        raise ValueError(
            "No valid rows remained after cleaning. Check concentration/response columns."
        )

    return df


def sample_sort_key(sample_name: str) -> Tuple[int, int, str]:
    """
    Sort samples by the first integer found in the name.

    Examples:
    - "PD1 Variant 7"  -> numeric key 7
    - "PD1 Variant 15" -> numeric key 15

    Return tuple format:
    - (0, number, name) when a number is found
    - (1, inf, name) when no number is found (these go after numbered samples)
    """
    # Use the last integer token, which matches labels like "PD1 Variant 36".
    # This avoids incorrectly sorting by the "1" in "PD1".
    matches = re.findall(r"\d+", sample_name)
    if matches:
        return (0, int(matches[-1]), sample_name)
    return (1, int(1e9), sample_name)


def fit_sample_curve(sample_df: pd.DataFrame) -> Tuple[Optional[np.ndarray], Optional[str]]:
    """
    Fit 4PL to one sample's concentration-response data.

    Returns:
    - popt: fitted parameters [bottom, top, ec50_um, hill_slope], or None if fit fails
    - error_message: None if successful, otherwise reason fit failed
    """
    x = sample_df["concentration_um"].to_numpy(dtype=float)
    y = sample_df["response"].to_numpy(dtype=float)

    # Sort by concentration for cleaner plotting and more stable initial guesses.
    sort_idx = np.argsort(x)
    x = x[sort_idx]
    y = y[sort_idx]

    # Fitting a 4-parameter model with very few points is unstable.
    if len(x) < 4 or len(np.unique(x)) < 4:
        return None, "insufficient points (need >= 4 unique concentrations)"

    # Reasonable initial guesses usually help optimizer converge.
    bottom_guess = float(np.min(y))
    top_guess = float(np.max(y))
    ec50_guess = float(np.median(x))
    hill_guess = 1.0
    p0 = [bottom_guess, top_guess, ec50_guess, hill_guess]

    # Broad but practical bounds:
    # - EC50 and Hill slope must be positive
    # - bottom and top are allowed wide ranges based on observed response scale
    response_span = max(1.0, np.max(y) - np.min(y))
    lower_bounds = [np.min(y) - 10 * response_span, np.min(y) - 10 * response_span, 1e-12, 0.01]
    upper_bounds = [np.max(y) + 10 * response_span, np.max(y) + 10 * response_span, 1e6, 10.0]

    try:
        popt, _pcov = curve_fit(
            four_param_logistic,
            x,
            y,
            p0=p0,
            bounds=(lower_bounds, upper_bounds),
            maxfev=20000,
        )
        return popt, None
    except Exception as exc:  # noqa: BLE001
        return None, str(exc)


def format_ec50_for_display(value_um: Optional[float]) -> str:
    """
    Render EC50 in a compact, human-readable style.
    """
    if value_um is None or not np.isfinite(value_um):
        return "fit failed"
    if value_um >= 1:
        return f"{value_um:.3g} uM"
    return f"{value_um:.3e} uM"


def plot_and_calculate_ec50(
    df: pd.DataFrame,
    output_plot_path: Path,
    output_table_path: Path,
    asterisk_samples: Optional[Set[str]] = None,
) -> pd.DataFrame:
    """
    Core analysis function:
    - Fit each sample
    - Plot points + fitted curves in unique colors
    - Save EC50 summary CSV
    - Save PNG figure
    """
    samples: List[str] = sorted(df["sample_name"].unique(), key=sample_sort_key)
    asterisk_samples = asterisk_samples or set()

    # Create a color map with enough distinct colors.
    # tab20 works well for up to ~20 groups.
    cmap = plt.get_cmap("tab20")
    color_map: Dict[str, Tuple[float, float, float, float]] = {
        sample: cmap(i % cmap.N) for i, sample in enumerate(samples)
    }

    fig, ax = plt.subplots(figsize=(12, 7))

    ec50_rows = []
    ec50_lines_for_box = ["EC50 Values"]

    for sample in samples:
        sample_df = df[df["sample_name"] == sample].copy()
        sample_df = sample_df.sort_values("concentration_um")

        x = sample_df["concentration_um"].to_numpy(dtype=float)
        y = sample_df["response"].to_numpy(dtype=float)
        color = color_map[sample]

        # Plot raw data points for this sample.
        ax.scatter(
            x,
            y,
            color=color,
            alpha=0.9,
            s=45,
            edgecolor="black",
            linewidth=0.5,
            label=sample,
        )

        popt, fit_error = fit_sample_curve(sample_df)

        if popt is not None:
            # Create a smooth concentration range for drawing fitted curve.
            x_fit = np.logspace(np.log10(np.min(x)), np.log10(np.max(x)), 200)
            y_fit = four_param_logistic(x_fit, *popt)

            ax.plot(x_fit, y_fit, color=color, linewidth=2)
            ec50_value = float(popt[2])
            fit_status = "ok"
        else:
            ec50_value = np.nan
            fit_status = f"failed: {fit_error}"

        ec50_rows.append(
            {
                "sample_name": sample,
                "ec50_um": ec50_value,
                "fit_status": fit_status,
                "n_points": len(sample_df),
            }
        )
        ec50_display = format_ec50_for_display(ec50_value)
        if sample in asterisk_samples:
            ec50_display = f"{ec50_display}*"
        ec50_lines_for_box.append(f"{sample}: {ec50_display}")

    # Use log scale because dose-response concentrations are typically logarithmic.
    ax.set_xscale("log")

    # Clear, presentation-friendly axis labels and title.
    ax.set_xlabel("Concentration (uM)", fontsize=12)
    ax.set_ylabel("Response (%Parent)", fontsize=12)
    ax.set_title("Dose-Response Curves by Sample", fontsize=14, pad=12)

    # Light grid helps read the figure without being distracting.
    ax.grid(True, which="both", linestyle="--", linewidth=0.6, alpha=0.35)

    # Legend explicitly placed in top-left as requested.
    legend = ax.legend(
        loc="upper left",
        frameon=True,
        framealpha=0.95,
        fontsize=9,
        title="Samples",
    )
    legend.get_title().set_fontsize(10)

    # Place EC50 summary box directly below the legend.
    # We compute legend bounds in axis coordinates for robust placement.
    fig.canvas.draw()
    legend_bbox_display = legend.get_window_extent(fig.canvas.get_renderer())
    legend_bbox_axes = legend_bbox_display.transformed(ax.transAxes.inverted())
    ec50_x = float(legend_bbox_axes.x0)
    ec50_y = float(max(0.02, legend_bbox_axes.y0 - 0.02))
    ec50_text = "\n".join(ec50_lines_for_box)
    ax.text(
        ec50_x,
        ec50_y,
        ec50_text,
        transform=ax.transAxes,
        va="top",
        ha="left",
        fontsize=9,
        bbox={"boxstyle": "round,pad=0.4", "facecolor": "white", "alpha": 0.9, "edgecolor": "gray"},
    )

    fig.tight_layout()
    fig.savefig(output_plot_path, dpi=300)
    plt.close(fig)

    # Keep EC50 output in the same numeric sample order used in the legend/plot loop.
    ec50_df = pd.DataFrame(ec50_rows)
    ec50_df.to_csv(output_table_path, index=False)
    return ec50_df


def parse_args() -> argparse.Namespace:
    """
    Parse command-line arguments.
    """
    parser = argparse.ArgumentParser(
        description="Plot dose-response curves and compute EC50 per sample from 3-column CSV input."
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Path to input CSV file (3 columns: sample, concentration uM, response).",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help=(
            "Optional output directory for plot/table. "
            "If omitted, outputs are written next to the input file."
        ),
    )
    parser.add_argument(
        "--ec50-asterisk-samples",
        nargs="*",
        default=[],
        help=(
            "Optional list of exact sample names to mark with '*' in the EC50 box. "
            "Example: --ec50-asterisk-samples \"PD1 Variant 1\" \"PD1 Variant 36\""
        ),
    )
    return parser.parse_args()


def main() -> None:
    """
    Program entry point.
    """
    args = parse_args()

    input_path = Path(args.input).expanduser().resolve()
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    if args.output_dir:
        output_dir = Path(args.output_dir).expanduser().resolve()
        output_dir.mkdir(parents=True, exist_ok=True)
    else:
        output_dir = input_path.parent

    # Derive output names from input stem for easy traceability.
    base_name = input_path.stem
    output_plot_path = output_dir / f"{base_name}_dose_response.png"
    output_table_path = output_dir / f"{base_name}_ec50_summary.csv"

    raw_df = pd.read_csv(input_path)
    df = normalize_input_columns(raw_df)
    ec50_df = plot_and_calculate_ec50(
        df,
        output_plot_path,
        output_table_path,
        asterisk_samples=set(args.ec50_asterisk_samples),
    )

    print(f"Input file: {input_path}")
    print(f"Saved plot: {output_plot_path}")
    print(f"Saved EC50 table: {output_table_path}")
    print("\nEC50 summary:")
    print(ec50_df.to_string(index=False))


if __name__ == "__main__":
    main()
