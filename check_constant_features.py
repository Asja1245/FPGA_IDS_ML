import pandas as pd
from pathlib import Path

file = Path("dataset/CICIoT2023/experiments/number10_binary/train.csv.gz")

unique_values = {}

for chunk in pd.read_csv(file, chunksize=200_000):
    features = chunk.drop(columns=["Label", "Number"])

    for col in features.columns:
        values = set(features[col].dropna().unique())
        unique_values.setdefault(col, set()).update(values)

constant = [col for col, values in unique_values.items() if len(values) <= 1]

print("Total candidate features:", len(unique_values))
print("Constant features across full training data:", len(constant))
print(constant if constant else "None")

print("\nUnique-value counts:")
for col, values in unique_values.items():
    print(f"{col}: {len(values)}")
