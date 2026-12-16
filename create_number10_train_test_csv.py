import gzip
from collections import Counter
import pandas as pd
from pathlib import Path

DATASET = Path("dataset/CICIoT2023/processed")
OUTPUT = Path("dataset/CICIoT2023/experiments/number10_binary")

TRAIN_HASH_FILE = Path("/tmp/number10_train_hashes.txt")
TEST_HASH_FILE = Path("/tmp/number10_test_hashes.txt")
CONFLICT_FILE = Path("/tmp/number10_conflict_hashes.txt")

CHUNK_SIZE = 200_000

EXPECTED_TRAIN = 1_751_011
EXPECTED_TEST = 438_155
EXPECTED_EXCLUDED = 25_155
EXPECTED_TOTAL = 2_214_321


def load_hashes(path):
    with path.open() as f:
        return {int(line.strip(), 16) for line in f if line.strip()}


train_hashes = load_hashes(TRAIN_HASH_FILE)
test_hashes = load_hashes(TEST_HASH_FILE)
conflict_hashes = load_hashes(CONFLICT_FILE)

print("Training groups:", f"{len(train_hashes):,}")
print("Testing groups:", f"{len(test_hashes):,}")
print("Conflict groups:", f"{len(conflict_hashes):,}")

assert train_hashes.isdisjoint(test_hashes)
assert len(conflict_hashes) == 855

OUTPUT.mkdir(parents=True, exist_ok=True)

train_tmp = OUTPUT / "train.tmp.csv.gz"
test_tmp = OUTPUT / "test.tmp.csv.gz"

counts = {"train": 0, "test": 0, "excluded": 0, "total": 0}
class_counts = {"train": Counter(), "test": Counter()}
found_conflicts = set()

try:
    with gzip.open(train_tmp, "wt", compresslevel=1) as train_out, \
         gzip.open(test_tmp, "wt", compresslevel=1) as test_out:

        train_header = True
        test_header = True

        files = sorted(DATASET.glob("Merged*.csv"))

        if len(files) != 63:
            raise RuntimeError(f"Expected 63 files, found {len(files)}")

        for file in files:
            print("Processing:", file.name)

            for chunk in pd.read_csv(file, chunksize=CHUNK_SIZE):
                subset = chunk.loc[chunk["Number"].eq(10)]

                if subset.empty:
                    continue

                features = subset.drop(columns=["Label"]).astype("float64")
                hashes = pd.util.hash_pandas_object(features, index=False)

                train_mask = hashes.isin(train_hashes)
                test_mask = hashes.isin(test_hashes)
                conflict_mask = hashes.isin(conflict_hashes)

                assigned = train_mask | test_mask | conflict_mask

                if not assigned.all():
                    unknown = hashes.loc[~assigned].head().tolist()
                    raise RuntimeError(f"Found unassigned feature hashes: {unknown}")

                if (
                    (train_mask & test_mask).any()
                    or (train_mask & conflict_mask).any()
                    or (test_mask & conflict_mask).any()
                ):
                    raise RuntimeError("Overlapping hash assignments")

                train_data = subset.loc[train_mask].copy()
                test_data = subset.loc[test_mask].copy()

                # Convert original attack labels into binary labels.
                for data in (train_data, test_data):
                    data["Label"] = data["Label"].map(
                        lambda x: "BENIGN" if x == "BENIGN" else "ATTACK"
                    )

                if not train_data.empty:
                    train_data.to_csv(
                        train_out, index=False, header=train_header
                    )
                    train_header = False
                    counts["train"] += len(train_data)
                    class_counts["train"].update(
                        train_data["Label"].value_counts().to_dict()
                    )

                if not test_data.empty:
                    test_data.to_csv(
                        test_out, index=False, header=test_header
                    )
                    test_header = False
                    counts["test"] += len(test_data)
                    class_counts["test"].update(
                        test_data["Label"].value_counts().to_dict()
                    )

                counts["excluded"] += int(conflict_mask.sum())
                counts["total"] += len(subset)

                found_conflicts.update(
                    int(h) for h in hashes[conflict_mask].unique()
                )

    print("\n=== GENERATION SUMMARY ===")
    print("Number=10 records:", f"{counts['total']:,}")
    print("Training records:", f"{counts['train']:,}")
    print("Testing records:", f"{counts['test']:,}")
    print("Excluded records:", f"{counts['excluded']:,}")
    print("Conflict groups found:", len(found_conflicts))

    for name in ("train", "test"):
        print(f"\n{name.upper()} class distribution:")
        for label, count in class_counts[name].items():
            print(f"  {label}: {count:,}")

    assert counts["total"] == EXPECTED_TOTAL
    assert counts["train"] == EXPECTED_TRAIN
    assert counts["test"] == EXPECTED_TEST
    assert counts["excluded"] == EXPECTED_EXCLUDED
    assert len(found_conflicts) == 855

    assert counts["train"] + counts["test"] + counts["excluded"] == counts["total"]

    assert class_counts["train"] == {
        "BENIGN": 838_377,
        "ATTACK": 912_634
    }
    assert class_counts["test"] == {
        "BENIGN": 209_693,
        "ATTACK": 228_462
    }

    train_tmp.replace(OUTPUT / "train.csv.gz")
    test_tmp.replace(OUTPUT / "test.csv.gz")

    print("\nAll validation checks passed.")
    print("Datasets saved in:", OUTPUT)

except Exception:
    train_tmp.unlink(missing_ok=True)
    test_tmp.unlink(missing_ok=True)
    raise
