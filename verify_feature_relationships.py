import pandas as pd
import numpy as np
from pathlib import Path

DATASET = Path("dataset/CICIoT2023/processed")
CHUNK_SIZE = 200_000

duplicate_pairs = [
    ("AVG", "Tot size"),
    ("IPv", "LLC"),
]

flag_pairs = [
    ("fin_flag_number", "fin_count"),
    ("syn_flag_number", "syn_count"),
    ("rst_flag_number", "rst_count"),
    ("ack_flag_number", "ack_count"),
]

total_rows = 0
infinite_rate = 0

duplicate_mismatches = {pair: 0 for pair in duplicate_pairs}
flag_mismatches = {pair: 0 for pair in flag_pairs}
max_flag_errors = {pair: 0.0 for pair in flag_pairs}

for file in sorted(DATASET.glob("Merged*.csv")):
    print("Processing:", file.name)

    required = (
        ["Rate", "Number"]
        + [col for pair in duplicate_pairs for col in pair]
        + [col for pair in flag_pairs for col in pair]
    )

    for chunk in pd.read_csv(
        file,
        usecols=required,
        chunksize=CHUNK_SIZE
    ):
        total_rows += len(chunk)

        infinite_rate += np.isinf(chunk["Rate"]).sum()

        for a, b in duplicate_pairs:
            equal = chunk[a].to_numpy() == chunk[b].to_numpy()
            duplicate_mismatches[(a, b)] += (~equal).sum()

        for flag, count in flag_pairs:
            calculated = chunk[flag].to_numpy() * chunk["Number"].to_numpy()
            actual = chunk[count].to_numpy()

            errors = np.abs(calculated - actual)

            matches = np.isclose(
                calculated,
                actual,
                rtol=1e-5,
                atol=1e-5
            )

            flag_mismatches[(flag, count)] += (~matches).sum()

            if len(errors):
                max_flag_errors[(flag, count)] = max(
                    max_flag_errors[(flag, count)],
                    errors.max()
                )

print("\n=== FULL DATASET RESULTS ===")
print("Total records:", total_rows)
print("Infinite Rate values:", infinite_rate)

print("\n=== EXACT DUPLICATE COLUMN CHECK ===")
for pair, mismatches in duplicate_mismatches.items():
    print(
        f"{pair[0]} vs {pair[1]}: "
        f"mismatching records = {mismatches}"
    )

print("\n=== FLAG PROPORTION RELATIONSHIP CHECK ===")
for pair, mismatches in flag_mismatches.items():
    print(
        f"{pair[0]} * Number vs {pair[1]}: "
        f"mismatching records = {mismatches}, "
        f"maximum absolute error = {max_flag_errors[pair]:.10f}"
    )
