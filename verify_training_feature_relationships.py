import pandas as pd
import numpy as np

PATH = "dataset/CICIoT2023/experiments/number10_binary/train_model.csv.gz"

print("Loading model-training dataset...")
df = pd.read_csv(PATH)

checks = {
    "AVG = Tot size":
        np.equal(df["AVG"], df["Tot size"]),

    "Tot sum = AVG * 10":
        np.isclose(df["Tot sum"], df["AVG"] * 10,
                   rtol=1e-9, atol=1e-9),

    "IPv = LLC":
        np.equal(df["IPv"], df["LLC"]),

    "ARP = -IPv":
        np.equal(df["ARP"], -df["IPv"]),

    "ARP = -LLC":
        np.equal(df["ARP"], -df["LLC"]),

    "ack_count = ack_flag_number * 10":
        np.isclose(df["ack_count"], df["ack_flag_number"] * 10,
                   rtol=1e-9, atol=1e-9),

    "syn_count = syn_flag_number * 10":
        np.isclose(df["syn_count"], df["syn_flag_number"] * 10,
                   rtol=1e-9, atol=1e-9),

    "fin_count = fin_flag_number * 10":
        np.isclose(df["fin_count"], df["fin_flag_number"] * 10,
                   rtol=1e-9, atol=1e-9),

    "rst_count = rst_flag_number * 10":
        np.isclose(df["rst_count"], df["rst_flag_number"] * 10,
                   rtol=1e-9, atol=1e-9),
}

print(f"\nRecords checked: {len(df):,}")
print("\n=== EXACT RELATIONSHIP VERIFICATION ===")

for name, matches in checks.items():
    mismatches = int((~matches).sum())

    print(
        f"{name}: "
        f"{'PASS' if mismatches == 0 else 'FAIL'} "
        f"| mismatches = {mismatches:,}"
    )

print("\nVerification completed.")
