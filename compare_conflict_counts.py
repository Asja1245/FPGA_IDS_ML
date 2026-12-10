import pandas as pd
import numpy as np
from pathlib import Path
from collections import Counter, defaultdict

DATASET = Path("dataset/CICIoT2023/processed")

targets = {
    int(line.strip(), 16)
    for line in open("binary_conflict_hashes.txt")
}

sorted_counts = defaultdict(Counter)
csv_counts = defaultdict(Counter)

print("Reading sorted hash-label file...")

with open("ciciot_feature_hash_label_sorted.tsv") as f:
    for line in f:
        h, label = line.rstrip("\n").split("\t")
        h = int(h, 16)
        if h in targets:
            sorted_counts[h][label] += 1

print("Scanning processed CSV files...")

target_array = np.array(list(targets), dtype="uint64")

for file in sorted(DATASET.glob("Merged*.csv")):
    print("Checking", file.name)

    for chunk in pd.read_csv(file, chunksize=200_000):
        features = chunk.drop(columns=["Label"])

        hashes = pd.util.hash_pandas_object(
            features, index=False
        ).to_numpy(dtype="uint64")

        positions = np.flatnonzero(np.isin(hashes, target_array))

        for i in positions:
            h = int(hashes[i])
            label = chunk["Label"].iloc[i]
            csv_counts[h][label] += 1

print("\n=== TOTALS ===")
print("Sorted file:", sum(sum(c.values()) for c in sorted_counts.values()))
print("CSV files:", sum(sum(c.values()) for c in csv_counts.values()))

print("\n=== HASH GROUPS WITH DIFFERENT COUNTS ===")

differences = 0

for h in sorted(targets):
    a = sorted_counts[h]
    b = csv_counts[h]

    if a != b:
        differences += 1
        print(f"\nHash: {h:016x}")
        print("Sorted file:", dict(a))
        print("CSV files:  ", dict(b))

print("\nGroups with differences:", differences)
print("Groups in sorted file:", len(sorted_counts))
print("Groups in CSV files:", len(csv_counts))
