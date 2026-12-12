import pandas as pd
import numpy as np

DATA_PATH = "dataset/CICIoT2023/experiments/number10_binary/train_model.csv.gz"
OUTPUT_PATH = "results/feature_correlation_matrix.csv"
THRESHOLD = 0.95

print("Loading model-training dataset...")
df = pd.read_csv(DATA_PATH)

X = df.drop(columns=["Label", "Number"], errors="ignore")

print(f"Training records: {len(X):,}")
print(f"Input features: {X.shape[1]}")

print("\nCalculating Pearson correlation matrix...")
corr = X.corr(method="pearson")

corr.to_csv(OUTPUT_PATH)
print(f"Correlation matrix saved to: {OUTPUT_PATH}")

print("\nHighly correlated feature pairs")
print(f"Threshold: |correlation| >= {THRESHOLD}")

pairs = []

columns = corr.columns.tolist()

for i in range(len(columns)):
    for j in range(i + 1, len(columns)):
        value = corr.iloc[i, j]

        if abs(value) >= THRESHOLD:
            pairs.append({
                "Feature 1": columns[i],
                "Feature 2": columns[j],
                "Correlation": value,
                "Absolute correlation": abs(value)
            })

if pairs:
    pairs_df = pd.DataFrame(pairs)
    pairs_df = pairs_df.sort_values(
        "Absolute correlation",
        ascending=False
    )

    print(pairs_df.to_string(index=False))

    pairs_df.to_csv(
        "results/highly_correlated_feature_pairs.csv",
        index=False
    )

    print("\nHighly correlated pairs saved.")
else:
    print("No feature pairs crossed the threshold.")

print("\nAnalysis completed.")
