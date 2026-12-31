
`timescale 1ns / 1ps

module tb_packet_flag_aggregator;

    logic clk = 0;
    logic reset = 1;
    logic packet_valid = 0;

    logic fin_flag = 0;
    logic syn_flag = 0;
    logic rst_flag = 0;
    logic psh_flag = 0;
    logic ack_flag = 0;
    logic ece_flag = 0;
    logic cwr_flag = 0;

    logic [3:0] packet_count;

    logic [3:0] fin_count, syn_count, rst_count;
    logic [3:0] psh_count, ack_count, ece_count, cwr_count;

    logic [3:0] completed_fin_count;
    logic [3:0] completed_syn_count;
    logic [3:0] completed_rst_count;
    logic [3:0] completed_psh_count;
    logic [3:0] completed_ack_count;
    logic [3:0] completed_ece_count;
    logic [3:0] completed_cwr_count;

    logic window_done;

    packet_flag_aggregator dut (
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

        .packet_count(packet_count),

        .fin_count(fin_count),
        .syn_count(syn_count),
        .rst_count(rst_count),
        .psh_count(psh_count),
        .ack_count(ack_count),
        .ece_count(ece_count),
        .cwr_count(cwr_count),

        .completed_fin_count(completed_fin_count),
        .completed_syn_count(completed_syn_count),
        .completed_rst_count(completed_rst_count),
        .completed_psh_count(completed_psh_count),
        .completed_ack_count(completed_ack_count),
        .completed_ece_count(completed_ece_count),
        .completed_cwr_count(completed_cwr_count),

        .window_done(window_done)
    );

    always #5 clk = ~clk;

    task send_packet(
        input logic fin,
        input logic syn,
        input logic rst,
        input logic psh,
        input logic ack,
        input logic ece,
        input logic cwr
    );
        begin
            @(negedge clk);

            packet_valid = 1;

            fin_flag = fin;
            syn_flag = syn;
            rst_flag = rst;
            psh_flag = psh;
            ack_flag = ack;
            ece_flag = ece;
            cwr_flag = cwr;

            @(negedge clk);

            packet_valid = 0;

            fin_flag = 0;
            syn_flag = 0;
            rst_flag = 0;
            psh_flag = 0;
            ack_flag = 0;
            ece_flag = 0;
            cwr_flag = 0;
        end
    endtask

    initial begin

        repeat (2) @(negedge clk);
        reset = 0;

        send_packet(0,1,0,0,1,0,0);
        send_packet(0,1,0,0,1,0,0);
        send_packet(1,0,0,0,1,0,0);
        send_packet(0,0,1,0,1,0,0);
        send_packet(0,1,0,1,1,0,0);
        send_packet(0,0,0,0,1,1,0);
        send_packet(0,0,0,0,1,0,1);
        send_packet(1,0,0,0,1,0,0);
        send_packet(0,1,0,0,1,0,0);
        send_packet(0,0,1,0,1,0,0);

        #1;

        $display("window_done=%0d", window_done);

        $display("Completed FIN=%0d SYN=%0d RST=%0d PSH=%0d ACK=%0d ECE=%0d CWR=%0d",
            completed_fin_count,
            completed_syn_count,
            completed_rst_count,
            completed_psh_count,
            completed_ack_count,
            completed_ece_count,
            completed_cwr_count
        );

        if (window_done !== 1)
            $fatal(1, "FAIL: window_done");

        if (completed_fin_count !== 2 ||
            completed_syn_count !== 4 ||
            completed_rst_count !== 2 ||
            completed_psh_count !== 1 ||
            completed_ack_count !== 10 ||
            completed_ece_count !== 1 ||
            completed_cwr_count !== 1)
            $fatal(1, "FAIL: Incorrect completed flag counts");

        $display("PASS: Flag aggregation and completed counts retained");

        $finish;
    end

endmodule
