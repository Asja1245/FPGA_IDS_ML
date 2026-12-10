import pandas as pd
import numpy as np
from pathlib import Path
from collections import Counter, defaultdict

DATASET = Path("dataset/CICIoT2023/processed")
HASH_FILE = Path("binary_conflict_hashes.txt")

targets = {
    int(line.strip(), 16)
    for line in HASH_FILE.open()
}

target_array = np.array(list(targets), dtype="uint64")

label_counts = defaultdict(Counter)
feature_variants = defaultdict(set)
feature_labels = defaultdict(set)

total_records = 0

for file in sorted(DATASET.glob("Merged*.csv")):
    print("Checking", file.name)

    for chunk in pd.read_csv(file, chunksize=200_000):
        features = chunk.drop(columns=["Label"])

        hashes = pd.util.hash_pandas_object(
            features,
            index=False
        ).to_numpy(dtype="uint64")

        positions = np.flatnonzero(
            np.isin(hashes, target_array)
        )

        for i in positions:
            h = int(hashes[i])
            label = chunk["Label"].iloc[i]
            row = tuple(features.iloc[i].tolist())

            label_counts[h][label] += 1
            feature_variants[h].add(row)
            feature_labels[row].add(label)

            total_records += 1

verified_groups = sum(
    len(feature_variants[h]) == 1
    for h in targets
)

collision_groups = sum(
    len(feature_variants[h]) > 1
    for h in targets
)

binary_conflicts_by_hash = sum(
    "BENIGN" in label_counts[h]
    and len(label_counts[h]) > 1
    for h in targets
)

print("Binary-conflicting groups counted by hash:",
      binary_conflicts_by_hash)

print("Groups without BENIGN in verification:",
      sum("BENIGN" not in label_counts[h] for h in targets))

print("Records per hash:", sum(
    sum(label_counts[h].values()) for h in targets
))
print("\n=== COMPLETE BINARY CONFLICT VERIFICATION ===")
print("Target hash groups:", len(targets))
print("Hash groups found:", len(label_counts))
print("Records examined:", total_records)
print("Groups with one exact feature vector:", verified_groups)
print("Groups with multiple feature vectors:", collision_groups)
print("Actual feature vectors mixing BENIGN and ATTACK:",
      binary_conflicts_by_hash)

print("\n=== LABEL TOTALS ===")
benign = sum(c["BENIGN"] for c in label_counts.values())
attack = total_records - benign

print("BENIGN records:", benign)
print("ATTACK records:", attack)
