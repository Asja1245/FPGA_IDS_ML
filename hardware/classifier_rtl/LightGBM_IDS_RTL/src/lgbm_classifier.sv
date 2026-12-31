`timescale 1ns / 1ps

module lgbm_classifier (
    input  wire         clk,
    input  wire         rst,
    input  wire         start,
    input  wire [596:0] feature_bus,

    output reg          busy,
    output reg          done,
    output reg          prediction,
    output reg          error,
    output reg signed [28:0] final_score
);

    localparam IDLE      = 3'd0;
    localparam ROOT_REQ  = 3'd1;
    localparam ROOT_WAIT = 3'd2;
    localparam NODE_REQ  = 3'd3;
    localparam NODE_WAIT = 3'd4;
    localparam EVALUATE  = 3'd5;

    reg [2:0] state;

    reg [6:0] tree_index;
    reg [12:0] current_node;
    reg [596:0] feature_latched;

    reg signed [28:0] accumulator;

    wire node_en;
    wire root_en;

    wire [6:0] root_addr;
    wire [12:0] node_addr;

    wire [12:0] root_data;
    wire [95:0] node_data;

    assign root_en  = (state == ROOT_REQ);
    assign node_en  = (state == NODE_REQ);

    assign root_addr = tree_index;
    assign node_addr = current_node;

    lgbm_model_mem u_mem (
        .clk(clk),
        .node_en(node_en),
        .node_addr(node_addr),
        .node_data(node_data),
        .root_en(root_en),
        .root_addr(root_addr),
        .root_data(root_data)
    );

    wire node_type;
    wire [4:0] feature_index;
    wire [31:0] threshold_integer;
    wire [12:0] left_child;
    wire [12:0] right_child;
    wire signed [31:0] leaf_value;
    wire default_left;

    lgbm_node_decode u_decode (
        .node_word(node_data),
        .node_type(node_type),
        .feature_index(feature_index),
        .threshold_integer(threshold_integer),
        .left_child(left_child),
        .right_child(right_child),
        .leaf_value(leaf_value),
        .default_left(default_left)
    );

    wire signed [37:0] feature_value;
    wire feature_valid;

    lgbm_feature_select u_feature (
        .feature_bus(feature_latched),
        .feature_index(feature_index),
        .feature_value(feature_value),
        .valid(feature_valid)
    );

    wire signed [37:0] threshold_signed;
    wire go_left;

    assign threshold_signed = {6'b0, threshold_integer};
    assign go_left = (feature_value <= threshold_signed);

    wire signed [28:0] leaf_extended;
    wire signed [28:0] accumulated_next;

    assign leaf_extended = {{8{leaf_value[20]}}, leaf_value[20:0]};
    assign accumulated_next = accumulator + leaf_extended;

    always @(posedge clk) begin
        if (rst) begin
            state          <= IDLE;
            tree_index     <= 7'd0;
            current_node   <= 13'd0;
            feature_latched <= 597'd0;
            accumulator   <= 29'sd0;
            final_score   <= 29'sd0;
            prediction    <= 1'b0;
            busy          <= 1'b0;
            done          <= 1'b0;
            error         <= 1'b0;
        end
        else begin
            done <= 1'b0;

            case (state)

                IDLE: begin
                    busy <= 1'b0;

                    if (start) begin
                        feature_latched <= feature_bus;
                        accumulator <= 29'sd0;
                        tree_index <= 7'd0;
                        error <= 1'b0;
                        busy <= 1'b1;
                        state <= ROOT_REQ;
                    end
                end

                ROOT_REQ: begin
                    state <= ROOT_WAIT;
                end

                ROOT_WAIT: begin
                    current_node <= root_data;
                    state <= NODE_REQ;
                end

                NODE_REQ: begin
                    state <= NODE_WAIT;
                end

                NODE_WAIT: begin
                    state <= EVALUATE;
                end

                EVALUATE: begin

                    if (node_type == 1'b1) begin
                        if (tree_index == 7'd99) begin
                            final_score <= accumulated_next;
                            prediction <= (accumulated_next >= 0);
                            done <= 1'b1;
                            busy <= 1'b0;
                            state <= IDLE;
                        end
                        else begin
                            accumulator <= accumulated_next;
                            tree_index <= tree_index + 1'b1;
                            state <= ROOT_REQ;
                        end
                    end
                    else begin
                        if (!feature_valid) begin
                            error <= 1'b1;
                            busy <= 1'b0;
                            done <= 1'b1;
                            state <= IDLE;
                        end
                        else begin
                            if (go_left)
                                current_node <= left_child;
                            else
                                current_node <= right_child;

                            state <= NODE_REQ;
                        end
                    end
                end

                default: begin
                    state <= IDLE;
                    busy <= 1'b0;
                    error <= 1'b1;
                end

            endcase
        end
    end

endmodule
