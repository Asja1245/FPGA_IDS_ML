
`timescale 1ns / 1ps

module tb_protocol_feature_aggregator;

    logic clk = 0;
    logic reset = 1;
    logic packet_valid = 0;

    logic http_flag = 0, https_flag = 0;
    logic dns_flag = 0, telnet_flag = 0;
    logic smtp_flag = 0, ssh_flag = 0;
    logic irc_flag = 0, tcp_flag = 0;
    logic udp_flag = 0, dhcp_flag = 0;
    logic icmp_flag = 0, igmp_flag = 0;
    logic ipv_flag = 0;

    logic [3:0] packet_count;

    logic [3:0] http_count, https_count, dns_count;
    logic [3:0] telnet_count, smtp_count, ssh_count;
    logic [3:0] irc_count, tcp_count, udp_count;
    logic [3:0] dhcp_count, icmp_count, igmp_count, ipv_count;

    logic [3:0] completed_http_count, completed_https_count;
    logic [3:0] completed_dns_count, completed_telnet_count;
    logic [3:0] completed_smtp_count, completed_ssh_count;
    logic [3:0] completed_irc_count, completed_tcp_count;
    logic [3:0] completed_udp_count, completed_dhcp_count;
    logic [3:0] completed_icmp_count, completed_igmp_count;
    logic [3:0] completed_ipv_count;

    logic window_done;

    protocol_feature_aggregator dut (
        .clk(clk), .reset(reset), .packet_valid(packet_valid),

        .http_flag(http_flag), .https_flag(https_flag),
        .dns_flag(dns_flag), .telnet_flag(telnet_flag),
        .smtp_flag(smtp_flag), .ssh_flag(ssh_flag),
        .irc_flag(irc_flag), .tcp_flag(tcp_flag),
        .udp_flag(udp_flag), .dhcp_flag(dhcp_flag),
        .icmp_flag(icmp_flag), .igmp_flag(igmp_flag),
        .ipv_flag(ipv_flag),

        .packet_count(packet_count),

        .http_count(http_count), .https_count(https_count),
        .dns_count(dns_count), .telnet_count(telnet_count),
        .smtp_count(smtp_count), .ssh_count(ssh_count),
        .irc_count(irc_count), .tcp_count(tcp_count),
        .udp_count(udp_count), .dhcp_count(dhcp_count),
        .icmp_count(icmp_count), .igmp_count(igmp_count),
        .ipv_count(ipv_count),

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

        .window_done(window_done)
    );

    always #5 clk = ~clk;

    task send_packet(
        input logic http, input logic https,
        input logic dns, input logic telnet,
        input logic smtp, input logic ssh,
        input logic irc, input logic tcp,
        input logic udp, input logic dhcp,
        input logic icmp, input logic igmp,
        input logic ipv
    );
        begin
            @(negedge clk);
            packet_valid = 1;

            http_flag = http;
            https_flag = https;
            dns_flag = dns;
            telnet_flag = telnet;
            smtp_flag = smtp;
            ssh_flag = ssh;
            irc_flag = irc;
            tcp_flag = tcp;
            udp_flag = udp;
            dhcp_flag = dhcp;
            icmp_flag = icmp;
            igmp_flag = igmp;
            ipv_flag = ipv;

            @(negedge clk);
            packet_valid = 0;

            http_flag = 0;
            https_flag = 0;
            dns_flag = 0;
            telnet_flag = 0;
            smtp_flag = 0;
            ssh_flag = 0;
            irc_flag = 0;
            tcp_flag = 0;
            udp_flag = 0;
            dhcp_flag = 0;
            icmp_flag = 0;
            igmp_flag = 0;
            ipv_flag = 0;
        end
    endtask

    initial begin
        repeat (2) @(negedge clk);
        reset = 0;

        send_packet(1,0,1,0,0,0,0,1,0,0,0,0,1);
        send_packet(1,0,1,0,0,0,0,1,0,0,0,0,1);
        send_packet(0,1,0,0,0,0,0,1,0,0,0,0,1);
        send_packet(0,1,0,0,0,0,0,1,0,0,0,0,1);
        send_packet(0,0,1,0,0,0,0,0,1,0,0,0,1);
        send_packet(0,0,1,0,0,0,0,0,1,0,0,0,1);
        send_packet(0,0,0,1,1,1,1,0,0,1,1,1,1);
        send_packet(0,0,0,1,1,1,1,0,0,1,1,1,1);
        send_packet(1,0,0,0,0,0,0,1,0,0,0,0,1);
        send_packet(0,1,0,0,0,0,0,1,0,0,0,0,1);

        #1;

        if (window_done !== 1)
            $fatal(1, "FAIL: window_done");

        if (completed_http_count !== 3 ||
            completed_https_count !== 3 ||
            completed_dns_count !== 4 ||
            completed_telnet_count !== 2 ||
            completed_smtp_count !== 2 ||
            completed_ssh_count !== 2 ||
            completed_irc_count !== 2 ||
            completed_tcp_count !== 6 ||
            completed_udp_count !== 2 ||
            completed_dhcp_count !== 2 ||
            completed_icmp_count !== 2 ||
            completed_igmp_count !== 2 ||
            completed_ipv_count !== 10)
            $fatal(1, "FAIL: protocol feature counts");

        $display("HTTP=%0d HTTPS=%0d DNS=%0d TCP=%0d UDP=%0d IPv=%0d",
            completed_http_count, completed_https_count,
            completed_dns_count, completed_tcp_count,
            completed_udp_count, completed_ipv_count);

        $display("PASS: Protocol feature aggregation and completed counts");
        $finish;
    end

endmodule
