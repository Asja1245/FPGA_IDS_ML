`timescale 1ns / 1ps

module lgbm_model_mem (
    input  wire        clk,

    input  wire        node_en,
    input  wire [12:0] node_addr,
    output reg  [95:0] node_data,

    input  wire        root_en,
    input  wire [6:0]  root_addr,
    output reg  [12:0] root_data
);

    reg [95:0] node_mem [0:6099];
    reg [12:0] root_mem [0:99];

   initial begin
    $readmemh("C:/FPGA_IDS/LightGBM_IDS_RTL/mem/nodes_96bit.hex", node_mem);
    $readmemh("C:/FPGA_IDS/LightGBM_IDS_RTL/mem/tree_roots.hex", root_mem);
   end
 
   always @(posedge clk) begin
        if (node_en)
            node_data <= node_mem[node_addr];

        if (root_en)
            root_data <= root_mem[root_addr];
    end

endmodule
