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

print("=== GROUPS WITHOUT BENIGN ===")

found = 0

for h in sorted(targets):
    labels = counts[h]

    if len(labels) > 1 and "BENIGN" not in labels:
        found += 1
        print("\nHash:", h)
        print("Records:", sum(labels.values()))
        print("Labels:", dict(labels))

print("\nGroups without BENIGN:", found)
