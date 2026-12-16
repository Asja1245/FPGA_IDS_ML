import pandas as pd

path = "dataset/CICIoT2023/experiments/number10_binary/train.csv.gz"

df = pd.read_csv(path)

print("=== IAT THRESHOLD COUNTS ===")

for threshold in [0.1, 1, 10, 100, 1000]:
    subset = df[df["IAT"] > threshold]

    print(f"\nIAT > {threshold}")
    print("Records:", len(subset))
    print("Percentage:", round(len(subset) / len(df) * 100, 6), "%")

    if len(subset) > 0:
        print("\nLabels:")
        print(subset["Label"].value_counts().to_string())

print("\n=== EXTREME IAT RECORDS ===")

columns = [
    "IAT", "Rate", "Variance", "Min", "Max",
    "AVG", "Std", "Tot sum", "Label"
]

print(
    df.nlargest(20, "IAT")[columns]
    .to_string(index=False)
)

print("\nInvestigation completed.")
