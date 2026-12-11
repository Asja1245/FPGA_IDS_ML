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

### 5.1 Standardized hash investigation

The binary conflict investigation was repeated using all
39 input features converted to `float64` before calculating
the feature hashes. This was done to maintain consistent
numeric representation across the processed CSV files.

The full dataset produced 856 candidate feature hashes.
All 856 candidates were found when scanning the 63 processed
CSV files.

### 5.2 Exact feature-vector verification

For every candidate hash, the actual 39-feature values were
collected and compared as complete feature tuples.

Verification results:

- Candidate hashes: 856
- Candidate hashes found: 856
- Records examined: 25,157
- Candidate hashes with one distinct feature vector: 856
- Candidate hashes with multiple feature vectors: 0
- Exact feature vectors containing both BENIGN and ATTACK: 856
- Records in these conflicting groups: 25,157
- BENIGN records: 2,693
- ATTACK records: 22,464

Therefore, all 856 candidate groups correspond to distinct
feature vectors that have both BENIGN and ATTACK labels.
No multiple-feature-vector groups were found among these
candidate hashes.

### 5.3 Relationship with the Number feature

A separate analysis of the `Number=10` subset identified
855 binary-conflicting feature vectors.

Comparison with the full-dataset investigation:

- Full-dataset conflicting feature vectors: 856
- Conflicting feature vectors with Number=10: 855
- Conflicting feature vectors outside Number=10: 1

The remaining feature vector has `Number=1`. Its two records
were located in:

- Merged13.csv: BENIGN
- Merged34.csv: DNS_SPOOFING

An exact comparison confirmed that all 39 feature values
of these two records are identical.

### 5.4 Correction to preliminary results

An earlier investigation reported 849 candidate hashes and
847 binary-conflicting groups. Those figures came from the
preliminary hash analysis and are superseded by the
standardized investigation and exact feature-vector
verification documented above.

The verified full-dataset result is 856 conflicting
feature vectors, not 847.

## 6. Interpretation

Identical supplied feature vectors associated with different
binary labels indicate that the provided feature representation
does not distinguish those observations.

A classifier receiving only these 39 features cannot assign
different predictions to identical feature vectors.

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
6. Decide how conflicting-label groups will be handled and
   document the decision before model evaluation.
7. Report these dataset limitations when interpreting
   model performance.
8. Investigate whether the supplied features can be extracted
   from live network traffic before FPGA deployment.
## 8. Current Status

- Missing-value cleaning: Completed.
- Exact duplicate hash aggregation: Completed.
- Selected exact duplicate verification: Completed.
- Multiclass feature-conflict aggregation: Completed.
- Selected multiclass conflict verification: Completed.
- Standardized full-dataset binary conflict aggregation: Completed.
- Verification of all 856 binary candidate feature vectors:
  Completed.
- Number=10 binary conflict investigation: Completed.
- Group-aware Number=10 experimental split: Completed.
- Binary label mapping: BENIGN retained as BENIGN;
  all attack categories mapped to ATTACK.
- Conflicting feature groups excluded from the Number=10
  experimental dataset: 855 groups, 25,155 records.

### Final data-handling decision

The original processed CICIoT2023 dataset remains unchanged.

For the initial Number=10 binary classification experiment,
the 855 feature groups containing conflicting BENIGN/ATTACK
labels were excluded. The remaining records were divided
into training and testing subsets using a group-aware split.

The training subset was further divided into model-training
and validation subsets using a group-aware split.

Identical feature groups are kept within a single subset to
avoid group overlap between training, validation, and testing.

The held-out testing subset is reserved for final model
evaluation.

These decisions apply to the current experimental subset
and do not imply that the original CICIoT2023 dataset has
been modified.
