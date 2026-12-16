import pandas as pd
from pathlib import Path
from collections import Counter

DATASET = Path("dataset/CICIoT2023/processed")
HASH_FILE = Path("/tmp/number10_conflict_hashes.txt")
CHUNK_SIZE = 200_000

with HASH_FILE.open() as f:
    target_hashes = {
        int(line.strip(), 16)
        for line in f if line.strip()
    }

original = Counter()
excluded = Counter()
retained = Counter()
found_hashes = set()

for file in sorted(DATASET.glob("Merged*.csv")):
    print("Processing:", file.name)

    for chunk in pd.read_csv(file, chunksize=CHUNK_SIZE):
        number10 = chunk["Number"].eq(10)
        subset = chunk.loc[number10]

        if subset.empty:
            continue

        features = subset.drop(columns=["Label"]).astype("float64")
        hashes = pd.util.hash_pandas_object(features, index=False)

        mask = hashes.isin(target_hashes)

        original.update(subset["Label"].value_counts().to_dict())
        excluded.update(subset.loc[mask, "Label"].value_counts().to_dict())
        retained.update(subset.loc[~mask, "Label"].value_counts().to_dict())

        found_hashes.update(int(h) for h in hashes[mask].unique())

print("\n=== NUMBER=10 EXCLUSION SUMMARY ===")
print("Target conflict hashes:", len(target_hashes))
print("Conflict hashes found:", len(found_hashes))

for name, counts in [
    ("Original", original),
    ("Excluded", excluded),
    ("Retained", retained)
]:
    benign = counts.get("BENIGN", 0)
    attack = sum(v for k, v in counts.items() if k != "BENIGN")

    print(f"\n{name}:")
    print(f"  BENIGN: {benign:,}")
    print(f"  ATTACK: {attack:,}")
    print(f"  Total:  {benign + attack:,}")

print("\n=== CHECKS ===")
print("Original total:", sum(original.values()))
print("Excluded total:", sum(excluded.values()))
print("Retained total:", sum(retained.values()))
print("Expected conflict hashes: 855")
print("Actual conflict hashes:", len(found_hashes))

assert len(found_hashes) == len(target_hashes)
assert sum(original.values()) == sum(excluded.values()) + sum(retained.values())

print("All checks passed.")
