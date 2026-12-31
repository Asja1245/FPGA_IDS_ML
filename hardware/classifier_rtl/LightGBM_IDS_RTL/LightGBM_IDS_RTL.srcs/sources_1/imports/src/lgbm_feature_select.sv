`timescale 1ns / 1ps

module lgbm_feature_select (
    input  wire [596:0] feature_bus,
    input  wire [4:0]   feature_index,
    output reg  signed [37:0] feature_value,
    output reg              valid
);

    always @(*) begin
        feature_value = 38'sd0;
        valid = 1'b1;

        case (feature_index)

            0:  feature_value = {{22{feature_bus[15]}}, feature_bus[15:0]};
            1:  feature_value = {{22{feature_bus[31]}}, feature_bus[31:16]};
            2:  feature_value = {22'b0, feature_bus[47:32]};
            3:  feature_value = {{6{feature_bus[79]}}, feature_bus[79:48]};

            4:  feature_value = {{22{feature_bus[95]}}, feature_bus[95:80]};
            5:  feature_value = {{22{feature_bus[111]}}, feature_bus[111:96]};
            6:  feature_value = {{22{feature_bus[127]}}, feature_bus[127:112]};
            7:  feature_value = {{22{feature_bus[143]}}, feature_bus[143:128]};
            8:  feature_value = {{22{feature_bus[159]}}, feature_bus[159:144]};
            9:  feature_value = {{22{feature_bus[175]}}, feature_bus[175:160]};
            10: feature_value = {{22{feature_bus[191]}}, feature_bus[191:176]};

            11: feature_value = {{22{feature_bus[207]}}, feature_bus[207:192]};
            12: feature_value = {{22{feature_bus[223]}}, feature_bus[223:208]};
            13: feature_value = {{22{feature_bus[239]}}, feature_bus[239:224]};
            14: feature_value = {{22{feature_bus[255]}}, feature_bus[255:240]};
            15: feature_value = {{22{feature_bus[271]}}, feature_bus[271:256]};
            16: feature_value = {{22{feature_bus[287]}}, feature_bus[287:272]};
            17: feature_value = {{22{feature_bus[303]}}, feature_bus[303:288]};

            18: feature_value = {{22{feature_bus[319]}}, feature_bus[319:304]};
            19: feature_value = {{22{feature_bus[335]}}, feature_bus[335:320]};
            20: feature_value = {{22{feature_bus[351]}}, feature_bus[351:336]};
            21: feature_value = {{22{feature_bus[367]}}, feature_bus[367:352]};
            22: feature_value = {{22{feature_bus[383]}}, feature_bus[383:368]};
            23: feature_value = {{22{feature_bus[399]}}, feature_bus[399:384]};

            24: feature_value = {{14{feature_bus[423]}}, feature_bus[423:400]};
            25: feature_value = {{6{feature_bus[455]}}, feature_bus[455:424]};
            26: feature_value = {{6{feature_bus[487]}}, feature_bus[487:456]};
            27: feature_value = {{2{feature_bus[523]}}, feature_bus[523:488]};
            28: feature_value = {{2{feature_bus[559]}}, feature_bus[559:524]};
            29: feature_value = {{1{feature_bus[596]}}, feature_bus[596:560]};

            default: begin
                feature_value = 38'sd0;
                valid = 1'b0;
            end

        endcase
    end

endmodule
