import pandas as pd
import numpy as np

path = "dataset/CICIoT2023/experiments/number10_binary/train.csv.gz"
df = pd.read_csv(path)

features = df.drop(columns=["Label"])

print("=== CONSTANT FEATURES ===")
for col in features.columns:
    if features[col].nunique() == 1:
        print(col, "=", features[col].iloc[0])

print("\n=== EXACT DUPLICATE FEATURES ===")
columns = list(features.columns)

for i, col1 in enumerate(columns):
    for col2 in columns[i + 1:]:
        if features[col1].equals(features[col2]):
            print(f"{col1} == {col2}")

print("\n=== MATHEMATICAL RELATIONSHIPS ===")

checks = {
    "AVG = Tot size": np.allclose(
        df["AVG"], df["Tot size"], rtol=0, atol=1e-12
    ),
    "Tot sum = AVG * 10": np.allclose(
        df["Tot sum"], df["AVG"] * 10, rtol=0, atol=1e-9
    ),
    "IPv = LLC": np.allclose(
        df["IPv"], df["LLC"], rtol=0, atol=1e-12
    ),
    "ack_count = ack_flag_number * 10": np.allclose(
        df["ack_count"], df["ack_flag_number"] * 10,
        rtol=0, atol=1e-9
    ),
    "syn_count = syn_flag_number * 10": np.allclose(
        df["syn_count"], df["syn_flag_number"] * 10,
        rtol=0, atol=1e-9
    ),
    "fin_count = fin_flag_number * 10": np.allclose(
        df["fin_count"], df["fin_flag_number"] * 10,
        rtol=0, atol=1e-9
    ),
    "rst_count = rst_flag_number * 10": np.allclose(
        df["rst_count"], df["rst_flag_number"] * 10,
        rtol=0, atol=1e-9
    )
}

for relationship, result in checks.items():
    print(f"{relationship}: {result}")

print("\n=== SKEWNESS AND PERCENTILES ===")

for col in ["Rate", "Variance", "IAT", "Tot sum", "Max", "Std"]:
    print(f"\n{col}")
    print("Skewness:", df[col].skew())
    print(df[col].quantile([0, 0.50, 0.90, 0.95, 0.99, 0.999, 1]))

print("\nAnalysis completed.")
