import pandas as pd
from pathlib import Path
from sklearn.model_selection import train_test_split

SOURCE = Path("/tmp/number10_group_summary.csv")
OUTPUT = Path("/tmp")

RANDOM_STATE = 42
TEST_SIZE = 0.20

groups = pd.read_csv(SOURCE, dtype={"feature_hash": str})

train, test = train_test_split(
    groups,
    test_size=TEST_SIZE,
    random_state=RANDOM_STATE,
    stratify=groups["label"]
)

# Save feature-group hashes, not individual records.
train["feature_hash"].to_csv(
    OUTPUT / "number10_train_hashes.txt",
    index=False,
    header=False
)

test["feature_hash"].to_csv(
    OUTPUT / "number10_test_hashes.txt",
    index=False,
    header=False
)

def report(name, data):
    records = data["record_count"].sum()
    benign_groups = (data["label"] == "BENIGN").sum()
    attack_groups = (data["label"] == "ATTACK").sum()

    benign_records = data.loc[
        data["label"] == "BENIGN", "record_count"
    ].sum()

    attack_records = data.loc[
        data["label"] == "ATTACK", "record_count"
    ].sum()

    print(f"\n=== {name} ===")
    print(f"Feature groups: {len(data):,}")
    print(f"Records: {records:,}")
    print(f"BENIGN groups: {benign_groups:,}")
    print(f"ATTACK groups: {attack_groups:,}")
    print(f"BENIGN records: {benign_records:,}")
    print(f"ATTACK records: {attack_records:,}")
    print(f"BENIGN record percentage: {benign_records / records * 100:.4f}%")
    print(f"ATTACK record percentage: {attack_records / records * 100:.4f}%")

report("TRAINING SET", train)
report("TEST SET", test)

print("\n=== SPLIT VALIDATION ===")
print("Total groups:", f"{len(train) + len(test):,}")
print("Total records:", f"{train['record_count'].sum() + test['record_count'].sum():,}")
print("Training group percentage:", f"{len(train) / len(groups) * 100:.2f}%")
print("Testing group percentage:", f"{len(test) / len(groups) * 100:.2f}%")

assert len(train) + len(test) == len(groups)
assert train["record_count"].sum() + test["record_count"].sum() == 2_189_166
assert set(train["feature_hash"]).isdisjoint(set(test["feature_hash"]))
assert set(train["label"].unique()) == {"BENIGN", "ATTACK"}
assert set(test["label"].unique()) == {"BENIGN", "ATTACK"}

print("\nNo feature group appears in both sets.")
print("All validation checks passed.")
