
module packet_size_aggregator (
    input  logic        clk,
    input  logic        reset,
    input  logic        packet_valid,
    input  logic [15:0] packet_size,

    output logic [3:0]  packet_count,
    output logic [15:0] min_size,
    output logic [15:0] max_size,
    output logic [31:0] size_sum,
    output logic [31:0] avg_size_x10,
    output logic [47:0] completed_variance_q16,
    output logic [31:0] completed_std_q16,
    output logic        window_done
);

    logic [15:0] next_min;
    logic [15:0] next_max;

    logic [35:0] size_sq_sum;

    logic [63:0] sum_next;
    logic [63:0] sum_sq_next;
    logic [63:0] variance_numerator;
    logic [63:0] variance_q16_next;
    logic [63:0] std_radicand;
    logic [31:0] std_q16_next;

    // Integer square root.
    // Returns floor(sqrt(value)).
    // Binary search over the 32-bit result.
    function automatic logic [31:0] integer_sqrt64 (
        input logic [63:0] value
    );
        logic [63:0] root_work;
        logic [63:0] candidate;
        integer i;

        begin
            root_work = 0;

            for (i = 31; i >= 0; i = i - 1) begin
                candidate = root_work | (64'd1 << i);

                if ((candidate * candidate) <= value)
                    root_work = candidate;
            end

            integer_sqrt64 = root_work[31:0];
        end
    endfunction

    always_comb begin

        if (packet_count == 0) begin
            next_min = packet_size;
            next_max = packet_size;
        end
        else begin
            next_min = (packet_size < min_size)
                       ? packet_size : min_size;

            next_max = (packet_size > max_size)
                       ? packet_size : max_size;
        end

        // Include the current packet in the next sum.
        sum_next = {32'b0, size_sum} + packet_size;

        sum_sq_next = {28'b0, size_sq_sum}
                    + (64'(packet_size) * 64'(packet_size));

        // Sample variance for a 10-packet window:
        // variance = (10 * sum(x^2) - sum(x)^2) / 90
        variance_numerator =
            (64'd10 * sum_sq_next) - (sum_next * sum_next);

        // Q16 variance
        variance_q16_next =
            (variance_numerator * 64'd65536) / 64'd90;

        // Convert variance Q16 to std Q16:
        // sqrt(variance * 65536) = std * 65536
        std_radicand = variance_q16_next << 16;

        std_q16_next = integer_sqrt64(std_radicand);
    end

    always_ff @(posedge clk) begin

        if (reset) begin
            packet_count <= 0;
            min_size <= 0;
            max_size <= 0;
            size_sum <= 0;
            size_sq_sum <= 0;
            avg_size_x10 <= 0;
            completed_variance_q16 <= 0;
            completed_std_q16 <= 0;
            window_done <= 0;
        end
        else begin
            window_done <= 0;

            if (packet_valid) begin

                min_size <= next_min;
                max_size <= next_max;

                if (packet_count == 9) begin

                    avg_size_x10 <= sum_next[31:0];

                    completed_variance_q16 <=
                        variance_q16_next[47:0];

                    completed_std_q16 <=
                        std_q16_next;

                    packet_count <= 0;
                    size_sum <= 0;
                    size_sq_sum <= 0;

                    window_done <= 1;
                end
                else begin

                    size_sum <= sum_next[31:0];

                    size_sq_sum <= sum_sq_next[35:0];

                    packet_count <= packet_count + 1;
                end
            end
        end
    end

endmodule
