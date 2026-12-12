# M.Sc. Electronics Project – Progress Report

**Project title:** Hardware–Software Co-Design of a Real-Time Intrusion Detection System for Internet of Things Devices

**Programme:** M.Sc. Electronics, CUSAT  
**Current phase:** Machine-learning evaluation and feature-reduction experiments  
**Last updated:** 12 December 2026

---

## 1. Project Overview

The project aims to develop a real-time intrusion detection system for IoT devices using hardware–software co-design on an FPGA platform.

The current work focuses on evaluating classical machine-learning algorithms using Python before selecting suitable candidates for FPGA implementation.

The ML algorithm has deliberately not been fixed as Random Forest. The project guide advised evaluating alternative algorithms and considering both detection performance and hardware resource requirements.

The intended hardware demonstration is:

1. Network packets are sent from a PC to the FPGA through Ethernet.
2. The FPGA receives and processes the packet information.
3. The extracted features are passed to the intrusion detection classifier.
4. The traffic is classified as BENIGN or ATTACK.
5. The classification result is displayed through a UART serial monitor.

An important project objective is to investigate the trade-off between detection accuracy and FPGA resource utilisation.

---

## 2. Development Environment

The ML experiments are conducted in WSL2 Ubuntu.

| Component | Configuration |
|---|---|
| Operating system | Ubuntu 26.04.1 LTS under WSL2 |
| Python | 3.14.4 |
| NumPy | 2.5.5 |
| Pandas | 3.1.1 |
| Scikit-learn | 1.9.1 |
| Environment | Python virtual environment `.venv` |
| Project directory | `~/FPGA_IDS_ML` |
| CPU | AMD Ryzen 5 7535HS |
| GPU | NVIDIA GeForce RTX 3050 6GB |

The current Scikit-learn experiments run on the CPU. GPU acceleration has not been configured.

Git is used for version control. The project repository is:

https://github.com/Asja1245/FPGA_IDS_ML

---

## 3. Dataset Selection and Preparation

### 3.1 Dataset

The current experiments use the CICIoT2023 dataset.

The official archive contains 63 merged CSV files. All 63 original CSV files were verified against the local copies using SHA-256 checksums. Every file matched.

### 3.2 Dataset cleaning

The original dataset contained approximately:

- 45,019,243 records.
- 9 records with missing labels or incomplete information.
- 670 missing values in Std/Variance fields, which were filled with zero.

After cleaning, the processed dataset contained 45,019,234 records. No missing values remained.

### 3.3 Investigation of the Number feature

A potential data leakage issue was identified during dataset analysis.

The `Number` feature was strongly associated with the traffic label:

- Most BENIGN records were associated with Number=10.
- Most ATTACK records were associated with Number=100.

Using this feature could allow a classifier to learn dataset-generation characteristics rather than meaningful network traffic patterns.

Therefore, Number=10 was selected for the initial binary classification experiment, and the `Number` feature was excluded from model inputs.

This is a controlled initial experiment and does not establish generalisation to all attack types or traffic conditions.

### 3.4 Duplicate and conflicting-label investigation

An investigation of duplicate feature vectors and conflicting binary labels found:

- 856 conflicting feature-vector groups in the full dataset.
- 25,157 records belonging to these groups.
- 855 conflicting groups in Number=10.
- One conflicting group in Number=1.

For the Number=10 subset:

| Description | Records |
|---|---:|
| Initial records | 2,214,321 |
| Records excluded due to conflicting labels | 25,155 |
| Remaining records | 2,189,166 |

The conflicting records were excluded from the initial binary classification experiment.

### 3.5 Group-aware data splitting

A group-aware split was used to prevent identical feature vectors from appearing in both training and test partitions.

The resulting Number=10 dataset was divided as follows:

| Partition | Records | BENIGN | ATTACK |
|---|---:|---:|---:|
| Training | 1,751,011 | 838,377 | 912,634 |
| Held-out test | 438,155 | 209,693 | 228,462 |

The training partition was further divided using the first fold of `StratifiedGroupKFold` with five splits, shuffling enabled and random state 42.

| Partition | Records | BENIGN | ATTACK |
|---|---:|---:|---:|
| Model training | 1,400,808 | 670,701 | 730,107 |
| Validation | 350,203 | 167,676 | 182,527 |

There was no overlap between feature groups in the model-training and validation partitions.

The held-out test partition has not been used for model selection or tuning.

### 3.6 Input features

The original model input contained 38 numerical features after excluding:

- `Label`, which is the target.
- `Number`, which was excluded due to its potential leakage risk.

---

## 4. Initial Baseline ML Evaluation

Eight classical ML algorithms were evaluated using the same model-training and validation partitions, except where explicitly noted.

The baseline experiments used the original 38 input features.

### 4.1 Baseline comparison

| Algorithm | Accuracy (%) | Macro-F1 (%) | Training time (s) | Validation prediction time (s) |
|---|---:|---:|---:|---:|
| Logistic Regression | 73.73 | 73.65 | 4.207 | 0.112 |
| Decision Tree | 83.07 | 83.06 | 16.641 | 0.089 |
| Random Forest | 83.68 | 83.65 | 93.267 | 0.742 |
| Linear SVM | 73.62 | 73.52 | 27.340 | 0.116 |
| Gaussian Naive Bayes | 61.69 | 58.83 | 1.173 | 0.145 |
| Gradient Boosting | 83.33 | 83.32 | 514.236 | 0.587 |
| Extra Trees | 75.48 | 75.48 | 44.507 | 0.621 |
| AdaBoost | 79.60 | 79.60 | 655.262 | 3.010 |

### 4.2 KNN preliminary experiment

K-Nearest Neighbours was evaluated separately using a smaller controlled subset:

- Training records: 20,000.
- Validation records: 10,000.
- Input features: 38.
- Number of neighbours: 5.
- Distance metric: Euclidean.
- StandardScaler was used.

Results:

| Metric | Result |
|---|---:|
| Accuracy | 77.49% |
| Macro-F1 | 77.48% |
| Training time | 0.028 s |
| Validation prediction time | 0.192 s |

This KNN result is not directly comparable with the full-data experiments because it uses a smaller dataset.

### 4.3 Baseline evaluation metrics

A separate evaluation script was used to calculate additional metrics for the eight full-data models.

| Model | Balanced Accuracy | FPR | FNR | ROC-AUC | PR-AUC |
|---|---:|---:|---:|---:|---:|
| Logistic Regression | 0.736273 | 0.288580 | 0.238874 | 0.812204 | 0.831801 |
| Decision Tree | 0.831079 | 0.159677 | 0.178165 | 0.910887 | 0.929068 |
| Random Forest | 0.836684 | 0.165581 | 0.161050 | 0.916504 | 0.932151 |
| Linear SVM | 0.734976 | 0.292845 | 0.237203 | 0.810423 | 0.830458 |
| Gaussian Naive Bayes | 0.606812 | 0.630788 | 0.155588 | 0.683681 | 0.691425 |
| Gradient Boosting | 0.833574 | 0.161090 | 0.171761 | 0.913297 | 0.928808 |
| Extra Trees | 0.756017 | 0.214676 | 0.273291 | 0.845679 | 0.861449 |
| AdaBoost | 0.797133 | 0.176447 | 0.229287 | 0.876224 | 0.892027 |

### 4.4 Initial observations

- Random Forest achieved the highest baseline accuracy, Macro-F1, ROC-AUC and PR-AUC among the eight full-data experiments.
- Gradient Boosting and Decision Tree also achieved competitive results.
- Logistic Regression and Linear SVM had lower classification performance in their current configurations.
- Gaussian Naive Bayes had low BENIGN recall and a high false-positive rate.
- Gradient Boosting and AdaBoost required substantially longer training times in the current configurations.
- KNN requires a fairer full-data or controlled-size comparison before drawing conclusions.

These are baseline validation results, not final test-set performance.

---

## 5. Feature Relationship and Correlation Analysis

Feature analysis was conducted to identify redundant inputs and investigate whether the model input dimension could be reduced without sacrificing classification performance.

Pearson correlation was calculated using the model-training partition only.

### 5.1 Highly correlated feature pairs

Several pairs showed very high or perfect correlation:

| Feature pair | Pearson correlation |
|---|---:|
| fin_flag_number and fin_count | 1.000 |
| syn_flag_number and syn_count | 1.000 |
| rst_flag_number and rst_count | 1.000 |
| ARP and IPv | -1.000 |
| ARP and LLC | -1.000 |
| IPv and LLC | 1.000 |
| AVG and Tot size | 1.000 |
| Tot sum and AVG | 1.000 |
| Tot sum and Tot size | 1.000 |
| ack_flag_number and ack_count | 1.000 |
| Max and Std | 0.967958 |
| TCP and UDP | -0.955535 |

### 5.2 Verification of exact relationships

The relationships were checked against all 1,400,808 model-training records.

The following exact relationships were verified:

1. `AVG = Tot size`
2. `Tot sum = 10 × AVG`
3. `IPv = LLC`
4. `ARP = 1 - IPv`
5. `ack_count = 10 × ack_flag_number`
6. `syn_count = 10 × syn_flag_number`
7. `fin_count = 10 × fin_flag_number`
8. `rst_count = 10 × rst_flag_number`

These relationships form six redundant feature groups.

### 5.3 Candidate reduced feature set

Eight features were removed, retaining one representative from each redundant group.

Removed features:

- `Tot size`
- `Tot sum`
- `LLC`
- `ARP`
- `ack_count`
- `syn_count`
- `fin_count`
- `rst_count`

The input dimension was reduced from 38 to 30 features.

The highly correlated `Max` and `Std` features were retained because their relationship was not exact. TCP and UDP were also retained.

This 30-feature set is a candidate reduced feature set. Its suitability must be assessed separately for each algorithm.

---

## 6. Reduced-Feature Experiments

The same model-training and validation partitions were used. The original hyperparameters were retained to isolate the effect of feature reduction.

### 6.1 Decision Tree

Configuration:

- Criterion: Gini.
- Maximum depth: 10.
- Minimum samples split: 2.
- Minimum samples leaf: 1.
- Random state: 42.

| Metric | Original (38 features) | Reduced (30 features) |
|---|---:|---:|
| Accuracy | 83.0687% | 83.0684% |
| Macro-F1 | 83.0572% | 83.0570% |
| Training time | 16.641 s | 15.309 s |
| Validation prediction time | 0.089 s | 0.104 s |
| Tree depth | 10 | 10 |
| Nodes | 1,317 | 1,317 |
| Leaves | 659 | 659 |

**Observation:** Removing eight redundant features caused a negligible change in accuracy and Macro-F1. The tree structure remained identical. Training time decreased in this run, while prediction time was slightly higher.

### 6.2 Random Forest

Configuration:

- Number of trees: 100.
- Criterion: Gini.
- Maximum depth: 10.
- Minimum samples split: 2.
- Minimum samples leaf: 1.
- Maximum features: square root.
- Parallel jobs: 4.
- Random state: 42.

| Metric | Original (38 features) | Reduced (30 features) |
|---|---:|---:|
| Accuracy | 83.6780% | 83.8608% |
| Macro-F1 | 83.6547% | 83.8377% |
| Training time | 93.267 s | 84.761 s |
| Validation prediction time | 0.742 s | 0.661 s |
| Number of trees | 100 | 100 |
| Total nodes | 130,058 | 131,978 |
| Total leaves | 65,079 | 66,039 |

**Observation:** The reduced-feature Random Forest achieved a small improvement in accuracy and Macro-F1. Training and batch prediction times decreased in this run. However, the forest contained slightly more nodes and leaves.

Feature reduction does not necessarily reduce tree-ensemble structural complexity. The change in available candidate features can also alter the trees selected during training.

### 6.3 Interpretation of feature-reduction experiments

The current experiments suggest:

- The eight identified redundant features can be removed without materially affecting Decision Tree performance.
- Random Forest performance improved slightly with the reduced feature set.
- Reducing the number of input features does not guarantee fewer tree nodes or leaves.
- Feature reduction may simplify the input and feature-processing stages of a hardware implementation, but actual FPGA resource savings have not yet been measured.

The results are based on one fixed random seed and one validation partition. Further experiments may be needed to assess stability.

---

## 7. Important Evaluation Considerations

### 7.1 Validation versus final test performance

The held-out test partition remains untouched.

All current comparisons are based on validation data. Final performance must be measured using the held-out test set after model selection and tuning are completed.

### 7.2 Prediction-time interpretation

The reported validation prediction times are batch prediction times.

The average prediction time per record is calculated by dividing the batch time by the number of validation records. It is not a measurement of single-packet latency or end-to-end system latency.

### 7.3 Model file size versus FPGA resources

The serialized Joblib file size is not equivalent to FPGA memory or resource utilisation.

Actual FPGA implementation must measure:

- LUT utilisation.
- Flip-flop utilisation.
- BRAM utilisation.
- DSP utilisation.
- Timing and maximum operating frequency.
- Hardware inference latency.
- Interface and data-transfer overhead.

### 7.4 Feature reduction and model complexity

Feature reduction and model-structure reduction are different.

The current Decision Tree retained the same node count after feature reduction. The reduced Random Forest contained slightly more nodes and leaves.

Therefore, the number of input features alone cannot be used to predict FPGA resource utilisation.

---

## 8. Current Repository and Version Control

GitHub repository:

https://github.com/Asja1245/FPGA_IDS_ML

Latest confirmed pushed commit:

`0848941` – Add reduced-feature Decision Tree and Random Forest experiments

Recent experiment milestones include:

- Logistic Regression baseline.
- Decision Tree baseline.
- Random Forest baseline.
- Linear SVM baseline.
- KNN preliminary experiment.
- Gaussian Naive Bayes baseline.
- Gradient Boosting baseline.
- Extra Trees baseline.
- AdaBoost baseline.
- Comprehensive baseline metrics.
- Feature-correlation analysis.
- Reduced-feature Decision Tree.
- Reduced-feature Random Forest.

Important scripts include:

- `train_logistic_regression.py`
- `train_decision_tree.py`
- `train_random_forest.py`
- `train_linear_svm.py`
- `train_knn.py`
- `train_naive_bayes.py`
- `train_gradient_boosting.py`
- `train_extra_trees.py`
- `train_adaboost.py`
- `evaluate_baseline_metrics.py`
- `analyze_feature_correlations.py`
- `train_decision_tree_reduced.py`
- `train_random_forest_reduced.py`

Generated model artifacts are stored under `models/` and ignored by Git.

---

## 9. Current Project Status

| Activity | Status |
|---|---|
| Dataset provenance verification | Completed |
| Dataset cleaning and integrity checks | Completed |
| Duplicate/conflicting-label investigation | Completed |
| Group-aware train/validation/test split | Completed |
| Eight full-data baseline algorithms | Completed |
| Preliminary KNN experiment | Completed |
| Comprehensive baseline metrics | Completed |
| Feature-correlation analysis | Completed |
| Verification of exact feature relationships | Completed |
| Reduced-feature Decision Tree | Completed |
| Reduced-feature Random Forest | Completed |
| Reduced-feature Gradient Boosting | Pending |
| Reduced-feature evaluation of other selected models | Pending |
| Hyperparameter tuning | Pending |
| Final held-out test evaluation | Pending |
| Model selection for FPGA implementation | Pending |
| FPGA model implementation | Pending |
| Ethernet packet reception and feature extraction | Pending |
| UART classification output | Pending |
| FPGA resource utilisation analysis | Pending |
| Hardware latency and real-time evaluation | Pending |

---

## 10. Next Steps

The planned next activities are:

1. Apply the same 30-feature set to Gradient Boosting, keeping its original hyperparameters unchanged.
2. Compare original and reduced-feature results for additional algorithms where useful.
3. Review the baseline and feature-reduction results to identify promising candidates.
4. Perform controlled hyperparameter tuning on selected algorithms.
5. Investigate hardware-friendly model representations and implementation requirements.
6. Select suitable candidate models based on detection performance and implementation complexity.
7. Evaluate selected models using the untouched held-out test partition.
8. Begin FPGA implementation and measure actual LUT, FF, BRAM and DSP utilisation.
9. Develop the Ethernet packet reception and feature-extraction pipeline.
10. Integrate classification and UART output for the live demonstration.
11. Measure hardware inference latency and end-to-end processing performance.

The final algorithm will be selected based on experimental evidence, including detection performance and FPGA implementation requirements, rather than baseline accuracy alone.
