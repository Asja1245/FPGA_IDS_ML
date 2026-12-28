# CICIoT2023 Reference Window Aggregation Test

Date: 2026-12-28

## Purpose

Compare a local replica of the supplementary CICIoT2023 PCAP feature
extractor's 10-packet window aggregation with output from the inspected
reference extractor on a controlled synthetic PCAP.

## Test fixture

- Synthetic PCAP: `results/pcap_reference_test/synthetic_tcp_udp_20.pcap`
- 20 crafted Ethernet/IPv4 packets
- 10 TCP packets followed by 10 UDP packets
- Reference output: `results/pcap_reference_test/official_reference_20.csv`
- Packet-row diagnostics:
  `results/pcap_reference_test/diagnostic_official_packet_rows.csv`
- Comparison harness:
  `scripts/pcap_reference_test/compare_official_aggregation.py`
- Replica and synthetic edge tests:
  `scripts/test_model30_reference_window_aggregator.py`

## Result

The harness reported:

`PASS: All shared numerical window features match.`

The reference extractor produced two 10-packet windows. The replica
produced the same two windows, with 39 shared columns and matching
numerical aggregation results for the tested TCP and UDP fixtures.

Synthetic edge tests passed for:
- Complete and partial windows
- Single-packet windows
- Zero timestamp span
- Protocol-mode tie
- Nonmonotonic timestamps
- Multiple windows with a final partial window

## Interpretation and limitations

This test provides evidence that the local aggregation replica matches
the inspected reference aggregation behavior for this synthetic fixture.

It does not establish:
- Exact equivalence to the extractor used to create the published
  CICIoT2023 merged CSV files
- Correct feature generation for every real packet type or protocol
- Equivalence of a future live packet feature generator
- FPGA hardware timing, resource usage, or throughput

A future live-path validation must compare packet-level and window-level
features from the same input stream against a trusted reference.
