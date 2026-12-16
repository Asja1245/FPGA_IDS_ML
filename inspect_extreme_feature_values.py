import pandas as pd

path = "dataset/CICIoT2023/experiments/number10_binary/train.csv.gz"
df = pd.read_csv(path)

for feature in ["Rate", "Variance", "IAT"]:

    print("\n" + "=" * 60)
    print(f"FEATURE: {feature}")
    print("=" * 60)

    print("\nPercentiles:")
    print(df[feature].quantile([0.99, 0.999, 0.9999]))

    threshold = df[feature].quantile(0.999)
    extreme = df[df[feature] > threshold]

    print(f"\n99.9th percentile threshold: {threshold}")
    print("Records above threshold:", len(extreme))

    print("\nLabel distribution:")
    print(extreme["Label"].value_counts().head(15))

    print("\nTop 10 records:")
    columns = [feature, "Label", "Rate", "Variance", "IAT"]
    print(
        df.nlargest(10, feature)[columns].to_string(index=False)
    )

print("\nInvestigation completed.")
