
module packet_flag_aggregator (
    input  logic clk,
    input  logic reset,
    input  logic packet_valid,

    input  logic fin_flag,
    input  logic syn_flag,
    input  logic rst_flag,
    input  logic psh_flag,
    input  logic ack_flag,
    input  logic ece_flag,
    input  logic cwr_flag,

    output logic [3:0] packet_count,

    output logic [3:0] fin_count,
    output logic [3:0] syn_count,
    output logic [3:0] rst_count,
    output logic [3:0] psh_count,
    output logic [3:0] ack_count,
    output logic [3:0] ece_count,
    output logic [3:0] cwr_count,

    output logic [3:0] completed_fin_count,
    output logic [3:0] completed_syn_count,
    output logic [3:0] completed_rst_count,
    output logic [3:0] completed_psh_count,
    output logic [3:0] completed_ack_count,
    output logic [3:0] completed_ece_count,
    output logic [3:0] completed_cwr_count,

    output logic window_done
);

always_ff @(posedge clk) begin
    if (reset) begin
        packet_count <= 0;

        fin_count <= 0;
        syn_count <= 0;
        rst_count <= 0;
        psh_count <= 0;
        ack_count <= 0;
        ece_count <= 0;
        cwr_count <= 0;

        completed_fin_count <= 0;
        completed_syn_count <= 0;
        completed_rst_count <= 0;
        completed_psh_count <= 0;
        completed_ack_count <= 0;
        completed_ece_count <= 0;
        completed_cwr_count <= 0;

        window_done <= 0;
    end
    else begin
        window_done <= 0;

        if (packet_valid) begin

            if (packet_count == 9) begin

                completed_fin_count <= fin_count + fin_flag;
                completed_syn_count <= syn_count + syn_flag;
                completed_rst_count <= rst_count + rst_flag;
                completed_psh_count <= psh_count + psh_flag;
                completed_ack_count <= ack_count + ack_flag;
                completed_ece_count <= ece_count + ece_flag;
                completed_cwr_count <= cwr_count + cwr_flag;

                packet_count <= 0;

                fin_count <= 0;
                syn_count <= 0;
                rst_count <= 0;
                psh_count <= 0;
                ack_count <= 0;
                ece_count <= 0;
                cwr_count <= 0;

                window_done <= 1;
            end
            else begin
                packet_count <= packet_count + 1;

                if (fin_flag) fin_count <= fin_count + 1;
                if (syn_flag) syn_count <= syn_count + 1;
                if (rst_flag) rst_count <= rst_count + 1;
                if (psh_flag) psh_count <= psh_count + 1;
                if (ack_flag) ack_count <= ack_count + 1;
                if (ece_flag) ece_count <= ece_count + 1;
                if (cwr_flag) cwr_count <= cwr_count + 1;
            end
        end
    end
end

endmodule
