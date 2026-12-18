import pandas as pd
import numpy as np
from pathlib import Path

# Configuration
CSV_PATH = Path("vitals_sample.csv")
OUTPUT_DIR = Path("results")
BOOTSTRAP_REPS = 2000
RANDOM_SEED = 42

# Predicted and reference column pairs
MEASUREMENTS = {
    "HR": ("pred_hr_bpm", "ref_hr_bpm"),
    "SpO2": ("pred_spo2_pct", "ref_spo2_pct"),
    "Systolic BP": ("pred_sys_mmhg", "ref_sys_mmhg"),
    "Diastolic BP": ("pred_dia_mmhg", "ref_dia_mmhg"),
}


def compute_overall_metrics(
    df: pd.DataFrame,
    output_dir: Path = OUTPUT_DIR,
    measurements: dict = MEASUREMENTS,
    bootstrap_reps: int = BOOTSTRAP_REPS,
    random_seed: int = RANDOM_SEED,
) -> pd.DataFrame:
    """
        Compute overall measurement agreement metrics for each vital sign.

        Functionality: Calculates error, MAE, subject-level cluster bootstrap 95%
        confidence intervals, bias, P95 absolute error, and Bland-Altman limits of
        agreement, prints the summary table, and writes overall_metrics.csv.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(random_seed)

    # 1. Overall measurement agreement
    overall_results = []

    for name, (pred_col, ref_col) in measurements.items():

        error = df[pred_col] - df[ref_col]
        abs_error = error.abs()

        # Cluster bootstrap: resample subjects, not individual captures
        subjects = df["subject_id"].unique()
        bootstrap_mae = []

        for _ in range(bootstrap_reps):
            sampled_subjects = rng.choice(
                subjects, size=len(subjects), replace=True
            )

            sampled = pd.concat(
                [df[df["subject_id"] == subject] for subject in sampled_subjects],
                ignore_index=True
            )

            sampled_error = (
                sampled[pred_col] - sampled[ref_col]
            ).abs()

            bootstrap_mae.append(sampled_error.mean())

        ci_lower, ci_upper = np.percentile(
            bootstrap_mae, [2.5, 97.5]
        )

        bias = error.mean()
        sd = error.std(ddof=1)

        overall_results.append({
            "measurement": name,
            "n_captures": len(df),
            "n_subjects": df["subject_id"].nunique(),
            "MAE": abs_error.mean(),
            "MAE_CI_2.5%": ci_lower,
            "MAE_CI_97.5%": ci_upper,
            "bias": bias,
            "P95_absolute_error": abs_error.quantile(0.95),
            "BA_lower_limit": bias - 1.96 * sd,
            "BA_upper_limit": bias + 1.96 * sd,
        })

    overall = pd.DataFrame(overall_results)

    print("\n=== OVERALL MEASUREMENT AGREEMENT ===")
    print(overall.round(2).to_string(index=False))

    overall.to_csv(output_dir / "overall_metrics.csv", index=False)
    return overall


def compute_subgroup_mae(
    df: pd.DataFrame,
    output_dir: Path = OUTPUT_DIR,
    measurements: dict = MEASUREMENTS,
) -> pd.DataFrame:
    output_dir.mkdir(parents=True, exist_ok=True)
    """
        Evaluate MAE across demographic and capture-condition subgroups.
    
        Functionality: Groups capture-level absolute errors by fitzpatrick, lighting,
        and motion for each measurement, prints the results table, and writes
        subgroup_mae.csv.
    """

    # 2. Subgroup analysis
    subgroups = ["fitzpatrick", "lighting", "motion"]

    subgroup_results = []

    for name, (pred_col, ref_col) in measurements.items():

        temp = df.copy()
        temp["absolute_error"] = (
            temp[pred_col] - temp[ref_col]
        ).abs()

        for group_col in subgroups:

            grouped = temp.groupby(group_col)

            for group_value, group_df in grouped:

                subgroup_results.append({
                    "measurement": name,
                    "grouping": group_col,
                    "group": group_value,
                    "n_captures": len(group_df),
                    "n_subjects": group_df["subject_id"].nunique(),
                    "MAE": group_df["absolute_error"].mean(),
                })

    subgroup = pd.DataFrame(subgroup_results)

    print("\n=== SUBGROUP MAE ===")
    print(subgroup.round(2).to_string(index=False))

    subgroup.to_csv(output_dir / "subgroup_mae.csv", index=False)
    return subgroup


def analyze_reference_timing(df: pd.DataFrame) -> pd.Series:
    """
        Summarize how captures are distributed relative to reference timing.

        Functionality: Bins ref_offset_s into timing buckets, assigns timing_group
        on df, and prints and returns the value counts.
    """
    # 3. Reference timing analysis
    print("\n=== REFERENCE TIMING ANALYSIS ===")

    timing_bins = [-np.inf, -30, -5, 5, 30, np.inf]
    timing_labels = [
        "More than 30s before",
        "5-30s before",
        "Within +/-5s",
        "5-30s after",
        "More than 30s after",
    ]

    df["timing_group"] = pd.cut(
        df["ref_offset_s"],
        bins=timing_bins,
        labels=timing_labels
    )

    counts = df["timing_group"].value_counts(sort=False)
    print(counts.to_string())
    return counts


def save_capture_errors(
    df: pd.DataFrame,
    output_dir: Path = OUTPUT_DIR,
    measurements: dict = MEASUREMENTS,
) -> pd.DataFrame:
    output_dir.mkdir(parents=True, exist_ok=True)

    """
        Export per-capture signed and absolute errors for all measurements.
    """

    # 4. Save a copy of capture-level errors
    errors = df[["capture_id", "subject_id"]].copy()

    for name, (pred_col, ref_col) in measurements.items():
        errors[f"{name}_error"] = df[pred_col] - df[ref_col]
        errors[f"{name}_absolute_error"] = errors[f"{name}_error"].abs()

    errors.to_csv(output_dir / "capture_errors.csv", index=False)
    return errors


if __name__ == "__main__":
    df = pd.read_csv(CSV_PATH)

    compute_overall_metrics(df)
    compute_subgroup_mae(df)
    analyze_reference_timing(df)
    save_capture_errors(df)

    print(f"\nResults saved in: {OUTPUT_DIR.resolve()}")