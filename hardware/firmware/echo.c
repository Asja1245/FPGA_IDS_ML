#include <stdio.h>
#include <string.h>
#include <stdint.h>
#include <limits.h>

#include "lwip/tcp.h"
#include "lwip/pbuf.h"
#include "lwip/err.h"

#include "xil_printf.h"
#include "xparameters.h"
#include "xil_io.h"

#undef XPAR_CPU_CORTEXA9_CORE_CLOCK_FREQ_HZ
#define XPAR_CPU_CORTEXA9_CORE_CLOCK_FREQ_HZ XPAR_CPU_CORE_CLOCK_FREQ_HZ

#include "C:/FPGA_IDS/VitisCLI_BSP_WS/ZYBO_LWIP_V2/ps7_cortexa9_0/standalone_ps7_cortexa9_0/bsp/libsrc/standalone/src/arm/cortexa9/xtime_l.h"

#define IDS_RECORD_SIZE     32
#define IDS_WINDOW_SIZE     10

#define IDS_MODEL_FEATURES  30
#define IDS_FEATURE_WORDS   19

#define PARITY_COMMAND_SIZE   4
#define PARITY_FRAME_SIZE    81
#define PARITY_RESPONSE_SIZE 10
#define PARITY_VECTOR_COUNT  100
#define PARITY_MODE_COMPLETE 3

#define PARITY_MODE_IDS       1
#define PARITY_MODE_TEST      2

/* ============================================================
   AXI LIGHTGBM CLASSIFIER REGISTERS
   ============================================================ */

#define IDS_CLASSIFIER_BASE   XPAR_LGBM_AXI_LITE_WRAPPER_0_BASEADDR

#define IDS_REG_CONTROL       0x4C
#define IDS_REG_STATUS        0x50
#define IDS_REG_PREDICTION    0x54
#define IDS_REG_SCORE         0x58

#define IDS_STATUS_BUSY       0x01
#define IDS_STATUS_DONE       0x02
#define IDS_STATUS_ERROR      0x04

#define IDS_CLASSIFIER_TIMEOUT 10000000U

/* Classifier inference timing statistics */
static uint32_t inference_count = 0;
static uint64_t inference_total_us = 0;
static uint32_t inference_min_us = UINT32_MAX;
static uint32_t inference_max_us = 0;

#define IDS_FLAG_FIN 0x0001
#define IDS_FLAG_SYN 0x0002
#define IDS_FLAG_RST 0x0004
#define IDS_FLAG_PSH 0x0008
#define IDS_FLAG_ACK 0x0010
#define IDS_FLAG_ECE 0x0040
#define IDS_FLAG_CWR 0x0080


/* ============================================================
   TCP RECEIVER STATE
   ============================================================ */

static unsigned char record_buffer[IDS_RECORD_SIZE];
static unsigned int record_count = 0;

/* Parity-test TCP session state */
static unsigned char session_header[4];
static unsigned int session_header_count = 0;
static unsigned int session_mode = 0;

static unsigned char parity_frame[PARITY_FRAME_SIZE];
static unsigned int parity_count = 0;
static uint32_t parity_vector_index = 0;
static unsigned char parity_response_buffer[1000];
static unsigned int parity_response_count = 0;



/* ============================================================
   WINDOW ARRAYS
   ============================================================ */

static uint64_t timestamps[IDS_WINDOW_SIZE];
static uint64_t iat_values[IDS_WINDOW_SIZE];

static uint16_t packet_sizes[IDS_WINDOW_SIZE];
static uint16_t header_lengths[IDS_WINDOW_SIZE];

static uint16_t source_ports[IDS_WINDOW_SIZE];
static uint16_t destination_ports[IDS_WINDOW_SIZE];

static uint8_t ttls[IDS_WINDOW_SIZE];
static uint8_t protocols[IDS_WINDOW_SIZE];

static uint8_t fin_flags[IDS_WINDOW_SIZE];
static uint8_t syn_flags[IDS_WINDOW_SIZE];
static uint8_t rst_flags[IDS_WINDOW_SIZE];
static uint8_t psh_flags[IDS_WINDOW_SIZE];
static uint8_t ack_flags[IDS_WINDOW_SIZE];
static uint8_t ece_flags[IDS_WINDOW_SIZE];
static uint8_t cwr_flags[IDS_WINDOW_SIZE];


/* ============================================================
   GLOBAL IAT STATE
   ============================================================ */

static uint64_t last_packet_timestamp = 0;
static uint8_t have_last_packet_timestamp = 0;


/* ============================================================
   SERVICE AND PROTOCOL COUNTERS
   ============================================================ */

static uint32_t http_count = 0;
static uint32_t https_count = 0;
static uint32_t dns_count = 0;
static uint32_t telnet_count = 0;
static uint32_t smtp_count = 0;
static uint32_t ssh_count = 0;
static uint32_t irc_count = 0;
static uint32_t dhcp_count = 0;

static uint32_t tcp_count = 0;
static uint32_t udp_count = 0;
static uint32_t icmp_count = 0;
static uint32_t igmp_count = 0;

static unsigned int window_records = 0;

/* End-to-end timing for normal IDS windows */
static XTime ids_window_start;
static XTime ids_window_end;
static XTime ids_feature_start;
static XTime ids_feature_end;
static XTime ids_inference_start;
static XTime ids_inference_end;


/* ============================================================
   MODEL FEATURE WIDTHS
   Total = 597 bits

   Q20: Std, IAT
   Q8 : all other features
   ============================================================ */

static const uint8_t model_feature_widths[IDS_MODEL_FEATURES] =
{
    16, 16, 16, 32,
    16, 16, 16, 16, 16, 16, 16,
    16, 16, 16, 16, 16, 16, 16,
    16, 16, 16, 16, 16,
    16, 24, 32, 32, 36, 36, 37
};

static const uint8_t model_feature_fracbits[IDS_MODEL_FEATURES] =
{
    8, 8, 8, 8,
    8, 8, 8, 8, 8, 8, 8,
    8, 8, 8, 8, 8, 8, 8,
    8, 8, 8, 8, 8,
    8, 8, 8, 8, 20, 20, 8
};


/* ============================================================
   ROUND TO NEAREST, TIES TO EVEN

   Matches NumPy np.rint() for normal model feature values.
   Protects conversion against values outside int64 range.
   ============================================================ */

static int64_t round_nearest_even(double value)
{
    int64_t base;
    double fraction;

    /*
       Values at or beyond these limits cannot safely be
       converted to int64 by a C cast.
    */

    if (value >= 9223372036854775808.0)
        return INT64_MAX;

    if (value <= -9223372036854775808.0)
        return INT64_MIN;

    /* C conversion truncates toward zero */

    base = (int64_t)value;

    fraction = value - (double)base;

    if (fraction > 0.5)
        return base + 1;

    if (fraction < -0.5)
        return base - 1;

    if (fraction == 0.5)
    {
        if ((base & 1LL) != 0)
            return base + 1;

        return base;
    }

    if (fraction == -0.5)
    {
        if ((base & 1LL) != 0)
            return base - 1;

        return base;
    }

    return base;
}


/* ============================================================
   SQUARE ROOT USING NEWTON ITERATION

   Replaces external sqrt() to avoid math library linker error.
   ============================================================ */

static double sqrt_newton(double x)
{
    double guess;
    double next;
    unsigned int i;

    if (x <= 0.0)
        return 0.0;

    /*
       Use a stable initial estimate.
       Model packet-size variance is normally well below 1e10.
    */

    if (x >= 1.0)
        guess = x;
    else
        guess = 1.0;

    /*
       Newton iteration:
       next = 0.5 * (guess + x / guess)

       32 iterations provide ample convergence for the
       expected packet-size variance range.
    */

    for (i = 0; i < 32; i++)
    {
        next = 0.5 * (guess + x / guess);

        if (next == guess)
            break;

        guess = next;
    }

    return guess;
}


/* ============================================================
   BIG-ENDIAN READERS
   ============================================================ */

static uint16_t read_u16_be(const unsigned char *p)
{
    return ((uint16_t)p[0] << 8) | p[1];
}


static uint64_t read_u64_be(const unsigned char *p)
{
    uint64_t value = 0;
    unsigned int i;

    for (i = 0; i < 8; i++)
        value = (value << 8) | p[i];

    return value;
}


/* ============================================================
   RESET WINDOW STATE
   ============================================================ */

static void reset_ids_window(void)
{
    window_records = 0;

    http_count = 0;
    https_count = 0;
    dns_count = 0;
    telnet_count = 0;
    smtp_count = 0;
    ssh_count = 0;
    irc_count = 0;
    dhcp_count = 0;

    tcp_count = 0;
    udp_count = 0;
    icmp_count = 0;
    igmp_count = 0;
}


/* ============================================================
   PROTOCOL MODE
   Most frequent protocol; smallest protocol wins ties.
   ============================================================ */

static uint8_t calculate_protocol_mode(void)
{
    unsigned int i;
    unsigned int j;
    unsigned int count;
    unsigned int best_count = 0;

    uint8_t best_protocol = 255;

    for (i = 0; i < IDS_WINDOW_SIZE; i++)
    {
        count = 0;

        for (j = 0; j < IDS_WINDOW_SIZE; j++)
        {
            if (protocols[i] == protocols[j])
                count++;
        }

        if (count > best_count ||
            (count == best_count &&
             protocols[i] < best_protocol))
        {
            best_count = count;
            best_protocol = protocols[i];
        }
    }

    return best_protocol;
}


/* ============================================================
   BUILD MODEL30 FEATURE VECTOR
   ============================================================ */

static void build_model30_features(
    double features[IDS_MODEL_FEATURES])
{
    unsigned int i;

    uint64_t size_sum = 0;
    uint64_t size_sq_sum = 0;

    uint64_t ttl_sum = 0;
    uint64_t header_sum = 0;
    uint64_t iat_sum = 0;

    uint16_t min_size = 65535;
    uint16_t max_size = 0;

    uint32_t fin_sum = 0;
    uint32_t syn_sum = 0;
    uint32_t rst_sum = 0;
    uint32_t psh_sum = 0;
    uint32_t ack_sum = 0;
    uint32_t ece_sum = 0;
    uint32_t cwr_sum = 0;

    uint64_t span;

    double mean_size;
    double variance;
    double std_dev;
    double rate;

    uint8_t protocol_mode;

    if (window_records != IDS_WINDOW_SIZE)
        return;

    for (i = 0; i < IDS_WINDOW_SIZE; i++)
    {
        uint64_t size = packet_sizes[i];

        if (packet_sizes[i] < min_size)
            min_size = packet_sizes[i];

        if (packet_sizes[i] > max_size)
            max_size = packet_sizes[i];

        size_sum += size;
        size_sq_sum += size * size;

        ttl_sum += ttls[i];
        header_sum += header_lengths[i];

        iat_sum += iat_values[i];

        fin_sum += fin_flags[i];
        syn_sum += syn_flags[i];
        rst_sum += rst_flags[i];
        psh_sum += psh_flags[i];
        ack_sum += ack_flags[i];
        ece_sum += ece_flags[i];
        cwr_sum += cwr_flags[i];
    }

    span = timestamps[IDS_WINDOW_SIZE - 1] -
           timestamps[0];

    mean_size =
        (double)size_sum / IDS_WINDOW_SIZE;

    /* Sample variance, ddof=1 */

    variance =
        ((double)size_sq_sum -
         ((double)size_sum * (double)size_sum /
          IDS_WINDOW_SIZE)) /
        (IDS_WINDOW_SIZE - 1);

    if (variance < 0.0)
        variance = 0.0;

    std_dev = sqrt_newton(variance);

    /* Rate: packets per second, timestamp in microseconds */

    if (span > 0)
        rate = 10000000.0 / (double)span;
    else
        rate = 0.0;

    protocol_mode = calculate_protocol_mode();


    /* Model feature order */

    features[0] = (double)header_sum / IDS_WINDOW_SIZE;
    features[1] = (double)protocol_mode;
    features[2] = (double)ttl_sum / IDS_WINDOW_SIZE;
    features[3] = rate;

    features[4]  = (double)fin_sum / IDS_WINDOW_SIZE;
    features[5]  = (double)syn_sum / IDS_WINDOW_SIZE;
    features[6]  = (double)rst_sum / IDS_WINDOW_SIZE;
    features[7]  = (double)psh_sum / IDS_WINDOW_SIZE;
    features[8]  = (double)ack_sum / IDS_WINDOW_SIZE;
    features[9]  = (double)ece_sum / IDS_WINDOW_SIZE;
    features[10] = (double)cwr_sum / IDS_WINDOW_SIZE;

    features[11] = (double)http_count / IDS_WINDOW_SIZE;
    features[12] = (double)https_count / IDS_WINDOW_SIZE;
    features[13] = (double)dns_count / IDS_WINDOW_SIZE;
    features[14] = (double)telnet_count / IDS_WINDOW_SIZE;
    features[15] = (double)smtp_count / IDS_WINDOW_SIZE;
    features[16] = (double)ssh_count / IDS_WINDOW_SIZE;
    features[17] = (double)irc_count / IDS_WINDOW_SIZE;

    features[18] = (double)tcp_count / IDS_WINDOW_SIZE;
    features[19] = (double)udp_count / IDS_WINDOW_SIZE;
    features[20] = (double)dhcp_count / IDS_WINDOW_SIZE;
    features[21] = (double)icmp_count / IDS_WINDOW_SIZE;
    features[22] = (double)igmp_count / IDS_WINDOW_SIZE;

    /*
       IDS1 currently assumes IPv4 metadata.
       IPv feature is not independently extracted yet.
    */

    features[23] = 1.0;

    features[24] = (double)min_size;
    features[25] = (double)max_size;
    features[26] = mean_size;
    features[27] = std_dev;
    features[28] = (double)iat_sum / IDS_WINDOW_SIZE;
    features[29] = variance;
}


/* ============================================================
   QUANTIZE ONE FEATURE
   ============================================================ */

static int64_t quantize_model_feature(
    double value,
    unsigned int fractional_bits)
{
    double scale;

    if (fractional_bits > 30)
        fractional_bits = 30;

    scale = (double)(1ULL << fractional_bits);

    return round_nearest_even(value * scale);
}


/* ============================================================
   PACK ONE FIELD INTO 597-BIT BUS
   ============================================================ */

static void pack_model_field(
    uint32_t words[IDS_FEATURE_WORDS],
    unsigned int bit_offset,
    unsigned int width,
    int64_t quantized_value)
{
    uint64_t raw = (uint64_t)quantized_value;

    /* Limit to declared width, two's-complement encoding */

    if (width == 0 || width > 63)
        return;

    raw &= ((1ULL << width) - 1ULL);

    for (unsigned int bit = 0; bit < width; bit++)
    {
        unsigned int dst_bit = bit_offset + bit;
        unsigned int word = dst_bit / 32;
        unsigned int word_bit = dst_bit % 32;

        if (word >= IDS_FEATURE_WORDS)
            return;

        if ((raw >> bit) & 1ULL)
            words[word] |= (1U << word_bit);
    }
}


/* ============================================================
   PACK 30 FEATURES INTO 19 WORDS
   ============================================================ */

static void pack_model30_features(
    const double features[IDS_MODEL_FEATURES],
    uint32_t words[IDS_FEATURE_WORDS])
{
    unsigned int offset = 0;
    unsigned int i;

    memset(words, 0,
           IDS_FEATURE_WORDS * sizeof(uint32_t));

    for (i = 0; i < IDS_MODEL_FEATURES; i++)
    {
        int64_t qvalue =
            quantize_model_feature(
                features[i],
                model_feature_fracbits[i]);

        pack_model_field(
            words,
            offset,
            model_feature_widths[i],
            qvalue);

        offset += model_feature_widths[i];
    }
}


/* ============================================================
   PRINT MODEL FEATURES AND PACKED WORDS
   ============================================================ */

static void print_model30_debug(
    const double features[IDS_MODEL_FEATURES],
    const uint32_t words[IDS_FEATURE_WORDS])
{
    unsigned int i;

    xil_printf("\r\n--- MODEL30 FEATURES ---\r\n");

    for (i = 0; i < IDS_MODEL_FEATURES; i++)
    {
        xil_printf("F%02d = %d\r\n",
                   i,
                   (int32_t)round_nearest_even(
                       features[i] * 1000.0));
    }

    xil_printf("\r\n--- PACKED RTL INPUT ---\r\n");

    for (i = 0; i < IDS_FEATURE_WORDS; i++)
    {
        xil_printf("W%02d = %08X\r\n",
                   i,
                   (unsigned int)words[i]);
    }
}


/* ============================================================
   PROCESS COMPLETED WINDOW
   ============================================================ */

/* ============================================================
   RUN FPGA LIGHTGBM CLASSIFIER THROUGH AXI-LITE
   ============================================================ */

static int run_ids_classifier(
    const uint32_t feature_words[IDS_FEATURE_WORDS],
    uint32_t *prediction,
    int32_t *score)
{
    unsigned int i;
    unsigned int poll;
    uint32_t status;

    /* Write the 597-bit packed feature vector */
    for (i = 0; i < IDS_FEATURE_WORDS; i++)
    {
        Xil_Out32(
            IDS_CLASSIFIER_BASE + (i * 4U),
            feature_words[i]);
    }

    /* Start classifier */
    Xil_Out32(
        IDS_CLASSIFIER_BASE + IDS_REG_CONTROL,
        1U);

    /* Wait for completion, error, or timeout */
    for (poll = 0; poll < IDS_CLASSIFIER_TIMEOUT; poll++)
    {
        status = Xil_In32(
            IDS_CLASSIFIER_BASE + IDS_REG_STATUS);

        if (status & IDS_STATUS_ERROR)
        {
            xil_printf("[IDS] FPGA classifier ERROR\r\n");
            return -1;
        }

        if (status & IDS_STATUS_DONE)
        {
            *prediction = Xil_In32(
                IDS_CLASSIFIER_BASE + IDS_REG_PREDICTION) & 1U;

            *score = (int32_t)Xil_In32(
                IDS_CLASSIFIER_BASE + IDS_REG_SCORE);

            return 0;
        }
    }

    xil_printf("[IDS] FPGA classifier TIMEOUT\r\n");
    return -2;
}

static void process_ids_window(void)
{
    unsigned int i;

    uint16_t min_size = 65535;
    uint16_t max_size = 0;

    uint64_t size_sum = 0;
    uint64_t size_sq_sum = 0;

    uint64_t ttl_sum = 0;
    uint64_t header_sum = 0;
    uint64_t iat_sum = 0;

    uint64_t span;
    uint64_t variance_numerator;

    uint32_t variance;
    uint32_t std_dev;
    uint32_t rate = 0;

    uint8_t protocol_mode;

    uint32_t fin_sum = 0;
    uint32_t syn_sum = 0;
    uint32_t rst_sum = 0;
    uint32_t psh_sum = 0;
    uint32_t ack_sum = 0;
    uint32_t ece_sum = 0;
    uint32_t cwr_sum = 0;

    double model_features[IDS_MODEL_FEATURES];
    uint32_t feature_words[IDS_FEATURE_WORDS];
    uint32_t ids_prediction = 0;
    int32_t ids_score = 0;
    int ids_result;

    /* Per-window timing results in microseconds */
    uint32_t ids_collection_us;
    uint32_t ids_feature_us;
    uint32_t ids_inference_us;
    uint32_t ids_total_us;

    if (window_records != IDS_WINDOW_SIZE)
        return;


    /* Existing diagnostic aggregation */

    for (i = 0; i < IDS_WINDOW_SIZE; i++)
    {
        uint64_t size = packet_sizes[i];

        if (packet_sizes[i] < min_size)
            min_size = packet_sizes[i];

        if (packet_sizes[i] > max_size)
            max_size = packet_sizes[i];

        size_sum += size;
        size_sq_sum += size * size;

        ttl_sum += ttls[i];
        header_sum += header_lengths[i];

        iat_sum += iat_values[i];

        fin_sum += fin_flags[i];
        syn_sum += syn_flags[i];
        rst_sum += rst_flags[i];
        psh_sum += psh_flags[i];
        ack_sum += ack_flags[i];
        ece_sum += ece_flags[i];
        cwr_sum += cwr_flags[i];
    }

    span = timestamps[IDS_WINDOW_SIZE - 1] -
           timestamps[0];

    if (span > 0)
        rate = (uint32_t)(10000000ULL / span);

    variance_numerator =
        ((uint64_t)IDS_WINDOW_SIZE * size_sq_sum) -
        (size_sum * size_sum);

    variance =
        (uint32_t)(
            variance_numerator /
            ((uint64_t)IDS_WINDOW_SIZE *
             (IDS_WINDOW_SIZE - 1))
        );

    /* Integer square root for legacy diagnostic */

    {
        uint64_t value = variance;
        uint64_t result = 0;
        uint64_t bit = 1ULL << 62;

        while (bit > value)
            bit >>= 2;

        while (bit != 0)
        {
            if (value >= result + bit)
            {
                value -= result + bit;
                result = (result >> 1) + bit;
            }
            else
            {
                result >>= 1;
            }

            bit >>= 2;
        }

        std_dev = (uint32_t)result;
    }

    protocol_mode = calculate_protocol_mode();


    /* Build actual classifier input and measure feature processing */
    XTime_GetTime(&ids_feature_start);

    build_model30_features(model_features);

    pack_model30_features(
        model_features,
        feature_words);

    XTime_GetTime(&ids_feature_end);


    /* Serial output */

    xil_printf("\r\n");
    xil_printf("================================\r\n");
    xil_printf("[IDS] 10-RECORD WINDOW COMPLETE\r\n");
    xil_printf("================================\r\n");

    xil_printf("Min packet size: %d\r\n", min_size);
    xil_printf("Max packet size: %d\r\n", max_size);

    xil_printf("Mean packet size x1000: %d\r\n",
               (int32_t)round_nearest_even(
                   model_features[26] * 1000.0));

    xil_printf("Variance integer diagnostic: %d\r\n",
               (int32_t)variance);

    xil_printf("Standard deviation integer diagnostic: %d\r\n",
               (int32_t)std_dev);

    xil_printf("Window span (us): %08X%08X\r\n",
               (unsigned int)(span >> 32),
               (unsigned int)span);

    xil_printf("Mean IAT (us) x1000: %d\r\n",
               (int32_t)round_nearest_even(
                   model_features[28] * 1000.0));

    xil_printf("Rate: %d\r\n", (int32_t)rate);
    xil_printf("Protocol mode: %d\r\n", protocol_mode);

    xil_printf("Mean TTL: %d\r\n",
               (int32_t)(ttl_sum / IDS_WINDOW_SIZE));

    xil_printf("Mean header length: %d\r\n",
               (int32_t)(header_sum / IDS_WINDOW_SIZE));


    xil_printf("\r\n--- TCP FLAGS ---\r\n");

    xil_printf("FIN: %d/10\r\n", (int32_t)fin_sum);
    xil_printf("SYN: %d/10\r\n", (int32_t)syn_sum);
    xil_printf("RST: %d/10\r\n", (int32_t)rst_sum);
    xil_printf("PSH: %d/10\r\n", (int32_t)psh_sum);
    xil_printf("ACK: %d/10\r\n", (int32_t)ack_sum);
    xil_printf("ECE: %d/10\r\n", (int32_t)ece_sum);
    xil_printf("CWR: %d/10\r\n", (int32_t)cwr_sum);


    xil_printf("\r\n--- SERVICE INDICATORS ---\r\n");

    xil_printf("HTTP: %d/10\r\n", (int32_t)http_count);
    xil_printf("HTTPS: %d/10\r\n", (int32_t)https_count);
    xil_printf("DNS: %d/10\r\n", (int32_t)dns_count);
    xil_printf("Telnet: %d/10\r\n", (int32_t)telnet_count);
    xil_printf("SMTP: %d/10\r\n", (int32_t)smtp_count);
    xil_printf("SSH: %d/10\r\n", (int32_t)ssh_count);
    xil_printf("IRC: %d/10\r\n", (int32_t)irc_count);
    xil_printf("DHCP: %d/10\r\n", (int32_t)dhcp_count);


    xil_printf("\r\n--- PROTOCOL INDICATORS ---\r\n");

    xil_printf("TCP: %d/10\r\n", (int32_t)tcp_count);
    xil_printf("UDP: %d/10\r\n", (int32_t)udp_count);
    xil_printf("ICMP: %d/10\r\n", (int32_t)icmp_count);
    xil_printf("IGMP: %d/10\r\n", (int32_t)igmp_count);


    /* Actual feature vector and packed bus */

    print_model30_debug(
        model_features,
        feature_words);

    xil_printf("================================\r\n");

    /* Run FPGA classifier on packed 597-bit feature vector */

    xil_printf("\r\n[IDS] Starting FPGA inference...\r\n");

    XTime_GetTime(&ids_inference_start);

    ids_result = run_ids_classifier(
        feature_words,
        &ids_prediction,
        &ids_score);

    XTime_GetTime(&ids_inference_end);

    /* Convert Cortex-A9 timer counts to microseconds */
    ids_collection_us = (uint32_t)(
        ((ids_window_end - ids_window_start) * 1000000ULL)
        / COUNTS_PER_SECOND);

    ids_feature_us = (uint32_t)(
        ((ids_feature_end - ids_feature_start) * 1000000ULL)
        / COUNTS_PER_SECOND);

    ids_inference_us = (uint32_t)(
        ((ids_inference_end - ids_inference_start) * 1000000ULL)
        / COUNTS_PER_SECOND);

    ids_total_us = (uint32_t)(
        ((ids_inference_end - ids_window_start) * 1000000ULL)
        / COUNTS_PER_SECOND);

    if (ids_result == 0)
    {
        xil_printf("[IDS] FPGA prediction: %d\r\n",
                   (int32_t)ids_prediction);

        xil_printf("[IDS] FPGA score: %d\r\n",
                   ids_score);
    }
    else
    {
        xil_printf("[IDS] FPGA inference failed: %d\r\n",
                   ids_result);
    }


    /* Report per-window timing */
    xil_printf("[TIMING] Collection: %d us\r\n",
        (int32_t)ids_collection_us);

    xil_printf("[TIMING] Feature + packing: %d us\r\n",
        (int32_t)ids_feature_us);

    xil_printf("[TIMING] AXI + FPGA inference: %d us\r\n",
        (int32_t)ids_inference_us);

    xil_printf("[TIMING] First record to result: %d us\r\n",
        (int32_t)ids_total_us);

    /* Reset window */

    reset_ids_window();
}


/* ============================================================
   PROCESS ONE IDS1 RECORD
   ============================================================ */


/* ============================================================
   PARITY TEST HELPERS
   ============================================================ */

static uint32_t parity_read_u32_be(const unsigned char *p)
{
    return ((uint32_t)p[0] << 24) |
           ((uint32_t)p[1] << 16) |
           ((uint32_t)p[2] << 8)  |
           ((uint32_t)p[3]);
}

static void parity_write_u32_be(unsigned char *p, uint32_t value)
{
    p[0] = (unsigned char)(value >> 24);
    p[1] = (unsigned char)(value >> 16);
    p[2] = (unsigned char)(value >> 8);
    p[3] = (unsigned char)value;
}

/*
 * Input frame:
 *   Bytes  0-75 : 19 feature words
 *   Bytes 76-79 : expected signed score
 *   Byte      80: expected prediction
 *
 * Response:
 *   Bytes 0-3 : vector index
 *   Bytes 4-7 : actual signed score
 *   Byte    8 : actual prediction
 *   Byte    9 : status (1=match, 0=mismatch,
 *                       0xFD=classifier error,
 *                       0xFE=invalid input)
 */
static err_t process_parity_frame(
    const unsigned char *frame)
{
    unsigned int i;
    uint32_t feature_words[IDS_FEATURE_WORDS];
    uint32_t expected_raw;
    uint32_t actual_prediction = 0;
    int32_t expected_score;
    int32_t actual_score = 0;
    unsigned char response[PARITY_RESPONSE_SIZE];
    unsigned char status;
    int rc;
    XTime inference_start;
    XTime inference_end;
    uint32_t inference_us;

    for (i = 0; i < IDS_FEATURE_WORDS; i++)
    {
        feature_words[i] =
            parity_read_u32_be(&frame[i * 4U]);
    }

    expected_raw = parity_read_u32_be(&frame[76]);
    expected_score = (int32_t)expected_raw;

    status = 0;

    /* Only 21 bits are valid in feature word 18. */
    if ((feature_words[18] & 0xFFE00000U) != 0U ||
        frame[80] > 1U)
    {
        status = 0xFE;
    }
    else
    {
        XTime_GetTime(&inference_start);

        rc = run_ids_classifier(
            feature_words,
            &actual_prediction,
            &actual_score);

        XTime_GetTime(&inference_end);

        inference_us = (uint32_t)(
            ((inference_end - inference_start) * 1000000ULL)
            / COUNTS_PER_SECOND
        );

        inference_count++;
        inference_total_us += inference_us;

        if (inference_us < inference_min_us)
            inference_min_us = inference_us;

        if (inference_us > inference_max_us)
            inference_max_us = inference_us;

        if (rc != 0)
        {
            status = 0xFD;
        }
        else if (actual_score == expected_score &&
                 actual_prediction == frame[80])
        {
            status = 1;
        }
        else
        {
            status = 0;
        }
    }

    parity_write_u32_be(
        &response[0], parity_vector_index);

    parity_write_u32_be(
        &response[4], (uint32_t)actual_score);

    response[8] = (unsigned char)actual_prediction;
    response[9] = status;

    if (status == 0)
    {
        xil_printf(
            "[PARITY] Mismatch vector %lu\r\n",
            (unsigned long)parity_vector_index);
    }
    else if (status == 0xFD)
    {
        xil_printf(
            "[PARITY] Classifier failure vector %lu\r\n",
            (unsigned long)parity_vector_index);
    }
    else if (status == 0xFE)
    {
        xil_printf(
            "[PARITY] Invalid vector %lu\r\n",
            (unsigned long)parity_vector_index);
    }

    parity_vector_index++;

    if (parity_response_count >= PARITY_VECTOR_COUNT)
        return ERR_VAL;

    memcpy(
        &parity_response_buffer[parity_response_count * PARITY_RESPONSE_SIZE],
        response,
        PARITY_RESPONSE_SIZE);

    parity_response_count++;

    return ERR_OK;
}

static void process_ids_record(unsigned char *record)
{
    uint64_t timestamp;

    uint16_t packet_length;
    uint16_t header_length;
    uint16_t tcp_flags;
    uint16_t source_port;
    uint16_t destination_port;

    uint8_t ttl;
    uint8_t protocol;

    if (record[0] != 'I' ||
        record[1] != 'D' ||
        record[2] != 'S' ||
        record[3] != '1')
    {
        xil_printf("[IDS] Invalid record magic\r\n");
        return;
    }

    if (record[4] != 1 ||
        record[5] != IDS_RECORD_SIZE)
    {
        xil_printf("[IDS] Invalid version/record length\r\n");
        return;
    }

    timestamp = read_u64_be(&record[6]);

    packet_length = read_u16_be(&record[14]);
    header_length = read_u16_be(&record[16]);

    ttl = record[18];
    protocol = record[19];

    source_port = read_u16_be(&record[20]);
    destination_port = read_u16_be(&record[22]);

    tcp_flags = read_u16_be(&record[24]);

    if (packet_length == 0 ||
        header_length == 0 ||
        header_length > packet_length)
    {
        xil_printf("[IDS] Invalid packet/header length\r\n");
        return;
    }

    /*
       Defensive protection against array overflow.
       A normal window resets automatically at 10 records.
    */

    if (window_records >= IDS_WINDOW_SIZE)
    {
        xil_printf("[IDS] Window overflow prevented\r\n");
        reset_ids_window();
    }


    /* Reject timestamp regression across windows too */

    if (have_last_packet_timestamp &&
        timestamp < last_packet_timestamp)
    {
        xil_printf("[IDS] Out-of-order record rejected\r\n");
        return;
    }


    /* Start window timing on first accepted record */
    if (window_records == 0)
        XTime_GetTime(&ids_window_start);

    /* IAT in microseconds; persists between windows */

    if (have_last_packet_timestamp)
        iat_values[window_records] =
            timestamp - last_packet_timestamp;
    else
        iat_values[window_records] = 0;

    last_packet_timestamp = timestamp;
    have_last_packet_timestamp = 1;


    /* Store packet */

    timestamps[window_records] = timestamp;

    packet_sizes[window_records] = packet_length;
    header_lengths[window_records] = header_length;

    source_ports[window_records] = source_port;
    destination_ports[window_records] = destination_port;

    ttls[window_records] = ttl;
    protocols[window_records] = protocol;


    /* TCP flags */

    fin_flags[window_records] =
        (tcp_flags & IDS_FLAG_FIN) ? 1 : 0;

    syn_flags[window_records] =
        (tcp_flags & IDS_FLAG_SYN) ? 1 : 0;

    rst_flags[window_records] =
        (tcp_flags & IDS_FLAG_RST) ? 1 : 0;

    psh_flags[window_records] =
        (tcp_flags & IDS_FLAG_PSH) ? 1 : 0;

    ack_flags[window_records] =
        (tcp_flags & IDS_FLAG_ACK) ? 1 : 0;

    ece_flags[window_records] =
        (tcp_flags & IDS_FLAG_ECE) ? 1 : 0;

    cwr_flags[window_records] =
        (tcp_flags & IDS_FLAG_CWR) ? 1 : 0;


    /* Protocol indicators */

    if (protocol == 6)
        tcp_count++;

    if (protocol == 17)
        udp_count++;

    if (protocol == 1)
        icmp_count++;

    if (protocol == 2)
        igmp_count++;


    /* Service indicators */

    if (source_port == 80 || destination_port == 80)
        http_count++;

    if (source_port == 443 || destination_port == 443)
        https_count++;

    if (protocol == 17 &&
        (source_port == 53 || destination_port == 53))
        dns_count++;

    if (source_port == 23 || destination_port == 23)
        telnet_count++;

    if (source_port == 25 || destination_port == 25)
        smtp_count++;

    if (source_port == 22 || destination_port == 22)
        ssh_count++;

    /* Official extractor port 21 behavior */

    if (source_port == 21 || destination_port == 21)
        irc_count++;

    /* DHCP exact port pair */

    if ((source_port == 67 && destination_port == 68) ||
        (source_port == 68 && destination_port == 67))
        dhcp_count++;


    /* Advance window */

    window_records++;

    /* Capture acceptance of the tenth record */
    if (window_records == IDS_WINDOW_SIZE)
        XTime_GetTime(&ids_window_end);

    xil_printf("[IDS] Valid record: %d/10\r\n",
               (int32_t)window_records);

    if (window_records == IDS_WINDOW_SIZE)
        process_ids_window();
}


/* ============================================================
   TCP RECEIVE CALLBACK
   ============================================================ */

static err_t recv_callback(void *arg,
                           struct tcp_pcb *tpcb,
                           struct pbuf *p,
                           err_t err)
{
    unsigned int i;
    unsigned int j;
    unsigned char byte_value;
    err_t tx_err;

    (void)arg;

    if (err != ERR_OK)
    {
        if (p != NULL)
            pbuf_free(p);

        return err;
    }

    if (p == NULL)
    {
        xil_printf("[IDS] TCP client disconnected\r\n");

        record_count = 0;
        session_header_count = 0;
        session_mode = 0;
        parity_count = 0;
        parity_response_count = 0;

        tx_err = tcp_close(tpcb);

        if (tx_err != ERR_OK)
        {
            tcp_abort(tpcb);
            return ERR_ABRT;
        }

        return ERR_OK;
    }

    tcp_recved(tpcb, p->tot_len);

    for (i = 0; i < p->tot_len; i++)
    {
        byte_value = pbuf_get_at(p, (u16_t)i);

        /* Determine protocol from the first four bytes. */
        if (session_mode == 0)
        {
            session_header[session_header_count++] = byte_value;

            if (session_header_count == PARITY_COMMAND_SIZE)
            {
                if (memcmp(session_header, "PAR1", 4) == 0)
                {
                    session_mode = PARITY_MODE_TEST;

                    /* Reset inference timing for this parity session */
                    inference_count = 0;
                    inference_total_us = 0;
                    inference_min_us = UINT32_MAX;
                    inference_max_us = 0;
                    parity_count = 0;
                    parity_vector_index = 0;
                    parity_response_count = 0;

                    xil_printf("[PARITY] Test mode selected\r\n");
                }
                else
                {
                    session_mode = PARITY_MODE_IDS;

                    /* Preserve the first four IDS record bytes. */
                    for (j = 0; j < 4; j++)
                    {
                        record_buffer[record_count++] =
                            session_header[j];
                    }
                }
            }

            continue;
        }

        if (session_mode == PARITY_MODE_IDS)
        {
            record_buffer[record_count++] = byte_value;

            if (record_count == IDS_RECORD_SIZE)
            {
                process_ids_record(record_buffer);
                record_count = 0;
            }
        }
        else if (session_mode == PARITY_MODE_TEST)
        {
            parity_frame[parity_count++] = byte_value;

            if (parity_count == PARITY_FRAME_SIZE)
            {
                tx_err = process_parity_frame(parity_frame);

                if (tx_err != ERR_OK)
                {
                    xil_printf("[PARITY] Result buffer error\\r\\n");
                    pbuf_free(p);
                    tcp_abort(tpcb);
                    return ERR_ABRT;
                }

                parity_count = 0;

                if (parity_response_count == PARITY_VECTOR_COUNT)
                {
                    tx_err = tcp_write(
                        tpcb,
                        parity_response_buffer,
                        PARITY_VECTOR_COUNT * PARITY_RESPONSE_SIZE,
                        TCP_WRITE_FLAG_COPY);

                    if (tx_err != ERR_OK)
                    {
                        xil_printf("[PARITY] Batch TCP write failed\\r\\n");
                        pbuf_free(p);
                        tcp_abort(tpcb);
                        return ERR_ABRT;
                    }

                    tx_err = tcp_output(tpcb);

                    if (tx_err != ERR_OK)
                    {
                        xil_printf("[PARITY] Batch TCP output failed\\r\\n");
                        pbuf_free(p);
                        tcp_abort(tpcb);
                        return ERR_ABRT;
                    }

                    if (inference_count > 0)
        {
            xil_printf("[TIMING] Inferences: %d\r\n",
    (int)inference_count);

xil_printf("[TIMING] Min: %d us\r\n",
    (int)inference_min_us);

xil_printf("[TIMING] Avg: %d us\r\n",
    (int)(inference_total_us / inference_count));

xil_printf("[TIMING] Max: %d us\r\n",
    (int)inference_max_us);
        }

        session_mode = PARITY_MODE_COMPLETE;
                    xil_printf("[PARITY] 100 results transmitted\\r\\n");
                }
            }
        }
    }

    pbuf_free(p);

    if (session_mode == PARITY_MODE_TEST)
    {
        tx_err = tcp_output(tpcb);

        if (tx_err != ERR_OK)
        {
            xil_printf("[PARITY] TCP output error\r\n");
            return tx_err;
        }
    }

    return ERR_OK;
}


/* ============================================================
   ACCEPT TCP CLIENT
   ============================================================ */

static err_t accept_callback(void *arg,
                             struct tcp_pcb *newpcb,
                             err_t err)
{
    (void)arg;

    if (err != ERR_OK || newpcb == NULL)
        return ERR_VAL;

    record_count = 0;
    session_header_count = 0;
    session_mode = 0;
    parity_count = 0;
    parity_vector_index = 0;
    parity_response_count = 0;

    /* Reset IDS state for each new TCP client session */
    reset_ids_window();
    last_packet_timestamp = 0;
    have_last_packet_timestamp = 0;

    xil_printf("[IDS] TCP client connected\r\n");

    tcp_recv(newpcb, recv_callback);

    return ERR_OK;
}


/* ============================================================
   START TCP SERVER
   ============================================================ */

int start_application(void)
{
    struct tcp_pcb *pcb;
    err_t err;

    record_count = 0;
    session_header_count = 0;
    session_mode = 0;
    parity_count = 0;
    parity_vector_index = 0;
    parity_response_count = 0;

    reset_ids_window();

    last_packet_timestamp = 0;
    have_last_packet_timestamp = 0;

    pcb = tcp_new();

    if (pcb == NULL)
    {
        xil_printf("[IDS] TCP PCB creation failed\r\n");
        return -1;
    }

    err = tcp_bind(pcb, IP_ADDR_ANY, 7);

    if (err != ERR_OK)
    {
        xil_printf("[IDS] TCP bind failed\r\n");
        tcp_close(pcb);
        return -2;
    }

    pcb = tcp_listen(pcb);

    if (pcb == NULL)
    {
        xil_printf("[IDS] TCP listen conversion failed\r\n");
        return -3;
    }

    tcp_accept(pcb, accept_callback);

    xil_printf("[IDS] TCP server listening on port 7\r\n");

    return 0;
}


/* ============================================================
   APPLICATION HEADER
   ============================================================ */

void print_app_header(void)
{
    xil_printf("\r\n");
    xil_printf("================================\r\n");
    xil_printf(" FPGA IDS TCP Receiver\r\n");
    xil_printf(" 10-Record Aggregation\r\n");
    xil_printf(" TCP Port: 7\r\n");
    xil_printf("================================\r\n");
}


/* ============================================================
   TRANSFER DATA
   ============================================================ */

int transfer_data(void)
{
    return 0;
}