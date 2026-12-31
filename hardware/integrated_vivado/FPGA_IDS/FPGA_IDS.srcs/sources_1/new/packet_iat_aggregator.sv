
module packet_iat_aggregator (
    input  logic        clk,
    input  logic        reset,
    input  logic        packet_valid,
    input  logic [31:0] timestamp,

    output logic [3:0]  packet_count,
    output logic [3:0]  iat_count,

    output logic [31:0] min_iat,
    output logic [31:0] max_iat,
    output logic [39:0] iat_sum,

    output logic [3:0]  completed_iat_count,
    output logic [31:0] completed_min_iat,
    output logic [31:0] completed_max_iat,
    output logic [39:0] completed_iat_sum,
    output logic [31:0] completed_avg_iat,

    output logic        window_done
);

    logic [31:0] previous_timestamp;
    logic [31:0] current_iat;
    logic        first_packet;

    logic [31:0] next_min_iat;
    logic [31:0] next_max_iat;
    logic [39:0] next_iat_sum;
    logic [3:0]  next_iat_count;

    always_comb begin
        // Official extractor semantics:
        // First packet IAT = 0.
        // Later packet IAT = current timestamp - previous timestamp.
        if (first_packet)
            current_iat = 0;
        else
            current_iat = timestamp - previous_timestamp;

        next_min_iat   = min_iat;
        next_max_iat   = max_iat;
        next_iat_sum   = iat_sum + current_iat;
        next_iat_count = iat_count + 1'b1;

        if (iat_count == 0) begin
            next_min_iat = current_iat;
            next_max_iat = current_iat;
        end
        else begin
            if (current_iat < min_iat)
                next_min_iat = current_iat;

            if (current_iat > max_iat)
                next_max_iat = current_iat;
        end
    end

    always_ff @(posedge clk) begin
        if (reset) begin
            packet_count        <= 0;
            iat_count           <= 0;

            previous_timestamp  <= 0;
            first_packet        <= 1'b1;

            min_iat             <= 32'hFFFFFFFF;
            max_iat             <= 0;
            iat_sum              <= 0;

            completed_iat_count <= 0;
            completed_min_iat   <= 0;
            completed_max_iat   <= 0;
            completed_iat_sum   <= 0;
            completed_avg_iat   <= 0;

            window_done         <= 0;
        end
        else begin
            window_done <= 0;

            if (packet_valid) begin
                previous_timestamp <= timestamp;
                first_packet       <= 1'b0;

                if (packet_count == 9) begin
                    packet_count <= 0;

                    completed_iat_count <= next_iat_count;
                    completed_min_iat   <= next_min_iat;
                    completed_max_iat   <= next_max_iat;
                    completed_iat_sum   <= next_iat_sum;

                    // Integer average of 10 packet-level IAT values.
                    completed_avg_iat <= next_iat_sum / 10;

                    window_done <= 1'b1;

                    // Reset window statistics only.
                    // Keep previous_timestamp and first_packet across windows.
                    iat_count <= 0;
                    iat_sum   <= 0;
                    min_iat   <= 32'hFFFFFFFF;
                    max_iat   <= 0;
                end
                else begin
                    packet_count <= packet_count + 1'b1;

                    iat_count <= next_iat_count;
                    iat_sum   <= next_iat_sum;
                    min_iat   <= next_min_iat;
                    max_iat   <= next_max_iat;
                end
            end
        end
    end

endmodule
