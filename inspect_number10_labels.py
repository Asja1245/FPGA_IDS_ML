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
        subset = chunk[chunk["Number"] == 10]

        grouped = subset["Label"].value_counts()

        for label, count in grouped.items():
            counts[label] = counts.get(label, 0) + int(count)

result = pd.DataFrame(
    list(counts.items()),
    columns=["Label", "Records"]
)

result = result.sort_values("Records", ascending=False)
result["Percentage"] = (
    result["Records"] / result["Records"].sum() * 100
)

print("\n=== LABEL DISTRIBUTION FOR NUMBER = 10 ===")
print(result.to_string(index=False))

print("\nTotal records:", result["Records"].sum())

output = Path(
    "dataset/CICIoT2023/reports/number10_label_distribution.csv"
)
result.to_csv(output, index=False)

print("\nSaved:", output)
