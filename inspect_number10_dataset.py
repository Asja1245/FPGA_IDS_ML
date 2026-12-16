import pandas as pd
import numpy as np
from pathlib import Path

folder = Path("dataset/CICIoT2023/experiments/number10_binary")

for filename in ["train.csv.gz", "test.csv.gz"]:
    print("\n" + "=" * 60)
    print(filename)
    print("=" * 60)

    df = pd.read_csv(folder / filename)

    numeric = df.select_dtypes(include=np.number)

    print("\nDataset shape:", df.shape)
    print("\nData types:")
    print(df.dtypes.value_counts())

    print("\nMissing values:", df.isna().sum().sum())

    print("Infinite values:", np.isinf(numeric).sum().sum())

    print("\nInfinite values per feature:")
    infinite_counts = np.isinf(numeric).sum()
    print(infinite_counts[infinite_counts > 0])

    print("\nNumerical feature statistics:")
    print(numeric.describe().T.to_string())

    print("\nLabel counts:")
    print(df["Label"].value_counts())

    del df, numeric

print("\nInspection completed.")
