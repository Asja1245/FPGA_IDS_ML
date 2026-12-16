import pandas as pd

base = "dataset/CICIoT2023/experiments/number10_binary"

datasets = {
    "TRAIN": f"{base}/train.csv.gz",
    "TEST": f"{base}/test.csv.gz"
}

thresholds = [0.1, 1, 10, 100, 1000]

for name, path in datasets.items():
    df = pd.read_csv(path)

    print("\n" + "=" * 55)
    print(name)
    print("=" * 55)

    for threshold in thresholds:
        subset = df[df["IAT"] > threshold]

        print(f"\nIAT > {threshold}")
        print("Records:", len(subset))
        print("Percentage:", round(
            len(subset) / len(df) * 100, 6
        ), "%")

        if len(subset):
            print(subset["Label"].value_counts().head(10).to_string())

    print("\nMaximum IAT:", df["IAT"].max())
    print("99.9th percentile:", df["IAT"].quantile(0.999))

print("\nComparison completed.")
