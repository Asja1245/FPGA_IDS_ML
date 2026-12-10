import pandas as pd
from pathlib import Path

folder = Path("dataset/CICIoT2023/processed")

seen = set()
total_rows = 0
duplicate_rows = 0

for file in sorted(folder.glob("Merged*.csv")):
    print(f"Checking {file.name}...")

    for chunk in pd.read_csv(file, chunksize=200_000):
        total_rows += len(chunk)

        hashes = pd.util.hash_pandas_object(
            chunk, index=False
        )

        for value in hashes:
            value = int(value)

            if value in seen:
                duplicate_rows += 1
            else:
                seen.add(value)

print("\n=== DUPLICATE SUMMARY ===")
print("Total records:", total_rows)
print("Duplicate records:", duplicate_rows)
print("Unique hash values:", len(seen))
