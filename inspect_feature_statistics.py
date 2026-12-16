import pandas as pd
from pathlib import Path

file = Path("dataset/CICIoT2023/processed/Merged01.csv")

df = pd.read_csv(file, nrows=100_000)

features = df.drop(columns=["Label"])

print("Records analysed:", len(df))
print("Features analysed:", len(features.columns))

stats = pd.DataFrame({
    "Min": features.min(),
    "Max": features.max(),
    "Mean": features.mean(),
    "Std": features.std(),
    "Unique": features.nunique(),
    "Zero_Count": (features == 0).sum()
})

stats["Zero_Percent"] = (
    stats["Zero_Count"] / len(df) * 100
)

print("\n=== FEATURE STATISTICS ===")
print(stats.round(4).to_string())

stats.to_csv(
    "dataset/CICIoT2023/reports/feature_statistics_sample.csv"
)

print("\nSaved statistics to:")
print("dataset/CICIoT2023/reports/feature_statistics_sample.csv")
