
`timescale 1ns / 1ps

module tb_packet_iat_aggregator;

    logic clk = 0;
    logic reset = 1;
    logic packet_valid = 0;
    logic [31:0] timestamp = 0;

    logic [3:0] packet_count;
    logic [3:0] iat_count;

    logic [31:0] min_iat;
    logic [31:0] max_iat;
    logic [39:0] iat_sum;

    logic [3:0] completed_iat_count;
    logic [31:0] completed_min_iat;
    logic [31:0] completed_max_iat;
    logic [39:0] completed_iat_sum;

    logic window_done;

    packet_iat_aggregator dut (
        .clk(clk),
        .reset(reset),
        .packet_valid(packet_valid),
        .timestamp(timestamp),

        .packet_count(packet_count),
        .iat_count(iat_count),

        .min_iat(min_iat),
        .max_iat(max_iat),
        .iat_sum(iat_sum),

        .completed_iat_count(completed_iat_count),
        .completed_min_iat(completed_min_iat),
        .completed_max_iat(completed_max_iat),
        .completed_iat_sum(completed_iat_sum),

        .window_done(window_done)
    );

    always #10 clk = ~clk;

    task send_packet(input logic [31:0] ts);
        begin
            @(negedge clk);
            packet_valid = 1;
            timestamp = ts;

            @(negedge clk);
            packet_valid = 0;
        end
    endtask

    initial begin
        $display("TESTBENCH STARTED");

        repeat (2) @(negedge clk);
        reset = 0;

        // 10 packets with 9 intervals:
        // 100, 200, 150, 250, 100, 300, 200, 150, 250
        send_packet(1000);
        send_packet(1100);
        send_packet(1300);
        send_packet(1450);
        send_packet(1700);
        send_packet(1800);
        send_packet(2100);
        send_packet(2300);
        send_packet(2450);
        send_packet(2700);

        @(negedge clk);

        if (completed_iat_count !== 9)
            $fatal(1, "FAIL: IAT count expected 9 got %0d",
                   completed_iat_count);

        if (completed_min_iat !== 100)
            $fatal(1, "FAIL: Min IAT expected 100 got %0d",
                   completed_min_iat);

        if (completed_max_iat !== 300)
            $fatal(1, "FAIL: Max IAT expected 300 got %0d",
                   completed_max_iat);

        if (completed_iat_sum !== 1700)
    $fatal(1, "FAIL: IAT sum expected 1700 got %0d",
           completed_iat_sum);

        if (packet_count !== 0)
            $fatal(1, "FAIL: packet_count should reset to 0");

        if (iat_count !== 0)
            $fatal(1, "FAIL: iat_count should reset to 0");

        if (window_done !== 0)
            $fatal(1, "FAIL: window_done should be a one-cycle pulse");

        $display("Completed IAT count = %0d", completed_iat_count);
        $display("Completed Min IAT   = %0d", completed_min_iat);
        $display("Completed Max IAT   = %0d", completed_max_iat);
        $display("Completed IAT Sum   = %0d", completed_iat_sum);

        $display("PASS: Timestamp / IAT aggregation");

        $finish;
    end

endmodule
