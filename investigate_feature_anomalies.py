import pandas as pd
import numpy as np
from pathlib import Path

file = Path("dataset/CICIoT2023/processed/Merged01.csv")
df = pd.read_csv(file, nrows=100_000)

features = df.drop(columns=["Label"])

print("=== 1. NON-FINITE VALUES ===")

for col in features.columns:
    values = features[col]

    inf_count = np.isinf(values).sum()
    nan_count = values.isna().sum()

    if inf_count > 0 or nan_count > 0:
        print(
            f"{col}: infinity={inf_count}, "
            f"NaN={nan_count}"
        )

print("\n=== 2. RECORDS WITH INFINITE RATE ===")

bad = df[np.isinf(df["Rate"])]

print("Number of records:", len(bad))

if len(bad) > 0:
    cols = [
        "Rate", "IAT", "Number", "Tot sum",
        "AVG", "Tot size", "Label"
    ]
    print(bad[cols].head(15).to_string(index=False))

print("\n=== 3. EXACT COLUMN COMPARISONS ===")

pairs = [
    ("AVG", "Tot size"),
    ("IPv", "LLC"),
    ("fin_flag_number", "fin_count"),
    ("syn_flag_number", "syn_count"),
    ("rst_flag_number", "rst_count"),
]

for a, b in pairs:
    equal = features[a].equals(features[b])
    print(f"{a} vs {b}: exactly identical = {equal}")

print("\n=== 4. SUMMARY ===")
print("Records analysed:", len(df))
print("Features analysed:", len(features.columns))
