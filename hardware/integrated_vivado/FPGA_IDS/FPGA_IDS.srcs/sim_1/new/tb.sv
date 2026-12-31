
`timescale 1ns / 1ps

module tb_packet_size_aggregator;

    logic clk = 0;
    logic reset = 1;
    logic packet_valid = 0;
    logic [15:0] packet_size = 0;

    logic [3:0] packet_count;
    logic [15:0] min_size;
    logic [15:0] max_size;
    logic [31:0] size_sum;
    logic [31:0] avg_size_x10;
    logic window_done;

    packet_size_aggregator dut (
        .clk(clk),
        .reset(reset),
        .packet_valid(packet_valid),
        .packet_size(packet_size),
        .packet_count(packet_count),
        .min_size(min_size),
        .max_size(max_size),
        .size_sum(size_sum),
        .avg_size_x10(avg_size_x10),
        .window_done(window_done)
    );

    always #5 clk = ~clk;

    task automatic send_packet(input logic [15:0] size);
        @(negedge clk);
        packet_valid = 1;
        packet_size = size;
        @(negedge clk);
        packet_valid = 0;
    endtask

    initial begin
        reset = 1;
        repeat (2) @(negedge clk);
        reset = 0;

        // Send sizes 100 through 190 in steps of 10
        for (int i = 0; i < 10; i++)
            send_packet(100 + i * 10);

        #1;

        if (min_size !== 100)
            $fatal(1, "FAIL: Min incorrect");

        if (max_size !== 190)
            $fatal(1, "FAIL: Max incorrect");

        if (avg_size_x10 !== 1450)
            $fatal(1, "FAIL: AVG x10 incorrect");

        if (packet_count !== 0)
            $fatal(1, "FAIL: Counter did not reset");

        if (window_done !== 1)
            $fatal(1, "FAIL: window_done not asserted");

        $display("PASS: Packet size aggregation");
        $display("Min=%0d Max=%0d Sum=%0d AVG_x10=%0d",
                 min_size, max_size, size_sum, avg_size_x10);

        $finish;
    end

endmodule
