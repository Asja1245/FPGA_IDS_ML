# Model30 Corrected Source Feature Evidence

Date: 2026-12-27

## Scope and limitation

This report documents behavior observed in the local supplementary CICIoT2023
PCAP-to-CSV source code. It does NOT establish that this source is identical
to the exact code used to generate the published CICIoT2023 merged CSV files,
nor does it establish equivalence to a future live FPGA packet stream.

Source files inspected:
- official_pcap2csv/Feature_extraction.py
- official_pcap2csv/Dynamic_features.py
- official_pcap2csv/Layered_features.py
- official_pcap2csv/Supporting_functions.py
- official_pcap2csv/Connectivity_features.py

## Confirmed window aggregation

Feature_extraction.py sets n_rows = 10 and slices consecutive packet rows.

| Feature | Observed operation |
|---|---|
| Protocol Type | Window mode |
| ack_count | Window sum |
| syn_count | Window sum |
| fin_count | Window sum |
| rst_count | Window sum |
| Tot sum | Sum of packet Tot size |
| Min | Minimum packet Tot size |
| Max | Maximum packet Tot size |
| AVG | Mean packet Tot size |
| Std | Pandas Series.std(), sample standard deviation, ddof=1 |
| Variance | Pandas Series.var(), sample variance, ddof=1 |
| Number | Sum of packet Number |
| Rate | Number / (max timestamp - min timestamp) |
| Other numeric fields | Generic Pandas mean |
| ts | Dropped after aggregation |

The final window may contain fewer than 10 rows because the loop processes
the remaining rows without an explicit full-window check.

## Packet-level feature evidence

### TCP flags

Supporting_functions.py extracts FIN, SYN, RST, PSH, ACK, URG, ECE, CWR
using TCP flag bit masks and converts each result to 0/1.

Feature_extraction.py assigns:
- fin_flag_number = flag_valus[0]
- syn_flag_number = flag_valus[1]
- rst_flag_number = flag_valus[2]
- psh_flag_number = flag_valus[3]
- ack_flag_number = flag_valus[4]
- ece_flag_number = flag_valus[6]
- cwr_flag_number = flag_valus[7]

These packet indicators are generic window means unless explicitly overridden.
PSH is not explicitly replaced with a window sum in the inspected aggregation.

The separate ack_count, syn_count, fin_count, rst_count columns are explicitly
replaced with window sums.

### Header_Length

- UDP branch assigns 8.
- TCP branch uses helper get_header_len().
- Helper returns TCP header __hdr_len__ plus len(opts).

The window feature is the mean of packet-level Header_Length values.

### Port-based indicators

Layered_features.py uses either source or destination port equality:

| Indicator | Port |
|---|---:|
| HTTP | 80 |
| HTTPS | 443 |
| DNS | 53 |
| Telnet | 23 |
| SMTP | 25 |
| SSH | 22 |
| IRC | 21 |
| MQTT | 1883 |
| COAP | 5683 |

DHCP is set only for UDP port pairs 67->68 or 68->67.

These indicators are assigned packet-level values and then generally averaged
across the window.

## Likely source implementation bugs / quirks

### UDP SMTP / COAP assignment order

Feature_extraction.py initializes src_port and dst_port to zero for each packet.
It calls L4(src_port, dst_port) and evaluates COAP/SMTP before the UDP branch
extracts actual ports.

The UDP branch later extracts ports and calculates DHCP/DNS, but the inspected
code does not recompute UDP SMTP/COAP there.

This strongly suggests UDP SMTP/COAP indicators remain zero in this path.
TCP SMTP is recomputed after TCP ports are extracted.

### LLC helper

Layered_features.py contains:

    if type(self.packet == dpkt.llc):

This checks the type of a comparison result rather than checking the packet
type. It is a likely bug and should not be silently corrected in reproduction.

### IRC port

The inspected source checks port 21 for IRC. This is recorded as actual
implementation behavior, not corrected to a conventional IRC port.

## IAT behavior

Feature_extraction.py initializes last_pac_time to zero and calculates:

    IAT = ts - last_pac_time

The buffer and timestamp state have separate handling. The code resets the
packet-size buffer at a separate point in the loop. Full equivalence of IAT
behavior across sub-PCAP boundaries, live capture, and the published dataset
generator remains unresolved.

## Statistical implementation distinction

Dynamic_features.py uses:

    np.std(ethsize)

NumPy defaults to population standard deviation, ddof=0.

However, the inspected final 10-row aggregation in Feature_extraction.py uses:

    sliced_df["Tot size"].std()
    sliced_df["Tot size"].var()

Pandas defaults to ddof=1 for these operations.

The final aggregation block therefore uses sample Std and sample Variance.
The standalone helper must not be confused with the final aggregation path.

## FPGA / streaming implications

The inspected source provides useful offline feature semantics, but does not
prove a streaming implementation equivalent to the published training data.

Unresolved issues include:
- Exact source PCAP to published MergedXX file lineage
- Whether this local supplementary source matches the published generator
- IAT reset and timestamp handling
- Rate definition and zero-duration behavior
- Partial-window policy
- Protocol mode tie behavior
- Sample Std/Variance numerical equivalence
- TCP/UDP parser behavior and feature assignment quirks
- Exact input feature generation for live Ethernet traffic

All 30 model features remain NOT RTL-READY until their live input definition,
window behavior, numerical representation, and equivalence tests are specified.

## Conclusion

The 10-row aggregation semantics are confirmed for the inspected supplementary
source. Several feature assignments and probable source bugs have been
identified. Dataset integrity and offline ML validity do not by themselves
establish live-stream feature equivalence or FPGA readiness.

## Additional source review — packet initialization and common row path

A further review of Feature_extraction.py confirms that many packet-level
feature variables are initialized before Ethernet-type branching, including
source/destination ports and IPs, protocol type, TTL, header length, Number,
IAT, TCP flag values and counts, service indicators, and several other
feature fields (approximately lines 99–118).

This reduces the concern that these initialized fields are accidentally
carried over from a preceding packet. It does not establish that every
branch populates every model feature meaningfully.

The common new_row construction occurs after the IPv4, ARP, WiFi, and RARP
branches (approximately lines 376–463). These branches can therefore reach
a shared row-construction path. For non-IPv4 branches, many IP-oriented
features may remain at their initialized defaults; the resulting rows'
validity for the trained 30-feature model is not established.

The IPv6 condition at approximately line 181 compares the parsed ip object
with the dpkt.ip6.IP6 class. This is not a reliable type check as written.
Correct IPv6 exclusion behavior remains unverified and must not be assumed.

IAT state is distinct from the per-packet feature initialization:
last_pac_time is maintained across accepted IP/ARP packets within an
extractor invocation and is updated in that path. Its behavior across
independent sub-PCAP invocations and against the published dataset remains
unverified.
