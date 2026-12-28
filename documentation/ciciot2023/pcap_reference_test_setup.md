# PCAP Reference Aggregation Test

## Purpose

These tests compare a replica of CICIoT2023's inspected 10-packet
aggregation behavior against the locally available reference extractor
using synthetic Ethernet/IPv4 TCP and UDP traffic.

They test aggregation semantics on controlled fixtures. They do not prove
equivalence with the full published CICIoT2023 dataset or validate a live
FPGA packet feature extractor.

## Isolated environment

From the repository root:

    python3.14 -m venv .venv_pcap_reference
    source .venv_pcap_reference/bin/activate
    python -m pip install -r scripts/pcap_reference_test/requirements.txt

Keep this environment separate from the main ML environment.

## Run tests

From the repository root, with the environment activated:

    python scripts/pcap_reference_test/run_synthetic_reference.py
    python scripts/pcap_reference_test/compare_official_aggregation.py

The scripts resolve repository paths relative to their own locations,
so they can also be launched from another working directory.

## Outputs

Synthetic PCAP and reference CSV:
- results/pcap_reference_test/

Aggregation edge-case report and summary:
- results/ciciot_reference_window_aggregator/

## Interpretation

A PASS means the inspected aggregation replica matches the reference
on the tested synthetic inputs and edge cases. It does not establish
published-dataset extraction equivalence, complete packet parsing
equivalence, or FPGA/live-stream feature equivalence.

The reference extractor's provenance and redistribution terms remain
subject to separate verification.

## Supplementary extractor source requirement

The supplementary official PCAP-to-CSV extractor source is not included in
this repository checkpoint because its redistribution terms have not been
verified. The comparison harness expects the seven Python source files under
`documentation/ciciot2023/official_pcap2csv/`.

Obtain the source independently from the CICIoT2023 supplementary materials
and place it in that directory before running the official comparison.
Verify applicable source redistribution terms before sharing a copy.
The standalone synthetic reference-window aggregator tests do not require
this supplementary source.
