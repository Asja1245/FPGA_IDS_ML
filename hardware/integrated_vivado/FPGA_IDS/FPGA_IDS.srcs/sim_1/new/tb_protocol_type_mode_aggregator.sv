
`timescale 1ns / 1ps

module tb_protocol_type_mode_aggregator;

    logic clk = 0;
    logic reset = 1;
    logic packet_valid = 0;
    logic [5:0] protocol_type = 0;

    logic [5:0] completed_protocol_type;
    logic window_done;

    protocol_type_mode_aggregator dut (
        .clk(clk),
        .reset(reset),
        .packet_valid(packet_valid),
        .protocol_type(protocol_type),
        .completed_protocol_type(completed_protocol_type),
        .window_done(window_done)
    );

    always #10 clk = ~clk;

    task send_packet(input logic [5:0] proto);
        begin
            @(negedge clk);
            packet_valid = 1;
            protocol_type = proto;

            @(negedge clk);
            packet_valid = 0;
        end
    endtask

    initial begin
        $display("TESTBENCH STARTED");

        repeat (2) @(negedge clk);
        reset = 0;

        // =====================================
        // TEST 1: Protocol 17 is the clear mode
        // =====================================

        send_packet(6);
        send_packet(17);
        send_packet(17);
        send_packet(2);
        send_packet(17);
        send_packet(1);
        send_packet(17);
        send_packet(6);
        send_packet(47);
        send_packet(17);

        #1;

        if (window_done !== 1)
            $fatal(1, "FAIL: First window_done missing");

        if (completed_protocol_type !== 17)
            $fatal(1, "FAIL: Mode should be protocol 17");

        $display("PASS: Protocol mode 17");

        // =====================================
        // TEST 2: Tie -> smallest value wins
        // =====================================

        send_packet(6);
        send_packet(17);
        send_packet(6);
        send_packet(17);
        send_packet(2);
        send_packet(1);
        send_packet(47);
        send_packet(2);
        send_packet(1);
        send_packet(47);

        #1;

        if (window_done !== 1)
            $fatal(1, "FAIL: Second window_done missing");

        if (completed_protocol_type !== 1)
            $fatal(1, "FAIL: Tie-break should select protocol 1");

        $display("PASS: Tie-break selects smallest mode");

        // =====================================
        // TEST 3: Reset clears completed output
        // =====================================

        @(negedge clk);
        reset = 1;

        @(posedge clk);
        #1;

        if (completed_protocol_type !== 0 || window_done !== 0)
            $fatal(1, "FAIL: Reset did not clear outputs");

        $display("PASS: Reset clears protocol mode");

        @(negedge clk);
        reset = 0;

        $display("PASS: Protocol mode aggregator tests complete");

        $finish;
    end

endmodule
