from collections import Counter, defaultdict
from pathlib import Path

targets = {
    line.strip()
    for line in Path("binary_conflict_hashes.txt").open()
}

counts = defaultdict(Counter)

with open("ciciot_feature_hash_label_sorted.tsv") as f:
    for line in f:
        h, label = line.rstrip("\n").split("\t")
        if h in targets:
            counts[h][label] += 1

binary_groups = 0
binary_records = 0
benign_records = 0
attack_records = 0
attack_only_groups = 0
missing_groups = 0

for h in targets:
    labels = counts[h]

    if not labels:
        missing_groups += 1
    elif "BENIGN" in labels and any(label != "BENIGN" for label in labels):
        binary_groups += 1
        binary_records += sum(labels.values())
        benign_records += labels["BENIGN"]
        attack_records += sum(
            count for label, count in labels.items()
            if label != "BENIGN"
        )
    elif len(labels) > 1:
        attack_only_groups += 1

print("=== INDEPENDENT RECOUNT ===")
print("Target hashes:", len(targets))
print("Hashes found:", len(counts))
print("Binary-conflicting groups:", binary_groups)
print("Attack-only multiclass groups:", attack_only_groups)
print("Missing groups:", missing_groups)
print("Records in binary-conflicting groups:", binary_records)
print("BENIGN records:", benign_records)
print("ATTACK records:", attack_records)
