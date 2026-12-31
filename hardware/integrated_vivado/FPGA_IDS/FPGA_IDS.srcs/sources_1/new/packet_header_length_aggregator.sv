module packet_header_length_aggregator (
    input  logic        clk,
    input  logic        reset,
    input  logic        packet_valid,
    input  logic [15:0] packet_header_length,

    output logic [15:0] completed_header_length_avg_x10,
    output logic        window_done
);

    logic [3:0] packet_count;
    logic [15:0] header_length_sum;
    logic [15:0] sum_next;

    always_comb begin
        sum_next = header_length_sum + packet_header_length;
    end

    always_ff @(posedge clk) begin
        if (reset) begin
            packet_count <= 0;
            header_length_sum <= 0;
            completed_header_length_avg_x10 <= 0;
            window_done <= 0;
        end else begin
            window_done <= 0;

            if (packet_valid) begin
                if (packet_count == 9) begin
                    completed_header_length_avg_x10 <= sum_next;
                    packet_count <= 0;
                    header_length_sum <= 0;
                    window_done <= 1;
                end else begin
                    header_length_sum <= sum_next;
                    packet_count <= packet_count + 1;
                end
            end
        end
    end

endmodule