import pandas as pd
import numpy as np
from pathlib import Path
from collections import Counter, defaultdict

DATASET = Path("dataset/CICIoT2023/processed")

with open("/tmp/ciciot_top20.txt") as f:
    targets = {int(line.strip(), 16) for line in f}

counts = Counter()
file_counts = defaultdict(Counter)
samples = {}
exact_counts = Counter()
variants = defaultdict(set)

for file in sorted(DATASET.glob("Merged*.csv")):
    print("Checking", file.name)

    for chunk in pd.read_csv(
        file,
        chunksize=200_000,
        dtype={"Label": "string"}
    ):
        hashes = pd.util.hash_pandas_object(
            chunk,
            index=False
        ).to_numpy(dtype="uint64")

        positions = np.flatnonzero(np.isin(hashes, list(targets)))

        for index in positions:
            key = int(hashes[index])
            row = tuple(chunk.iloc[index].tolist())

            counts[key] += 1
            file_counts[key][file.name] += 1
            variants[key].add(row)

            if key not in samples:
                samples[key] = row

            if row == samples[key]:
                exact_counts[key] += 1

print("\n=== TOP 20 HASH VERIFICATION ===")

for key in sorted(targets, key=lambda x: counts[x], reverse=True):
    print("\nHash:", f"{key:016x}")
    print("Occurrences:", counts[key])
    print("Exact matches to first row:", exact_counts[key])
    print("Distinct row variants:", len(variants[key]))
    print("Number of files:", len(file_counts[key]))
    print("File distribution:", dict(file_counts[key]))

    if key in samples:
        row = samples[key]
        print("Sample Label:", row[-1])
        print("Sample Protocol Type:", row[1])
        print("Sample Rate:", row[3])
        print("Sample Tot size:", row[35])
        print("Sample Number:", row[37])
