from pathlib import Path
import tempfile
import shutil
import sys
import pandas as pd
import numpy as np
import runpy

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "documentation/ciciot2023/official_pcap2csv"
OUT = ROOT / "results/pcap_reference_test"

pcap = OUT / "synthetic_tcp_udp_20.pcap"
official_csv = OUT / "official_reference_20.csv"

if not pcap.exists() or not official_csv.exists():
    raise FileNotFoundError("Run the synthetic PCAP test first.")

# Load the existing aggregation function and its test definitions.
aggregator_ns = runpy.run_path(
    str(ROOT / "scripts/test_model30_reference_window_aggregator.py")
)
source_aggregate = aggregator_ns["source_aggregate"]

# Make an isolated temporary copy of the official extractor and helpers.
with tempfile.TemporaryDirectory(prefix="official_reference_copy_") as tmp:
    tmp = Path(tmp)

    for pyfile in SOURCE.glob("*.py"):
        shutil.copy2(pyfile, tmp / pyfile.name)

    copied_source = tmp / "Feature_extraction.py"
    source_text = copied_source.read_text()

    target = "        processed_df = pd.DataFrame(base_row)"
    diagnostic = (
        target
        + "\n"
        + "        processed_df.to_csv(csv_file_name + "
          "\"_packet_rows.csv\", index=False)"
    )

    if source_text.count(target) != 1:
        raise RuntimeError("Could not locate unique packet-row export point.")

    copied_source.write_text(source_text.replace(target, diagnostic))

    sys.path.insert(0, str(tmp))
    try:
        from Feature_extraction import Feature_extraction
        extractor = Feature_extraction()
        extractor.pcap_evaluation(
            str(pcap),
            str(OUT / "diagnostic_official")
        )
    finally:
        sys.path.remove(str(tmp))
        sys.modules.pop("Feature_extraction", None)

raw_csv = OUT / "diagnostic_official_packet_rows.csv"
official_diag_csv = OUT / "diagnostic_official.csv"

packet_df = pd.read_csv(raw_csv)
reference_df = pd.read_csv(official_diag_csv)
aggregated_df = source_aggregate(packet_df)

# Align columns and compare numerical outputs.
common = [
    c for c in reference_df.columns
    if c in aggregated_df.columns
]

reference_df = reference_df[common]
aggregated_df = aggregated_df[common]

print("\nPacket-level rows exported:", len(packet_df))
print("Official window rows:", len(reference_df))
print("Aggregator window rows:", len(aggregated_df))
print("Shared columns:", len(common))

if reference_df.shape != aggregated_df.shape:
    print("\nFAIL: Output shapes differ.")
    print("Official:", reference_df.shape)
    print("Aggregator:", aggregated_df.shape)
    raise SystemExit(1)

diff = (reference_df - aggregated_df).abs()
numeric_cols = diff.select_dtypes(include=[np.number]).columns

mismatches = []

for col in numeric_cols:
    max_diff = diff[col].max()
    if not np.isfinite(max_diff):
        # Treat matching NaNs/Infs as equal through element comparison.
        equal = np.allclose(
            reference_df[col].to_numpy(),
            aggregated_df[col].to_numpy(),
            rtol=1e-10,
            atol=1e-10,
            equal_nan=True
        )
        if not equal:
            mismatches.append((col, max_diff))
    elif max_diff > 1e-10:
        mismatches.append((col, max_diff))

print("\n=== COMPARISON ===")
if mismatches:
    print("MISMATCHES:")
    for col, max_diff in mismatches:
        print(f"{col}: max absolute difference = {max_diff}")
else:
    print("PASS: All shared numerical window features match.")

print("\nOfficial output:")
print(reference_df.to_string(index=False))

print("\nAggregator output:")
print(aggregated_df.to_string(index=False))

print("\nDiagnostic packet rows:", raw_csv)
print("Diagnostic official CSV:", official_diag_csv)
