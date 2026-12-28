import numpy as np
import pandas as pd
from pathlib import Path

OUT = Path("results/ciciot_reference_window_aggregator")
OUT.mkdir(parents=True, exist_ok=True)

N_ROWS = 10

def source_aggregate(packet_df):
    """
    Reproduce the inspected supplementary source's window aggregation
    behavior for the fields represented in this synthetic fixture.

    This is NOT the full packet extractor and does not prove published
    CICIoT2023 generator equivalence.
    """
    results = []

    for start in range(0, len(packet_df), N_ROWS):
        window = packet_df.iloc[start:start + N_ROWS].copy()

        if window.empty:
            continue

        mode_df = pd.DataFrame(window["Protocol Type"].mode())

        reduced = pd.DataFrame(window.mean(numeric_only=True)).T

        for col in ["ack_count", "syn_count", "fin_count", "rst_count"]:
            if col in window.columns:
                reduced[col] = window[col].sum()

        reduced["Protocol Type"] = mode_df
        reduced["Number"] = window["Number"].sum()
        if "Tot sum" in window.columns:
            reduced["Tot sum"] = window["Tot size"].sum()
        reduced["Tot size"] = window["Tot size"].mean()
        reduced["Min"] = window["Tot size"].min()
        reduced["Max"] = window["Tot size"].max()
        reduced["AVG"] = window["Tot size"].mean()
        reduced["Std"] = window["Tot size"].std()
        reduced["Variance"] = window["Tot size"].var()

        duration = window["ts"].max() - window["ts"].min()
        reduced["Rate"] = reduced["Number"] / duration

        results.append(reduced)

    if not results:
        return pd.DataFrame()

    return pd.concat(results).reset_index(drop=True).drop(columns="ts")


def fixture(count, timestamps=None, protocols=None, sizes=None):
    if timestamps is None:
        timestamps = [float(i + 1) for i in range(count)]
    if protocols is None:
        protocols = [6] * count
    if sizes is None:
        sizes = [60 + i * 10 for i in range(count)]

    return pd.DataFrame({
        "Protocol Type": protocols,
        "Number": [1] * count,
        "Tot size": sizes,
        "ts": timestamps,
        "Time_To_Live": [64] * count,
        "HTTP": [0] * count,
    })


tests = [
    ("complete_10_packet_window", fixture(10)),
    ("partial_4_packet_window", fixture(4)),
    ("single_packet_window", fixture(1)),
    ("zero_timestamp_span", fixture(
        4, timestamps=[5.0, 5.0, 5.0, 5.0]
    )),
    ("protocol_mode_tie", fixture(
        4, protocols=[6, 6, 17, 17]
    )),
    ("nonmonotonic_timestamps", fixture(
        4, timestamps=[1.0, 4.0, 2.0, 3.0]
    )),
    ("two_windows_10_plus_3", fixture(13)),
]

summary = []

for name, data in tests:
    print(f"\n=== {name} ===")
    print("Input packet rows:", len(data))

    try:
        output = source_aggregate(data)
        print(output.to_string(index=False))

        row = output.iloc[0] if len(output) else pd.Series(dtype=float)

        summary.append({
            "test": name,
            "input_rows": len(data),
            "output_windows": len(output),
            "protocol_type": row.get("Protocol Type", np.nan),
            "rate": row.get("Rate", np.nan),
            "std": row.get("Std", np.nan),
            "variance": row.get("Variance", np.nan),
            "rate_is_infinite": bool(
                np.isinf(row.get("Rate", np.nan))
            ),
            "std_is_nan": bool(
                pd.isna(row.get("Std", np.nan))
            ),
            "variance_is_nan": bool(
                pd.isna(row.get("Variance", np.nan))
            ),
            "status": "PASS",
        })

    except Exception as exc:
        print("ERROR:", type(exc).__name__, str(exc))
        summary.append({
            "test": name,
            "input_rows": len(data),
            "output_windows": 0,
            "status": f"ERROR: {type(exc).__name__}: {exc}",
        })

report = pd.DataFrame(summary)
report.to_csv(OUT / "synthetic_edge_case_summary.csv", index=False)

with open(OUT / "synthetic_edge_case_report.md", "w") as f:
    f.write("# Model30 Reference Window Aggregator: Synthetic Edge Tests\n\n")
    f.write("Synthetic test only; not a live packet extractor or dataset equivalence proof.\n\n")
    f.write(report.to_markdown(index=False))
    f.write("\n\n## Interpretation notes\n")
    f.write("- Partial windows are included because the inspected source slices the final remainder.\n")
    f.write("- Sample Std/Variance use Pandas ddof=1.\n")
    f.write("- Zero timestamp span can produce infinite Rate.\n")
    f.write("- Protocol mode ties follow the tested installed Pandas assignment behavior.\n")
    f.write("- Nonmonotonic timestamps are not rejected by max(timestamp)-min(timestamp).\n")

print("\n=== SUMMARY ===")
print(report.to_string(index=False))
print("\nSaved:")
print(OUT / "synthetic_edge_case_summary.csv")
print(OUT / "synthetic_edge_case_report.md")
