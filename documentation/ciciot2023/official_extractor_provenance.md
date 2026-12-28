# CICIoT2023 Supplementary PCAP Feature Extractor Provenance

## Source

The local supplementary PCAP-to-CSV extractor source was obtained for
inspection and synthetic reference testing.

Official CICIoT2023 dataset page:
https://www.unb.ca/cic/datasets/iotdataset-2023.html

Official CIC source-code description:
https://www.unb.ca/cic/iot_datasets/iot_datasets_files.html

The official documentation describes seven Python source files implementing
feature extraction from PCAP files.

## Scope and limitations

The local source was inspected to understand packet-level feature generation
and 10-packet window aggregation.

This inspection does not establish that the local supplementary source is
identical to the exact code used to generate the published CICIoT2023 CSVs.

A successful synthetic comparison validates the tested aggregation behavior
only for the synthetic packets and features examined. It does not establish
full equivalence with the published dataset or with a future FPGA live
packet-processing pipeline.

## Redistribution

No license or redistribution permission for the specific supplementary
extractor source files has yet been verified. Confirm the applicable terms
before redistributing copied source code in this repository.

## Dataset citation

Neto, E. C. P., Dadkhah, S., Ferreira, R., Zohourian, A., Lu, R., and
Ghorbani, A. A. (2023). CICIoT2023: A Real-Time Dataset and Benchmark for
Large-Scale Attacks in IoT Environment. Sensors, 23(13), 5941.
https://doi.org/10.3390/s23135941
