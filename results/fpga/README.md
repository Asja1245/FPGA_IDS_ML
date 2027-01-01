# FPGA IDS Implementation Results

## 1. Repeated End-to-End Verification

The integrated FPGA IDS was tested using three consecutive end-to-end runs on 1 January 2027.

Each run transmitted 100 IDS1 records, grouped into 10 inference windows.

| Run | PC-side elapsed time (s) | Result |
|---:|---:|---|
| 1 | 1.827209 | PASS (10/10) |
| 2 | 1.833841 | PASS (10/10) |
| 3 | 1.835942 | PASS (10/10) |

**Overall results**

- Successful runs: 3/3
- Total records transmitted: 300
- Total inference windows: 30
- Average PC-side elapsed time: 1.832331 s
- Average throughput: 54.58 records/s

All 30 windows completed successfully. The firmware included a per-client timestamp-state reset.

The elapsed time and throughput above represent the complete PC-side communication and test cycle. They are not measurements of standalone FPGA classifier inference latency.

The detailed recorded results are available in `repeated_test_results.txt`.

## 2. FPGA Resource Utilisation

The integrated design was implemented for the Zybo Z7-10 board, using the Zynq-7000 XC7Z010 device.

The following values are from the integrated design's placed utilisation report.

| Resource | Utilised | Device utilisation |
|---|---:|---:|
| LUT | 1,364 | 7.75% |
| Flip-flops | 1,825 | 5.18% |
| BRAM tiles | 22 | 36.67% |
| DSP | 0 | 0% |

These figures describe the integrated hardware design, not the software model file size or tree-node count.

## 3. Timing and Power

The integrated design's routed timing report gives:

| Timing metric | Result |
|---|---:|
| WNS | +0.045 ns |
| TNS | 0 ns |
| WHS | +0.019 ns |
| THS | 0 ns |

The positive setup and hold slack values indicate that the reported routed design meets its timing constraints.

The routed power report estimates total on-chip power at approximately 1.554 W. This is a tool-generated estimate, not a direct board power measurement. The report indicates medium confidence.

## 4. Firmware-Side Timing Measurements

The firmware recorded the following timing measurements over 30 inference windows:

| Operation | Minimum (µs) | Average (µs) | Maximum (µs) |
|---|---:|---:|---:|
| Record collection | 14,674 | 19,827.1 | 20,311 |
| Feature generation and packing | 60 | 61.9 | 64 |
| AXI communication and FPGA inference | 20 | 27.2 | 31 |
| First record to result | 145,072 | 149,791.1 | 151,057 |

**Measurement interpretation**

- Record collection measures the board-side interval from the first accepted record to the tenth accepted record. It includes diagnostic UART output and is not a pure Ethernet transfer measurement.
- Feature generation and packing covers the firmware feature-generation and input-packing functions.
- AXI communication and FPGA inference includes feature-register writes, classifier start, completion polling, and prediction and score reads. It is not a measurement of the classifier's internal logic alone.
- First record to result is an end-to-end board-side interval. It includes collection and other firmware processing and excludes the final prediction and score UART output.

These firmware-side measurements and the PC-side elapsed times describe different measurement boundaries and should not be directly equated.

## 5. Existing Implementation Reports

The detailed Vivado reports are maintained under `hardware/reports/`:

- `integrated_design_utilization_placed.rpt`
- `integrated_design_timing_summary_routed.rpt`
- `integrated_design_power_routed.rpt`
- `integrated_design_route_status.rpt`
- `integrated_design_utilization_synth.rpt`
- `integrated_classifier_utilization_synth.rpt`
- `standalone_classifier_utilization_synth.rpt`

The placed and routed reports provide the principal evidence for the integrated implementation. The synthesis and standalone-classifier reports provide supporting implementation information.

## 6. Scope and Limitations

The results demonstrate successful repeated operation of the integrated PC-to-FPGA IDS path under the tested conditions.

They do not, by themselves, establish performance under arbitrary network traffic, sustained production load, or all possible attack patterns. The reported resource utilisation, timing and power are specific to the implemented design and tool reports.

The repeated test evidence is recorded in `repeated_test_results.txt`.
