`timescale 1ns / 1ps

module tb_lgbm_classifier_vectors;

    reg clk;
    reg rst;
    reg start;
    reg [596:0] feature_bus;

    wire busy;
    wire done;
    wire prediction;
    wire error;
    wire signed [28:0] final_score;

    // Ten test vectors
    reg [596:0] vector_mem [0:99];
    reg [31:0] expected_score_mem [0:99];
    reg expected_prediction_mem [0:99];

    integer i;
    integer cycles;
    integer pass_count;
    integer fail_count;

    localparam MAX_CYCLES = 20000;

    lgbm_classifier dut (
        .clk(clk),
        .rst(rst),
        .start(start),
        .feature_bus(feature_bus),
        .busy(busy),
        .done(done),
        .prediction(prediction),
        .error(error),
        .final_score(final_score)
    );

    // 100 MHz clock
    initial clk = 0;
    always #5 clk = ~clk;

    initial begin

        $display("==============================================");
        $display(" LIGHTGBM 10-VECTOR RTL EQUIVALENCE TEST");
        $display("==============================================");

        $readmemh("C:/FPGA_IDS/LightGBM_IDS_RTL/mem/feature_bus.hex", vector_mem);
        $readmemh("C:/FPGA_IDS/LightGBM_IDS_RTL/mem/expected_score.hex", expected_score_mem);
        $readmemh("C:/FPGA_IDS/LightGBM_IDS_RTL/mem/expected_prediction.hex", expected_prediction_mem);

        rst = 1;
        start = 0;
        feature_bus = 0;

        pass_count = 0;
        fail_count = 0;

        repeat (5) @(negedge clk);

        rst = 0;

        repeat (2) @(negedge clk);

        for (i = 0; i < 100; i = i + 1) begin

            $display("----------------------------------------------");
            $display("TEST VECTOR %0d", i);

            feature_bus = vector_mem[i];

            // Start pulse away from active clock edge.
            @(negedge clk);
            start = 1;

            @(negedge clk);
            start = 0;

            // Wait for completion with timeout.
            cycles = 0;

            while (done !== 1'b1 && cycles < MAX_CYCLES) begin
                @(posedge clk);
                #1;
                cycles = cycles + 1;
            end

            if (cycles >= MAX_CYCLES) begin

                $display("FAIL: Vector %0d TIMEOUT", i);
                fail_count = fail_count + 1;

            end else if (error !== 1'b0) begin

                $display("FAIL: Vector %0d RTL ERROR asserted", i);
                $display("RTL score = %0d", $signed(final_score));
                fail_count = fail_count + 1;

            end else begin

                $display("Expected prediction = %0d",
                         expected_prediction_mem[i]);

                $display("RTL prediction      = %0d",
                         prediction);

                $display("Expected score      = %0d",
                         $signed(expected_score_mem[i]));

                $display("RTL score           = %0d",
                         $signed(final_score));

                $display("RTL cycles           = %0d",
                         cycles);

                // Compare the exact 29-bit score.
                // Expected score is stored as a 32-bit two's-complement word.
                if (
                    prediction === expected_prediction_mem[i] &&
                    final_score === expected_score_mem[i][28:0]
                ) begin

                    $display("PASS: Vector %0d", i);
                    pass_count = pass_count + 1;

                end else begin

                    $display("FAIL: Vector %0d MISMATCH", i);
                    fail_count = fail_count + 1;

                end

            end

            // Allow classifier to return to IDLE before next sample.
            repeat (3) @(negedge clk);

        end

        $display("==============================================");
        $display(" RTL VECTOR TEST SUMMARY");
        $display("==============================================");

        $display("Total vectors = 100");
        $display("Passed        = %0d", pass_count);
        $display("Failed        = %0d", fail_count);

        if (fail_count == 0) begin
            $display("PASS: ALL 10 RTL VECTORS MATCH PYTHON");
        end else begin
            $display("FAIL: RTL AND PYTHON DIFFER");
        end

        $display("==============================================");

        $finish;

    end

endmodule
