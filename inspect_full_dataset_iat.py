import pandas as pd
import glob

files = sorted(
    glob.glob("dataset/CICIoT2023/processed/Merged*.csv")
)

print("Files found:", len(files))

thresholds = [0.1, 1, 10, 100, 1000, 10000, 100000]

total = 0
counts = {x: 0 for x in thresholds}
minimum = float("inf")
maximum = float("-inf")

for file in files:
    for chunk in pd.read_csv(file, chunksize=200000):
        iat = chunk["IAT"]

        total += len(iat)
        minimum = min(minimum, iat.min())
        maximum = max(maximum, iat.max())

        for threshold in thresholds:
            counts[threshold] += (iat > threshold).sum()

print("\n=== FULL DATASET IAT ===")
print("Total records:", total)
print("Minimum:", minimum)
print("Maximum:", maximum)

for threshold, count in counts.items():
    print(
        f"IAT > {threshold}: {count:,} "
        f"({count / total * 100:.6f}%)"
    )

print("\n=== IAT DISTRIBUTION BY NUMBER ===")

for file in files:
    pass

print("\nAnalysis completed.")
