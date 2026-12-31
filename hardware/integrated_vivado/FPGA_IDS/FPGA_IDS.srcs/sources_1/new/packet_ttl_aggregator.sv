
module packet_ttl_aggregator (
    input  logic       clk,
    input  logic       reset,
    input  logic       packet_valid,
    input  logic [7:0] packet_ttl,

    output logic [11:0] completed_ttl_avg_x10,
    output logic        window_done
);

    logic [3:0] packet_count;
    logic [11:0] ttl_sum;
    logic [11:0] sum_next;

    // Include current packet TTL in the running sum.
    always_comb begin
        sum_next = ttl_sum + {4'b0, packet_ttl};
    end

    always_ff @(posedge clk) begin

        if (reset) begin
            packet_count <= 0;
            ttl_sum <= 0;
            completed_ttl_avg_x10 <= 0;
            window_done <= 0;
        end
        else begin
            window_done <= 0;

            if (packet_valid) begin

                if (packet_count == 9) begin

                    // For 10 packets:
                    // sum = mean * 10
                    // Therefore this sum is the mean scaled by 10.
                    completed_ttl_avg_x10 <= sum_next;

                    packet_count <= 0;
                    ttl_sum <= 0;

                    window_done <= 1;
                end
                else begin

                    ttl_sum <= sum_next;
                    packet_count <= packet_count + 1;

                end
            end
        end
    end

endmodule
