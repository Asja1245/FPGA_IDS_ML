import pandas as pd
from pathlib import Path

DATASET = Path("dataset/CICIoT2023/processed")
OUTPUT = Path("/tmp/ciciot_number10_hashes.tsv")
CHUNK_SIZE = 200_000

feature_columns = None
total = 0

with OUTPUT.open("w") as out:
    for file in sorted(DATASET.glob("Merged*.csv")):
        print("Processing:", file.name)

        for chunk in pd.read_csv(file, chunksize=CHUNK_SIZE):
            if feature_columns is None:
                feature_columns = [
                    col for col in chunk.columns if col != "Label"
                ]

            subset = chunk.loc[chunk["Number"] == 10].copy()

            if subset.empty:
                continue

            features = subset[feature_columns].astype("float64")

            hashes = pd.util.hash_pandas_object(
                features,
                index=False
            )

            for h, label in zip(hashes, subset["Label"]):
                binary_label = (
                    "BENIGN" if label == "BENIGN" else "ATTACK"
                )
                out.write(f"{h:016x}\t{binary_label}\n")

            total += len(subset)

print("\nNumber=10 records:", total)
print("Saved:", OUTPUT)
