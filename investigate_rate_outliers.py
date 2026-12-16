import pandas as pd
import numpy as np
import heapq
from pathlib import Path

DATASET = Path("dataset/CICIoT2023/processed")
CHUNK_SIZE = 200_000
TOP_N = 15

counts = {
    "total": 0,
    "within_1_percent": 0,
    "within_10_percent": 0,
    "below_0.99": 0,
    "above_1.01": 0,
    "product_overflow": 0,
}

largest = []
smallest = []

for file in sorted(DATASET.glob("Merged*.csv")):
    print("Processing:", file.name)

    for chunk in pd.read_csv(
        file,
        usecols=["Rate", "IAT", "Number", "Label"],
        chunksize=CHUNK_SIZE
    ):
        rate = chunk["Rate"].to_numpy()
        iat = chunk["IAT"].to_numpy()

        mask = np.isfinite(rate) & np.isfinite(iat) & (iat > 0)

        if not mask.any():
            continue

        selected = chunk.loc[mask]

        with np.errstate(over="ignore", invalid="ignore"):
            products = (
                selected["Rate"].to_numpy()
                * selected["IAT"].to_numpy()
            )

        for idx, product in enumerate(products):
            if not np.isfinite(product):
                counts["product_overflow"] += 1
                continue

            counts["total"] += 1

            if abs(product - 1) <= 0.01:
                counts["within_1_percent"] += 1

            if abs(product - 1) <= 0.10:
                counts["within_10_percent"] += 1

            if product < 0.99:
                counts["below_0.99"] += 1

            if product > 1.01:
                counts["above_1.01"] += 1

            row = selected.iloc[idx]

            record = (
                float(product),
                float(row["Rate"]),
                float(row["IAT"]),
                int(row["Number"]),
                str(row["Label"]),
                file.name
            )

            if len(largest) < TOP_N:
                heapq.heappush(largest, record)
            elif product > largest[0][0]:
                heapq.heapreplace(largest, record)

            reverse_record = (
                -float(product),
                float(row["Rate"]),
                float(row["IAT"]),
                int(row["Number"]),
                str(row["Label"]),
                file.name
            )

            if len(smallest) < TOP_N:
                heapq.heappush(smallest, reverse_record)
            elif product < -smallest[0][0]:
                heapq.heapreplace(smallest, reverse_record)

print("\n=== PRODUCT DISTRIBUTION ===")
for key, value in counts.items():
    print(f"{key}: {value}")

print("\n=== 15 LARGEST RATE × IAT VALUES ===")
for item in sorted(largest, reverse=True):
    print(item)

print("\n=== 15 SMALLEST RATE × IAT VALUES ===")
for item in sorted(smallest, key=lambda x: -x[0]):
    print(item)
