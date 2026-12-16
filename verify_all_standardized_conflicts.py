import pandas as pd
from pathlib import Path
from collections import defaultdict

DATASET = Path("dataset/CICIoT2023/processed")
HASH_FILE = Path("/tmp/full_conflict_hashes.txt")
CHUNK_SIZE = 200_000

with HASH_FILE.open() as f:
    target_hashes = {
        int(line.strip(), 16)
        for line in f
        if line.strip()
    }

print("Target hashes:", len(target_hashes))

# hash -> feature tuple -> statistics
results = defaultdict(
    lambda: defaultdict(
        lambda: {
            "BENIGN": 0,
            "ATTACK": 0,
            "records": 0,
            "number_values": set()
        }
    )
)

hashes_found = set()
records_examined = 0

files = sorted(DATASET.glob("Merged*.csv"))

if len(files) != 63:
    raise SystemExit(
        f"Expected 63 processed CSV files, found {len(files)}"
    )

for file in files:
    print("Scanning:", file.name)

    for chunk in pd.read_csv(file, chunksize=CHUNK_SIZE):
        features = chunk.drop(columns=["Label"]).astype("float64")

        hashes = pd.util.hash_pandas_object(
            features,
            index=False
        )

        mask = hashes.isin(target_hashes)

        if not mask.any():
            continue

        selected = features.loc[mask]
        labels = chunk.loc[mask, "Label"]

        for (_, row), label in zip(
            selected.iterrows(),
            labels
        ):
            h = int(
                pd.util.hash_pandas_object(
                    pd.DataFrame([row]),
                    index=False
                ).iloc[0]
            )

            vector = tuple(row.tolist())

            binary_label = (
                "BENIGN" if label == "BENIGN" else "ATTACK"
            )

            item = results[h][vector]
            item[binary_label] += 1
            item["records"] += 1
            item["number_values"].add(row["Number"])

            hashes_found.add(h)
            records_examined += 1

print("\n=== VERIFICATION SUMMARY ===")
print("Target hashes:", len(target_hashes))
print("Hashes found:", len(hashes_found))
print("Records examined:", records_examined)

multiple_vectors = sum(
    len(vectors) > 1
    for vectors in results.values()
)

exact_conflicts = []

for h, vectors in results.items():
    for vector, stats in vectors.items():
        if stats["BENIGN"] > 0 and stats["ATTACK"] > 0:
            exact_conflicts.append((h, stats))

print("Hashes with multiple feature vectors:", multiple_vectors)
print("Exact feature vectors mixing BENIGN and ATTACK:",
      len(exact_conflicts))

print(
    "Records in exact conflicting vectors:",
    sum(stats["records"] for _, stats in exact_conflicts)
)

print(
    "BENIGN records:",
    sum(stats["BENIGN"] for _, stats in exact_conflicts)
)

print(
    "ATTACK records:",
    sum(stats["ATTACK"] for _, stats in exact_conflicts)
)

number10_conflicts = sum(
    1 for _, stats in exact_conflicts
    if stats["number_values"] == {10.0}
)

print("Exact conflicting vectors with Number=10:",
      number10_conflicts)

print("\n=== HASH GROUPS WITH MULTIPLE FEATURE VECTORS ===")

for h, vectors in results.items():
    if len(vectors) > 1:
        print(
            f"{h:016x}: {len(vectors)} distinct feature vectors"
        )

if hashes_found != target_hashes:
    print("\nWARNING: Some target hashes were not found.")
    print("Missing:", len(target_hashes - hashes_found))
else:
    print("\nAll target hashes were found.")
