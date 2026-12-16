import pandas as pd
from pathlib import Path

DATASET = Path("dataset/CICIoT2023/processed")
TARGET_HASH = int("8cb06012a7d27061", 16)
CHUNK_SIZE = 200_000

matches = []

for file in sorted(DATASET.glob("Merged*.csv")):
    print("Scanning:", file.name)

    for chunk in pd.read_csv(file, chunksize=CHUNK_SIZE):
        features = chunk.drop(columns=["Label"]).astype("float64")

        hashes = pd.util.hash_pandas_object(
            features,
            index=False
        )

        mask = hashes == TARGET_HASH

        if mask.any():
            for index in chunk.index[mask]:
                row = chunk.loc[index]

                matches.append({
                    "File": file.name,
                    "Label": row["Label"],
                    "Number": row["Number"]
                })

print("\n=== MATCHING RECORDS ===")

for record in matches:
    print(record)

print("\nTotal matching records:", len(matches))
