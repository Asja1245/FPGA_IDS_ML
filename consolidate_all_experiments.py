import pandas as pd
from pathlib import Path

RESULTS_DIR = Path("results")
OUTPUT_FILE = RESULTS_DIR / "all_experiments_consolidated.csv"

frames = []

for csv_file in sorted(RESULTS_DIR.glob("*.csv")):

    # Prevent including the consolidated output in itself
    if csv_file.name == OUTPUT_FILE.name:
        continue

    try:
        df = pd.read_csv(csv_file)

        if df.empty:
            print(f"Skipping empty file: {csv_file.name}")
            continue

        df.insert(0, "Source_Row", range(1, len(df) + 1))
        df.insert(0, "Source_CSV", csv_file.name)

        name = csv_file.stem.lower()

        if "final_test" in name:
            category = "Final_Test"
        elif "seed_repeatability" in name:
            category = "Seed_Repeatability"
        elif "correlation" in name:
            category = "Feature_Correlation"
        elif "feature_usage" in name:
            category = "Feature_Usage"
        elif "feature_reduction" in name or "feature_pruning" in name:
            category = "Feature_Reduction"
        elif "comparison" in name or "consolidated" in name:
            category = "Comparison"
        else:
            category = "Experiment"

        df.insert(0, "Experiment_Category", category)

        frames.append(df)

        print(f"Loaded {csv_file.name}: {len(df)} rows")

    except Exception as e:
        print(f"ERROR reading {csv_file.name}: {e}")

if not frames:
    raise RuntimeError("No result CSV files were loaded.")

consolidated = pd.concat(
    frames,
    ignore_index=True,
    sort=False
)

consolidated.to_csv(OUTPUT_FILE, index=False)

print("\n===== CONSOLIDATION COMPLETE =====")
print(f"Source CSV files loaded: {len(frames)}")
print(f"Total rows: {len(consolidated)}")
print(f"Total columns: {len(consolidated.columns)}")
print(f"Output: {OUTPUT_FILE}")

print("\nRows by category:")
print(consolidated["Experiment_Category"].value_counts())

print("\nPreview:")
print(consolidated.head().to_string(index=False))

