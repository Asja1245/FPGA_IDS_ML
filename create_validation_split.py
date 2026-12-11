from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

SOURCE = Path("dataset/CICIoT2023/experiments/number10_binary")
TRAIN_FILE = SOURCE / "train.csv.gz"

TRAIN_OUTPUT = SOURCE / "train_model.csv.gz"
VAL_OUTPUT = SOURCE / "validation.csv.gz"

TRAIN_TMP = SOURCE / "train_model.tmp.csv.gz"
VAL_TMP = SOURCE / "validation.tmp.csv.gz"

CHUNK_SIZE = 200_000
EXPECTED_ROWS = 1_751_011


def calculate_groups(chunk):
    features = chunk.drop(columns=["Label"]).astype("float64")
    return pd.util.hash_pandas_object(
        features, index=False
    ).to_numpy(dtype=np.uint64)


# Pass 1: collect labels and group IDs.
print("Pass 1: identifying feature groups...")

hash_parts = []
label_parts = []

for chunk in pd.read_csv(TRAIN_FILE, chunksize=CHUNK_SIZE):
    hash_parts.append(calculate_groups(chunk))
    label_parts.append(chunk["Label"].to_numpy())

groups = np.concatenate(hash_parts)
labels = np.concatenate(label_parts)

assert len(groups) == EXPECTED_ROWS
assert set(np.unique(labels)) == {"BENIGN", "ATTACK"}

# Each identical feature group must have only one label.
group_check = pd.DataFrame({
    "group": groups,
    "label": labels
}).groupby("group")["label"].nunique()

if group_check.max() != 1:
    raise RuntimeError("A feature group contains conflicting labels.")

print("Records:", f"{len(labels):,}")
print("Unique feature groups:", f"{len(group_check):,}")

# Split whole groups, maintaining class proportions as closely as possible.
print("\nCreating group-aware 80/20 split...")

splitter = StratifiedGroupKFold(
    n_splits=5, shuffle=True,
    random_state=42
)

train_indices, val_indices = next(
    splitter.split(
        np.zeros(len(labels)),
        labels,
        groups=groups
    )
)

train_groups = np.unique(groups[train_indices])
val_groups = np.unique(groups[val_indices])

if np.intersect1d(train_groups, val_groups).size:
    raise RuntimeError("Feature groups overlap between subsets.")

print("Training groups:", f"{len(train_groups):,}")
print("Validation groups:", f"{len(val_groups):,}")

# Pass 2: write the records without loading the full feature dataset.
print("\nPass 2: writing CSV files...")

counts = Counter()
class_counts = {
    "train": Counter(),
    "validation": Counter()
}

try:
    with gzip.open(TRAIN_TMP, "wt", compresslevel=1) as train_out, \
         gzip.open(VAL_TMP, "wt", compresslevel=1) as val_out:

        train_header = True
        val_header = True

        for chunk in pd.read_csv(TRAIN_FILE, chunksize=CHUNK_SIZE):
            chunk_groups = calculate_groups(chunk)

            train_mask = np.isin(chunk_groups, train_groups)
            val_mask = np.isin(chunk_groups, val_groups)

            if np.any(train_mask & val_mask):
                raise RuntimeError("A record was assigned to both subsets.")

            if not np.all(train_mask | val_mask):
                raise RuntimeError("Some records were not assigned.")

            train_data = chunk.loc[train_mask]
            val_data = chunk.loc[val_mask]

            if not train_data.empty:
                train_data.to_csv(
                    train_out, index=False, header=train_header
                )
                train_header = False
                counts["train"] += len(train_data)
                class_counts["train"].update(
                    train_data["Label"].value_counts().to_dict()
                )

            if not val_data.empty:
                val_data.to_csv(
                    val_out, index=False, header=val_header
                )
                val_header = False
                counts["validation"] += len(val_data)
                class_counts["validation"].update(
                    val_data["Label"].value_counts().to_dict()
                )

    assert counts["train"] + counts["validation"] == EXPECTED_ROWS

    for name in ("train", "validation"):
        assert class_counts[name]["BENIGN"] > 0
        assert class_counts[name]["ATTACK"] > 0

    TRAIN_TMP.replace(TRAIN_OUTPUT)
    VAL_TMP.replace(VAL_OUTPUT)

    print("\n=== SPLIT SUMMARY ===")
    for name in ("train", "validation"):
        print(f"\n{name.upper()}:")
        print("Records:", f"{counts[name]:,}")
        for label, count in class_counts[name].items():
            print(f"  {label}: {count:,}")

    print("\nGroup overlap: 0")
    print("All validation checks passed.")
    print("Saved:", TRAIN_OUTPUT)
    print("Saved:", VAL_OUTPUT)

except Exception:
    TRAIN_TMP.unlink(missing_ok=True)
    VAL_TMP.unlink(missing_ok=True)
    raise
