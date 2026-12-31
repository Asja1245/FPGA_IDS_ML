
`timescale 1ns / 1ps

module lgbm_axi_lite_wrapper (
    input  wire        s_axi_aclk,
    input  wire        s_axi_aresetn,

    // AXI4-Lite Write Address
    input  wire [7:0]  s_axi_awaddr,
    input  wire        s_axi_awvalid,
    output wire        s_axi_awready,

    // AXI4-Lite Write Data
    input  wire [31:0] s_axi_wdata,
    input  wire [3:0]  s_axi_wstrb,
    input  wire        s_axi_wvalid,
    output wire        s_axi_wready,

    // AXI4-Lite Write Response
    output reg  [1:0]  s_axi_bresp,
    output reg         s_axi_bvalid,
    input  wire        s_axi_bready,

    // AXI4-Lite Read Address
    input  wire [7:0]  s_axi_araddr,
    input  wire        s_axi_arvalid,
    output wire        s_axi_arready,

    // AXI4-Lite Read Data
    output reg  [31:0] s_axi_rdata,
    output reg  [1:0]  s_axi_rresp,
    output reg         s_axi_rvalid,
    input  wire        s_axi_rready
);

    // --------------------------------------------------------
    // Register map
    // --------------------------------------------------------
    // 0x00 - 0x48 : Feature words 0..18 (write)
    // 0x4C        : Control (bit 0 = start)
    // 0x50        : Status (bit 0 busy, bit 1 done, bit 2 error)
    // 0x54        : Prediction (bit 0)
    // 0x58        : Final score (signed 29-bit, sign extended)
    //
    // Feature vector packing:
    // Word 0  -> feature_bus[31:0]
    // Word 1  -> feature_bus[63:32]
    // ...
    // Word 17 -> feature_bus[575:544]
    // Word 18 -> feature_bus[596:576] (21 valid bits)

    reg [31:0] feature_regs [0:18];

    wire [596:0] feature_bus;

    genvar i;
    generate
        for (i = 0; i < 18; i = i + 1) begin : GEN_FEATURE_WORDS
            assign feature_bus[i*32 +: 32] = feature_regs[i];
        end
    endgenerate

    assign feature_bus[596:576] = feature_regs[18][20:0];

    // --------------------------------------------------------
    // AXI write address/data buffering
    // --------------------------------------------------------

    reg [7:0]  awaddr_hold;
    reg [31:0] wdata_hold;
    reg [3:0]  wstrb_hold;

    reg aw_pending;
    reg w_pending;

    wire aw_handshake = s_axi_awvalid && s_axi_awready;
    wire w_handshake  = s_axi_wvalid  && s_axi_wready;

    assign s_axi_awready = !aw_pending && !s_axi_bvalid;
    assign s_axi_wready  = !w_pending  && !s_axi_bvalid;

    wire write_commit =
        (aw_pending || aw_handshake) &&
        (w_pending  || w_handshake)  &&
        !s_axi_bvalid;

    wire [7:0] write_addr =
        aw_pending ? awaddr_hold : s_axi_awaddr;

    wire [31:0] write_data =
        w_pending ? wdata_hold : s_axi_wdata;

    wire [3:0] write_strb =
        w_pending ? wstrb_hold : s_axi_wstrb;

    // --------------------------------------------------------
    // Classifier control and result
    // --------------------------------------------------------

    reg start_pulse;

    wire classifier_busy;
    wire classifier_done;
    wire classifier_prediction;
    wire classifier_error;
    wire signed [28:0] classifier_score;

    reg done_sticky;
    reg error_sticky;

    lgbm_classifier u_classifier (
        .clk        (s_axi_aclk),
        .rst        (!s_axi_aresetn),
        .start      (start_pulse),
        .feature_bus (feature_bus),

        .busy       (classifier_busy),
        .done       (classifier_done),
        .prediction (classifier_prediction),
        .error      (classifier_error),
        .final_score(classifier_score)
    );

    // --------------------------------------------------------
    // AXI write logic
    // --------------------------------------------------------

    integer k;

    always @(posedge s_axi_aclk) begin
        if (!s_axi_aresetn) begin
            awaddr_hold <= 8'd0;
            wdata_hold  <= 32'd0;
            wstrb_hold  <= 4'd0;

            aw_pending <= 1'b0;
            w_pending  <= 1'b0;

            s_axi_bvalid <= 1'b0;
            s_axi_bresp  <= 2'b00;

            start_pulse <= 1'b0;
            done_sticky <= 1'b0;
            error_sticky <= 1'b0;

            for (k = 0; k < 19; k = k + 1)
                feature_regs[k] <= 32'd0;
        end
        else begin
            start_pulse <= 1'b0;

            // Capture address and data independently.
            if (aw_handshake) begin
                awaddr_hold <= s_axi_awaddr;
                aw_pending <= 1'b1;
            end

            if (w_handshake) begin
                wdata_hold <= s_axi_wdata;
                wstrb_hold <= s_axi_wstrb;
                w_pending <= 1'b1;
            end

            // Commit once both address and data are available.
            if (write_commit) begin
                aw_pending <= 1'b0;
                w_pending  <= 1'b0;

                s_axi_bvalid <= 1'b1;
                s_axi_bresp  <= 2'b00; // OKAY

                if (write_addr <= 8'h48 &&
                    write_addr[1:0] == 2'b00) begin

                    for (k = 0; k < 4; k = k + 1) begin
                        if (write_strb[k])
                            feature_regs[write_addr[7:2]][k*8 +: 8]
                                <= write_data[k*8 +: 8];
                    end
                end
                else if (write_addr == 8'h4C) begin
                    if (write_strb[0] && write_data[0]) begin
                        if (!classifier_busy) begin
                            start_pulse <= 1'b1;
                            done_sticky <= 1'b0;
                            error_sticky <= 1'b0;
                        end
                    end
                end
                else begin
                    // Unsupported write address.
                    s_axi_bresp <= 2'b10; // SLVERR
                end
            end

            if (s_axi_bvalid && s_axi_bready)
                s_axi_bvalid <= 1'b0;

            // Latch one-cycle classifier completion.
            if (classifier_done)
                done_sticky <= 1'b1;

            if (classifier_error)
                error_sticky <= 1'b1;
        end
    end

    // --------------------------------------------------------
    // AXI read logic
    // --------------------------------------------------------

    assign s_axi_arready = !s_axi_rvalid;

    always @(posedge s_axi_aclk) begin
        if (!s_axi_aresetn) begin
            s_axi_rdata  <= 32'd0;
            s_axi_rresp  <= 2'b00;
            s_axi_rvalid <= 1'b0;
        end
        else begin
            if (s_axi_rvalid && s_axi_rready)
                s_axi_rvalid <= 1'b0;

            if (s_axi_arvalid && s_axi_arready) begin
                s_axi_rvalid <= 1'b1;
                s_axi_rresp  <= 2'b00;

                case (s_axi_araddr)

                    8'h50: begin
                        s_axi_rdata <= {
                            29'd0,
                            error_sticky,
                            done_sticky,
                            classifier_busy
                        };
                    end

                    8'h54: begin
                        s_axi_rdata <= {
                            31'd0,
                            classifier_prediction
                        };
                    end

                    8'h58: begin
                        s_axi_rdata <= {
                            {3{classifier_score[28]}},
                            classifier_score
                        };
                    end

                    8'h4C: begin
                        s_axi_rdata <= 32'd0;
                    end

                    default: begin
                        if (s_axi_araddr <= 8'h48 &&
                            s_axi_araddr[1:0] == 2'b00) begin

                            s_axi_rdata <=
                                feature_regs[s_axi_araddr[7:2]];
                        end
                        else begin
                            s_axi_rdata <= 32'd0;
                            s_axi_rresp <= 2'b10; // SLVERR
                        end
                    end

                endcase
            end
        end
    end

endmodule
