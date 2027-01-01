# FPGA IDS Implementation and Integration Report

**Project:** Hardware–Software Co-Design of a Real-Time Intrusion Detection System for Internet of Things Devices
**Target board:** Digilent Zybo Z7-10 (Zynq-7000, XC7Z010CLG400-1)
**Implementation tool:** AMD Vivado 2026.2
**Status:** Integrated hardware/software implementation and repeated end-to-end parity testing completed
**Date:** 1 January 2027

---

## 1. Purpose and scope

This report documents the implemented FPGA-based intrusion detection system, including its hardware/software partitioning, packet-record interface, embedded firmware, feature-generation procedure, fixed-point representation, AXI4-Lite interface, LightGBM classifier RTL, Vivado integration, implementation results and end-to-end verification.

The implemented system is a hardware/software co-design. The Zynq Processing System (PS), running on the ARM Cortex-A9, receives packet metadata records over Ethernet, aggregates records into windows, generates the model features and transfers the quantised feature vector to the Programmable Logic (PL). The PL contains the decision-tree classifier. The PS reads the classifier result and reports it through UART.

The implementation therefore demonstrates hardware acceleration of the classification stage. It should not be described as a complete raw-packet parser implemented in FPGA fabric: packet metadata is supplied by the PC, and packet reception and feature generation are performed by the embedded processor.

The report distinguishes:
- software and firmware operations from PL hardware operations;
- model-memory dimensions from measured FPGA resource utilisation;
- PC-side end-to-end test duration from FPGA inference latency;
- parity against a software reference from independent classification-accuracy evaluation.

## 2. System overview

### 2.1 Hardware platform

The design targets the Digilent Zybo Z7-10 development board, based on the Xilinx Zynq-7000 XC7Z010CLG400-1 device. The Zynq device combines:
- a Processing System containing an ARM Cortex-A9 processor and hard peripherals; and
- Programmable Logic used to implement the custom classifier and its AXI interface.

The integrated Vivado project selects the Zybo Z7-10 board part and the XC7Z010CLG400-1 device.

### 2.2 Functional architecture

The implemented processing sequence is:

1. The PC prepares IDS1 packet-metadata records.
2. The PC transmits the records to the Zybo board over TCP.
3. The Zynq PS receives the TCP byte stream using the lwIP stack.
4. Firmware reconstructs fixed-size IDS1 records from the received byte stream.
5. Ten records are aggregated into one classification window.
6. Firmware calculates the 30 model input features.
7. Features are quantised and packed into a 597-bit vector.
8. The PS writes the vector to the classifier's AXI4-Lite registers.
9. The PS starts classification and polls the status register.
10. The PL traverses the LightGBM decision trees and accumulates the leaf values.
11. The PS reads the prediction and score.
12. The result is reported through UART and the window counters are reset for the next window.

### 2.3 Hardware/software partition

| Function | Implementation |
|---|---|
| PC-side record preparation and transmission | PC software |
| Ethernet physical interface and TCP stack | Zynq PS and board Ethernet interface |
| TCP byte-stream reassembly into IDS1 records | ARM firmware |
| Ten-record window aggregation | ARM firmware |
| 30-feature generation | ARM firmware |
| Fixed-point quantisation and bit packing | ARM firmware |
| AXI4-Lite register interface | Custom PL IP |
| LightGBM tree traversal | PL |
| Leaf-score accumulation and prediction | PL |
| UART result reporting | Zynq PS |

The repository also contains earlier packet aggregation RTL modules and simulation testbenches. These are retained as design and verification material, but the integrated Vivado project marks the packet aggregation source files as disabled. They are not part of the active integrated classifier datapath documented here.

## 3. PC-to-board record interface

### 3.1 Network configuration

The test setup uses the following endpoint configuration:

| Parameter | Value |
|---|---|
| Board IP address | `192.168.1.10` |
| PC IP address used by the test setup | `192.168.1.20` |
| TCP port | `7` |
| UART port on the PC | `COM8` |
| UART baud rate | `115200` |
| Records per inference window | `10` |
| Windows in the repeated test | `10` |
| Records per repeated test run | `100` |

The embedded application creates a TCP server PCB, binds it to `IP_ADDR_ANY` on port 7, listens for incoming connections and installs the receive callback.

### 3.2 IDS1 record format

Each IDS1 record is 32 bytes. The firmware treats TCP as a byte stream and does not assume that a received TCP segment begins or ends on a record boundary. Bytes are copied into a record buffer until a complete 32-byte record has been assembled.

| Byte offset | Length | Field | Encoding |
|---:|---:|---|---|
| 0 | 4 | Magic | ASCII `IDS1` |
| 4 | 1 | Version | `1` |
| 5 | 1 | Record size | `32` |
| 6 | 8 | Timestamp | Unsigned 64-bit, big-endian |
| 14 | 2 | Packet length | Unsigned 16-bit, big-endian |
| 16 | 2 | Header length | Unsigned 16-bit, big-endian |
| 18 | 1 | TTL | 8-bit |
| 19 | 1 | IP protocol | 8-bit |
| 20 | 2 | Source port | Unsigned 16-bit, big-endian |
| 22 | 2 | Destination port | Unsigned 16-bit, big-endian |
| 24 | 2 | TCP flags | Unsigned 16-bit, big-endian |
| 26–31 | 6 | Reserved / not consumed by the shown firmware | — |

The firmware checks the record magic, version, record size and relevant length fields before accepting a record. It also checks timestamp progression and derives the inter-arrival time from consecutive timestamps.

This interface carries packet metadata, not the complete Ethernet frame or packet payload. The classifier therefore operates on features derived from the metadata supplied through the IDS1 record stream.

### 3.3 TCP receive handling

The receive callback:
- acknowledges received bytes using `tcp_recved`;
- iterates over the bytes in each received pbuf;
- appends bytes to the current 32-byte record buffer;
- processes a record whenever the buffer reaches 32 bytes;
- frees the received pbuf after processing.

This permits a record to span multiple TCP segments and permits a segment to contain multiple records.

When the peer closes the connection, the callback closes or aborts the connection as appropriate. The application uses the lwIP TCP server model.

## 4. Window aggregation and feature generation

### 4.1 Window size

The embedded firmware processes exactly ten IDS1 records per inference window. It stores the packet-level values needed for the window calculation, including timestamps, inter-arrival times, packet sizes, header lengths, ports, TTL values, protocol values and TCP flags.

After ten records have been collected, the firmware calculates the 30 model features and invokes the FPGA classifier.

### 4.2 Service and protocol indicators

The firmware increments service counters according to the source or destination port values:

| Service indicator | Implemented condition |
|---|---|
| HTTP | Either port is 80 |
| HTTPS | Either port is 443 |
| DNS | UDP and either port is 53 |
| Telnet | Either port is 23 |
| SMTP | Either port is 25 |
| SSH | Either port is 22 |
| IRC | Either port is 21 |
| DHCP | UDP port pair 67 and 68 in either direction |

The IRC condition is documented as implemented, rather than silently replacing it with a different conventional port assignment.

Protocol counters are maintained for:
- TCP (protocol number 6);
- UDP (17);
- ICMP (1); and
- IGMP (2).

The protocol-mode feature is the most frequent protocol value in the window. When counts are tied, the implementation selects the smallest protocol number.

TCP flag indicators are derived from the TCP flag bit masks for FIN, SYN, RST, PSH, ACK, ECE and CWR.

The IPv feature is currently assigned a constant value of 1.0 in the firmware. It is not an independently detected IPv4/IPv6 feature in this implementation.

### 4.3 Model feature vector

The classifier receives 30 features in the following order. The feature indices below correspond to the firmware's model input order.

| Index | Feature | Window calculation / source |
|---:|---|---|
| F00 | Average header length | Sum of ten header lengths divided by 10 |
| F01 | Protocol type | Mode of the ten protocol values |
| F02 | Average TTL | Sum of ten TTL values divided by 10 |
| F03 | Rate | \(10{,}000{,}000 / (t_{last}-t_{first})\), with timestamps in microseconds; zero if the span is zero |
| F04 | FIN flag number | FIN indicator count divided by 10 |
| F05 | SYN flag number | SYN indicator count divided by 10 |
| F06 | RST flag number | RST indicator count divided by 10 |
| F07 | PSH flag number | PSH indicator count divided by 10 |
| F08 | ACK flag number | ACK indicator count divided by 10 |
| F09 | ECE flag number | ECE indicator count divided by 10 |
| F10 | CWR flag number | CWR indicator count divided by 10 |
| F11 | HTTP | HTTP count divided by 10 |
| F12 | HTTPS | HTTPS count divided by 10 |
| F13 | DNS | DNS count divided by 10 |
| F14 | Telnet | Telnet count divided by 10 |
| F15 | SMTP | SMTP count divided by 10 |
| F16 | SSH | SSH count divided by 10 |
| F17 | IRC | IRC count divided by 10 |
| F18 | TCP | TCP count divided by 10 |
| F19 | UDP | UDP count divided by 10 |
| F20 | DHCP | DHCP count divided by 10 |
| F21 | ICMP | ICMP count divided by 10 |
| F22 | IGMP | IGMP count divided by 10 |
| F23 | IPv | Constant 1.0 |
| F24 | Minimum packet size | Minimum of ten packet sizes |
| F25 | Maximum packet size | Maximum of ten packet sizes |
| F26 | Average packet size | Mean of ten packet sizes |
| F27 | Packet-size standard deviation | Sample standard deviation, \(ddof=1\) |
| F28 | Mean IAT | Mean of the ten stored IAT values |
| F29 | Packet-size variance | Sample variance, \(ddof=1\) |

The packet-size sample variance is calculated as:

\[
s^2 = \frac{\sum_{i=1}^{10}x_i^2 -
\frac{(\sum_{i=1}^{10}x_i)^2}{10}}{9}
\]

The standard deviation is obtained from the variance using the firmware's square-root routine. The firmware uses double-precision arithmetic for feature generation before fixed-point conversion.

The firmware also prints integer diagnostic statistics. These diagnostic values should not be confused with the floating-point feature vector that is quantised and sent to the FPGA.

## 5. Fixed-point conversion and feature packing

### 5.1 Quantisation

The feature vector is converted to signed fixed-point integers before being transferred to the classifier.

The conversion uses round-to-nearest, ties-to-even, corresponding to the behaviour intended to match NumPy's `np.rint()` for the tested values. The quantised integer is formed by multiplying the feature by \(2^F\), where \(F\) is the feature's fractional-bit count.

The quantised signed value is encoded in two's-complement form and masked to the width assigned to that feature.

Most features use eight fractional bits. F27 and F28 use twenty fractional bits to retain greater precision for standard deviation and inter-arrival time.

### 5.2 Feature widths

| Feature indices | Width per feature | Fractional bits |
|---|---:|---:|
| F00–F02 | 16 bits | 8 |
| F03 | 32 bits | 8 |
| F04–F23 | 16 bits | 8 |
| F24 | 24 bits | 8 |
| F25–F26 | 32 bits | 8 |
| F27–F28 | 36 bits | 20 |
| F29 | 37 bits | 8 |
| **Total** | **597 bits** | — |

### 5.3 Bit positions

The 597-bit vector is packed least-significant feature first. Within each feature, the encoded bits occupy the next available positions in the aggregate vector.

| Feature | Bit range | Width | Fractional bits |
|---|---:|---:|---:|
| F00 | [15:0] | 16 | 8 |
| F01 | [31:16] | 16 | 8 |
| F02 | [47:32] | 16 | 8 |
| F03 | [79:48] | 32 | 8 |
| F04 | [95:80] | 16 | 8 |
| F05 | [111:96] | 16 | 8 |
| F06 | [127:112] | 16 | 8 |
| F07 | [143:128] | 16 | 8 |
| F08 | [159:144] | 16 | 8 |
| F09 | [175:160] | 16 | 8 |
| F10 | [191:176] | 16 | 8 |
| F11 | [207:192] | 16 | 8 |
| F12 | [223:208] | 16 | 8 |
| F13 | [239:224] | 16 | 8 |
| F14 | [255:240] | 16 | 8 |
| F15 | [271:256] | 16 | 8 |
| F16 | [287:272] | 16 | 8 |
| F17 | [303:288] | 16 | 8 |
| F18 | [319:304] | 16 | 8 |
| F19 | [335:320] | 16 | 8 |
| F20 | [351:336] | 16 | 8 |
| F21 | [367:352] | 16 | 8 |
| F22 | [383:368] | 16 | 8 |
| F23 | [399:384] | 16 | 8 |
| F24 | [423:400] | 24 | 8 |
| F25 | [455:424] | 32 | 8 |
| F26 | [487:456] | 32 | 8 |
| F27 | [523:488] | 36 | 20 |
| F28 | [559:524] | 36 | 20 |
| F29 | [596:560] | 37 | 8 |

### 5.4 AXI word packing

The 597 meaningful bits are packed into 19 32-bit words, giving 608 physical transfer bits. The upper 11 bits are unused and are zero because the firmware clears the destination words before packing.

The PS writes the words in increasing word order. Word 0 contains the lowest 32 bits of the packed feature vector.

## 6. AXI4-Lite register interface

The custom classifier IP is exposed to the Zynq PS through an AXI4-Lite slave interface.

### 6.1 Register map

| Offset | Register | Access | Function |
|---:|---|---|---|
| `0x00`–`0x48` | Feature input words 0–18 | Write | 19 × 32-bit words containing the 597-bit feature vector |
| `0x4C` | Control | Write | Start classifier operation |
| `0x50` | Status | Read | Busy, done and error status |
| `0x54` | Prediction | Read | Binary prediction |
| `0x58` | Score | Read | Signed classifier score |

The firmware writes each feature word at base address plus four times the word index. It then writes `1` to the control register to start the classifier.

### 6.2 Status handling

The firmware polls the status register, with a maximum polling loop of 10,000,000 iterations.

The status bits used by the firmware are:
- `0x01`: BUSY;
- `0x02`: DONE;
- `0x04`: ERROR.

The firmware checks ERROR and DONE. It reads the prediction and score after completion. A timeout returns an error code to the calling routine.

The prediction is read from bit 0 of the prediction register. The score is read as a signed 32-bit register value by the firmware, although the classifier's internal score accumulator is 29 bits.

### 6.3 Control sequence

The transaction is:

1. Write feature words 0–18.
2. Write `1` to the control register.
3. Poll status.
4. Check the error flag.
5. Wait for the done flag.
6. Read prediction.
7. Read score.
8. Print the result over UART.

The AXI transaction time measured in the firmware includes register writes, start, polling and result reads. It is not a measurement of the classifier's internal tree traversal alone.

## 7. LightGBM classifier RTL

### 7.1 RTL organisation

The classifier implementation is organised into the following modules:

| RTL module | Responsibility |
|---|---|
| `lgbm_classifier.sv` | Tree traversal, FSM control and score accumulation |
| `lgbm_axi_lite_wrapper.sv` | AXI4-Lite slave registers and classifier control |
| `lgbm_feature_select.sv` | Selects the feature specified by a node |
| `lgbm_model_mem.sv` | Stores tree nodes and root addresses |
| `lgbm_node_decode.sv` | Decodes node fields |

The integrated Vivado project uses the packaged `lgbm_axi_lite_wrapper` IP from the `new_lgbm_ip_v3` repository.

### 7.2 Model memory

The checked-in model memory files include:
- `nodes_96bit.hex`;
- `tree_roots.hex`.

The node memory contains 6,100 entries, each represented by 96 bits. The root memory contains 100 entries, one for each tree.

Inspection of the checked-in memory images found:
- 100 root entries;
- 6,100 node entries;
- 3,000 split nodes;
- 3,100 leaf nodes;
- split-feature indices within the 30-feature input range;
- child addresses within the node-memory address range.

The model memory is a hardware representation of the trained classifier. Its entry count and file size are not direct measures of FPGA LUT, flip-flop or BRAM utilisation. Actual hardware resource usage must be taken from the Vivado synthesis and implementation reports.

### 7.3 Tree traversal

The classifier processes the 100 trees sequentially. For each tree, it starts from the corresponding root address and traverses the node structure.

At a split node, the RTL:
1. decodes the feature index and threshold;
2. selects the corresponding fixed-point feature;
3. compares the selected feature against the node threshold;
4. chooses the left or right child address; and
5. continues traversal until a leaf is reached.

At a leaf, the signed leaf value is added to the running score. The classifier then advances to the next tree. After all 100 trees have been processed, it produces the final score and binary prediction.

This sequential tree traversal reuses the traversal datapath across trees rather than instantiating an independent traversal engine for every tree.

### 7.4 Prediction output

The classifier uses the sign of the accumulated score for the binary decision. The model-training label mapping in the ML scripts is:
- BENIGN = 0;
- ATTACK = 1.

The firmware reports the prediction and score. The prediction label interpretation in the project should follow the training mapping above.

## 8. Vivado block design and clocking

### 8.1 Integrated block design

The integrated Vivado project contains the Processing System 7, AXI interconnect infrastructure, reset infrastructure and custom LightGBM AXI-Lite IP.

The PS master interface `M_AXI_GP0` provides the path from the ARM processor to the custom classifier's AXI4-Lite slave interface.

### 8.2 Clock configuration

The Processing System configuration specifies:
- `FCLK_CLK0` enabled;
- PL fabric clock frequency: 100 MHz;
- AXI GP0 interface frequency: 100 MHz.

The nominal clock period is therefore 10 ns.

### 8.3 Address mapping

The classifier is mapped at base address:

`0x40000000`

The assigned address range is 4 KB. The firmware uses the generated BSP symbol `XPAR_LGBM_AXI_LITE_WRAPPER_0_BASEADDR` rather than hardcoding the base address in the application logic.

### 8.4 Board peripherals

The PS configuration enables the Ethernet and UART peripherals. The Ethernet configuration is associated with the Zynq PS Ethernet interface, while UART1 is configured for 115200 baud. The embedded application uses the lwIP network stack for TCP communication.

## 9. Embedded firmware

### 9.1 Application responsibilities

The final uploaded `echo.c` firmware is the implementation documented in this report. It performs:
- TCP server initialisation;
- IDS1 byte-stream reception;
- record validation and reconstruction;
- packet timestamp and IAT handling;
- ten-record window collection;
- protocol and service counter updates;
- feature generation;
- fixed-point conversion and packing;
- AXI4-Lite classifier invocation;
- result retrieval and UART reporting.

### 9.2 Timestamp and IAT handling

The firmware calculates IAT from the difference between the current record timestamp and the previously accepted timestamp. Timestamp history is maintained separately from the per-window feature counters. The first timestamp processed after application initialisation has no preceding packet timestamp and is assigned an initial IAT value of zero.

The IAT feature is the mean of the ten stored IAT values for a window. The treatment of timestamp history is part of the firmware's streaming behaviour and should be considered when comparing independently generated reference windows with a continuous live stream.

### 9.3 Error handling

The firmware validates record headers and relevant field values before using the data. It detects timestamp regression and handles incomplete TCP records by retaining the partial record buffer until more bytes arrive. Classifier errors and timeouts are checked through the AXI status mechanism.

### 9.4 BSP dependency

The firmware is built for the Zynq standalone environment and uses Xilinx platform and BSP facilities, including timing support. The uploaded source contains a local absolute include path for the BSP timing header. A reproducible build on another machine will require updating that include path or configuring the include directory through the Vitis platform/BSP project.

## 10. Simulation and verification material

The repository contains classifier RTL testbenches and memory-based test vectors, including:
- classifier-level testbench;
- classifier vector testbench;
- AXI-Lite wrapper testbench;
- expected feature bus values;
- expected score values;
- expected prediction values.

The memory-based test vectors provide repeatable inputs and expected outputs for RTL-level verification. The project also retains testbenches for the earlier packet aggregation modules, including window control, packet IAT, packet flags, protocol feature aggregation and protocol-mode aggregation.

The earlier aggregation RTL is useful design evidence, but it must not be represented as part of the active integrated PS-to-PL inference path when the Vivado project marks those sources disabled.

## 11. End-to-end FPGA test

### 11.1 Test arrangement

The integrated test client sends 100 IDS1 records to the board over one TCP connection. The board is expected to process ten consecutive windows, with ten records in each window.

The Python test client:
1. loads the expected reference windows;
2. validates the record format and timestamp sequence;
3. loads the software model and feature configuration;
4. generates the expected feature vector for each window;
5. quantises and packs the expected feature vector;
6. checks the software reference score and prediction;
7. opens the TCP connection to the board;
8. sends the 100 records;
9. reads the board's UART output;
10. compares the board output with the expected values.

For each window, the test checks:
- all 30 feature diagnostics;
- all 19 packed 32-bit words;
- the integer classifier score;
- the binary prediction.

### 11.2 Repeated test results

Three repeated runs were recorded:

| Run | Elapsed time | Result |
|---:|---:|---|
| 1 | 1.827209 s | PASS — 10/10 windows |
| 2 | 1.833841 s | PASS — 10/10 windows |
| 3 | 1.835942 s | PASS — 10/10 windows |

Summary:

| Measurement | Result |
|---|---:|
| Successful runs | 3/3 |
| Total records | 300 |
| Total windows | 30 |
| Average elapsed time | 1.832331 s |
| Average PC-observed throughput | 54.58 records/s |
| Feature comparisons | 30/30 matched |
| Packed-word comparisons | 570/570 matched |
| Score comparisons | 30/30 matched |
| Prediction comparisons | 30/30 matched |

### 11.3 Interpretation

The repeated tests demonstrate end-to-end parity between the software reference and the FPGA-integrated system for the tested input windows. The comparisons cover feature diagnostics, the packed AXI input words, classifier score and prediction.

These tests are not an independent measurement of classification accuracy against ground-truth labels. The expected values are generated using the PC-side software reference, so the test establishes implementation parity for the tested vectors rather than independent detection performance.

The reported average duration of 1.832331 seconds is measured by the PC test client across connection, transmission, board processing, UART reception and completion waiting. It is an end-to-end test duration and must not be reported as the PL classifier's inference latency.

The recorded 54.58 records/s is likewise a test-client throughput figure for this specific test arrangement. It is not a sustained Ethernet throughput benchmark.

## 12. Firmware timing observations

The recorded firmware timing measurements over 30 windows are:

| Stage | Minimum | Average | Maximum |
|---|---:|---:|---:|
| Record collection | 14,674 µs | 19,827.1 µs | 20,311 µs |
| Feature generation and packing | 60 µs | 61.9 µs | 64 µs |
| AXI communication and FPGA inference | 20 µs | 27.2 µs | 31 µs |
| First record to result | 145,072 µs | 149,791.1 µs | 151,057 µs |

The record-collection interval includes firmware diagnostic UART activity. The AXI interval includes feature-register writes, classifier start, status polling and result reads. The first-record-to-result measurement includes the window collection and other firmware processing, but excludes final prediction and score UART reporting.

The AXI interval is the measured software-visible transaction interval. It should not be interpreted as an isolated measurement of the internal PL tree traversal cycle count.

## 13. FPGA implementation results

### 13.1 Resource utilisation

The integrated design's placed utilisation report records:

| Resource | Utilised | Reported utilisation |
|---|---:|---:|
| Slice LUTs | 1,364 | 7.75% |
| Slice registers | 1,825 | 5.18% |
| Block RAM tiles | 22 | 36.67% |
| DSP slices | 0 | 0% |

The design uses block RAM for model storage and does not use DSP slices in the reported implementation.

### 13.2 Timing

The routed timing summary records:

| Timing metric | Result |
|---|---:|
| WNS | +0.045 ns |
| TNS | 0 ns |
| WHS | +0.019 ns |
| THS | 0 ns |
| Nominal clock | 100 MHz |
| Nominal clock period | 10 ns |

The positive WNS and WHS values and zero TNS and THS indicate that the reported setup and hold checks pass. The setup margin is small, so the timing result should be reported with the actual margin rather than simply describing the design as having substantial timing headroom.

### 13.3 Power estimate

The routed Vivado power report gives an estimated total on-chip power of 1.554 W with medium confidence.

This is a tool-generated estimate based on the implementation and activity assumptions. It is not a direct measurement of power consumed by the physical Zybo board. The report should therefore call it an estimated on-chip power figure.

### 13.4 Resource interpretation

The model memory contains 6,100 96-bit node entries and 100 tree roots, but these software/model representation dimensions do not directly determine LUT, register, BRAM or DSP utilisation. The FPGA resource values in this report come from Vivado implementation reports and are the appropriate figures for hardware resource discussion.

## 14. Repository structure and implementation artefacts

The relevant implementation artefacts are organised under the repository's hardware, scripts, results and documentation directories.

Important hardware files include:
- `hardware/firmware/echo.c` — final embedded firmware;
- `hardware/classifier_rtl/LightGBM_IDS_RTL/src/` — classifier RTL and testbenches;
- `hardware/classifier_rtl/LightGBM_IDS_RTL/mem/` — classifier memory images and test vectors;
- `hardware/integrated_vivado/FPGA_IDS/` — integrated Vivado project and packaged IP;
- `hardware/reports/` — synthesis, placement, routing, timing, power and utilisation reports.

The integrated project uses the packaged IP repository `new_lgbm_ip_v3`. The project and packaged IP sources should be kept together when reproducing the design.

The model-memory RTL currently contains absolute Windows paths to the model memory files. The firmware also contains an absolute BSP include path. These paths are machine-specific and should be updated or converted to project-relative/Vivado-managed paths before attempting a clean build on a different computer.

## 15. Limitations and engineering considerations

The following limitations define the scope of the current implementation and its test evidence.

1. **Metadata input rather than raw packet parsing in PL.** The board receives IDS1 metadata records. Raw Ethernet packet parsing and packet-to-record generation are outside the current PL classifier datapath.
2. **PS-side feature generation.** The ten-record aggregation and all 30 feature calculations are performed by the ARM processor. The PL accelerates classification.
3. **Feature-extraction equivalence.** The implementation uses a defined ten-record live window. Existing inspection of supplementary CICIoT2023 extraction code and synthetic aggregation tests do not prove that every live feature row is identical to the exact process used to generate the published merged dataset.
4. **Test scope.** The 30-window repeated test verifies parity against the software reference for the tested vectors. It is not an independent test-set accuracy measurement.
5. **Timing scope.** PC-observed elapsed time and firmware AXI transaction time are not the same as isolated PL inference latency.
6. **Power scope.** The reported 1.554 W is a Vivado estimate, not a board-level measurement.
7. **Portability.** Absolute Windows paths in the model-memory RTL and firmware BSP include need to be addressed for reproducible builds on other systems.
8. **Timing margin.** The routed WNS is positive but small (+0.045 ns). Any clock-frequency increase or logic modification should be followed by a new implementation and timing analysis.
9. **Input validation.** The IDS1 record is a compact metadata protocol. It does not carry packet payload and does not establish the correctness of the upstream packet-to-metadata extraction process.

These limitations do not invalidate the demonstrated PS-to-PL classifier integration, but they constrain the claims that can be made about a complete live-network IDS.

## 16. Conclusion

A hardware/software co-designed intrusion detection system has been implemented on the Zybo Z7-10 platform. The Zynq PS receives IDS1 records over TCP, reconstructs the record stream, aggregates ten records per window, calculates the 30 model features, quantises and packs the feature vector, and transfers it to a custom AXI4-Lite classifier in the PL.

The PL implementation contains a 100-tree LightGBM-derived classifier with a 96-bit node representation, 6,100 node-memory entries and 100 root entries. The classifier traverses the trees sequentially, accumulates leaf values and returns a binary prediction and score to the PS.

The integrated design uses 1,364 LUTs, 1,825 registers, 22 BRAM tiles and no DSP slices in the reported placed implementation. The routed design meets the reported 100 MHz timing constraint with WNS of +0.045 ns and WHS of +0.019 ns. Vivado estimates total on-chip power at 1.554 W with medium confidence.

Three repeated end-to-end tests completed successfully. Across 30 windows, the test recorded 30/30 feature matches, 570/570 packed-word matches, 30/30 score matches and 30/30 prediction matches. This provides evidence of software-to-FPGA implementation parity for the tested windows.

The completed work demonstrates the integration of embedded Ethernet reception, firmware-side feature processing, AXI4-Lite communication and FPGA-based tree classification. Claims about full raw-packet processing in PL, complete equivalence to the published dataset extraction path, independent classification accuracy, isolated PL latency and measured board power are outside the evidence established by the current implementation and tests.
