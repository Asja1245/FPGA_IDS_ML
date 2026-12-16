import pandas as pd
import numpy as np
from pathlib import Path

DATASET = Path("dataset/CICIoT2023/processed")
CHUNK_SIZE = 200_000

total_inf = 0
label_counts = {}
file_counts = {}
iat_zero = 0
number_counts = {}
samples = []

for file in sorted(DATASET.glob("Merged*.csv")):
    print("Processing:", file.name)

    for chunk in pd.read_csv(
        file,
        usecols=["Rate", "IAT", "Number", "Label"],
        chunksize=CHUNK_SIZE
    ):
        bad = chunk[np.isinf(chunk["Rate"])]

        if bad.empty:
            continue

        total_inf += len(bad)
        file_counts[file.name] = file_counts.get(file.name, 0) + len(bad)

        iat_zero += (bad["IAT"] == 0).sum()

        for label, count in bad["Label"].value_counts().items():
            label_counts[label] = label_counts.get(label, 0) + count

        for number, count in bad["Number"].value_counts().items():
            number_counts[number] = number_counts.get(number, 0) + count

        if len(samples) < 20:
            samples.extend(
                bad.head(20 - len(samples)).assign(
                    Source_File=file.name
                ).to_dict("records")
            )

print("\n=== INFINITE RATE INVESTIGATION ===")
print("Total infinite Rate records:", total_inf)
print("Records with IAT = 0:", iat_zero)
print("Records with IAT != 0:", total_inf - iat_zero)

print("\n=== COUNTS BY LABEL ===")
for label, count in sorted(
    label_counts.items(),
    key=lambda item: item[1],
    reverse=True
):
    print(f"{label}: {count}")

print("\n=== COUNTS BY NUMBER ===")
for number, count in sorted(number_counts.items()):
    print(f"{number}: {count}")

print("\n=== COUNTS BY SOURCE FILE ===")
for filename, count in sorted(file_counts.items()):
    print(f"{filename}: {count}")

print("\n=== SAMPLE RECORDS ===")
print(pd.DataFrame(samples).to_string(index=False))
