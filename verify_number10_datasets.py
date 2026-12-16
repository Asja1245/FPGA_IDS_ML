import pandas as pd
from pathlib import Path

folder = Path("dataset/CICIoT2023/experiments/number10_binary")

expected = {
    "train.csv.gz": {
        "rows": 1_751_011,
        "BENIGN": 838_377,
        "ATTACK": 912_634
    },
    "test.csv.gz": {
        "rows": 438_155,
        "BENIGN": 209_693,
        "ATTACK": 228_462
    }
}

for filename, target in expected.items():
    path = folder / filename
    print(f"\n=== {filename} ===")

    df = pd.read_csv(path)

    print("Rows:", f"{len(df):,}")
    print("Columns:", len(df.columns))
    print("\nLabel distribution:")
    print(df["Label"].value_counts())

    assert len(df) == target["rows"]
    assert len(df.columns) == 40
    assert (df["Label"] == "BENIGN").sum() == target["BENIGN"]
    assert (df["Label"] != "BENIGN").sum() == target["ATTACK"]

    print("Validation: PASSED")

print("\nBoth datasets verified successfully.")
