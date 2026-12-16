import pandas as pd
from pathlib import Path

TARGET_HASH = int("8cb06012a7d27061", 16)
FILES = [
    Path("dataset/CICIoT2023/processed/Merged13.csv"),
    Path("dataset/CICIoT2023/processed/Merged34.csv"),
]

matches = []

for file in FILES:
    for chunk in pd.read_csv(file, chunksize=200_000):
        features = chunk.drop(columns=["Label"]).astype("float64")
        hashes = pd.util.hash_pandas_object(features, index=False)
        mask = hashes == TARGET_HASH

        if mask.any():
            for idx in chunk.index[mask]:
                matches.append({
                    "file": file.name,
                    "label": chunk.loc[idx, "Label"],
                    "features": features.loc[idx].to_dict()
                })

print("Matching records:", len(matches))

if len(matches) != 2:
    raise SystemExit("ERROR: Expected exactly two matching records.")

first, second = matches

print("\nRecord 1:", first["file"], first["label"])
print("Record 2:", second["file"], second["label"])

differences = [
    (column, first["features"][column], second["features"][column])
    for column in first["features"]
    if first["features"][column] != second["features"][column]
]

print("\n=== EXACT FEATURE COMPARISON ===")

if differences:
    print("Feature vectors are DIFFERENT.")
    for column, a, b in differences:
        print(f"{column}: {a} != {b}")
else:
    print("All 39 feature values are IDENTICAL.")
    print("Confirmed BENIGN/ATTACK feature conflict.")
