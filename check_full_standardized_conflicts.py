import pandas as pd
from pathlib import Path

DATASET = Path("dataset/CICIoT2023/processed")
OUTPUT = Path("/tmp/ciciot_full_standardized_hashes.tsv")
CHUNK_SIZE = 200_000

total = 0

with OUTPUT.open("w") as out:
    for file in sorted(DATASET.glob("Merged*.csv")):
        print("Processing:", file.name)

        for chunk in pd.read_csv(file, chunksize=CHUNK_SIZE):
            features = chunk.drop(columns=["Label"]).astype("float64")

            hashes = pd.util.hash_pandas_object(
                features,
                index=False
            )

            labels = chunk["Label"].map(
                lambda x: "BENIGN" if x == "BENIGN" else "ATTACK"
            )

            for h, label in zip(hashes, labels):
                out.write(f"{h:016x}\t{label}\n")

            total += len(chunk)

print("\nTotal records:", total)
print("Saved:", OUTPUT)
