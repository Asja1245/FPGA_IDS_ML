
module protocol_feature_aggregator (
    input  logic clk,
    input  logic reset,
    input  logic packet_valid,

    // Protocol indicators for each accepted packet
    input  logic http_flag,
    input  logic https_flag,
    input  logic dns_flag,
    input  logic telnet_flag,
    input  logic smtp_flag,
    input  logic ssh_flag,
    input  logic irc_flag,
    input  logic tcp_flag,
    input  logic udp_flag,
    input  logic dhcp_flag,
    input  logic icmp_flag,
    input  logic igmp_flag,
    input  logic ipv_flag,

    output logic [3:0] packet_count,

    // Running counts
    output logic [3:0] http_count,
    output logic [3:0] https_count,
    output logic [3:0] dns_count,
    output logic [3:0] telnet_count,
    output logic [3:0] smtp_count,
    output logic [3:0] ssh_count,
    output logic [3:0] irc_count,
    output logic [3:0] tcp_count,
    output logic [3:0] udp_count,
    output logic [3:0] dhcp_count,
    output logic [3:0] icmp_count,
    output logic [3:0] igmp_count,
    output logic [3:0] ipv_count,

    // Completed-window counts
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

    output logic window_done
);

always_ff @(posedge clk) begin
    if (reset) begin
        packet_count <= 0;

        http_count <= 0;
        https_count <= 0;
        dns_count <= 0;
        telnet_count <= 0;
        smtp_count <= 0;
        ssh_count <= 0;
        irc_count <= 0;
        tcp_count <= 0;
        udp_count <= 0;
        dhcp_count <= 0;
        icmp_count <= 0;
        igmp_count <= 0;
        ipv_count <= 0;

        completed_http_count <= 0;
        completed_https_count <= 0;
        completed_dns_count <= 0;
        completed_telnet_count <= 0;
        completed_smtp_count <= 0;
        completed_ssh_count <= 0;
        completed_irc_count <= 0;
        completed_tcp_count <= 0;
        completed_udp_count <= 0;
        completed_dhcp_count <= 0;
        completed_icmp_count <= 0;
        completed_igmp_count <= 0;
        completed_ipv_count <= 0;

        window_done <= 0;
    end
    else begin
        window_done <= 0;

        if (packet_valid) begin

            if (packet_count == 9) begin

                completed_http_count <= http_count + http_flag;
                completed_https_count <= https_count + https_flag;
                completed_dns_count <= dns_count + dns_flag;
                completed_telnet_count <= telnet_count + telnet_flag;
                completed_smtp_count <= smtp_count + smtp_flag;
                completed_ssh_count <= ssh_count + ssh_flag;
                completed_irc_count <= irc_count + irc_flag;
                completed_tcp_count <= tcp_count + tcp_flag;
                completed_udp_count <= udp_count + udp_flag;
                completed_dhcp_count <= dhcp_count + dhcp_flag;
                completed_icmp_count <= icmp_count + icmp_flag;
                completed_igmp_count <= igmp_count + igmp_flag;
                completed_ipv_count <= ipv_count + ipv_flag;

                packet_count <= 0;

                http_count <= 0;
                https_count <= 0;
                dns_count <= 0;
                telnet_count <= 0;
                smtp_count <= 0;
                ssh_count <= 0;
                irc_count <= 0;
                tcp_count <= 0;
                udp_count <= 0;
                dhcp_count <= 0;
                icmp_count <= 0;
                igmp_count <= 0;
                ipv_count <= 0;

                window_done <= 1;
            end
            else begin
                packet_count <= packet_count + 1;

                if (http_flag)  http_count  <= http_count  + 1;
                if (https_flag) https_count <= https_count + 1;
                if (dns_flag)   dns_count   <= dns_count   + 1;
                if (telnet_flag) telnet_count <= telnet_count + 1;
                if (smtp_flag)  smtp_count  <= smtp_count  + 1;
                if (ssh_flag)   ssh_count   <= ssh_count   + 1;
                if (irc_flag)   irc_count   <= irc_count   + 1;
                if (tcp_flag)   tcp_count   <= tcp_count   + 1;
                if (udp_flag)   udp_count   <= udp_count   + 1;
                if (dhcp_flag)  dhcp_count  <= dhcp_count  + 1;
                if (icmp_flag)  icmp_count  <= icmp_count  + 1;
                if (igmp_flag)  igmp_count  <= igmp_count  + 1;
                if (ipv_flag)   ipv_count   <= ipv_count   + 1;
            end
        end
    end
end

endmodule
