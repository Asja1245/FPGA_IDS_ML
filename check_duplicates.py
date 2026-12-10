import pandas as pd
import numpy as np
from pathlib import Path

DATASET = Path("dataset/CICIoT2023/processed")
HASH_FILE = Path("/tmp/ciciot2023_row_hashes.txt")

# Start with a fresh hash file.
if HASH_FILE.exists():
    HASH_FILE.unlink()

total_rows = 0

with HASH_FILE.open("w") as output:
    for file in sorted(DATASET.glob("Merged*.csv")):
        print(f"Processing {file.name}...")

        for chunk in pd.read_csv(
            file,
            chunksize=200_000,
            dtype={"Label": "string"}
        ):
            hashes = pd.util.hash_pandas_object(
                chunk,
                index=False
            ).to_numpy(dtype="uint64")

            # Write one fixed-width hexadecimal hash per line.
            np.savetxt(
                output,
                hashes.reshape(-1, 1),
                fmt="%016x"
            )

            total_rows += len(chunk)

print("\n=== HASH GENERATION COMPLETE ===")
print("Total records processed:", total_rows)
print("Expected records:       45019234")
print("Hash file:", HASH_FILE)
print("Hash file size (GB):", round(HASH_FILE.stat().st_size / 1e9, 2))
