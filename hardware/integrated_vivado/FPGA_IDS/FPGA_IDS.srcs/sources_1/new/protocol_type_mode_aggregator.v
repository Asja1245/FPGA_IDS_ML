

module protocol_type_mode_aggregator (
    input logic clk,
    input logic reset,
    input logic packet_valid,
    input logic [5:0] protocol_type,

    output logic [5:0] completed_protocol_type,
    output logic window_done
);

    logic [3:0] count_0;
    logic [3:0] count_1;
    logic [3:0] count_2;
    logic [3:0] count_6;
    logic [3:0] count_17;
    logic [3:0] count_47;

    logic [3:0] next_count_0;
    logic [3:0] next_count_1;
    logic [3:0] next_count_2;
    logic [3:0] next_count_6;
    logic [3:0] next_count_17;
    logic [3:0] next_count_47;

    logic [3:0] packet_count;

    always_comb begin
        next_count_0  = count_0;
        next_count_1  = count_1;
        next_count_2  = count_2;
        next_count_6  = count_6;
        next_count_17 = count_17;
        next_count_47 = count_47;

        case (protocol_type)
            0:  next_count_0  = count_0  + 1'b1;
            1:  next_count_1  = count_1  + 1'b1;
            2:  next_count_2  = count_2  + 1'b1;
            6:  next_count_6  = count_6  + 1'b1;
            17: next_count_17 = count_17 + 1'b1;
            47: next_count_47 = count_47 + 1'b1;
            default: ;
        endcase
    end

    always_ff @(posedge clk) begin
        if (reset) begin
            packet_count <= 0;

            count_0  <= 0;
            count_1  <= 0;
            count_2  <= 0;
            count_6  <= 0;
            count_17 <= 0;
            count_47 <= 0;

            completed_protocol_type <= 0;
            window_done <= 0;
        end
        else begin
            window_done <= 0;

            if (packet_valid) begin
                if (packet_count == 9) begin
                    packet_count <= 0;

                    count_0  <= 0;
                    count_1  <= 0;
                    count_2  <= 0;
                    count_6  <= 0;
                    count_17 <= 0;
                    count_47 <= 0;

                    if (next_count_0 >= next_count_1 &&
                        next_count_0 >= next_count_2 &&
                        next_count_0 >= next_count_6 &&
                        next_count_0 >= next_count_17 &&
                        next_count_0 >= next_count_47)
                        completed_protocol_type <= 0;
                    else if (next_count_1 >= next_count_2 &&
                             next_count_1 >= next_count_6 &&
                             next_count_1 >= next_count_17 &&
                             next_count_1 >= next_count_47)
                        completed_protocol_type <= 1;
                    else if (next_count_2 >= next_count_6 &&
                             next_count_2 >= next_count_17 &&
                             next_count_2 >= next_count_47)
                        completed_protocol_type <= 2;
                    else if (next_count_6 >= next_count_17 &&
                             next_count_6 >= next_count_47)
                        completed_protocol_type <= 6;
                    else if (next_count_17 >= next_count_47)
                        completed_protocol_type <= 17;
                    else
                        completed_protocol_type <= 47;

                    window_done <= 1;
                end
                else begin
                    packet_count <= packet_count + 1'b1;

                    count_0  <= next_count_0;
                    count_1  <= next_count_1;
                    count_2  <= next_count_2;
                    count_6  <= next_count_6;
                    count_17 <= next_count_17;
                    count_47 <= next_count_47;
                end
            end
        end
    end

endmodule