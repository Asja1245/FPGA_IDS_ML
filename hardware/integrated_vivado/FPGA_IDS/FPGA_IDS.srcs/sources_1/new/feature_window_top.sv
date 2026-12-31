
module feature_window_top (
    input logic clk,
    input logic reset,
    input logic packet_valid,

    input logic [15:0] packet_size,
    input logic [31:0] timestamp,
    input logic [5:0] protocol_type,
    input logic [7:0] packet_ttl,
    input logic [15:0] packet_header_length,

    input logic fin_flag,
    input logic syn_flag,
    input logic rst_flag,
    input logic psh_flag,
    input logic ack_flag,
    input logic ece_flag,
    input logic cwr_flag,

    input logic http_flag,
    input logic https_flag,
    input logic dns_flag,
    input logic telnet_flag,
    input logic smtp_flag,
    input logic ssh_flag,
    input logic irc_flag,
    input logic tcp_flag,
    input logic udp_flag,
    input logic dhcp_flag,
    input logic icmp_flag,
    input logic igmp_flag,
    input logic ipv_flag,

    output logic [3:0] packet_count,
    output logic window_done,
    output logic [5:0] completed_protocol_type,

    output logic [15:0] min_size,
    output logic [15:0] max_size,
    output logic [31:0] size_sum,
    output logic [31:0] avg_size_x10,
    output logic [47:0] completed_variance_q16,
    output logic [31:0] completed_std_q16,
    output logic [11:0] completed_ttl_avg_x10,
    output logic [15:0] completed_header_length_avg_x10,
    output logic [31:0] completed_window_duration,
    
    
    output logic [3:0] completed_fin_count,
    output logic [3:0] completed_syn_count,
    output logic [3:0] completed_rst_count,
    output logic [3:0] completed_psh_count,
    output logic [3:0] completed_ack_count,
    output logic [3:0] completed_ece_count,
    output logic [3:0] completed_cwr_count,

    output logic [3:0] completed_http_count,
    output logic [3:0] completed_https_count,
    output logic [3:0] completed_dns_count,
    output logic [3:0] completed_telnet_count,
    output logic [3:0] completed_smtp_count,
    output logic [3:0] completed_ssh_count,
    output logic [3:0] completed_irc_count,
    output logic [3:0] completed_tcp_count,
    output logic [3:0] completed_udp_count,
    output logic [3:0] completed_dhcp_count,
    output logic [3:0] completed_icmp_count,
    output logic [3:0] completed_igmp_count,
    output logic [3:0] completed_ipv_count,

    output logic [3:0] completed_iat_count,
    output logic [31:0] completed_min_iat,
    output logic [31:0] completed_max_iat,
    output logic [39:0] completed_iat_sum,
    output logic [31:0] completed_avg_iat
);

    logic size_done;
    logic flag_done;
    logic protocol_done;
    logic iat_done;
    logic protocol_type_done;
    logic ttl_done;
    logic header_length_done;
    logic rate_done;

    // 1. Packet window controller
    packet_window_controller u_window (
        .clk(clk),
        .reset(reset),
        .packet_valid(packet_valid),
        .packet_count(packet_count),
        .window_done(window_done)
    );

    // 2. Packet size aggregation
    packet_size_aggregator u_size (
        .clk(clk),
        .reset(reset),
        .packet_valid(packet_valid),
        .packet_size(packet_size),
        .packet_count(),
        .min_size(min_size),
        .max_size(max_size),
        .size_sum(size_sum),
        .avg_size_x10(avg_size_x10),
        .completed_variance_q16(completed_variance_q16),
        .completed_std_q16(completed_std_q16),
        .window_done(size_done)
    );

    // 3. TCP flag aggregation
    packet_flag_aggregator u_flags (
        .clk(clk),
        .reset(reset),
        .packet_valid(packet_valid),

        .fin_flag(fin_flag),
        .syn_flag(syn_flag),
        .rst_flag(rst_flag),
        .psh_flag(psh_flag),
        .ack_flag(ack_flag),
        .ece_flag(ece_flag),
        .cwr_flag(cwr_flag),

        .fin_count(),
        .syn_count(),
        .rst_count(),
        .psh_count(),
        .ack_count(),
        .ece_count(),
        .cwr_count(),

        .completed_fin_count(completed_fin_count),
        .completed_syn_count(completed_syn_count),
        .completed_rst_count(completed_rst_count),
        .completed_psh_count(completed_psh_count),
        .completed_ack_count(completed_ack_count),
        .completed_ece_count(completed_ece_count),
        .completed_cwr_count(completed_cwr_count),

        .window_done(flag_done)
    );

    // 4. Protocol feature aggregation
    protocol_feature_aggregator u_protocol (
        .clk(clk),
        .reset(reset),
        .packet_valid(packet_valid),

        .http_flag(http_flag),
        .https_flag(https_flag),
        .dns_flag(dns_flag),
        .telnet_flag(telnet_flag),
        .smtp_flag(smtp_flag),
        .ssh_flag(ssh_flag),
        .irc_flag(irc_flag),
        .tcp_flag(tcp_flag),
        .udp_flag(udp_flag),
        .dhcp_flag(dhcp_flag),
        .icmp_flag(icmp_flag),
        .igmp_flag(igmp_flag),
        .ipv_flag(ipv_flag),

        .completed_http_count(completed_http_count),
        .completed_https_count(completed_https_count),
        .completed_dns_count(completed_dns_count),
        .completed_telnet_count(completed_telnet_count),
        .completed_smtp_count(completed_smtp_count),
        .completed_ssh_count(completed_ssh_count),
        .completed_irc_count(completed_irc_count),
        .completed_tcp_count(completed_tcp_count),
        .completed_udp_count(completed_udp_count),
        .completed_dhcp_count(completed_dhcp_count),
        .completed_icmp_count(completed_icmp_count),
        .completed_igmp_count(completed_igmp_count),
        .completed_ipv_count(completed_ipv_count),

        .window_done(protocol_done)
    );

    // 5. Timestamp / IAT aggregation
    packet_iat_aggregator u_iat (
        .clk(clk),
        .reset(reset),
        .packet_valid(packet_valid),
        .timestamp(timestamp),

        .packet_count(),
        .iat_count(),
        .min_iat(),
        .max_iat(),
        .iat_sum(),

        .completed_iat_count(completed_iat_count),
        .completed_min_iat(completed_min_iat),
        .completed_max_iat(completed_max_iat),
        .completed_iat_sum(completed_iat_sum),
        .completed_avg_iat(completed_avg_iat),

        .window_done(iat_done)
    );

    // 6. Numeric protocol type mode aggregation
    protocol_type_mode_aggregator u_protocol_type_mode (
        .clk(clk),
        .reset(reset),
        .packet_valid(packet_valid),
        .protocol_type(protocol_type),
        .completed_protocol_type(completed_protocol_type),
        .window_done(protocol_type_done)
    );
       // 7. TTL mean aggregation
packet_ttl_aggregator u_ttl (
    .clk(clk),
    .reset(reset),
    .packet_valid(packet_valid),
    .packet_ttl(packet_ttl),
    .completed_ttl_avg_x10(completed_ttl_avg_x10),
    .window_done(ttl_done)
);
packet_header_length_aggregator u_header_length (
    .clk(clk),
    .reset(reset),
    .packet_valid(packet_valid),
    .packet_header_length(packet_header_length),
    .completed_header_length_avg_x10(completed_header_length_avg_x10),
    .window_done(header_length_done)
);
// 8. Rate window duration collector
packet_rate_aggregator u_rate (
    .clk(clk),
    .reset(reset),
    .packet_valid(packet_valid),
    .timestamp(timestamp),

    .completed_window_duration(completed_window_duration),
    .window_done(rate_done)
);
endmodule
