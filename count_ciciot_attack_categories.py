import pandas as pd
from pathlib import Path

DATA_DIR = Path("dataset/CICIoT2023/processed")
CHUNK_SIZE = 200_000

included_counts = {}
excluded_counts = {}
included_total = 0
excluded_total = 0

for file in sorted(DATA_DIR.glob("Merged*.csv")):
    print(f"Processing {file.name}...", flush=True)

    for chunk in pd.read_csv(file, chunksize=CHUNK_SIZE):
        included = chunk["Number"] == 10
        excluded = ~included

        included_total += included.sum()
        excluded_total += excluded.sum()

        a = chunk.loc[included, "Label"].value_counts()
        b = chunk.loc[excluded, "Label"].value_counts()

        for label, count in a.items():
            included_counts[label] = included_counts.get(label, 0) + count

        for label, count in b.items():
            excluded_counts[label] = excluded_counts.get(label, 0) + count

def report(title, counts, total):
    print(f"\n=== {title} ===")
    print(f"Total records: {total:,}")
    print(f"Unique labels: {len(counts)}")

    result = pd.DataFrame({
        "Label": list(counts.keys()),
        "Records": list(counts.values())
    })

    result["Percentage"] = result["Records"] / total * 100
    result = result.sort_values("Records", ascending=False)

    print(result.to_string(
        index=False,
        formatters={"Percentage": "{:.4f}%".format}
    ))

report("NUMBER = 10 (INCLUDED)", included_counts, included_total)
report("NUMBER != 10 (EXCLUDED)", excluded_counts, excluded_total)

print("\n=== TOTAL CHECK ===")
print(f"Included: {included_total:,}")
print(f"Excluded: {excluded_total:,}")
print(f"Combined: {included_total + excluded_total:,}")
