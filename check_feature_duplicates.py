import pandas as pd
import numpy as np
from pathlib import Path

DATASET = Path("dataset/CICIoT2023/processed")
OUTPUT = Path("/tmp/ciciot_feature_hash_label.tsv")

if OUTPUT.exists():
    OUTPUT.unlink()

total = 0

with OUTPUT.open("w") as out:
    for file in sorted(DATASET.glob("Merged*.csv")):
        print("Processing", file.name)

        for chunk in pd.read_csv(file, chunksize=200_000):
            features = chunk.drop(columns=["Label"])

            hashes = pd.util.hash_pandas_object(
                features,
                index=False
            ).to_numpy(dtype="uint64")

            labels = chunk["Label"].astype(str).to_numpy()

            for h, label in zip(hashes, labels):
                out.write(f"{int(h):016x}\t{label}\n")

            total += len(chunk)

print("\nRecords processed:", total)
print("Output:", OUTPUT)
