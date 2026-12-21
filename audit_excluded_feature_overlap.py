from pathlib import Path
from collections import Counter

import pandas as pd

TRAIN_PATH = Path(
    "dataset/CICIoT2023/experiments/number10_binary/train_model.csv.gz"
)
PROCESSED_DIR = Path("dataset/CICIoT2023/processed")
CHUNK_SIZE = 200_000

REMOVED_FEATURES = [
    "Tot size", "Tot sum", "LLC", "ARP",
    "ack_count", "syn_count", "fin_count", "rst_count"
]

print("Loading training feature vectors...", flush=True)

train_df = pd.read_csv(TRAIN_PATH)

FEATURE_COLUMNS = [
    col for col in train_df.columns
    if col not in ["Label", "Number"] + REMOVED_FEATURES
]

if len(FEATURE_COLUMNS) != 30:
    raise ValueError(f"Expected 30 features, found {len(FEATURE_COLUMNS)}")

train_hashes = set(
    pd.util.hash_pandas_object(
        train_df[FEATURE_COLUMNS], index=False
    ).to_numpy()
)

print(f"Training rows: {len(train_df):,}")
print(f"Unique training feature hashes: {len(train_hashes):,}")
print(f"Features used: {len(FEATURE_COLUMNS)}")
print("Scanning processed CSVs...", flush=True)

total_excluded = 0
matched_excluded = 0
category_total = Counter()
category_matched = Counter()

files = sorted(PROCESSED_DIR.glob("Merged*.csv"))

for file_index, file_path in enumerate(files, start=1):
    print(f"[{file_index}/{len(files)}] {file_path.name}", flush=True)

    for chunk in pd.read_csv(file_path, chunksize=CHUNK_SIZE):
        excluded = chunk[chunk["Number"] != 10]

        if excluded.empty:
            continue

        hashes = pd.util.hash_pandas_object(
            excluded[FEATURE_COLUMNS], index=False
        ).to_numpy()

        matches = pd.Series(hashes).isin(train_hashes).to_numpy()
        labels = excluded["Label"].astype(str).to_numpy()

        total_excluded += len(excluded)
        matched_excluded += int(matches.sum())

        for label, matched in zip(labels, matches):
            category_total[label] += 1
            if matched:
                category_matched[label] += 1

print("\n===== AUDIT RESULTS =====")
print(f"Excluded rows scanned: {total_excluded:,}")
print(f"Excluded rows matching training vectors: {matched_excluded:,}")
print(
    f"Overall overlap: "
    f"{matched_excluded / total_excluded * 100:.6f}%"
)

print("\n===== MATCHES BY ORIGINAL LABEL =====")
for label, total in category_total.most_common():
    matched = category_matched[label]
    percentage = matched / total * 100
    print(f"{label}: {matched:,}/{total:,} ({percentage:.6f}%)")
