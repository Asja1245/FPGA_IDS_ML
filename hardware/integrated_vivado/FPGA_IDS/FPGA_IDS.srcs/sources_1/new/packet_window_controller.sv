
module packet_window_controller (
    input  logic       clk,
    input  logic       reset,
    input  logic       packet_valid,

    output logic [3:0] packet_count,
    output logic       window_done
);

    always_ff @(posedge clk) begin
        if (reset) begin
            packet_count <= 4'd0;
            window_done  <= 1'b0;
        end
        else begin
            // Default: one-cycle completion pulse
            window_done <= 1'b0;

            if (packet_valid) begin
                if (packet_count == 4'd9) begin
                    // 10th packet completes the window
                    packet_count <= 4'd0;
                    window_done  <= 1'b1;
                end
                else begin
                    packet_count <= packet_count + 1'b1;
                end
            end
        end
    end

endmodule
