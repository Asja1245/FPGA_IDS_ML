import pandas as pd
from pathlib import Path
from collections import Counter

DATASET = Path("dataset/CICIoT2023/processed")
HASH_FILE = Path("/tmp/full_conflict_hashes.txt")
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
        features = chunk.drop(columns=["Label"]).astype("float64")

        hashes = pd.util.hash_pandas_object(
            features, index=False
        )

        mask = hashes.isin(target_hashes)

        original.update(chunk["Label"].value_counts().to_dict())
        excluded.update(chunk.loc[mask, "Label"].value_counts().to_dict())
        retained.update(chunk.loc[~mask, "Label"].value_counts().to_dict())

        found_hashes.update(
            int(h) for h in hashes[mask].unique()
        )

print("\n=== EXCLUSION SUMMARY ===")
print("Target conflict hashes:", len(target_hashes))
print("Conflict hashes found:", len(found_hashes))

print("\nOriginal records:", sum(original.values()))
print("Excluded records:", sum(excluded.values()))
print("Retained records:", sum(retained.values()))

print("\n=== BINARY CLASS DISTRIBUTION ===")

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
print("Expected excluded records: 25,157")
print("Actual excluded records:", sum(excluded.values()))
print("Expected conflict hashes: 856")
print("Actual conflict hashes:", len(found_hashes))

if len(found_hashes) != len(target_hashes):
    print("WARNING: Not all conflict hashes were found.")

if sum(original.values()) != (
    sum(excluded.values()) + sum(retained.values())
):
    print("ERROR: Record totals do not balance.")
else:
    print("Record totals balance correctly.")
