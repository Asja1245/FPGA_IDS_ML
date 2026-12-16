import csv
from collections import Counter

SOURCE = "/tmp/number10_group_summary.csv"

size_counts = Counter()
class_size_counts = {
    "BENIGN": Counter(),
    "ATTACK": Counter()
}

total_records = 0
total_groups = 0
largest_group = 0

with open(SOURCE, newline="") as f:
    reader = csv.DictReader(f)

    for row in reader:
        label = row["label"]
        size = int(row["record_count"])

        size_counts[size] += 1
        class_size_counts[label][size] += 1

        total_records += size
        total_groups += 1
        largest_group = max(largest_group, size)

print("=== GROUP SIZE DISTRIBUTION ===")

for size in sorted(size_counts):
    print(f"Groups with {size} record(s): {size_counts[size]:,}")

print("\nLargest group:", largest_group)
print("Total groups:", f"{total_groups:,}")
print("Total records:", f"{total_records:,}")

print("\n=== GROUP SIZE BY CLASS ===")

for label in ["BENIGN", "ATTACK"]:
    print(f"\n{label}")
    for size in sorted(class_size_counts[label]):
        print(f"  Size {size}: {class_size_counts[label][size]:,} groups")
