# CICIoT2023 Duplicate and Feature-Label Conflict Investigation

Date: 10 December 2026

## 1. Objective

Investigate duplicate records and identical feature vectors carrying
different labels in the processed CICIoT2023 dataset.

The investigation aims to identify:
- Exact duplicate row candidates.
- Feature vectors associated with multiple multiclass labels.
- Feature vectors associated with both BENIGN and ATTACK labels.
- Potential implications for machine-learning evaluation.

## 2. Dataset

- Dataset: CICIoT2023
- Processed files: Merged01.csv to Merged63.csv
- Total records: 45,019,234
- Features: 39
- Target column: Label
- Missing values: None after the documented cleaning process.

## 3. Exact Duplicate Row Investigation

A 64-bit hash was calculated using pandas
`hash_pandas_object()` across all columns, including Label.

Aggregate results:

- Duplicate hash groups: 2,004,288
- Records belonging to duplicate groups: 25,819,840
- Extra duplicate occurrences: 23,815,552
- Unique row hashes: 21,203,682

The 20 most frequent hash groups were individually inspected.
All 20 matched their corresponding complete rows, with one
distinct row variant per hash group.

Limitation: The complete set of duplicate hash groups has not
been individually verified against full row contents.

## 4. Multiclass Feature-Label Conflicts

A second hash investigation excluded the Label column and
considered only the 39 input features.

Aggregate results:

- Feature hash groups with multiple labels: 539,246
- Records belonging to these groups: 13,672,815

The 10 most frequent examples were individually checked.
Each examined hash corresponded to one distinct feature vector
with multiple labels.

Limitation: The complete set of multiclass conflict groups
has not been individually verified.

## 5. Binary BENIGN/ATTACK Conflicts

Candidate feature hashes were extracted and checked against
all 63 processed CSV files.

Verification results:

- Candidate hashes: 849
- Candidate hashes found in the processed CSV files: 849
- Candidate hashes with one distinct feature vector: 849
- Candidate hashes with multiple feature vectors: 0
- Groups containing both BENIGN and ATTACK: 847
- Records in the 847 binary-conflicting groups: 24,844
- BENIGN records in those groups: 2,650
- ATTACK records in those groups: 22,194

The remaining two candidate hashes each correspond to a
single record. Their labels are `DOS-UDP_FLOOD` and
`DDOS-PSHACK_FLOOD`, respectively. Since neither record has
a corresponding BENIGN record with the same feature vector,
they are not binary-conflicting groups.

An independent comparison of the sorted hash-label file
against the original processed CSV files found identical
per-hash label counts for all 849 candidate hashes.

The total records across all 849 candidate hashes were
24,846. The additional two records are outside the 847
binary-conflicting groups.

## 6. Interpretation

Identical supplied feature vectors associated with different
labels indicate that the provided feature representation
does not distinguish those observations.

This does not, by itself, establish that the dataset labels
are incorrect. The differences may involve information
not represented in the supplied features or differences
in the original traffic context.

The large number of multiclass conflicts also warrants
careful consideration when selecting the classification
approach.

## 7. Implications for Machine-Learning Experiments

1. Do not automatically remove duplicate records.
2. Do not automatically change conflicting labels.
3. Investigate binary and multiclass classification separately.
4. Avoid allowing identical feature vectors to appear in
   both training and test sets without considering the
   resulting evaluation leakage.
5. Consider group-aware train/test splitting.
6. Report these dataset limitations when interpreting
   model performance.
7. Investigate whether the supplied features can be
   extracted from live network traffic before FPGA deployment.

## 8. Current Status

- Missing-value cleaning: Completed.
- Exact duplicate hash aggregation: Completed.
- Selected exact duplicate verification: Completed.
- Multiclass feature-conflict aggregation: Completed.
- Selected multiclass conflict verification: Completed.
- Binary conflict candidate verification: Completed.
- Per-hash cross-check against original processed CSVs: Completed.
- Final data-handling decision: Pending.

No dataset records have been deleted or relabelled as a
result of this investigation.
