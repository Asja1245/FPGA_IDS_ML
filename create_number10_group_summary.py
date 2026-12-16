from pathlib import Path
import csv

SOURCE = Path("/tmp/number10_retained_hashes_sorted.tsv")
OUTPUT = Path("/tmp/number10_group_summary.csv")

total_records = 0
total_groups = 0
class_records = {"BENIGN": 0, "ATTACK": 0}
class_groups = {"BENIGN": 0, "ATTACK": 0}

current_hash = None
current_label = None
current_count = 0


def write_group(writer):
    global total_groups

    if current_hash is None:
        return

    writer.writerow([current_hash, current_label, current_count])
    total_groups += 1
    class_groups[current_label] += 1
    class_records[current_label] += current_count


with SOURCE.open() as source, OUTPUT.open("w", newline="") as output:
    writer = csv.writer(output)
    writer.writerow(["feature_hash", "label", "record_count"])

    for line in source:
        feature_hash, label = line.rstrip("\n").split("\t")

        if feature_hash != current_hash:
            write_group(writer)

            current_hash = feature_hash
            current_label = label
            current_count = 0

        elif label != current_label:
            raise ValueError(
                f"Conflicting labels for hash {feature_hash}"
            )

        current_count += 1
        total_records += 1

    write_group(writer)

print("=== GROUP SUMMARY ===")
print("Total records:", f"{total_records:,}")
print("Unique feature groups:", f"{total_groups:,}")
print("BENIGN groups:", f"{class_groups['BENIGN']:,}")
print("ATTACK groups:", f"{class_groups['ATTACK']:,}")
print("BENIGN records:", f"{class_records['BENIGN']:,}")
print("ATTACK records:", f"{class_records['ATTACK']:,}")
print("Output:", OUTPUT)

assert total_records == 2_189_166
assert total_groups == 2_170_550
assert class_records["BENIGN"] == 1_048_070
assert class_records["ATTACK"] == 1_141_096

print("\nAll validation checks passed.")
