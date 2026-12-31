`timescale 1ns / 1ps

module lgbm_node_decode (
    input  wire [95:0] node_word,

    output wire        node_type,
    output wire [4:0]  feature_index,
    output wire [31:0] threshold_integer,
    output wire [12:0] left_child,
    output wire [12:0] right_child,
    output wire signed [31:0] leaf_value,
    output wire        default_left
);

    wire signed [20:0] leaf_raw;

    assign node_type        = node_word[95];
    assign feature_index    = node_word[94:90];
    assign threshold_integer = node_word[89:58];
    assign left_child       = node_word[57:45];
    assign right_child      = node_word[44:32];

    assign leaf_raw         = node_word[31:11];
    assign leaf_value       = {{11{leaf_raw[20]}}, leaf_raw};

    assign default_left     = node_word[10];

endmodule

