import pandas as pd
import numpy as np
from pathlib import Path

BASE = Path("dataset/CICIoT2023/experiments/number10_binary")
CHUNK_SIZE = 100_000

REMOVED_FEATURES = [
    "Tot size",
    "Tot sum",
    "LLC",
    "ARP",
    "ack_count",
    "syn_count",
    "fin_count",
    "rst_count",
]

PARTITIONS = {
    "train": BASE / "train_model.csv.gz",
    "validation": BASE / "validation.csv.gz",
    "test": BASE / "test.csv.gz",
}

# Store each feature-vector hash and its label by partition.
hashes = {
    name: set()
    for name in PARTITIONS
}

labels_by_hash = {
    name: {}
    for name in PARTITIONS
}

feature_columns = None

for partition, path in PARTITIONS.items():
    print(f"\nScanning {partition}: {path}")

    for chunk in pd.read_csv(path, chunksize=CHUNK_SIZE):
        if feature_columns is None:
            feature_columns = [
                c for c in chunk.columns
                if c not in REMOVED_FEATURES
                and c not in ["Label", "Number"]
            ]

            print(f"Retained feature count: {len(feature_columns)}")

            if len(feature_columns) != 30:
                raise ValueError(
                    f"Expected 30 features, got {len(feature_columns)}"
                )

        X = chunk[feature_columns]
        y = chunk["Label"]

        row_hashes = pd.util.hash_pandas_object(
            X,
            index=False
        ).to_numpy(dtype=np.uint64)

        for h, label in zip(row_hashes, y):
            h = int(h)
            hashes[partition].add(h)

            if h not in labels_by_hash[partition]:
                labels_by_hash[partition][h] = set()

            labels_by_hash[partition][h].add(label)

    print(f"Unique feature hashes: {len(hashes[partition]):,}")

print("\n===== PARTITION OVERLAP =====")

for a, b in [
    ("train", "validation"),
    ("train", "test"),
    ("validation", "test"),
]:
    overlap = hashes[a] & hashes[b]

    print(f"\n{a} vs {b}")
    print(f"Shared unique feature hashes: {len(overlap):,}")

    conflicting = 0

    for h in overlap:
        combined_labels = (
            labels_by_hash[a][h]
            | labels_by_hash[b][h]
        )

        if len(combined_labels) > 1:
            conflicting += 1

    print(f"Shared hashes with conflicting labels: {conflicting:,}")

print("\n===== TEST ROW HASH MATCHES =====")

train_hashes = hashes["train"]

test_hash_matches = sum(
    len(labels_by_hash["test"][h])
    for h in hashes["test"]
    if h in train_hashes
)

print(f"Unique test hashes matching train: "
      f"{len(hashes['test'] & train_hashes):,}")

print("\n===== WITHIN-PARTITION CONFLICTS =====")

for partition in PARTITIONS:
    conflicts = sum(
        1 for labels in labels_by_hash[partition].values()
        if len(labels) > 1
    )

    print(f"{partition}: {conflicts:,}")
