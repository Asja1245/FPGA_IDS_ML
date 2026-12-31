`timescale 1ns / 1ps

module tb_lgbm_classifier;

    reg clk = 0;
    reg rst = 1;
    reg start = 0;
    reg [596:0] feature_bus = 597'd0;

    wire busy;
    wire done;
    wire prediction;
    wire error;
    wire signed [28:0] final_score;

    integer cycle_count;
    reg completed;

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

    always #5 clk = ~clk;

    initial begin
        $display("===== LightGBM Classifier RTL Test =====");

        repeat (4) @(negedge clk);
        rst = 0;

        @(negedge clk);
        feature_bus = 597'd0;
        start = 1;

        @(negedge clk);
        start = 0;

        completed = 0;
        cycle_count = 0;

        while (!completed && cycle_count < 20000) begin
            @(posedge clk);
            cycle_count = cycle_count + 1;

            if (done === 1'b1)
                completed = 1;
        end

        #1;

        if (!completed) begin
            $display("FAIL: Timeout waiting for classifier");
            $display("DEBUG state=%0d tree=%0d node=%0d",
                     dut.state, dut.tree_index, dut.current_node);
            $display("DEBUG node_data=%h root_data=%h",
                     dut.node_data, dut.root_data);
            $display("DEBUG node_type=%b feature_index=%0d valid=%b",
                     dut.node_type, dut.feature_index, dut.feature_valid);
            $display("DEBUG accumulator=%0d busy=%b done=%b error=%b",
                     dut.accumulator, busy, done, error);
        end
        else if (error) begin
            $display("FAIL: Classifier asserted error");
        end
        else begin
            $display("PASS: Classifier completed");
            $display("Prediction = %0d", prediction);
            $display("Final score = %0d", final_score);
            $display("Cycles = %0d", cycle_count);
        end

        $display("===== Test Finished =====");
        $finish;
    end

endmodule
