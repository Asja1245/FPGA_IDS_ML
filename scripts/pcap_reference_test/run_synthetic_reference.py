from pathlib import Path
import sys
import pandas as pd
from scapy.all import Ether, IP, TCP, UDP, Raw, PcapWriter

ROOT = Path(__file__).resolve().parents[2]
OFFICIAL = ROOT / "documentation/ciciot2023/official_pcap2csv"
OUT = ROOT / "results/pcap_reference_test"

sys.path.insert(0, str(OFFICIAL))
from Feature_extraction import Feature_extraction

OUT.mkdir(parents=True, exist_ok=True)

pcap_path = OUT / "synthetic_tcp_udp_20.pcap"
csv_prefix = OUT / "official_reference_20"

packets = []
timestamps = []

# Ten TCP packets: HTTP port, known flags, TTL, and payload sizes.
tcp_flags = ["S", "SA", "A", "PA", "A", "PA", "A", "FA", "A", "R"]

for i in range(10):
    pkt = (
        Ether(src="02:00:00:00:00:01", dst="02:00:00:00:00:02")
        / IP(src="192.168.1.10", dst="192.168.1.20", ttl=64 + i, id=i)
        / TCP(sport=50000, dport=80, flags=tcp_flags[i], seq=1000 + i * 100,
             ack=2000 + i * 50, options=[("MSS", 1460)])
        / Raw(b"T" * (10 + i))
    )
    packets.append(pkt)
    timestamps.append(1000.0 + i * 0.1)

# Ten UDP packets: DNS and DHCP port pairs.
udp_ports = [
    (53000, 53), (53, 53000),
    (68, 67), (67, 68),
    (53001, 53), (53, 53001),
    (68, 67), (67, 68),
    (53002, 53), (53, 53002),
]

for i, (sport, dport) in enumerate(udp_ports):
    pkt = (
        Ether(src="02:00:00:00:00:03", dst="02:00:00:00:00:04")
        / IP(src="192.168.1.30", dst="192.168.1.40", ttl=50 + i, id=100 + i)
        / UDP(sport=sport, dport=dport)
        / Raw(b"U" * (20 + i))
    )
    packets.append(pkt)
    timestamps.append(1001.0 + i * 0.1)

# Write a PCAP with explicit packet timestamps.
writer = PcapWriter(str(pcap_path), sync=True)
for pkt, ts in zip(packets, timestamps):
    pkt.time = ts
    writer.write(pkt)
writer.close()

print(f"PCAP written: {pcap_path}")
print(f"Packet count: {len(packets)}")
print("Running official Feature_extraction.pcap_evaluation() ...")

extractor = Feature_extraction()
extractor.pcap_evaluation(str(pcap_path), str(csv_prefix))

csv_path = Path(str(csv_prefix) + ".csv")
df = pd.read_csv(csv_path)

print(f"\nOfficial CSV written: {csv_path}")
print(f"Output shape: {df.shape}")
print(f"Output columns: {len(df.columns)}")
print("\nSelected output features:")
selected = [
    "Header_Length", "Protocol Type", "Time_To_Live", "Rate",
    "fin_flag_number", "syn_flag_number", "rst_flag_number",
    "psh_flag_number", "ack_flag_number", "ece_flag_number",
    "cwr_flag_number", "HTTP", "HTTPS", "DNS", "TCP", "UDP",
    "DHCP", "IPv", "Tot size", "IAT", "Number",
    "Min", "Max", "AVG", "Std", "Variance",
]
print(df[[c for c in selected if c in df.columns]].to_string(index=False))

print("\nTest complete.")
