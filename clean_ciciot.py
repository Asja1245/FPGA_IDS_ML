import pandas as pd
from pathlib import Path

RAW = Path("dataset/CICIoT2023/raw")
OUT = Path("dataset/CICIoT2023/processed")

OUT.mkdir(parents=True, exist_ok=True)

total_input = 0
total_output = 0
total_removed = 0
total_filled = 0

for file in sorted(RAW.glob("Merged*.csv")):
    print(f"Processing {file.name}...")

    output_file = OUT / file.name
    first_chunk = True

    for chunk in pd.read_csv(file, chunksize=200_000):
        total_input += len(chunk)

        # Remove records without a target label.
        valid = chunk["Label"].notna()
        removed = (~valid).sum()
        total_removed += removed
        chunk = chunk.loc[valid].copy()

        # Identify records where Std and Variance are
        # mathematically known to be zero.
        zero_mask = (
            chunk["Std"].isna()
            & chunk["Variance"].isna()
            & (chunk["Number"] == 1)
            & (chunk["Min"] == chunk["Max"])
            & (chunk["Max"] == chunk["AVG"])
        )

        chunk.loc[zero_mask, ["Std", "Variance"]] = 0
        total_filled += zero_mask.sum()

        # Stop if unexpected missing values remain.
        if chunk.isna().any().any():
            print("UNEXPECTED MISSING VALUES:", file.name)
            print(chunk.isna().sum()[chunk.isna().sum() > 0])
            raise SystemExit("Cleaning stopped. Investigate before proceeding.")

        chunk.to_csv(
            output_file,
            mode="w" if first_chunk else "a",
            header=first_chunk,
            index=False
        )

        first_chunk = False
        total_output += len(chunk)

print("\n=== CLEANING SUMMARY ===")
print("Input records:", total_input)
print("Output records:", total_output)
print("Records removed:", total_removed)
print("Records with Std/Variance filled:", total_filled)
print("Output folder:", OUT)
