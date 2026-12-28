# Model30 Reference Window Aggregator: Synthetic Edge Tests

Synthetic test only; not a live packet extractor or dataset equivalence proof.

| test                      |   input_rows |   output_windows |   protocol_type |      rate |      std |   variance | rate_is_infinite   | std_is_nan   | variance_is_nan   | status   |
|:--------------------------|-------------:|-----------------:|----------------:|----------:|---------:|-----------:|:-------------------|:-------------|:------------------|:---------|
| complete_10_packet_window |           10 |                1 |               6 |   1.11111 |  30.2765 |    916.667 | False              | False        | False             | PASS     |
| partial_4_packet_window   |            4 |                1 |               6 |   1.33333 |  12.9099 |    166.667 | False              | False        | False             | PASS     |
| single_packet_window      |            1 |                1 |               6 | inf       | nan      |    nan     | True               | True         | True              | PASS     |
| zero_timestamp_span       |            4 |                1 |               6 | inf       |  12.9099 |    166.667 | True               | False        | False             | PASS     |
| protocol_mode_tie         |            4 |                1 |               6 |   1.33333 |  12.9099 |    166.667 | False              | False        | False             | PASS     |
| nonmonotonic_timestamps   |            4 |                1 |               6 |   1.33333 |  12.9099 |    166.667 | False              | False        | False             | PASS     |
| two_windows_10_plus_3     |           13 |                2 |               6 |   1.11111 |  30.2765 |    916.667 | False              | False        | False             | PASS     |

## Interpretation notes
- Partial windows are included because the inspected source slices the final remainder.
- Sample Std/Variance use Pandas ddof=1.
- Zero timestamp span can produce infinite Rate.
- Protocol mode ties follow the tested installed Pandas assignment behavior.
- Nonmonotonic timestamps are not rejected by max(timestamp)-min(timestamp).
