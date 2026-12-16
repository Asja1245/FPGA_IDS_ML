import pandas as pd
from pathlib import Path

DATASET = Path("dataset/CICIoT2023/processed")
CHUNK_SIZE = 200_000

counts = {}

for file in sorted(DATASET.glob("Merged*.csv")):
    print("Processing:", file.name)

    for chunk in pd.read_csv(
        file,
        usecols=["Number", "Label"],
        chunksize=CHUNK_SIZE
    ):
        chunk["Binary_Label"] = chunk["Label"].map(
            lambda x: "BENIGN" if x == "BENIGN" else "ATTACK"
        )

        chunk["Number_Group"] = pd.cut(
            chunk["Number"],
            bins=[0, 9, 10, 99, 100],
            labels=["1-9", "10", "11-99", "100"]
        )

        grouped = chunk.groupby(
            ["Binary_Label", "Number_Group"],
            observed=False
        ).size()

        for key, value in grouped.items():
            counts[key] = counts.get(key, 0) + int(value)

result = pd.Series(counts, name="Records").rename_axis(
    ["Binary_Label", "Number_Group"]
).reset_index()

result["Percentage_within_class"] = (
    result["Records"]
    / result.groupby("Binary_Label")["Records"].transform("sum")
    * 100
)

print("\n=== BINARY LABEL VS NUMBER GROUP ===")
print(result.to_string(index=False))

output = Path(
    "dataset/CICIoT2023/reports/binary_number_bias.csv"
)
result.to_csv(output, index=False)

print("\nSaved:", output)
