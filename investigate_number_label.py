import pandas as pd
from pathlib import Path
from collections import defaultdict

DATASET = Path("dataset/CICIoT2023/processed")
CHUNK_SIZE = 200_000

counts = defaultdict(int)

for file in sorted(DATASET.glob("Merged*.csv")):
    print("Processing:", file.name)

    for chunk in pd.read_csv(
        file,
        usecols=["Number", "Label"],
        chunksize=CHUNK_SIZE
    ):
        grouped = chunk.groupby(
            ["Label", "Number"]
        ).size()

        for (label, number), count in grouped.items():
            counts[(label, number)] += int(count)

df = pd.Series(counts, name="Records").rename_axis(
    ["Label", "Number"]
).reset_index()

df["Label_Total"] = df.groupby("Label")["Records"].transform("sum")
df["Percentage"] = (
    df["Records"] / df["Label_Total"] * 100
)

df = df.sort_values(["Label", "Number"])

print("\n=== NUMBER DISTRIBUTION BY LABEL ===")
print(df.to_string(index=False))

output = Path(
    "dataset/CICIoT2023/reports/number_label_distribution.csv"
)
df.to_csv(output, index=False)

print("\nSaved:", output)
