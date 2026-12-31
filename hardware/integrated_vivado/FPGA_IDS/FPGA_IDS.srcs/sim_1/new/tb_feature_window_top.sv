
`timescale 1ns / 1ps

module tb_feature_window_top;

    logic clk = 0;
    logic reset = 1;
    logic packet_valid = 0;

    logic [15:0] packet_size;
    logic [31:0] timestamp;
    logic [5:0] protocol_type;
    logic [5:0] completed_protocol_type;
    logic [7:0] packet_ttl;
    logic [11:0] completed_ttl_avg_x10;
    logic [15:0] packet_header_length;
    logic [15:0] completed_header_length_avg_x10;
    logic [31:0] completed_window_duration;
    
    logic fin_flag, syn_flag, rst_flag;
    logic psh_flag, ack_flag, ece_flag, cwr_flag;

    logic http_flag, https_flag, dns_flag;
    logic telnet_flag, smtp_flag, ssh_flag, irc_flag;
    logic tcp_flag, udp_flag, dhcp_flag;
    logic icmp_flag, igmp_flag, ipv_flag;

    logic [3:0] packet_count;
    logic window_done;

    logic [15:0] min_size, max_size;
    logic [31:0] size_sum, avg_size_x10;
    logic [47:0] completed_variance_q16;
    logic [31:0] completed_std_q16;

    logic [3:0] completed_fin_count;
    logic [3:0] completed_syn_count;
    logic [3:0] completed_rst_count;
    logic [3:0] completed_psh_count;
    logic [3:0] completed_ack_count;
    logic [3:0] completed_ece_count;
    logic [3:0] completed_cwr_count;

    logic [3:0] completed_http_count;
    logic [3:0] completed_https_count;
    logic [3:0] completed_dns_count;
    logic [3:0] completed_telnet_count;
    logic [3:0] completed_smtp_count;
    logic [3:0] completed_ssh_count;
    logic [3:0] completed_irc_count;
    logic [3:0] completed_tcp_count;
    logic [3:0] completed_udp_count;
    logic [3:0] completed_dhcp_count;
    logic [3:0] completed_icmp_count;
    logic [3:0] completed_igmp_count;
    logic [3:0] completed_ipv_count;

    logic [3:0] completed_iat_count;
    logic [31:0] completed_min_iat;
    logic [31:0] completed_max_iat;
    logic [39:0] completed_iat_sum;
    logic [31:0] completed_avg_iat;

    feature_window_top dut (
        .clk(clk),
        .reset(reset),
        .packet_valid(packet_valid),

        .packet_size(packet_size),
        .timestamp(timestamp),
        .protocol_type(protocol_type),
        .completed_protocol_type(completed_protocol_type),
        .completed_variance_q16(completed_variance_q16),
        .completed_std_q16(completed_std_q16),
        .packet_ttl(packet_ttl),
        .completed_ttl_avg_x10(completed_ttl_avg_x10),
        .packet_header_length(packet_header_length),
        .completed_header_length_avg_x10(completed_header_length_avg_x10),
        .completed_window_duration(completed_window_duration),
        
        
        .fin_flag(fin_flag),
        .syn_flag(syn_flag),
        .rst_flag(rst_flag),
        .psh_flag(psh_flag),
        .ack_flag(ack_flag),
        .ece_flag(ece_flag),
        .cwr_flag(cwr_flag),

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

        .packet_count(packet_count),
        .window_done(window_done),

        .min_size(min_size),
        .max_size(max_size),
        .size_sum(size_sum),
        .avg_size_x10(avg_size_x10),

        .completed_fin_count(completed_fin_count),
        .completed_syn_count(completed_syn_count),
        .completed_rst_count(completed_rst_count),
        .completed_psh_count(completed_psh_count),
        .completed_ack_count(completed_ack_count),
        .completed_ece_count(completed_ece_count),
        .completed_cwr_count(completed_cwr_count),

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

        .completed_iat_count(completed_iat_count),
        .completed_min_iat(completed_min_iat),
        .completed_max_iat(completed_max_iat),
        .completed_iat_sum(completed_iat_sum),
        .completed_avg_iat(completed_avg_iat)
    );

    always #10 clk = ~clk;

    task send_packet(
        input logic [15:0] size_in,
        input logic [31:0] time_in,
        input logic fin_in,
        input logic syn_in,
        input logic rst_in,
        input logic psh_in,
        input logic ack_in,
        input logic ece_in,
        input logic cwr_in,
        input logic http_in,
        input logic https_in,
        input logic dns_in,
        input logic telnet_in,
        input logic smtp_in,
        input logic ssh_in,
        input logic irc_in,
        input logic tcp_in,
        input logic udp_in,
        input logic dhcp_in,
        input logic icmp_in,
        input logic igmp_in,
        input logic ipv_in,
        input logic [5:0] protocol_type_in
    );
        begin
            @(negedge clk);

            packet_valid = 1;
            packet_size         = size_in;
            packet_ttl          = 8'd64 + ((size_in - 100) / 10);
            packet_header_length = 16'd20 + ((size_in - 100) / 10);
            timestamp           = time_in;
            protocol_type = protocol_type_in;

            fin_flag = fin_in;
            syn_flag = syn_in;
            rst_flag = rst_in;
            psh_flag = psh_in;
            ack_flag = ack_in;
            ece_flag = ece_in;
            cwr_flag = cwr_in;

            http_flag   = http_in;
            https_flag  = https_in;
            dns_flag    = dns_in;
            telnet_flag = telnet_in;
            smtp_flag   = smtp_in;
            ssh_flag    = ssh_in;
            irc_flag    = irc_in;
            tcp_flag    = tcp_in;
            udp_flag    = udp_in;
            dhcp_flag   = dhcp_in;
            icmp_flag   = icmp_in;
            igmp_flag   = igmp_in;
            ipv_flag    = ipv_in;

            @(negedge clk);
            packet_valid = 0;
        end
    endtask

    initial begin
        $display("TESTBENCH STARTED");

        packet_size = 0;
        timestamp = 0;
        packet_ttl = 0;
        packet_header_length = 0;
        
        
        fin_flag = 0; syn_flag = 0; rst_flag = 0;
        psh_flag = 0; ack_flag = 0; ece_flag = 0; cwr_flag = 0;

        http_flag = 0; https_flag = 0; dns_flag = 0;
        telnet_flag = 0; smtp_flag = 0; ssh_flag = 0; irc_flag = 0;
        tcp_flag = 0; udp_flag = 0; dhcp_flag = 0;
        icmp_flag = 0; igmp_flag = 0; ipv_flag = 0;

        repeat (2) @(negedge clk);
        reset = 0;

        // Packet 1
        send_packet(100,1000, 1,1,0,0,1,0,0, 1,0,1,0,0,0,0, 1,0,0,0,0,1, 6);
        // Packet 2
        send_packet(110,1100, 0,1,0,1,1,0,0, 1,0,1,0,0,0,0, 1,0,0,0,0,1, 17);
        // Packet 3
        send_packet(120,1300, 0,0,0,0,1,0,0, 0,1,0,0,0,0,0, 1,0,0,0,0,1, 17);
        // Packet 4
        send_packet(130,1450, 0,1,0,0,1,0,0, 0,1,0,0,0,0,0, 1,0,0,0,0,1, 2);
        // Packet 5
        send_packet(140,1700, 1,0,0,0,1,1,0, 0,0,1,0,0,0,0, 1,0,0,0,0,1, 17);
        // Packet 6
        send_packet(150,1800, 0,0,1,0,1,0,0, 0,0,1,0,0,0,0, 1,0,0,0,0,1, 1);
        // Packet 7
        send_packet(160,2100, 0,1,0,0,1,0,1, 0,0,0,1,1,1,1, 0,1,0,0,0,1, 17);
        // Packet 8
        send_packet(170,2300, 0,0,0,0,1,0,0, 0,0,0,1,1,1,1, 0,1,0,0,0,1, 6);
        // Packet 9
        send_packet(180,2450, 0,0,1,0,1,0,0, 0,0,0,0,0,0,0, 1,0,1,1,1,1, 47);
        // Packet 10
        send_packet(190,2700, 0,0,0,0,1,0,0, 0,1,0,0,0,0,0, 1,0,1,1,1,1, 17);

        #1;

        if (window_done !== 1)
            $fatal(1, "FAIL: window_done was not asserted");
        if (completed_ttl_avg_x10 !== 12'd685)
    $fatal(1, "FAIL: First-window TTL sum incorrect");

$display("PASS: First-window TTL sum = %0d",
         completed_ttl_avg_x10);
        if (min_size !== 100 || max_size !== 190)
            $fatal(1, "FAIL: Packet size min/max incorrect");

        if (avg_size_x10 !== 1450)
            $fatal(1, "FAIL: Average size x10 incorrect");
        
        if (completed_variance_q16 !== 48'd60074666)
    $fatal(1, "FAIL: First-window sample variance Q16 incorrect");

$display("PASS: First-window sample variance Q16 = %0d",
         completed_variance_q16);
         if (completed_std_q16 !== 32'd1984200)
    $fatal(1, "FAIL: First-window standard deviation Q16 incorrect");

$display("PASS: First-window standard deviation Q16 = %0d",
         completed_std_q16);
         if (completed_header_length_avg_x10 !== 16'd245)
    $fatal(1, "FAIL: First-window Header_Length sum incorrect");
if (completed_window_duration !== 32'd1700)
    $fatal(1, "FAIL: First-window duration incorrect");

$display("PASS: First-window duration = %0d",
         completed_window_duration);
$display("PASS: First-window Header_Length sum = %0d",
         completed_header_length_avg_x10);
         
        if (completed_fin_count !== 2 ||
            completed_syn_count !== 4 ||
            completed_rst_count !== 2 ||
            completed_psh_count !== 1 ||
            completed_ack_count !== 10 ||
            completed_ece_count !== 1 ||
            completed_cwr_count !== 1)
            $fatal(1, "FAIL: TCP flag counts incorrect");

        if (completed_http_count !== 2 ||
            completed_https_count !== 3 ||
            completed_dns_count !== 4 ||
            completed_telnet_count !== 2 ||
            completed_smtp_count !== 2 ||
            completed_ssh_count !== 2 ||
            completed_irc_count !== 2 ||
            completed_tcp_count !== 8 ||
            completed_udp_count !== 2 ||
            completed_dhcp_count !== 2 ||
            completed_icmp_count !== 2 ||
            completed_igmp_count !== 2 ||
            completed_ipv_count !== 10)
            $fatal(1, "FAIL: Protocol counts incorrect");

        if (completed_iat_count !== 10 ||
            completed_min_iat   !== 0  ||
            completed_max_iat   !== 300 ||
            completed_iat_sum   !== 1700 ||
            completed_avg_iat   !== 170)
            $fatal(1, "FAIL: First-window IAT statistics incorrect");

        if (completed_protocol_type !== 17)
            $fatal(1, "FAIL: First-window Protocol Type mode incorrect");
        $display("PASS: First-window Protocol Type mode = %0d",
                 completed_protocol_type);

        $display("PASS: Integrated 10-packet feature window");
        $display("Size Min=%0d Max=%0d AVG_x10=%0d",
                 min_size, max_size, avg_size_x10);
        $display("IAT Count=%0d Min=%0d Max=%0d Sum=%0d",
                 completed_iat_count, completed_min_iat,
                 completed_max_iat, completed_iat_sum);

        // ==========================================
        // SECOND WINDOW: verify no stale statistics
        // ==========================================

        send_packet(200,5000, 1,0,0,0,0,0,0, 1,0,0,0,0,0,0, 1,0,0,0,0,1, 6);
        send_packet(210,5100, 0,1,0,0,0,0,0, 1,0,0,0,0,0,0, 1,0,0,0,0,1, 6);
        send_packet(220,5200, 0,0,1,0,0,0,0, 0,1,0,0,0,0,0, 1,0,0,0,0,1, 17);
        send_packet(230,5300, 0,0,0,1,0,0,0, 0,1,0,0,0,0,0, 1,0,0,0,0,1, 6);
        send_packet(240,5400, 0,0,0,0,1,1,0, 0,1,0,0,0,0,0, 1,0,0,0,0,1, 2);
        send_packet(250,5500, 0,0,0,0,1,0,1, 0,0,1,0,0,0,0, 1,0,0,0,0,1, 1);
        send_packet(260,5600, 0,0,0,0,1,0,0, 0,0,1,0,0,0,0, 1,0,0,0,0,1, 47);
        send_packet(270,5700, 0,0,0,0,1,0,0, 0,0,1,0,0,0,0, 1,0,0,0,0,1, 6);
        send_packet(280,5800, 0,0,0,0,1,0,0, 0,0,1,0,0,0,0, 1,0,0,0,0,1, 1);
        send_packet(290,5900, 0,0,0,0,1,0,0, 0,0,1,0,0,0,0, 1,0,0,0,0,1, 6);

        #1;

        if (window_done !== 1)
            $fatal(1, "FAIL: Second window_done missing");
        
        if (completed_ttl_avg_x10 !== 12'd785)
    $fatal(1, "FAIL: Second-window TTL sum incorrect");

$display("PASS: Second-window TTL sum = %0d",
         completed_ttl_avg_x10);
         
        if (packet_count !== 0)
            $fatal(1, "FAIL: Packet count not reset after second window");

        if (min_size !== 200 || max_size !== 290)
            $fatal(1, "FAIL: Second-window min/max incorrect");

        if (size_sum !== 0 || avg_size_x10 !== 2450)
            $fatal(1, "FAIL: Second-window size statistics incorrect");

        if (completed_fin_count !== 1 ||
            completed_syn_count !== 1 ||
            completed_rst_count !== 1 ||
            completed_psh_count !== 1 ||
            completed_ack_count !== 6 ||
            completed_ece_count !== 1 ||
            completed_cwr_count !== 1)
            $fatal(1, "FAIL: Second-window flags contain stale/wrong counts");

        if (completed_http_count !== 2 ||
            completed_https_count !== 3 ||
            completed_dns_count !== 5 ||
            completed_tcp_count !== 10 ||
            completed_ipv_count !== 10)
            $fatal(1, "FAIL: Second-window protocol counts incorrect");

        if (completed_iat_count !== 10 ||
            completed_min_iat   !== 100 ||
            completed_max_iat   !== 2300 ||
            completed_iat_sum   !== 3200 ||
            completed_avg_iat   !== 320)
            $fatal(1, "FAIL: Second-window IAT statistics incorrect");

        if (completed_protocol_type !== 6)
            $fatal(1, "FAIL: Second-window Protocol Type mode incorrect");
        $display("PASS: Second-window Protocol Type mode = %0d",
                 completed_protocol_type);

        $display("PASS: Back-to-back 10-packet windows");
        $display("Second Size Min=%0d Max=%0d AVG_x10=%0d",
                 min_size, max_size, avg_size_x10);
if (completed_header_length_avg_x10 !== 16'd345)
    $fatal(1, "FAIL: Second-window Header_Length sum incorrect");

$display("PASS: Second-window Header_Length sum = %0d",
         completed_header_length_avg_x10);
         if (completed_window_duration !== 32'd900)
    $fatal(1, "FAIL: Second-window duration incorrect");

$display("PASS: Second-window duration = %0d",
         completed_window_duration);
        // ==========================================
        // EXTERNAL RESET: clear completed state
        // ==========================================

        @(negedge clk);
        reset = 1;

        @(posedge clk);
        #1;

        if (packet_count !== 0 || window_done !== 0)
            $fatal(1, "FAIL: Reset did not clear window controller");

        if (min_size !== 0 || max_size !== 0 ||
            size_sum !== 0 || avg_size_x10 !== 0)
            $fatal(1, "FAIL: Reset did not clear size statistics");
          if (completed_window_duration !== 0)
    $fatal(1, "FAIL: Reset did not clear window duration");
          if (completed_ttl_avg_x10 !== 0)
    $fatal(1, "FAIL: Reset did not clear completed TTL statistic");
    if (completed_header_length_avg_x10 !== 0)
    $fatal(1, "FAIL: Reset did not clear completed Header_Length statistic");
        if (completed_fin_count !== 0 ||
            completed_syn_count !== 0 ||
            completed_rst_count !== 0 ||
            completed_psh_count !== 0 ||
            completed_ack_count !== 0 ||
            completed_ece_count !== 0 ||
            completed_cwr_count !== 0)
            $fatal(1, "FAIL: Reset did not clear completed flag counts");

        if (completed_http_count !== 0 ||
            completed_https_count !== 0 ||
            completed_dns_count !== 0 ||
            completed_tcp_count !== 0 ||
            completed_ipv_count !== 0)
            $fatal(1, "FAIL: Reset did not clear completed protocol counts");

        if (completed_iat_count !== 0 ||
            completed_min_iat   !== 0 ||
            completed_max_iat   !== 0 ||
            completed_iat_sum   !== 0 ||
            completed_avg_iat   !== 0)
            $fatal(1, "FAIL: Reset did not clear completed IAT statistics");

        if (completed_protocol_type !== 0)
            $fatal(1, "FAIL: Reset did not clear completed Protocol Type mode");

        $display("PASS: External reset clears integrated feature state");

        @(negedge clk);
        reset = 0;

        $display("PASS: Reset and back-to-back window verification complete");

        $finish;
    end

endmodule
