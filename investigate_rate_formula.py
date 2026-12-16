import pandas as pd
import numpy as np
from pathlib import Path

DATASET = Path("dataset/CICIoT2023/processed")
CHUNK_SIZE = 200_000

finite_products = []
infinite_iat = []
finite_rate_count = 0

for file in sorted(DATASET.glob("Merged*.csv")):
    print("Processing:", file.name)

    for chunk in pd.read_csv(
        file,
        usecols=["Rate", "IAT", "Number", "Label"],
        chunksize=CHUNK_SIZE
    ):
        rate = chunk["Rate"].to_numpy()
        iat = chunk["IAT"].to_numpy()

        finite = np.isfinite(rate) & np.isfinite(iat)
        positive_iat = finite & (iat > 0)

        finite_rate_count += finite.sum()

        if positive_iat.any():
            finite_products.extend(
                (rate[positive_iat] * iat[positive_iat]).tolist()
            )

        inf_mask = np.isinf(rate) & (iat > 0)

        if inf_mask.any():
            infinite_iat.extend(
                iat[inf_mask].tolist()
            )

products = np.asarray(finite_products)
inf_iat = np.asarray(infinite_iat)

print("\n=== FINITE RATE × IAT ===")
print("Finite Rate records:", finite_rate_count)
print("Positive-IAT products:", len(products))
print("Minimum:", products.min())
print("Maximum:", products.max())
print("Mean:", products.mean())
print("Median:", np.median(products))
print("Standard deviation:", products.std())

print("\n=== INFINITE RATE WITH NONZERO IAT ===")
print("Count:", len(inf_iat))

if len(inf_iat):
    print("Minimum IAT:", inf_iat.min())
    print("Maximum IAT:", inf_iat.max())
    print("Mean IAT:", inf_iat.mean())
