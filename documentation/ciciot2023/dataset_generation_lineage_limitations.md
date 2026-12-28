# CICIoT2023 Dataset Generation and Lineage Audit

Audit date: 27 December 2026

## 1. Dataset integrity — VERIFIED

- Dataset: CICIoT2023
- Official archive: MERGED_CSV.zip
- Archive contains 63 merged CSV files, Merged01.csv through Merged63.csv.
- Local raw files were verified against the official archive.
- SHA-256 matched for all 63 files.
- Local dataset integrity is established.

## 2. Published extraction methodology — PAPER-DOCUMENTED

The CICIoT2023 paper describes:
- Scenario-based traffic capture using PCAP.
- Scenario-level attack labeling.
- PCAP splitting for parallel feature extraction.
- Packet feature extraction and aggregation into CSV rows.
- Different aggregation sizes for different traffic scenarios:
  - 10 packets for many scenarios.
  - 100 packets for DDoS, DoS, and Mirai scenarios.

This is paper-level methodology, not proof of exact local source execution.

## 3. Supplementary source code — LOCALLY INSPECTED

Files inspected:
- Feature_extraction.py
- Generating_dataset.py
- Communication_features.py
- Connectivity_features.py
- Dynamic_features.py
- Layered_features.py
- Supporting_functions.py

Observed behavior:
- User-supplied PCAPs are split into approximately 10 MB subfiles.
- Each subfile is processed separately.
- Feature_extraction.py uses n_rows = 10.
- Consecutive packet rows are aggregated in groups of 10.
- A final partial window can be processed.
- Subfile CSVs are merged into a PCAP-named CSV.
- The inspected source does not establish the complete published 10/100-packet scenario-specific process.
- The inspected source does not show attack-label assignment.

## 4. Unresolved provenance

- Exact original PCAP-to-MergedXX.csv mapping.
- Exact implementation used for scenario-specific 10/100-packet aggregation.
- Exact label assignment and merge procedure used to create the published merged CSVs.
- Whether the supplementary source exactly generated the published CSVs.
- Whether our live feature extractor can reproduce the published feature rows.

## 5. FPGA design implications

- Published dataset integrity does not prove live-stream equivalence.
- A 10-packet live window is a candidate architecture, not a verified reproduction.
- IAT behavior across PCAP/subfile boundaries may differ from continuous live traffic.
- Rate, sample standard deviation, sample variance, protocol mode, and partial-window behavior require explicit definitions.
- Any hardware evaluation must document the chosen live architecture and its differences from the published dataset generation process.

## 6. Current conclusion

The dataset is authentic and suitable for the completed offline ML experiments.
Exact extraction lineage and live feature equivalence remain open engineering limitations.
These limitations must be addressed or clearly disclosed before claiming a fully equivalent real-time IDS.
