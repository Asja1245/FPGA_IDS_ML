import pandas as pd
import glob

files = sorted(glob.glob(
    "dataset/CICIoT2023/processed/Merged*.csv"
))

summary = {}
negative_records = []
largest_records = []

for file in files:
    print("Processing:", file)

    for chunk in pd.read_csv(file, chunksize=200000):

        for number, group in chunk.groupby("Number"):
            if number not in summary:
                summary[number] = {
                    "records": 0,
                    "negative": 0,
                    "min": float("inf"),
                    "max": float("-inf"),
                    "above_1": 0,
                    "above_100": 0,
                    "above_1000": 0
                }

            s = summary[number]

            s["records"] += len(group)
            s["negative"] += int((group["IAT"] < 0).sum())
            s["min"] = min(s["min"], group["IAT"].min())
            s["max"] = max(s["max"], group["IAT"].max())
            s["above_1"] += int((group["IAT"] > 1).sum())
            s["above_100"] += int((group["IAT"] > 100).sum())
            s["above_1000"] += int((group["IAT"] > 1000).sum())

        negative = chunk[chunk["IAT"] < 0]

        if not negative.empty:
            negative_records.append(
                negative[["Number", "IAT", "Rate", "Label"]]
            )

        largest_records.append(
            chunk.nlargest(5, "IAT")[
                ["Number", "IAT", "Rate", "Label"]
            ]
        )

print("\n=== IAT SUMMARY BY NUMBER ===")

for number in sorted(summary):
    print(f"\nNumber = {number}")
    for key, value in summary[number].items():
        print(f"{key}: {value}")

if negative_records:
    negatives = pd.concat(negative_records, ignore_index=True)
    print("\n=== NEGATIVE IAT RECORDS ===")
    print("Total:", len(negatives))
    print(negatives.nsmallest(20, "IAT").to_string(index=False))

if largest_records:
    largest = pd.concat(largest_records, ignore_index=True)
    print("\n=== LARGEST IAT RECORDS ===")
    print(largest.nlargest(20, "IAT").to_string(index=False))

print("\nInvestigation completed.")
