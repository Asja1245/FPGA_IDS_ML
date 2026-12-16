import pandas as pd
from pathlib import Path

DATASET = Path("dataset/CICIoT2023/processed")
CONFLICT_FILE = Path("/tmp/number10_conflict_hashes.txt")
OUTPUT = Path("/tmp/number10_retained_hashes.tsv")
CHUNK_SIZE = 200_000

with CONFLICT_FILE.open() as f:
    conflict_hashes = {
        int(line.strip(), 16)
        for line in f if line.strip()
    }

print("Conflict hashes loaded:", len(conflict_hashes))

total_retained = 0

with OUTPUT.open("w") as out:
    for file in sorted(DATASET.glob("Merged*.csv")):
        print("Processing:", file.name)

        for chunk in pd.read_csv(file, chunksize=CHUNK_SIZE):
            subset = chunk.loc[chunk["Number"].eq(10)]

            if subset.empty:
                continue

            features = subset.drop(columns=["Label"]).astype("float64")
            hashes = pd.util.hash_pandas_object(
                features, index=False
            )

            keep = ~hashes.isin(conflict_hashes)

            retained_hashes = hashes.loc[keep]
            labels = subset.loc[keep, "Label"].map(
                lambda x: "BENIGN" if x == "BENIGN" else "ATTACK"
            )

            for h, label in zip(retained_hashes, labels):
                out.write(f"{int(h):016x}\t{label}\n")

            total_retained += len(retained_hashes)

print("\nRetained records written:", f"{total_retained:,}")
print("Expected retained records: 2,189,166")
print("Output:", OUTPUT)

assert total_retained == 2_189_166
print("Record-count check passed.")
