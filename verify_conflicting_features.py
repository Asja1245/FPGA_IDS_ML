import pandas as pd
from pathlib import Path
from collections import Counter, defaultdict

DATASET = Path("dataset/CICIoT2023/processed")
targets = {
    "009fa10984f3315c",
    "01179a9c7c42b950",
    "0120bd0d7a476983",
    "01a805c3d631e6aa",
    "01ca9851acb180e3",
    "01eed9d6d72760f3",
    "024e536d23cb9e8f",
    "0285e6b745b4023a",
    "02ab4da21502890d",
    "02f7455efbbd2c1b",
}
targets = {int(x, 16) for x in targets}

label_counts = defaultdict(Counter)
feature_variants = defaultdict(set)

for file in sorted(DATASET.glob("Merged*.csv")):
    print("Checking", file.name)

    for chunk in pd.read_csv(file, chunksize=200_000):
        features = chunk.drop(columns=["Label"])

        hashes = pd.util.hash_pandas_object(
            features,
            index=False
        ).to_numpy(dtype="uint64")

        positions = [
            i for i, h in enumerate(hashes)
            if int(h) in targets
        ]

        for i in positions:
            h = int(hashes[i])
            label = chunk["Label"].iloc[i]
            row = tuple(features.iloc[i].tolist())

            label_counts[h][label] += 1
            feature_variants[h].add(row)

print("\n=== EXACT FEATURE VERIFICATION ===")

for h in sorted(targets):
    print("\nHash:", f"{h:016x}")
    print("Label distribution:", dict(label_counts[h]))
    print("Distinct feature vectors:", len(feature_variants[h]))

