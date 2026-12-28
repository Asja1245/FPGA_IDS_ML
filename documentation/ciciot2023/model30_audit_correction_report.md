# Model30 Audit Correction Report

Date: 2026-12-27

## Purpose

Consolidate confirmed source behavior, inconsistencies between existing audit
reports, and unresolved blockers for a live-stream FPGA implementation.

This report does not establish that the supplementary feature-extraction
source exactly generated the published CICIoT2023 dataset.

## 1. Confirmed corrections to existing reports

### 1.1 TCP flag features are window means

Evidence:
- model30_window_spec.txt
- verified_model30_aggregation_evidence.txt
- model30_source_feature_evidence.md

The supplementary source applies generic numeric-column aggregation by mean
to the packet-level TCP flag indicator columns.

Correction:
- Do not describe the seven TCP flag indicator features as window sums.
- Their documented batch aggregation is a window mean.
- This is source behavior, not yet a verified live-stream or RTL contract.

### 1.2 Min, AVG, Std, and Variance have source evidence

Evidence:
- verified_model30_aggregation_evidence.txt
- model30_source_feature_evidence.md
- model30_traceability_discrepancy_audit.txt

The supplementary source documents:
- Min: minimum packet Tot size in the window
- AVG: arithmetic mean of packet Tot size
- Std: sample standard deviation, pandas ddof=1
- Variance: sample variance, pandas ddof=1

Correction:
- A traceability matrix marking these aggregation operations as missing is
  inconsistent with the available source evidence.
- Update the report's traceability status, but retain the caveat that the
  supplementary source is not proven identical to the published dataset
  generator.

### 1.3 Keep packet-level and window-level meanings separate

Max and Min are based on packet Tot size values within a window.
They are not automatically equivalent to maximum/minimum IP header length,
payload size, or another packet-layer field.

Correction:
- Use explicit wording: maximum/minimum Ethernet-frame Tot size as represented
  by the source extractor's packet feature.
- Do not silently substitute another network-layer quantity.

## 2. Known implementation risks requiring further verification

### IAT
- Source maintains timestamp state across accepted packets within an invocation.
- The first eligible packet can receive IAT=0.
- State resets at invocation/sub-PCAP boundaries.
- Live-stream equivalence and reset policy remain unresolved.

### Rate
- Source aggregation uses Number divided by timestamp span
  (maximum timestamp minus minimum timestamp).
- Live behavior for zero span, timestamp ordering, and window boundaries must
  be explicitly specified and tested.

### Standard deviation and variance
- Source uses sample statistics (ddof=1).
- Fixed-point implementation must reproduce the required behavior or document
  an intentional deviation.
- Single-packet and partial-window handling must be defined.

### Protocol Type
- Source uses a mode operation.
- Tie behavior and streaming implementation remain unresolved.

### Window boundaries
- Fixed 10-packet windows are a candidate, not proven live-equivalent.
- Partial final windows and reset semantics require an explicit specification.

### UDP SMTP/COAP indicators
- The supplementary source appears to evaluate these indicators before
  extracting UDP ports in the relevant path.
- Verify the exact variable ordering and resulting feature values before
  treating these checks as intended functional behavior.

## 3. Current RTL readiness

The existing blocker register marks Model30 features as not RTL-ready.

This is a defensible status because:
- Published-dataset source equivalence is unproven.
- Live packet/window semantics are not fully frozen.
- Numeric representation and boundary handling require a defined contract.
- Offline feature equivalence does not establish live-stream equivalence.

## 4. Recommended audit sequence

1. Correct contradictions in the FPGA feasibility and traceability reports.
2. Freeze a candidate live-window specification with explicit unresolved items.
3. Build a Python streaming feature extractor for that specification.
4. Compare streaming features against offline/reference features on controlled
   packet-window test cases.
5. Audit fixed-point feature and model arithmetic against the streaming
   reference.
6. Only then begin RTL implementation.

## 5. Important limitation

This report is an audit correction and planning document. It is not proof that
the published CICIoT2023 feature-generation pipeline, supplementary source,
proposed live extractor, and future FPGA RTL are equivalent.

## 6. Additional source review — packet initialization and branch handling

A further review of Feature_extraction.py (approximately lines 99–118)
confirms that many packet-level feature variables are initialized for each
packet before Ethernet-type branching. These include source/destination
ports and IPs, protocol type, TTL, header length, Number, IAT, TCP flag
values and counts, service indicators, and several other fields.

This reduces the concern that these initialized values are accidentally
carried over from a preceding packet. It does not prove that every branch
populates every model feature meaningfully.

The common new_row construction follows the IPv4, ARP, WiFi, and RARP
branches (approximately lines 376–463). These branches can reach a shared
row-construction path. For non-IPv4 branches, many IP-oriented features
may remain at initialized defaults. Their validity as inputs to the trained
30-feature model is not established.

The IPv6 condition at approximately line 181 compares the parsed ip object
with the dpkt.ip6.IP6 class. This is not a reliable type check as written.
Correct IPv6 exclusion behavior remains unverified.

IAT has distinct state handling: the feature variable is initialized per
packet, while last_pac_time is maintained across accepted IP/ARP packets
within an extractor invocation and updated in that path. Behavior across
independent sub-PCAP invocations and equivalence to the published dataset
remain unresolved.

These observations refine the source audit but do not change the current
RTL-readiness status. All 30 model features remain NOT RTL-READY.
