
`timescale 1ns / 1ps

module tb_packet_window_controller;

    logic clk = 0;
    logic reset = 1;
    logic packet_valid = 0;

    logic [3:0] packet_count;
    logic window_done;

    packet_window_controller dut (
        .clk(clk),
        .reset(reset),
        .packet_valid(packet_valid),
        .packet_count(packet_count),
        .window_done(window_done)
    );

    always #5 clk = ~clk;

    initial begin
        // Reset
        reset = 1;
        repeat (2) @(negedge clk);
        reset = 0;

        // Send first 9 packets
        repeat (9) begin
            @(negedge clk);
            packet_valid = 1;
            @(negedge clk);
            packet_valid = 0;
        end

        if (packet_count !== 9)
            $fatal(1, "FAIL: Count should be 9");

        if (window_done !== 0)
            $fatal(1, "FAIL: window_done early");

        // Send 10th packet
        @(negedge clk);
        packet_valid = 1;
        @(negedge clk);
        packet_valid = 0;

        if (packet_count !== 0)
            $fatal(1, "FAIL: Counter did not reset");

        if (window_done !== 1)
            $fatal(1, "FAIL: window_done not asserted");

        // Check pulse clears
        @(negedge clk);

        if (window_done !== 0)
            $fatal(1, "FAIL: window_done not one-cycle");

        $display("PASS: 10-packet window controller");
        $finish;
    end

endmodule
