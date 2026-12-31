
`timescale 1ns / 1ps

module tb_lgbm_axi_lite_wrapper;

    reg clk = 0;
    reg resetn = 0;

    reg [7:0]  awaddr = 0;
    reg        awvalid = 0;
    wire       awready;

    reg [31:0] wdata = 0;
    reg [3:0]  wstrb = 4'b1111;
    reg        wvalid = 0;
    wire       wready;

    wire [1:0] bresp;
    wire       bvalid;
    reg        bready = 0;

    reg [7:0]  araddr = 0;
    reg        arvalid = 0;
    wire       arready;

    wire [31:0] rdata;
    wire [1:0]  rresp;
    wire        rvalid;
    reg         rready = 0;

    reg [31:0] read_value;
    integer i;

    // 100 MHz clock
    always #5 clk = ~clk;

    lgbm_axi_lite_wrapper dut (
        .s_axi_aclk(clk),
        .s_axi_aresetn(resetn),

        .s_axi_awaddr(awaddr),
        .s_axi_awvalid(awvalid),
        .s_axi_awready(awready),

        .s_axi_wdata(wdata),
        .s_axi_wstrb(wstrb),
        .s_axi_wvalid(wvalid),
        .s_axi_wready(wready),

        .s_axi_bresp(bresp),
        .s_axi_bvalid(bvalid),
        .s_axi_bready(bready),

        .s_axi_araddr(araddr),
        .s_axi_arvalid(arvalid),
        .s_axi_arready(arready),

        .s_axi_rdata(rdata),
        .s_axi_rresp(rresp),
        .s_axi_rvalid(rvalid),
        .s_axi_rready(rready)
    );

    // AXI write transaction
    task axi_write;
        input [7:0] address;
        input [31:0] data;
        begin
            @(negedge clk);
            awaddr = address;
            wdata = data;
            awvalid = 1;
            wvalid = 1;
            bready = 1;

            while (!(awready && wready))
                @(posedge clk);

            @(negedge clk);
            awvalid = 0;
            wvalid = 0;

            while (!bvalid)
                @(posedge clk);

            @(posedge clk);

            if (bresp != 0)
                $fatal(1, "AXI WRITE ERROR at address %h", address);

            @(negedge clk);
            bready = 0;
        end
    endtask

    // AXI read transaction
    task axi_read;
        input [7:0] address;
        output [31:0] data;
        begin
            @(negedge clk);
            araddr = address;
            arvalid = 1;
            rready = 1;

            while (!arready)
                @(posedge clk);

            @(negedge clk);
            arvalid = 0;

            while (!rvalid)
                @(posedge clk);

            data = rdata;

            if (rresp != 0)
                $fatal(1, "AXI READ ERROR at address %h", address);

            @(posedge clk);

            @(negedge clk);
            rready = 0;
        end
    endtask

    initial begin
        $display("==================================");
        $display(" AXI LIGHTGBM WRAPPER TEST START");
        $display("==================================");

        // Reset
        repeat (10) @(posedge clk);
        @(negedge clk);
        resetn = 1;

        // Test 1: Write 19 feature registers
        $display("TEST 1: Writing 19 feature words");

        for (i = 0; i < 19; i = i + 1)
            axi_write(i * 4, 32'd0);

        $display("PASS: Feature register writes");

        // Test 2: Read back feature register
        axi_read(8'h00, read_value);

        if (read_value !== 32'd0)
            $fatal(1, "Feature register readback FAILED");

        $display("PASS: Feature register readback");

        // Test 3: Start classifier
        $display("TEST 3: Starting classifier");

        axi_write(8'h4C, 32'h00000001);

        // Test 4: Wait for classifier completion
        $display("TEST 4: Waiting for classification");

        for (i = 0; i < 10000; i = i + 1) begin
            axi_read(8'h50, read_value);

            if (read_value[2])
                $fatal(1, "Classifier error reported");

            if (read_value[1])
                i = 10000;
        end

        if (!read_value[1])
            $fatal(1, "TIMEOUT: Classifier did not finish");

        $display("PASS: Classifier completed");

        // Test 5: Check prediction
        axi_read(8'h54, read_value);

        $display("Prediction = %0d", read_value[0]);

        if (read_value[0] !== 1'b1)
            $fatal(1, "Prediction mismatch");

        $display("PASS: Prediction matches expected BENIGN result");

        // Test 6: Check score
        axi_read(8'h58, read_value);

        $display("Score = %0d", $signed(read_value));

        if ($signed(read_value) !== 32'sd9578182)
            $fatal(1, "Score mismatch");

        $display("PASS: Score matches standalone RTL result");

        $display("==================================");
        $display(" ALL AXI WRAPPER TESTS PASSED");
        $display("==================================");

        $finish;
    end

endmodule
