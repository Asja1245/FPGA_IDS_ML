module packet_rate_aggregator (
    input  logic        clk,
    input  logic        reset,
    input  logic        packet_valid,
    input  logic [31:0] timestamp,

    output logic [31:0] completed_window_duration,
    output logic        window_done
);

    logic [3:0] packet_count;

    logic [31:0] min_timestamp;
    logic [31:0] max_timestamp;

    logic [31:0] min_next;
    logic [31:0] max_next;

    always_comb begin
        min_next = min_timestamp;
        max_next = max_timestamp;

        if (timestamp < min_timestamp)
            min_next = timestamp;

        if (timestamp > max_timestamp)
            max_next = timestamp;
    end

    always_ff @(posedge clk) begin
        if (reset) begin
            packet_count              <= 0;
            min_timestamp             <= 0;
            max_timestamp             <= 0;
            completed_window_duration <= 0;
            window_done               <= 0;
        end
        else begin
            window_done <= 0;

            if (packet_valid) begin
                if (packet_count == 0) begin
                    min_timestamp <= timestamp;
                    max_timestamp <= timestamp;
                    packet_count  <= 1;
                end
                else if (packet_count == 9) begin
                    completed_window_duration <= max_next - min_next;

                    packet_count  <= 0;
                    min_timestamp <= 0;
                    max_timestamp <= 0;

                    window_done <= 1;
                end
                else begin
                    min_timestamp <= min_next;
                    max_timestamp <= max_next;
                    packet_count  <= packet_count + 1;
                end
            end
        end
    end

endmodule