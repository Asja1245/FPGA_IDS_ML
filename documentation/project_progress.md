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

### 6.3 Gradient Boosting

Configuration retained from the original baseline:

- Number of estimators: 100.
- Learning rate: 0.1.
- Maximum tree depth: 3.
- Minimum samples split: 2.
- Minimum samples leaf: 1.
- Random state: 42.

| Metric | Original (38 features) | Reduced (30 features) |
|---|---:|---:|
| Accuracy | 83.3348% | 83.3348% |
| Macro-F1 | 83.3198% | 83.3198% |
| Training time | 514.236 s | 445.141 s |
| Validation prediction time | 0.587 s | 0.793 s |
| Number of estimators | 100 | 100 |
| Model file size | 140.51 KB | 140.43 KB |

**Observation:** Classification performance remained unchanged at the reported precision. Training time decreased by approximately 13.4%. The serialized model size changed negligibly. Batch prediction time was higher in the reduced-feature run; this single measurement is not sufficient to establish a consistent performance difference.

### 6.4 Extra Trees

Configuration retained from the original baseline:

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
| Accuracy | 75.4774% | 74.6073% |
| Macro-F1 | 75.4772% | 74.6071% |
| Training time | 44.507 s | 39.803 s |
| Validation prediction time | 0.621 s | 0.565 s |
| Number of trees | 100 | 100 |
| Total nodes | 91,822 | 84,444 |
| Total leaves | 45,961 | 42,272 |
| Model file size | 7,214.71 KB | 6,638.23 KB |

**Observation:** Extra Trees showed a decrease of approximately 0.87 percentage points in accuracy and Macro-F1. Training time, node count, leaf count and serialized model size also decreased. This illustrates a trade-off between classification performance and model structure for this algorithm.

### 6.5 AdaBoost

Configuration retained from the original baseline:

- Base estimator: Decision Tree.
- Maximum base-tree depth: 3.
- Number of estimators: 100.
- Learning rate: 0.1.
- Random state: 42.

| Metric | Original (38 features) | Reduced (30 features) |
|---|---:|---:|
| Accuracy | 79.6013% | 79.6013% |
| Macro-F1 | 79.6001% | 79.6001% |
| Training time | 655.262 s | 569.343 s |
| Validation prediction time | 3.010 s | 3.495 s |
| Number of estimators | 100 | 100 |
| Model file size | 116.54 KB | 116.46 KB |

**Observation:** Classification performance remained unchanged at the reported precision. Training time decreased by approximately 13.1%, while serialized model size changed only marginally. The reduced-feature run had a higher batch prediction time; repeated measurements would be required to determine whether this difference is consistent.

### 6.6 Logistic Regression

The original and reduced-feature experiments used the same StandardScaler and LogisticRegression configuration (`solver="lbfgs"`, `max_iter=100`, `tol=1e-3`, `random_state=42`).

| Metric | Original (38 features) | Reduced (30 features) |
|---|---:|---:|
| Accuracy | 73.7327% | 73.6987% |
| Macro-F1 | 73.6498% | 73.6134% |
| Training time | 4.207 s | 5.858 s |
| Validation prediction time | 0.112 s | 0.096 s |

**Observation:** Accuracy and Macro-F1 changed only marginally after removing eight features. Training time increased in this run, while batch prediction time decreased. These timing measurements are individual observations and should not be treated as definitive performance differences.

### 6.7 Linear SVM

Both experiments used StandardScaler followed by LinearSVC with `C=1.0`, `max_iter=1000`, `tol=1e-3` and `random_state=42`.

| Metric | Original (38 features) | Reduced (30 features) |
|---|---:|---:|
| Accuracy | 73.6156% | 73.6167% |
| Macro-F1 | 73.5235% | 73.5248% |
| Training time | 27.340 s | 22.897 s |
| Validation prediction time | 0.116 s | 0.109 s |

**Observation:** Classification performance remained practically unchanged. Training time decreased by approximately 16.3%, and batch prediction time decreased by approximately 6.0% in these runs. The classifier converged in six iterations in both experiments.

### 6.8 Gaussian Naive Bayes

Both experiments used the default `GaussianNB` configuration.

| Metric | Original (38 features) | Reduced (30 features) |
|---|---:|---:|
| Accuracy | 61.6888% | 61.2333% |
| Macro-F1 | 58.8342% | 57.3250% |
| Training time | 1.173 s | 0.872 s |
| Validation prediction time | 0.145 s | 0.178 s |
| BENIGN recall | 36.92% | 32.34% |
| ATTACK recall | 84.44% | 87.77% |

**Observation:** Feature reduction decreased accuracy by approximately 0.4555 percentage points and Macro-F1 by approximately 1.5092 percentage points. BENIGN recall decreased while ATTACK recall increased. Training time decreased, but batch prediction time increased in this run. The reduced feature set therefore did not improve the overall classification performance of Gaussian Naive Bayes.

### 6.9 Overall interpretation of feature-reduction experiments

All eight full-data algorithms have now been evaluated using both the original 38-feature set and the reduced 30-feature set.

| Algorithm | Original accuracy | Reduced accuracy | Change (percentage points) |
|---|---:|---:|---:|
| Logistic Regression | 73.7327% | 73.6987% | -0.0340 |
| Decision Tree | 83.0687% | 83.0684% | -0.0003 |
| Random Forest | 83.6780% | 83.8608% | +0.1828 |
| Linear SVM | 73.6156% | 73.6167% | +0.0011 |
| Gaussian Naive Bayes | 61.6888% | 61.2333% | -0.4555 |
| Gradient Boosting | 83.3348% | 83.3348% | 0.0000 |
| Extra Trees | 75.4774% | 74.6073% | -0.8701 |
| AdaBoost | 79.6013% | 79.6013% | 0.0000 |

The main observations are:

- The input feature count was reduced from 38 to 30 by removing eight mathematically redundant features.
- Logistic Regression, Linear SVM, Decision Tree, Gradient Boosting and AdaBoost retained practically unchanged classification performance.
- Random Forest showed a small improvement in accuracy and Macro-F1.
- Gaussian Naive Bayes and Extra Trees showed reductions in accuracy and Macro-F1.
- Training time decreased in several reduced-feature experiments, but this was not consistent across all algorithms.
- Batch prediction time also varied between runs and algorithms.
- Feature reduction alone does not guarantee lower model complexity or FPGA resource utilisation.

These experiments use one fixed random seed and one validation partition. Their results are useful for comparing the current configurations, but do not establish that the observed differences will generalise across different splits or random seeds.

The results do not yet justify selecting a final algorithm. Further model-complexity experiments and FPGA implementation measurements are required.

---

## 7. Decision Tree Model-Complexity Experiment

### 7.1 Objective and experimental setup

A controlled experiment was conducted to investigate the relationship between Decision Tree depth, classification performance and model structure.

The experiment used the reduced 30-feature dataset and the same group-aware training and validation partitions used in the previous experiments.

| Parameter | Configuration |
|---|---|
| Algorithm | Decision Tree |
| Criterion | Gini |
| Maximum depths tested | 3, 5, 8, 10, 12, 15, 16, 17, 18, 19, 20 |
| Minimum samples split | 2 |
| Minimum samples leaf | 1 |
| Random state | 42 |
| Training records | 1,400,808 |
| Validation records | 350,203 |
| Input features | 30 |

Only the maximum tree depth was varied. All other classifier parameters and the data partitions were kept constant.

### 7.2 Experimental results

The following results were obtained on the validation partition.

| Maximum depth | Accuracy | Macro-F1 | Nodes | Leaves | Training time (s) |
|---:|---:|---:|---:|---:|---:|
| 3 | 73.8355% | 0.734548 | 15 | 8 | 7.328 |
| 5 | 77.1572% | 0.764575 | 61 | 31 | 10.081 |
| 8 | 81.9884% | 0.819788 | 413 | 207 | 15.403 |
| 10 | 83.0684% | 0.830570 | 1,317 | 659 | 20.653 |
| 12 | 83.9116% | 0.839006 | 3,653 | 1,827 | 24.694 |
| 15 | 84.5587% | 0.845529 | 12,643 | 6,322 | 26.056 |
| 16 | 84.6563% | 0.846504 | 17,879 | 8,940 | 21.549 |
| 17 | **84.7503%** | **0.847453** | 24,513 | 12,257 | 22.049 |
| 18 | 84.6755% | 0.846723 | 32,769 | 16,385 | 27.639 |
| 19 | 84.6600% | 0.846562 | 42,707 | 21,354 | 24.220 |
| 20 | 84.6141% | 0.846107 | 54,361 | 27,181 | 29.125 |

### 7.3 Observations and interpretation

The main observations are:

- Increasing tree depth from 3 to 17 improved validation accuracy and Macro-F1.
- The best result among the tested configurations was obtained at maximum depth 17, with 84.7503% accuracy and 0.847453 Macro-F1.
- Increasing the maximum depth beyond 17 did not improve validation performance. Accuracy and Macro-F1 decreased slightly at depths 18, 19 and 20.
- Tree structure grew substantially with depth. The depth-17 tree contained 24,513 nodes, whereas the depth-20 tree contained 54,361 nodes.
- The depth-20 configuration therefore had considerably more nodes without providing better classification performance.
- Training and batch prediction times varied between runs and should not be interpreted as precise hardware latency measurements.

Maximum depth 17 is the current best-performing Decision Tree configuration in this experiment. It is a candidate for further evaluation, not yet the final selected model.

Node count and leaf count provide software-level measures of tree structure and complexity. They are not direct measurements of FPGA LUT, flip-flop, BRAM or DSP utilisation. Actual hardware resource utilisation must be measured after FPGA implementation.

The experiment used one fixed training/validation partition and random state. The observed best depth may depend on this partition, so final generalisation performance must be checked using the untouched test partition after model selection.

### 7.4 Results and reproducibility

The consolidated results are stored in:

`results/decision_tree_depth_comparison.csv`

The individual experiment outputs are also preserved under `results/`:

- `decision_tree_depth_experiment_initial.csv`
- `decision_tree_depth_experiment_intermediate.csv`
- `decision_tree_depth_experiment_extended.csv`
- `decision_tree_depth_experiment_19.csv`

The experiment script is:

`experiment_decision_tree_depth.py`


---

## 8. Random Forest Ensemble-Size Experiment

### 8.1 Objective and experimental setup

A controlled experiment was conducted to investigate how the number of trees in a Random Forest affects intrusion-detection performance and model complexity.

The experiment used the reduced 30-feature CICIoT2023 Number=10 dataset and the same group-aware training and validation partitions used in the previous experiments.

| Parameter | Configuration |
|---|---|
| Algorithm | Random Forest |
| Number of trees tested | 10, 25, 50, 100, 150, 200 |
| Criterion | Gini |
| Maximum tree depth | 10 |
| Maximum features | sqrt |
| Minimum samples split | 2 |
| Minimum samples leaf | 1 |
| Number of parallel jobs | 4 |
| Random state | 42 |
| Training records | 1,400,808 |
| Validation records | 350,203 |
| Input features | 30 |

Only the number of trees (`n_estimators`) was varied. All other model parameters, data partitions and the random state were kept constant.

### 8.2 Experimental results

The following results were obtained on the validation partition.

| Number of trees | Accuracy | Macro-F1 | Total nodes | Total leaves | Training time (s) |
|---:|---:|---:|---:|---:|---:|
| 10 | 83.4636% | 0.834322 | 13,156 | 6,583 | 8.805 |
| 25 | 83.5875% | 0.835649 | 32,387 | 16,206 | 20.548 |
| 50 | 83.7226% | 0.837001 | 66,188 | 33,119 | 38.461 |
| 100 | **83.8608%** | **0.838377** | 131,978 | 66,039 | 79.300 |
| 150 | 83.7703% | 0.837470 | 195,044 | 97,597 | 113.154 |
| 200 | 83.7514% | 0.837270 | 260,298 | 130,249 | 153.217 |

### 8.3 Observations and interpretation

The main observations are:

- Validation accuracy and Macro-F1 improved as the number of trees increased from 10 to 100.
- The best result among the tested configurations was obtained with 100 trees, achieving 83.8608% accuracy and 0.838377 Macro-F1.
- Increasing the forest size to 150 or 200 trees did not improve validation performance. Both configurations performed slightly below the 100-tree model.
- The total number of nodes increased from 131,978 for 100 trees to 260,298 for 200 trees, while accuracy decreased from 83.8608% to 83.7514%.
- Training time also increased from 79.300 seconds to 153.217 seconds when moving from 100 to 200 trees.
- The 50-tree model achieved 83.7226% accuracy with 66,188 nodes, approximately half the node count of the 100-tree model. It therefore remains a useful lower-complexity candidate.
- Batch prediction times increased with forest size in this experiment. These measurements cover the complete validation batch and are not single-packet or end-to-end hardware latency measurements.

The results indicate diminishing returns beyond 100 trees for the tested configurations. The 100-tree model provides the highest validation performance, while the 50-tree model offers a possible performance-versus-complexity trade-off.

The 50-tree and 100-tree configurations should remain candidates for further evaluation. This experiment alone does not establish the final Random Forest configuration or the final algorithm.

Total node and leaf counts are software-level measures of ensemble structure. They are not direct measurements of FPGA LUT, flip-flop, BRAM or DSP utilisation. Actual hardware resource utilisation must be measured after implementation.

The experiment used one fixed random state and one training/validation partition. The results should therefore be treated as comparative evidence for these configurations, with final generalisation assessed using the untouched test partition after model selection.

### 8.4 Results and reproducibility

The results are stored in:

`results/random_forest_size_comparison.csv`

The experiment script is:

`experiment_random_forest_size.py`

---

### 8.5 Random Forest maximum-depth experiment

#### Objective and experimental setup

A second controlled Random Forest experiment was conducted to investigate the effect of maximum tree depth on intrusion-detection performance and ensemble complexity.

The experiment used the same reduced 30-feature CICIoT2023 Number=10 dataset and the same group-aware training and validation partitions.

| Parameter | Configuration |
|---|---|
| Algorithm | Random Forest |
| Number of trees | 100 |
| Maximum depths tested | 6, 8, 10, 12, 15, 17, 19, 21 |
| Criterion | Gini |
| Maximum features | sqrt |
| Minimum samples split | 2 |
| Minimum samples leaf | 1 |
| Number of parallel jobs | 4 |
| Random state | 42 |
| Training records | 1,400,808 |
| Validation records | 350,203 |
| Input features | 30 |

Only the maximum tree depth (`max_depth`) was varied. All other model parameters, data partitions and the random state were kept constant.

#### Experimental results

The following results were obtained on the validation partition.

| Maximum depth | Accuracy | Balanced accuracy | Macro-F1 | Total nodes | Total leaves | Training time (s) | Prediction time (s) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 6 | 81.0490% | 0.809578 | 0.809897 | 11,648 | 5,874 | 57.222 | 0.458 |
| 8 | 82.8111% | 0.827698 | 0.827765 | 42,406 | 21,253 | 73.215 | 0.622 |
| 10 | 83.8608% | 0.838512 | 0.838377 | 131,978 | 66,039 | 81.953 | 0.666 |
| 12 | 84.4682% | 0.844841 | 0.844522 | 359,674 | 179,887 | 92.580 | 0.718 |
| 15 | 85.1460% | 0.851808 | 0.851344 | 1,241,670 | 620,885 | 110.127 | 1.230 |
| 17 | 85.5184% | 0.855622 | 0.855086 | 2,444,610 | 1,222,355 | 124.275 | 1.608 |
| 19 | 85.8237% | 0.858687 | 0.858142 | 4,182,302 | 2,091,201 | 123.623 | 1.672 |
| 21 | **86.0906%** | **0.861384** | **0.860817** | 6,654,984 | 3,327,542 | 127.958 | 2.186 |

#### Observations and interpretation

The main observations are:

- Validation accuracy and Macro-F1 increased across all tested maximum depths, from depth 6 through depth 21.
- The best result among the tested configurations was obtained at maximum depth 21, achieving 86.0906% accuracy, 0.861384 balanced accuracy and 0.860817 Macro-F1.
- Increasing the maximum depth from 19 to 21 improved accuracy by approximately 0.2669 percentage points and Macro-F1 by approximately 0.2675 percentage points.
- This improvement came with an increase in total nodes from 4,182,302 to 6,654,984, approximately 59.1%.
- The validation prediction time increased from 1.672 seconds to 2.186 seconds for the complete validation batch.
- The total node count increased substantially at higher depths as the maximum tree depth increased, demonstrating a trade-off between detection performance and model complexity.

Maximum depth 21 is the best-performing Random Forest configuration in this experiment. However, it is a candidate for further evaluation rather than a final model selection. The experiment was limited to the tested depths, one random state and one validation partition.

Total node and leaf counts are software-level measures of ensemble structure. They are not direct measurements of FPGA LUT, flip-flop, BRAM or DSP utilisation. Actual hardware resource utilisation and inference latency must be measured after FPGA implementation.

The reported prediction times represent batch prediction over 350,203 validation records. They are not single-packet or end-to-end hardware latency measurements.

#### Results and reproducibility

The consolidated results are stored in:

`results/random_forest_depth_comparison.csv`

The experiment scripts are:

- `experiment_random_forest_depth.py`
- `experiment_random_forest_depth_extension.py`
- `experiment_random_forest_depth_19.py`
- `experiment_random_forest_depth_21.py`
- `experiment_random_forest_split.py`
- `experiment_random_forest_leaf.py`
- `experiment_logistic_regression_C.py`
- `experiment_linear_svm_C.py`
- `experiment_decision_tree_leaf.py`
- `experiment_decision_tree_split.py`
- `experiment_random_forest_max_features.py`
- `experiment_random_forest_size_updated.py`

The individual output CSV files are also retained under `results/`.

---

## 9. Important Evaluation Considerations

### 9.1 Validation versus final test performance

The held-out test partition remains untouched.

All current comparisons are based on validation data. Final performance must be measured using the held-out test set after model selection and tuning are completed.

### 9.2 Prediction-time interpretation

The reported validation prediction times are batch prediction times.

The average prediction time per record is calculated by dividing the batch time by the number of validation records. It is not a measurement of single-packet latency or end-to-end system latency.

### 9.3 Model file size versus FPGA resources

The serialized Joblib file size is not equivalent to FPGA memory or resource utilisation.

Actual FPGA implementation must measure:

- LUT utilisation.
- Flip-flop utilisation.
- BRAM utilisation.
- DSP utilisation.
- Timing and maximum operating frequency.
- Hardware inference latency.
- Interface and data-transfer overhead.

### 9.4 Feature reduction and model complexity

Feature reduction and model-structure reduction are different.

The current Decision Tree retained the same node count after feature reduction. The reduced Random Forest contained slightly more nodes and leaves.

Therefore, the number of input features alone cannot be used to predict FPGA resource utilisation.

---

## 10. Current Repository and Version Control

GitHub repository:

https://github.com/Asja1245/FPGA_IDS_ML

Previous progress-report update commit:

`1e2393f` – Update project progress with hyperparameter results.

The Logistic Regression, Linear SVM and Gaussian Naive Bayes reduced-feature experiments have been completed and documented alongside the other reduced-feature experiments. The Decision Tree depth experiment has been completed for 11 configurations, with consolidated results in `results/decision_tree_depth_comparison.csv`. The Random Forest ensemble-size experiment has been completed for six configurations, with results in `results/random_forest_size_comparison.csv`. The Random Forest maximum-depth experiment has also been completed for eight configurations, with consolidated results in `results/random_forest_depth_comparison.csv`. The Gradient Boosting maximum-depth experiment has been completed for five configurations using 30 features, with results in `results/gradient_boosting_depth_comparison.csv`.

Experiment scripts include:

**Baseline scripts**
- `train_logistic_regression.py`
- `train_decision_tree.py`
- `train_random_forest.py`
- `train_linear_svm.py`
- `train_knn.py`
- `train_naive_bayes.py`
- `train_gradient_boosting.py`
- `train_extra_trees.py`
- `train_adaboost.py`

**Evaluation and analysis scripts**
- `evaluate_baseline_metrics.py`
- `analyze_feature_correlations.py`
- `experiment_decision_tree_depth.py`
- `experiment_random_forest_size.py`
- `experiment_random_forest_depth.py`
- `experiment_random_forest_depth_extension.py`
- `experiment_random_forest_depth_19.py`
- `experiment_random_forest_depth_21.py`
- `experiment_gradient_boosting_depth.py`

**Reduced-feature scripts**
- `train_logistic_regression_reduced.py`
- `train_decision_tree_reduced.py`
- `train_random_forest_reduced.py`
- `train_linear_svm_reduced.py`
- `train_naive_bayes_reduced.py`
- `train_gradient_boosting_reduced.py`
- `train_extra_trees_reduced.py`
- `train_adaboost_reduced.py`

Feature-reduction comparison results are recorded in individual CSV files under `results/`, including:

- `results/logistic_regression_feature_reduction.csv`
- `results/linear_svm_feature_reduction.csv`
- `results/naive_bayes_feature_reduction.csv`
- `results/decision_tree_feature_reduction.csv`
- `results/random_forest_feature_reduction.csv`
- `results/gradient_boosting_feature_reduction.csv`
- `results/extra_trees_feature_reduction.csv`
- `results/adaboost_feature_reduction.csv`.

Decision Tree depth experiment results:
- `results/decision_tree_depth_comparison.csv` (consolidated results)
- Individual depth experiment CSV files are also retained under `results/`.
- `results/random_forest_size_comparison.csv` (Random Forest ensemble-size results).
- `results/random_forest_depth_comparison.csv` (Random Forest maximum-depth results).
- `results/logistic_regression_C_comparison.csv`
- `results/linear_svm_C_comparison.csv`
- `results/decision_tree_leaf_comparison.csv`
- `results/decision_tree_split_comparison.csv`
- `results/random_forest_max_features_comparison.csv`
- `results/random_forest_leaf_comparison.csv`
- `results/random_forest_split_comparison.csv`
- `results/random_forest_size_updated_comparison.csv`
- `results/gradient_boosting_depth_comparison.csv` (Gradient Boosting maximum-depth results).

Generated model artifacts are stored under `models/` and ignored by Git.

---

## 11. Current Project Status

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
| Reduced-feature Logistic Regression | Completed |
| Reduced-feature Decision Tree | Completed |
| Reduced-feature Random Forest | Completed |
| Reduced-feature Linear SVM | Completed |
| Reduced-feature Gaussian Naive Bayes | Completed |
| Reduced-feature Gradient Boosting | Completed |
| Reduced-feature Extra Trees | Completed |
| Reduced-feature AdaBoost | Completed |
| Consolidated feature-reduction comparison | Completed |
| Decision Tree depth and model-complexity experiment (11 configurations) | Completed |
| Random Forest ensemble-size experiment (6 configurations) | Completed |
| Gradient Boosting maximum-depth experiment (5 configurations) | Completed |
| Random Forest maximum-depth experiment (8 configurations) | Completed |
| Logistic Regression C-parameter experiment (5 configurations) | Completed |
| Linear SVM C-parameter experiment (5 configurations) | Completed |
| Decision Tree minimum-leaf-size experiment (6 configurations) | Completed |
| Decision Tree minimum-split-size experiment (6 configurations) | Completed |
| Random Forest max_features experiment (4 configurations) | Completed |
| Random Forest minimum-leaf-size experiment (4 configurations) | Completed |
| Hyperparameter tuning of remaining candidate algorithms | Pending |
| Final held-out test evaluation | Pending |
| Model selection for FPGA implementation | Pending |
| FPGA model implementation | Pending |
| Ethernet packet reception and feature extraction | Pending |
| UART classification output | Pending |
| FPGA resource utilisation analysis | Pending |
| Hardware latency and real-time evaluation | Pending |

---

## 12. Next Steps

The planned next activities are:

1. Use the completed baseline, feature-reduction and model-complexity comparisons to identify promising candidate algorithms.
2. Retain the Decision Tree with max_depth=17, min_samples_leaf=20 and min_samples_split=100 as a candidate. It achieved 84.8491% validation accuracy and 0.848426 Macro-F1 with 9,215 nodes.
3. Retain promising 50-tree and 100-tree Random Forest configurations for further evaluation. The 100-tree, maximum-depth-21 Random Forest with max_features=0.5, min_samples_leaf=2 and min_samples_split=2 achieved 86.3899% validation accuracy and 0.863817 Macro-F1. Increasing min_samples_split to 20 reduced the node count by approximately 40.5%, with 86.3436% accuracy. The min_samples_leaf=5 configuration is another possible complexity trade-off. These configurations remain candidates, not final selections.
4. Compare detection performance with model structure and hardware implementation requirements.
5. Investigate hardware-friendly model representations and implementation requirements.
6. Select candidate models based on detection performance and implementation complexity.
7. Evaluate selected models using the untouched held-out test partition.
8. Begin FPGA implementation and measure actual LUT, FF, BRAM and DSP utilisation.
9. Develop the Ethernet packet reception and feature-extraction pipeline.
10. Integrate classification and UART output for the live demonstration.
11. Measure hardware inference latency and end-to-end processing performance.

The final algorithm and configuration will be selected based on experimental evidence, including detection performance and FPGA implementation requirements, rather than validation accuracy alone.


---

## 13. Additional Hyperparameter Optimization Experiments

Following the initial baseline, feature-reduction and model-complexity experiments, additional hyperparameter experiments were conducted for Logistic Regression, Linear SVM, Decision Tree and Random Forest.

The experiments used the existing 30-feature dataset and the same group-aware model-training and validation partition. The held-out test partition remained untouched.

The purpose was to examine how hyperparameter choices affect detection performance, model structure and computational cost. These experiments do not establish actual FPGA resource utilisation.

### 13.1 Logistic Regression: Regularization Parameter C

The regularization parameter `C` was varied across five values while retaining the StandardScaler and LogisticRegression configuration.

Tested values:

`C = [0.01, 0.1, 1, 10, 100]`

| C | Accuracy | Macro-F1 | Training time (s) | Prediction time (s) |
|---:|---:|---:|---:|---:|
| 0.01 | **73.7358%** | **0.736520** | 4.310 | 0.109 |
| 0.1 | 73.7007% | 0.736155 | 3.873 | 0.110 |
| 1 | 73.6987% | 0.736134 | 3.495 | 0.088 |
| 10 | 73.6987% | 0.736134 | 3.799 | 0.088 |
| 100 | 73.6987% | 0.736134 | 3.316 | 0.106 |

#### Observations

- `C=0.01` produced the best validation result among the tested configurations.
- The improvement over `C=1` was small: approximately 0.0371 percentage points in accuracy.
- All configurations converged in 21 iterations.
- The tested C values had little influence on the validation performance.

The value `C=0.01` is retained as the best tested Logistic Regression candidate, but the improvement is not substantial.

Results: `results/logistic_regression_C_comparison.csv`

### 13.2 Linear SVM: Regularization Parameter C

The regularization parameter `C` was varied across five values using StandardScaler and LinearSVC.

Tested values:

`C = [0.01, 0.1, 1, 10, 100]`

| C | Accuracy | Macro-F1 | ATTACK precision | ATTACK recall | Training time (s) |
|---:|---:|---:|---:|---:|---:|
| 0.01 | **73.6184%** | **0.735267** | 0.739352 | 0.762720 | 18.220 |
| 0.1 | 73.6156% | 0.735237 | 0.739310 | 0.762726 | 16.594 |
| 1 | 73.6167% | 0.735248 | 0.739318 | 0.762742 | 16.759 |
| 10 | 73.6164% | 0.735245 | 0.739314 | 0.762742 | 17.298 |
| 100 | 73.6164% | 0.735245 | 0.739314 | 0.762742 | Not separately recorded here |

#### Observations

- `C=0.01` produced the highest displayed accuracy and Macro-F1, but the differences between configurations were negligible.
- All configurations converged in six iterations.
- The C-parameter sweep did not produce a meaningful performance improvement.

The value `C=0.01` is retained as the best tested configuration, not as a final model selection.

Results: `results/linear_svm_C_comparison.csv`

### 13.3 Decision Tree: Minimum Samples per Leaf

The minimum number of samples required at a leaf node was varied while holding maximum depth at 17 and the other baseline parameters fixed.

Tested values:

`min_samples_leaf = [1, 2, 5, 10, 20, 50]`

| Minimum leaf samples | Accuracy | Macro-F1 | Nodes | Leaves |
|---:|---:|---:|---:|---:|
| 1 | 84.7503% | 0.847453 | 24,513 | 12,257 |
| 2 | 84.7357% | 0.847313 | 23,763 | 11,882 |
| 5 | 84.7563% | 0.847512 | 20,461 | 10,231 |
| 10 | 84.8060% | 0.848009 | 16,893 | 8,447 |
| 20 | **84.8291%** | **0.848234** | 13,379 | 6,690 |
| 50 | 84.8034% | 0.847964 | 8,949 | 4,475 |

#### Observations

- `min_samples_leaf=20` produced the best validation accuracy and Macro-F1 in this experiment.
- Compared with a minimum leaf size of 1, it reduced the number of nodes by approximately 45.4% while slightly improving detection performance.
- A minimum leaf size of 50 produced a smaller tree, but with a small reduction in Macro-F1 relative to the best configuration.

Results: `results/decision_tree_leaf_comparison.csv`

### 13.4 Decision Tree: Minimum Samples Required to Split

The minimum number of samples required to split an internal node was varied while holding maximum depth at 17 and minimum leaf size at 20.

Tested values:

`min_samples_split = [2, 5, 10, 20, 50, 100]`

| Minimum split samples | Accuracy | Macro-F1 | Nodes | Leaves |
|---:|---:|---:|---:|---:|
| 2 | 84.8291% | 0.848234 | 13,379 | 6,690 |
| 5 | 84.8291% | 0.848234 | 13,379 | 6,690 |
| 10 | 84.8291% | 0.848234 | 13,379 | 6,690 |
| 20 | 84.8291% | 0.848234 | 13,379 | 6,690 |
| 50 | 84.8431% | 0.848371 | 12,261 | 6,131 |
| 100 | **84.8491%** | **0.848426** | **9,215** | **4,608** |

#### Observations

- Split values from 2 through 20 produced identical results for this configuration.
- `min_samples_split=100` produced the best validation accuracy and Macro-F1.
- Compared with `min_samples_split=2`, the resulting tree had approximately 31.1% fewer nodes and slightly better validation performance.
- The current best tested Decision Tree candidate therefore uses `max_depth=17`, `min_samples_leaf=20` and `min_samples_split=100`.

Results: `results/decision_tree_split_comparison.csv`

### 13.5 Random Forest: Maximum Features Considered at Each Split

The `max_features` parameter was varied while keeping the number of trees at 100, maximum depth at 21 and the other Random Forest parameters fixed.

Tested values:

`max_features = [sqrt, log2, 0.25, 0.5]`

| max_features | Accuracy | Macro-F1 | ATTACK precision | ATTACK recall | Nodes | Training time (s) |
|---|---:|---:|---:|---:|---:|---:|
| sqrt | 86.0906% | 0.860817 | 0.879022 | 0.850132 | 6,654,984 | 120.208 |
| log2 | 85.9767% | 0.859679 | 0.878031 | 0.848861 | 6,442,488 | 107.606 |
| 0.25 | 86.2191% | 0.862106 | 0.880560 | 0.851030 | 6,554,326 | 148.770 |
| 0.5 | **86.3756%** | **0.863676** | **0.882642** | **0.851863** | **6,378,064** | 282.155 |

#### Observations

- `max_features=0.5` produced the best validation accuracy and Macro-F1 among the tested configurations.
- Compared with `sqrt`, accuracy improved by approximately 0.2849 percentage points.
- The `0.5` configuration also had the lowest total node count among the four configurations.
- Its training time was substantially higher, increasing from approximately 120.2 seconds to 282.2 seconds.
- The result illustrates that a configuration with better detection performance and fewer nodes can still have a higher training cost.

The 100-tree Random Forest with maximum depth 21 and `max_features=0.5` is retained as a candidate for further evaluation. This configuration has not yet been evaluated on the untouched test partition or implemented on FPGA.

Results: `results/random_forest_max_features_comparison.csv`



### 13.6 Random Forest: Minimum Samples per Leaf

This experiment investigated the effect of increasing the minimum number
of training samples required at each leaf node of a Random Forest tree.

The experiment used the same 30-feature dataset and group-aware
model-training and validation partition.

The following parameters were held fixed:

- Number of trees: 100
- Maximum depth: 21
- Criterion: Gini
- Minimum samples required to split: 2
- Maximum features: 0.5
- Random state: 42
- Parallel jobs: 4

The parameter varied was:

`min_samples_leaf = [2, 5, 10, 20]`

The previously tested configuration with `min_samples_leaf=1` is included
as a reference for comparison.

| Minimum leaf samples | Accuracy | Macro-F1 | ATTACK precision | ATTACK recall | Total nodes | Training time (s) |
|---:|---:|---:|---:|---:|---:|---:|
| 1 (reference) | 86.3756% | 0.863676 | 0.882642 | 0.851863 | 6,378,064 | 282.155 |
| 2 | **86.3899%** | **0.863817** | 0.882576 | 0.852263 | 5,858,262 | 298.701 |
| 5 | 86.3542% | 0.863455 | 0.881677 | 0.852608 | 4,561,632 | 302.800 |
| 10 | 86.2934% | 0.862841 | 0.880529 | 0.852718 | 3,371,064 | 286.120 |
| 20 | 86.1754% | 0.861657 | 0.878912 | 0.852159 | 2,280,936 | 274.237 |

#### Observations

- `min_samples_leaf=2` produced the highest validation accuracy and Macro-F1 among the tested configurations.
- Compared with the reference configuration (`min_samples_leaf=1`), it reduced total nodes by approximately 8.15% while slightly improving validation accuracy.
- `min_samples_leaf=5` reduced total nodes by approximately 28.48%, with an accuracy decrease of only 0.0214 percentage points relative to the reference.
- `min_samples_leaf=10` reduced total nodes by approximately 47.15%, with an accuracy decrease of approximately 0.0822 percentage points.
- `min_samples_leaf=20` reduced total nodes by approximately 64.23%, but its accuracy decreased by approximately 0.2002 percentage points.
- The results illustrate a trade-off between detection performance and tree structure. The minimum leaf size of 5 is a possible compromise, while the minimum leaf size of 2 provides the best validation metrics in this experiment.

The results suggest that increasing the minimum leaf size can substantially reduce the number of nodes in the ensemble. However, node count is only a software-level complexity indicator and does not directly establish FPGA resource utilisation.

The measured prediction times represent batch prediction over the complete validation partition, not individual-packet or end-to-end hardware latency.

Results: `results/random_forest_leaf_comparison.csv`

### 13.7 Random Forest: Minimum Samples Required to Split

This experiment investigated the effect of the minimum number of training
samples required to split an internal node in a Random Forest.

The experiment used the same 30 input features and group-aware
model-training and validation partition.

The following parameters were held fixed:

- Number of trees: 100
- Maximum depth: 21
- Criterion: Gini
- Minimum samples per leaf: 2
- Maximum features: 0.5
- Random state: 42
- Parallel jobs: 4

The parameter varied was:

`min_samples_split = [5, 10, 20, 50, 100]`

The previously tested configuration with `min_samples_split=2` is included
as a reference.

| Minimum split samples | Accuracy | Balanced accuracy | Macro-F1 | ATTACK precision | ATTACK recall | Total nodes | Training time (s) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 2 (reference) | **86.3899%** | Not recorded | **0.863817** | 0.882576 | 0.852263 | 5,858,262 | 298.701 |
| 5 | 86.3853% | 0.864374 | 0.863772 | 0.882634 | 0.852088 | 5,553,198 | 424.009 |
| 10 | 86.3708% | 0.864188 | 0.863620 | 0.881760 | 0.852871 | 4,538,788 | 453.755 |
| 20 | 86.3436% | 0.863904 | 0.863347 | 0.881272 | 0.852888 | 3,482,998 | 417.274 |
| 50 | 86.2260% | 0.862688 | 0.862163 | 0.879453 | 0.852592 | 2,236,726 | 335.624 |
| 100 | 86.1220% | 0.861600 | 0.861115 | 0.877597 | 0.852657 | 1,515,878 | 336.933 |

#### Observations

- The reference configuration with `min_samples_split=2` produced the highest validation accuracy and Macro-F1.
- Increasing the minimum split requirement progressively reduced the total number of nodes.
- At `min_samples_split=20`, the node count decreased by approximately 40.5% compared with the reference, while accuracy decreased by approximately 0.0463 percentage points.
- At `min_samples_split=100`, the node count decreased by approximately 74.1%, while accuracy decreased by approximately 0.2679 percentage points.
- Values 10 and 20 provide possible compromises between validation performance and software-level model complexity.
- Training time did not decrease monotonically as the minimum split requirement increased.

These results demonstrate a trade-off between detection performance and ensemble structure. The configurations remain candidates for further evaluation, not final selections.

Node counts are software-level complexity indicators and do not represent actual FPGA LUT, FF, BRAM or DSP utilisation. Prediction times represent batch prediction over the validation partition, not individual-packet or end-to-end hardware latency.

Results: `results/random_forest_split_comparison.csv`

### 13.8 Random Forest: Number of Trees

This experiment investigated how the number of decision trees in a
Random Forest affects intrusion detection performance and ensemble
complexity.

The experiment used the same 30 input features and group-aware
model-training and validation partition used in the previous Random
Forest experiments.

The following parameters were held fixed:

- Criterion: Gini
- Maximum depth: 21
- Minimum samples per split: 2
- Minimum samples per leaf: 2
- Maximum features: 0.5
- Random state: 42
- Parallel jobs: 4

The parameter varied was:

`n_estimators = [25, 50, 100, 150, 200]`

| Trees | Accuracy | Balanced accuracy | Macro-F1 | ATTACK precision | ATTACK recall | Total nodes | Total leaves | Training time (s) | Prediction time (s) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 25 | 86.2348% | 0.862865 | 0.862266 | 0.881107 | 0.850685 | 1,453,717 | 726,871 | 79.264 | 0.522 |
| 50 | 86.3419% | 0.863926 | 0.863336 | 0.881969 | 0.851967 | 2,921,744 | 1,460,897 | 150.610 | 1.048 |
| 100 | 86.3899% | 0.864414 | 0.863817 | 0.882576 | 0.852263 | 5,858,262 | 2,929,181 | 295.962 | 1.932 |
| 150 | 86.4056% | 0.864553 | 0.863971 | 0.882404 | 0.852827 | 8,760,324 | 4,380,237 | 432.074 | 2.927 |
| 200 | **86.4093%** | **0.864590** | **0.864008** | 0.882426 | **0.852882** | 11,706,384 | 5,853,292 | 586.141 | 3.894 |

#### Observations

- The 200-tree configuration achieved the highest validation accuracy, balanced accuracy and Macro-F1 among the tested configurations.
- Increasing the number of trees progressively increased the total number of nodes, leaves, training time and batch prediction time.
- Increasing the tree count from 100 to 200 improved accuracy by only approximately 0.0194 percentage points and Macro-F1 by approximately 0.000191.
- The total node count increased from 5,858,262 to 11,706,384, approximately doubling the ensemble's software-level structure.
- The 100-tree configuration therefore represents a possible compromise between validation performance and model complexity. The 150-tree and 200-tree configurations remain candidates for comparison.
- The results show diminishing improvements in validation performance as more trees are added.

An earlier ensemble-size experiment used different settings, including
maximum depth 10, `max_features="sqrt"` and minimum leaf size 1.
Its results are not directly comparable with this experiment.

Node and leaf counts are software-level complexity indicators and do
not directly represent FPGA LUT, FF, BRAM or DSP utilisation.
Prediction times represent batch prediction over the validation
partition, not individual-packet or end-to-end hardware latency.

Results: `results/random_forest_size_updated_comparison.csv`

### 13.9 Gradient Boosting: Maximum Tree Depth

This experiment investigated the effect of maximum decision-tree depth
on Gradient Boosting classification performance and model complexity.

The experiment used the same 30-feature reduced input set and the
group-aware model-training and validation partition used in the
previous Gradient Boosting feature-reduction experiment.

The following parameters were held fixed:

- Number of estimators: 100
- Learning rate: 0.1
- Minimum samples per split: 2
- Minimum samples per leaf: 1
- Random state: 42

The parameter varied was:

`max_depth = [1, 2, 3, 4, 5]`

| Maximum depth | Accuracy | Balanced accuracy | Macro-F1 | ATTACK precision | ATTACK recall | Total nodes | Total leaves | Training time (s) | Prediction time (s) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 78.6036% | 0.784674 | 0.785117 | 0.782295 | 0.816783 | 300 | 200 | 158.446 | 0.360 |
| 2 | 82.4348% | 0.824669 | 0.824216 | 0.841318 | 0.817101 | 700 | 400 | 295.012 | 0.366 |
| 3 | 83.3348% | 0.833574 | 0.833198 | 0.848412 | 0.828239 | 1,500 | 800 | 419.846 | 0.463 |
| 4 | 84.1372% | 0.841762 | 0.841261 | 0.858782 | 0.832556 | 3,098 | 1,599 | 539.255 | 0.522 |
| 5 | **84.6837%** | **0.847284** | **0.846738** | **0.864970** | **0.836764** | 6,272 | 3,186 | 668.705 | 0.639 |

#### Observations

- The maximum-depth-5 configuration achieved the highest validation accuracy, balanced accuracy, Macro-F1, ATTACK precision and ATTACK recall among the five tested configurations.
- Increasing maximum depth progressively improved validation performance, but also increased the number of nodes and leaves.
- Compared with depth 3, depth 5 improved accuracy by approximately 1.35 percentage points and Macro-F1 by approximately 0.01354.
- The total node count increased from 1,500 at depth 3 to 6,272 at depth 5, while training time increased from approximately 419.85 seconds to 668.70 seconds.
- Depth 5 is the strongest configuration in this experiment, while shallower configurations remain relevant when considering model complexity and implementation constraints.

Node and leaf counts are software-level complexity indicators and do
not directly represent FPGA LUT, FF, BRAM or DSP utilisation.
Prediction times represent batch prediction over the validation
partition, not individual-packet or end-to-end hardware latency.

The depth-5 configuration is a candidate for further evaluation, not a
final model selection. The held-out test partition remains reserved
for final evaluation after model selection.

Results: `results/gradient_boosting_depth_comparison.csv`

### 13.10 Overall Interpretation

The additional experiments show that hyperparameter tuning should consider multiple aspects together:

- Detection performance, including accuracy and Macro-F1.
- Model structure, including nodes and leaves for tree-based models.
- Computational cost, including training and batch prediction time.
- Suitability for eventual hardware implementation.

The Decision Tree experiments demonstrate that increasing minimum leaf and split requirements can reduce tree size without necessarily reducing detection performance.

The Random Forest `max_features` experiment shows that changing the number of candidate features considered at each split can influence both detection performance and ensemble structure.

For Logistic Regression and Linear SVM, changing C produced only small differences in validation performance. Their hardware complexity should be examined through their coefficient representations, feature count and numerical precision rather than treating C itself as a direct measure of hardware size.

Node and leaf counts remain software-level complexity indicators. Actual FPGA resource utilisation must be established through synthesis and implementation.

These experiments use one validation partition and one fixed random state. Their best configurations are candidates for further evaluation, not final model selections.

### 13.11 AdaBoost: Estimator Count, Learning Rate and Base-Tree Depth

Three experiments were conducted to investigate the influence of
AdaBoost hyperparameters on binary intrusion detection performance
using the 30-feature reduced dataset and the same model-training and
validation partition.

AdaBoost uses a sequence of weak learners. In these experiments,
decision trees were used as the base estimators.

#### A. Number of estimators

The following parameters were held fixed:

- Base decision-tree maximum depth: 3
- Learning rate: 0.1
- Random state: 42

The number of estimators was varied:

`n_estimators = [50, 100, 200, 300]`

| Estimators | Accuracy | Balanced accuracy | Macro-F1 | ATTACK precision | ATTACK recall | Total nodes | Training time (s) | Prediction time (s) | Model size (KB) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 50 | 79.3080% | 0.794478 | 0.793080 | 0.827699 | 0.761520 | 516 | 301.98 | 1.168 | 61.77 |
| 100 | 79.6013% | 0.797133 | 0.796001 | 0.826233 | 0.770713 | 966 | 593.85 | 2.400 | 116.46 |
| 200 | 80.2977% | 0.803793 | 0.802934 | 0.828356 | 0.784552 | 1,866 | 1,206.87 | 4.657 | 225.83 |
| 300 | **80.6315%** | **0.807072** | **0.806263** | **0.830717** | **0.789215** | 2,766 | 2,107.78 | 10.653 | 335.21 |

Increasing the number of estimators improved validation performance,
but also increased training time, prediction time, node count and
serialized model size. The improvement in Macro-F1 from 200 to 300
estimators was relatively small compared with the additional
computational cost.

#### B. Learning rate

The number of estimators was fixed at 100 and the base-tree maximum
depth was fixed at 3. The learning rate was varied:

`learning_rate = [0.01, 0.05, 0.1, 0.5, 1.0]`

| Learning rate | Accuracy | Balanced accuracy | Macro-F1 | ATTACK precision | ATTACK recall | Total nodes | Training time (s) | Model size (KB) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.01 | 76.5533% | 0.769169 | 0.764870 | 0.836799 | 0.683433 | 1,470 | 648.71 | 155.83 |
| 0.05 | 79.3126% | 0.794538 | 0.793126 | 0.827977 | 0.761241 | 1,030 | 543.99 | 121.46 |
| 0.10 | 79.6013% | 0.797133 | 0.796001 | 0.826233 | 0.770713 | 966 | 512.64 | 116.46 |
| 0.50 | 81.1735% | 0.812190 | 0.811629 | 0.831280 | 0.801454 | 916 | 502.87 | 112.55 |
| 1.00 | **82.6224%** | **0.826260** | **0.826020** | **0.838631** | **0.825412** | 1,092 | 507.77 | 126.30 |

The learning rate of 1.0 produced the highest validation performance
among the tested values. The results also show that increasing the
learning rate did not cause a monotonic increase in model size or
training time.

#### C. Base decision-tree depth

The number of estimators was fixed at 100 and the learning rate was
fixed at 1.0. The base decision-tree maximum depth was varied:

`max_depth = [1, 2, 3, 4, 5]`

| Base-tree depth | Accuracy | Balanced accuracy | Macro-F1 | ATTACK precision | ATTACK recall | Total nodes | Training time (s) | Model size (KB) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 78.7480% | 0.787899 | 0.787363 | 0.807244 | 0.778033 | 300 | 289.84 | 64.43 |
| 2 | 81.7506% | 0.817958 | 0.817400 | 0.836810 | 0.807294 | 682 | 600.52 | 94.27 |
| 3 | 82.6224% | 0.826260 | 0.826020 | 0.838631 | 0.825412 | 1,092 | 854.98 | 126.30 |
| 4 | 83.3165% | 0.833498 | 0.833039 | 0.849965 | 0.825648 | 1,940 | 1,109.95 | 192.55 |
| 5 | **83.7668%** | **0.837776** | **0.837491** | **0.850601** | **0.835246** | 3,692 | 1,180.08 | 329.43 |

The depth-5 base-tree configuration produced the highest validation
metrics among the tested depths, with a corresponding increase in
model complexity.

#### AdaBoost interpretation

The strongest tested AdaBoost configuration was:

- Number of estimators: 100
- Learning rate: 1.0
- Base decision-tree maximum depth: 5
- Accuracy: 83.7668%
- Macro-F1: 0.837491
- ATTACK recall: 0.835246
- Total nodes: 3,692
- Serialized model size: 329.43 KB

This configuration is the best candidate among the reported
experiments, not a proven global optimum.

The three experiments varied different parameters under different
fixed settings. In particular, the estimator-count experiment used
learning rate 0.1 and depth 3, whereas the depth experiment used
learning rate 1.0. Therefore, the results do not establish the
performance of a combined configuration such as 300 estimators,
learning rate 1.0 and depth 5.

AdaBoost training is sequential, and its training time increased
substantially as the number and complexity of weak learners increased.
This computational cost must be considered alongside detection
performance.

Results:

- `results/adaboost_estimators_comparison.csv`
- `results/adaboost_learning_rate_comparison.csv`
- `results/adaboost_depth_comparison.csv`

### 13.12 Extra Trees: Estimator Count, Maximum Depth and Minimum Leaf Size

Three experiments were conducted to study the effect of ensemble size
and tree complexity on Extra Trees classification performance.

All experiments used the same 30 input features and the group-aware
model-training and validation partition.

#### A. Number of estimators

The following parameters were held fixed:

- Maximum depth: 10
- Minimum samples per split: 2
- Minimum samples per leaf: 1
- Maximum features: square root of the input feature count
- Criterion: Gini
- Random state: 42
- Parallel jobs: 4

The number of estimators was varied:

`n_estimators = [50, 100, 200, 300]`

| Estimators | Accuracy | Balanced accuracy | Macro-F1 | ATTACK precision | ATTACK recall | Total nodes | Training time (s) | Prediction time (s) | Model size (KB) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 50 | 74.4822% | 0.746211 | 0.744822 | 0.778449 | 0.713462 | 42,248 | 16.98 | 0.287 | 3,322.13 |
| 100 | 74.6073% | 0.747524 | 0.746071 | 0.780594 | 0.713297 | 84,444 | 33.24 | 0.508 | 6,638.23 |
| 200 | 74.7666% | 0.749111 | 0.747665 | 0.782128 | 0.715050 | 172,380 | 66.95 | 0.947 | 13,547.29 |
| 300 | **74.8075%** | **0.749590** | **0.748071** | **0.783540** | **0.713856** | 262,494 | 98.47 | 1.428 | 20,626.51 |

Increasing the number of estimators produced only a small improvement
in validation performance while increasing the ensemble size and
computational cost.

#### B. Maximum tree depth

The number of estimators was fixed at 100. The maximum depth was
varied:

`max_depth = [5, 10, 15, 20]`

| Maximum depth | Accuracy | Balanced accuracy | Macro-F1 | ATTACK precision | ATTACK recall | Total nodes | Training time (s) | Prediction time (s) | Model size (KB) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 5 | 70.9046% | 0.710162 | 0.709042 | 0.738559 | 0.683833 | 5,572 | 13.97 | 0.309 | 476.35 |
| 10 | 74.6073% | 0.747524 | 0.746071 | 0.780594 | 0.713297 | 84,444 | 32.70 | 0.521 | 6,638.23 |
| 15 | 78.1655% | 0.782673 | 0.781637 | 0.810308 | 0.758682 | 678,026 | 52.07 | 0.727 | 53,011.82 |
| 20 | **80.7483%** | **0.808196** | **0.807424** | **0.831161** | **0.791390** | 3,167,888 | 76.29 | 1.356 | 247,532.29 |

Increasing maximum depth substantially improved validation
performance, but also increased the number of nodes and serialized
model size.

#### C. Minimum samples per leaf

The maximum depth was fixed at 20, with 100 estimators. The minimum
number of samples required at a leaf was varied:

`min_samples_leaf = [1, 2, 4, 8, 16]`

| Minimum leaf samples | Accuracy | Balanced accuracy | Macro-F1 | ATTACK precision | ATTACK recall | Total nodes | Training time (s) | Model size (KB) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 80.7483% | 0.808196 | 0.807424 | 0.831161 | 0.791390 | 3,167,888 | 80.96 | 247,532.29 |
| 2 | **80.7977%** | **0.808697** | **0.807919** | 0.831760 | 0.791718 | 2,448,426 | 79.33 | 191,324.32 |
| 4 | 80.5833% | 0.806707 | 0.805797 | 0.832097 | 0.786081 | 1,772,820 | 82.45 | 138,542.60 |
| 8 | 80.1578% | 0.802409 | 0.801537 | 0.827211 | 0.782816 | 1,153,178 | 82.97 | 90,133.07 |
| 16 | 79.7920% | 0.798805 | 0.797886 | 0.824437 | 0.777945 | 785,128 | 76.05 | 61,379.17 |

A minimum leaf size of 2 produced a slightly higher Macro-F1 than
a minimum leaf size of 1 while reducing the total node count by
approximately 22.7%.

#### Extra Trees interpretation

Among the tested configurations, the strongest Extra Trees candidate
was:

- Number of estimators: 100
- Maximum depth: 20
- Minimum samples per split: 2
- Minimum samples per leaf: 2
- Maximum features: square root of the input feature count
- Criterion: Gini
- Accuracy: 80.7977%
- Macro-F1: 0.807919
- ATTACK recall: 0.791718
- Total nodes: 2,448,426
- Serialized model size: approximately 186.84 MiB

The model size and node count are particularly important observations.
Although Extra Trees achieved reasonable validation performance, its
large serialized model suggests a potentially challenging memory
requirement for hardware implementation.

The best values from separate experiments have not been jointly
optimized. The configuration above is a candidate based on the
depth-20 leaf-size experiment, not a globally optimized model.

Results:

- `results/extra_trees_estimators_comparison.csv`
- `results/extra_trees_depth_comparison.csv`
- `results/extra_trees_leaf_comparison.csv`

### 13.13 Gaussian Naive Bayes: Variance Smoothing

This experiment investigated the effect of the `var_smoothing`
parameter on Gaussian Naive Bayes classification performance.

The experiment used the same 30-feature reduced input set and the
full model-training and validation partitions.

The parameter varied was:

`var_smoothing = [1e-12, 1e-11, 1e-10, 1e-9, 1e-8, 1e-7, 1e-6]`

The default scikit-learn value is 1e-9.

| Variance smoothing | Accuracy | Balanced accuracy | Macro-F1 | ATTACK precision | ATTACK recall | Training time (s) | Prediction time (s) | Model size (KB) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1e-12 | 64.5206% | 0.652397 | 0.637913 | 0.746985 | 0.482816 | 0.989 | 0.115 | 2.24 |
| 1e-11 | **68.4600%** | **0.680608** | **0.679755** | 0.670991 | 0.774746 | 0.546 | 0.116 | 2.24 |
| 1e-10 | 61.7959% | 0.607073 | 0.584842 | 0.591406 | 0.863763 | 0.549 | 0.118 | 2.24 |
| 1e-9 | 61.2333% | 0.600580 | 0.573250 | 0.585445 | 0.877739 | 0.727 | 0.119 | 2.24 |
| 1e-8 | 61.9892% | 0.607805 | 0.579248 | 0.589346 | 0.892832 | 0.562 | 0.117 | 2.24 |
| 1e-7 | 62.4686% | 0.611782 | 0.578745 | 0.590163 | 0.916078 | 0.642 | 0.117 | 2.24 |
| 1e-6 | 62.0186% | 0.607000 | 0.571630 | 0.586692 | **0.917935** | 0.597 | 0.120 | 2.24 |

#### Observations

- The value 1e-11 achieved the highest accuracy and Macro-F1 among
  the tested configurations.
- The value 1e-6 achieved the highest ATTACK recall, but its Macro-F1
  was substantially lower.
- The results demonstrate a trade-off between detecting attacks and
  maintaining balanced classification performance.
- The serialized model size remained approximately 2.24 KB across
  all configurations.
- Training and validation prediction were computationally inexpensive
  compared with the tree-ensemble experiments.

The best tested GaussianNB configuration by Macro-F1 was
`var_smoothing=1e-11`. However, its Macro-F1 of 0.679755 remains
substantially below the stronger tree-based candidates.

GaussianNB assumes conditional independence between input features
given the class. Correlations among network traffic features may
limit its classification performance. Hyperparameter adjustment
cannot necessarily overcome this modelling assumption.

Results: `results/naive_bayes_smoothing_comparison.csv`

### 13.14 K-Nearest Neighbours: Neighbour Count and Voting Weights

This experiment investigated the influence of neighbour count and
voting strategy on KNN classification performance.

Unlike the other full-validation experiments, KNN was evaluated using
a reproducible subset:

- Training records: 20,000
- Validation records: 10,000
- Input features: 30
- Training sample random state: 42
- Validation sample random state: 42

Features were standardized using a scaler fitted only on the
training subset. The same fitted scaler was applied to the validation
subset.

The following settings were used:

- Distance metric: Euclidean
- Search algorithm: brute force
- Parallel jobs: 2

The parameters varied were:

`n_neighbors = [3, 5, 7, 11, 15]`

`weights = ["uniform", "distance"]`

| Neighbours | Voting weights | Accuracy | Balanced accuracy | Macro-F1 | ATTACK precision | ATTACK recall | Prediction time (s) |
|---:|---|---:|---:|---:|---:|---:|---:|
| 3 | Uniform | 77.0300% | 0.771302 | 0.770263 | 0.798817 | 0.749139 | 0.205 |
| 5 | Uniform | 77.3800% | 0.774804 | 0.773763 | 0.802326 | 0.752583 | 0.191 |
| 7 | Uniform | 77.7300% | 0.778434 | 0.777277 | 0.807590 | 0.753349 | 0.203 |
| 11 | Uniform | 77.9200% | 0.780324 | 0.779176 | 0.809348 | 0.755454 | 0.206 |
| 15 | Uniform | 78.1500% | 0.782570 | 0.781470 | 0.810877 | 0.758898 | 0.266 |
| 3 | Distance | 76.7800% | 0.768620 | 0.767736 | 0.793927 | 0.750478 | 0.213 |
| 5 | Distance | 77.1900% | 0.772878 | 0.771860 | 0.800082 | 0.751244 | 0.205 |
| 7 | Distance | 77.7500% | 0.778598 | 0.777474 | 0.807291 | 0.754305 | 0.183 |
| 11 | Distance | 78.1100% | 0.782251 | 0.781079 | 0.811615 | 0.756793 | 0.172 |
| 15 | Distance | **78.3600%** | **0.784606** | **0.783562** | **0.812067** | **0.762342** | 0.190 |

#### Observations

- The best tested configuration used 15 neighbours with distance
  weighting.
- Its accuracy was 78.36%, and its Macro-F1 was 0.783562.
- Increasing the neighbour count generally improved validation
  performance within the tested range.
- Distance weighting produced a small improvement over uniform
  weighting at 15 neighbours.
- KNN training time was very small because the algorithm primarily
  stores the training samples rather than constructing a complex
  predictive model during fitting.
- The serialized model, including the scaler, was approximately
  4,846 KB (4.73 MiB).

#### Evaluation limitation and hardware implications

The KNN results must not be directly ranked against the other
algorithms evaluated on the complete 350,203-record validation
partition. The KNN results are based on a 10,000-record validation
subset and 20,000 training records.

KNN prediction requires distance calculations between each incoming
sample and stored training samples. Consequently, increasing the
number of stored samples can increase memory requirements and
inference computation.

This characteristic may make KNN less suitable for a resource-
constrained FPGA implementation, despite its relatively simple
training procedure.

The best tested KNN configuration is a subset-evaluation candidate,
not a final model selection.

Results: `results/knn_comparison.csv`

### 13.15 Overall Interpretation of Additional Experiments

The additional hyperparameter experiments broadened the evaluation
to include AdaBoost, Extra Trees, Gaussian Naive Bayes and KNN.

The results illustrate that classification performance alone is
insufficient for selecting a model for an FPGA-based intrusion
detection system.

The experiments reveal several different trade-offs:

- AdaBoost achieved its best tested Macro-F1 of 0.837491 with
  100 estimators, learning rate 1.0 and base-tree depth 5, but
  required substantially more training time than several alternatives.
- Extra Trees achieved a Macro-F1 of 0.807919 in its best tested
  leaf-size configuration, but its serialized model was approximately
  186.84 MiB.
- GaussianNB had a very small serialized model and low software
  computation time, but its best tested Macro-F1 was only 0.679755.
- KNN achieved a Macro-F1 of 0.783562 on a smaller subset, but
  storing training samples and performing distance calculations
  introduce memory and inference costs.

These results should be interpreted alongside the previously
investigated Decision Tree, Random Forest and Gradient Boosting
configurations.

The current experiments do not establish a final algorithm.
In particular:

1. KNN was evaluated on a smaller subset and requires a common-size
   evaluation before direct comparison.
2. The hyperparameter searches were limited and generally varied
   one parameter at a time.
3. The best values from separate experiments have not necessarily
   been tested together.
4. Validation results are candidate-selection evidence, not final
   generalization results.
5. Software model size, node count and batch prediction time are
   not substitutes for measured FPGA resource utilisation and
   hardware inference latency.

The next stage should consolidate the strongest candidate
configurations, verify that their evaluation conditions are
comparable, and select a small number of finalists for evaluation
on the untouched test partition.

The eventual hardware evaluation must measure actual FPGA LUT, FF,
BRAM and DSP utilisation, operating frequency, inference latency
and the end-to-end packet-processing path. The final choice must
consider both detection performance and hardware feasibility.


### 13.16 XGBoost: Initial Baseline

XGBoost was evaluated using the same reduced 30-feature dataset and
the existing training and validation partitions used for the other
full-dataset experiments.

The initial configuration was:

- Number of estimators: 100
- Maximum tree depth: 6
- Learning rate: 0.1
- Subsample: 0.8
- Column subsampling per tree: 0.8
- Tree method: histogram (`hist`)
- Maximum histogram bins: 128
- Number of CPU threads: 4
- Random state: 42

#### Validation results

| Metric | Result |
|---|---:|
| Accuracy | 84.7297% |
| Balanced accuracy | 0.847823 |
| Macro-F1 | 0.847212 |
| ATTACK precision | 0.866782 |
| ATTACK recall | 0.835416 |
| Training time | 8.731 s |
| Validation prediction time | 0.119 s |
| Model size | 541.07 KB |
| Boosted rounds | 100 |

Confusion matrix:

| Actual / Predicted | BENIGN | ATTACK |
|---|---:|---:|
| BENIGN | 144,240 | 23,436 |
| ATTACK | 30,041 | 152,486 |

#### Observations

- The baseline achieved a Macro-F1 of 0.847212, making it
  competitive with the tested Gradient Boosting and AdaBoost models.
- Training completed in 8.731 seconds on the available CPU,
  substantially faster than the scikit-learn Gradient Boosting
  experiment.
- The serialized XGBoost model occupied approximately 541.07 KB.
- ATTACK recall was 0.835416. The model therefore missed 30,041
  attacks in the validation partition, which remains an important
  detection limitation.

The model has not yet undergone hyperparameter optimisation.
Consequently, this baseline does not establish its best achievable
performance or suitability for FPGA deployment.

The validation prediction time is a batch measurement on the PC.
It must not be interpreted as FPGA inference latency. Similarly,
the serialized model size does not represent FPGA LUT, FF, BRAM
or DSP utilisation.

The next experiments will investigate XGBoost hyperparameters
while retaining the same dataset split and feature set.

Results: `results/xgboost_baseline.csv`


### 13.17 XGBoost: Maximum Tree Depth

The effect of maximum tree depth was investigated using four
configurations: 3, 4, 6 and 8. All other parameters were held
constant: 100 estimators, learning rate 0.1, subsample 0.8 and
colsample_bytree 0.8.

#### Validation results

| Maximum depth | Accuracy | Macro-F1 | ATTACK precision | ATTACK recall | Training time (s) | Prediction time (s) | Model size (KB) | Total nodes |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 3 | 0.829864 | 0.829788 | 0.851129 | 0.816361 | 6.345 | 0.094 | 113.16 | 1386 |
| 4 | 0.838291 | 0.838193 | 0.857095 | 0.827752 | 4.730 | 0.081 | 184.45 | 2660 |
| 6 | 0.847297 | 0.847212 | 0.866782 | 0.835416 | 5.861 | 0.091 | 541.02 | 8952 |
| 8 | 0.855250 | 0.855160 | 0.873714 | 0.844313 | 7.121 | 0.128 | 1578.72 | 26778 |

#### Observations

- Validation accuracy, Macro-F1 and ATTACK recall improved
  consistently as maximum depth increased across the tested values.
- Depth 8 achieved the highest tested Macro-F1 (0.855160)
  and ATTACK recall (0.844313).
- Increasing depth from 6 to 8 increased model size and node
  count by approximately three times.
- This illustrates a trade-off between detection performance
  and model complexity.

Depth 8 is the leading candidate among the tested configurations,
not a proven global optimum. Further tuning and evaluation on the
untouched test partition are still required.

Serialized model size and node count are software-level complexity
indicators. They do not directly represent FPGA LUT, FF, BRAM or
DSP utilisation.

Results: `results/xgboost_depth_experiment.csv`


### 13.18 XGBoost: Number of Estimators

The effect of the number of boosting estimators was investigated
using 50, 100, 200 and 300 trees. Maximum tree depth was fixed
at 8, while learning rate was 0.1, subsample was 0.8 and
colsample_bytree was 0.8. All other settings were kept constant.

#### Validation results

| Estimators | Accuracy | Macro-F1 | ATTACK precision | ATTACK recall | Training time (s) | Prediction time (s) | Model size (KB) | Total nodes |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 50 | 0.849256 | 0.849158 | 0.867308 | 0.839164 | 6.701 | 0.067 | 861.40 | 14648 |
| 100 | 0.855250 | 0.855160 | 0.873714 | 0.844313 | 7.631 | 0.122 | 1578.72 | 26778 |
| 200 | 0.861686 | 0.861591 | 0.879067 | 0.851808 | 14.235 | 0.298 | 3481.66 | 58970 |
| 300 | 0.864756 | 0.864657 | 0.881539 | 0.855473 | 20.273 | 0.380 | 5467.21 | 92538 |

#### Observations

- Accuracy, Macro-F1 and ATTACK recall improved as the number
  of estimators increased across the tested configurations.
- The 300-estimator configuration achieved the highest tested
  Macro-F1 of 0.864657 and ATTACK recall of 0.855473.
- Increasing the estimator count also increased model size,
  total node count, training time and prediction time.
- The 200-estimator configuration may offer a compromise between
  detection performance and model complexity.
- The results demonstrate that increasing the number of boosting
  trees can improve detection performance, but also increases
  computational and storage requirements.

The 300-estimator configuration is the leading candidate among
the tested estimator counts, not a proven global optimum.
Further hyperparameter tuning and evaluation on the untouched
test partition are required.

Serialized model size and node count are software-level complexity
indicators. They do not directly represent FPGA LUT, FF, BRAM or
DSP utilisation.

Results: `results/xgboost_estimators_experiment.csv`


### 13.19 XGBoost: Learning Rate

The effect of the learning rate was investigated using values
0.01, 0.03, 0.05, 0.1 and 0.2. The number of estimators was fixed
at 300 and maximum tree depth at 8. Subsample was 0.8 and
colsample_bytree was 0.8.

#### Validation results

| Learning rate | Accuracy | Macro-F1 | ATTACK precision | ATTACK recall | Training time (s) | Prediction time (s) | Model size (KB) | Total nodes |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.01 | 0.845567 | 0.845460 | 0.863078 | 0.836386 | 26.528 | 0.364 | 5944.83 | 101298 |
| 0.03 | 0.853856 | 0.853773 | 0.873083 | 0.842001 | 22.442 | 0.376 | 4728.45 | 80260 |
| 0.05 | 0.859090 | 0.859002 | 0.877430 | 0.848121 | 22.485 | 0.431 | 5070.05 | 85964 |
| 0.1 | 0.864756 | 0.864657 | 0.881539 | 0.855473 | 21.819 | 0.453 | 5467.21 | 92538 |
| 0.2 | 0.868039 | 0.867943 | 0.884776 | 0.858635 | 21.675 | 0.394 | 5798.19 | 97956 |

#### Observations

- Accuracy, Macro-F1 and ATTACK recall improved consistently
  across the tested learning rates.
- Learning rate 0.2 achieved the highest tested Macro-F1
  (0.867943) and ATTACK recall (0.858635).
- Increasing the learning rate from 0.1 to 0.2 improved
  Macro-F1 while increasing model size moderately.
- The lowest learning rate, 0.01, produced the largest model
  in this experiment, showing that learning rate does not
  necessarily produce a simple relationship with model size.
- Training and prediction times showed some variation, but
  no major increase in training time was observed at 0.2.

Learning rate 0.2 is the leading candidate among the tested
values. Further regularisation experiments and evaluation on
the untouched test partition are required before final selection.

Serialized model size and node count are software-level complexity
indicators. They do not directly represent FPGA LUT, FF, BRAM or
DSP utilisation.

Results: `results/xgboost_learning_rate_experiment.csv`


### 13.20 XGBoost: Minimum Child Weight

The effect of the minimum child weight parameter was investigated
using values 1, 3, 5, 7 and 10. The number of estimators was fixed
at 300, maximum tree depth at 8 and learning rate at 0.2.
Subsample and colsample_bytree were both fixed at 0.8.

#### Validation results

| Min child weight | Accuracy | Macro-F1 | ATTACK precision | ATTACK recall | Training time (s) | Prediction time (s) | Model size (KB) | Total nodes |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.868039 | 0.867943 | 0.884776 | 0.858635 | 22.576 | 0.445 | 5798.19 | 97956 |
| 3 | 0.867791 | 0.867695 | 0.884550 | 0.858372 | 20.936 | 0.440 | 5107.50 | 86280 |
| 5 | 0.867879 | 0.867783 | 0.884649 | 0.858443 | 20.543 | 0.402 | 4882.65 | 82442 |
| 7 | 0.868402 | 0.868309 | 0.885481 | 0.858547 | 21.262 | 0.369 | 4612.31 | 77850 |
| 10 | 0.868042 | 0.867943 | 0.884521 | 0.858963 | 24.426 | 0.418 | 4371.57 | 73686 |

#### Observations

- The configuration with min_child_weight=7 achieved the highest
  Macro-F1 of 0.868309 among the tested values.
- The configuration with min_child_weight=10 achieved the
  highest ATTACK recall of 0.858963.
- Increasing min_child_weight from 1 to 10 reduced total node
  count by approximately 24.8% and serialized model size by
  approximately 24.6%.
- Detection performance remained very similar across all five
  configurations, while model complexity decreased.
- A min_child_weight value of 7 offers a promising balance
  between validation performance and software model complexity.

The value 7 is the leading candidate among the tested values,
not a proven global optimum. Further tuning and evaluation on
the untouched test partition are required.

Serialized model size and node count are software-level complexity
indicators. They do not directly represent FPGA LUT, FF, BRAM or
DSP utilisation.

Results: `results/xgboost_min_child_weight_experiment.csv`


### 13.21 XGBoost: Gamma Regularisation

The effect of the gamma parameter was investigated using values
0, 0.1, 0.2, 0.5 and 1.0. The number of estimators was fixed
at 300, maximum tree depth at 8, learning rate at 0.2 and
min_child_weight at 7. Subsample and colsample_bytree were both
fixed at 0.8.

Gamma controls the minimum loss reduction required to make a
further tree split. A higher gamma makes splitting more
conservative.

#### Validation results

| Gamma | Accuracy | Balanced accuracy | Macro-F1 | ATTACK precision | ATTACK recall | Training time (s) | Prediction time (s) | Model size (KB) | Total nodes |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0.868402 | 0.868838 | 0.868309 | 0.885481 | 0.858547 | 21.690 | 0.411 | 4612.31 | 77850 |
| 0.1 | 0.868151 | 0.868563 | 0.868054 | 0.884806 | 0.858843 | 19.148 | 0.367 | 4494.71 | 75846 |
| 0.2 | 0.868282 | 0.868725 | 0.868190 | 0.885489 | 0.858273 | 20.160 | 0.442 | 4625.79 | 78078 |
| 0.5 | 0.867857 | 0.868266 | 0.867759 | 0.884474 | 0.858613 | 19.537 | 0.371 | 4539.41 | 76616 |
| 1.0 | 0.868022 | 0.868435 | 0.867925 | 0.884686 | 0.858711 | 19.182 | 0.378 | 4396.33 | 74190 |

#### Observations

- Gamma=0 achieved the highest accuracy (0.868402) and
  Macro-F1 (0.868309) among the tested values.
- Gamma=0.1 achieved the highest ATTACK recall (0.858843),
  although the difference from gamma=0 was very small.
- Gamma=1.0 produced the smallest model, with 74,190 nodes
  and a serialized size of 4396.33 KB.
- Compared with gamma=0, gamma=1.0 reduced node count by
  approximately 4.7% and model size by approximately 4.7%.
- Increasing gamma did not consistently reduce model complexity
  or improve detection performance.
- The differences in classification metrics were small,
  indicating that gamma had a limited effect under the
  selected XGBoost configuration.

Gamma=0 is the leading candidate when prioritising validation
classification performance. Gamma=1.0 is an alternative when
a smaller software model is preferred. Neither is a proven
global optimum.

Further tuning and evaluation on the untouched test partition
are required before final model selection.

Serialized model size and node count are software-level
complexity indicators. They do not directly represent FPGA
LUT, FF, BRAM or DSP utilisation.

Results: `results/xgboost_gamma_experiment.csv`


### 13.22 XGBoost: L1 Regularisation (reg_alpha)

The effect of L1 regularisation was investigated using reg_alpha
values 0, 0.001, 0.01, 0.1, 1.0 and 10.0. The number of
estimators was fixed at 300, maximum tree depth at 8 and
learning rate at 0.2. The min_child_weight parameter was fixed
at 7 and gamma at 0. Subsample and colsample_bytree were both
fixed at 0.8.

The reg_alpha parameter applies L1 regularisation to leaf
weights, penalising large weights and potentially reducing
model complexity.

#### Validation results

| reg_alpha | Accuracy | Balanced accuracy | Macro-F1 | ATTACK precision | ATTACK recall | Training time (s) | Prediction time (s) | Model size (KB) | Total nodes |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0.868402 | 0.868838 | 0.868309 | 0.885481 | 0.858547 | 27.900 | 0.428 | 4612.31 | 77850 |
| 0.001 | 0.868079 | 0.868494 | 0.867983 | 0.884781 | 0.858717 | 23.949 | 0.439 | 4611.73 | 77852 |
| 0.01 | 0.867962 | 0.868376 | 0.867865 | 0.884655 | 0.858618 | 23.765 | 0.470 | 4615.57 | 77916 |
| 0.1 | 0.867957 | 0.868402 | 0.867865 | 0.885219 | 0.857895 | 23.536 | 0.412 | 4601.93 | 77748 |
| 1.0 | 0.868408 | 0.868837 | 0.868314 | 0.885356 | 0.858717 | 23.842 | 0.440 | 4747.42 | 80934 |
| 10.0 | 0.868302 | 0.868699 | 0.868203 | 0.884684 | 0.859330 | 24.695 | 0.395 | 4484.15 | 80510 |

#### Observations

- reg_alpha=1.0 achieved the highest accuracy (0.868408)
  and Macro-F1 (0.868314) among the tested values.
- However, its Macro-F1 improvement over reg_alpha=0 was
  only 0.000005, which is practically negligible.
- reg_alpha=10.0 achieved the highest ATTACK recall (0.859330)
  and the smallest serialized model size (4484.15 KB).
- Compared with reg_alpha=0, reg_alpha=10.0 reduced
  serialized model size by approximately 2.8%, but increased
  the total node count from 77,850 to 80,510.
- Model size and node count did not change consistently
  with increasing regularisation.
- Overall, L1 regularisation had only a small effect on
  classification performance under the tested configuration.

The reg_alpha=0 configuration is retained as the performance
baseline because the small numerical advantage at reg_alpha=1.0
does not represent a meaningful improvement. The reg_alpha=10.0
configuration remains an alternative for further investigation
where serialized model size and ATTACK recall are considered.

Neither configuration is a proven global optimum. Further
hyperparameter evaluation and testing on the untouched test
partition are required before final model selection.

Serialized model size and node count are software-level
complexity indicators. They do not directly represent FPGA
LUT, FF, BRAM or DSP utilisation.

Results: `results/xgboost_reg_alpha_experiment.csv`


### 13.23 XGBoost: L2 Regularisation (reg_lambda)

The effect of L2 regularisation was investigated using reg_lambda
values 0, 0.001, 0.01, 0.1, 1.0 and 10.0. The number of
estimators was fixed at 300, maximum tree depth at 8 and
learning rate at 0.2. The min_child_weight parameter was fixed
at 7 and gamma at 0. Subsample and colsample_bytree were both
fixed at 0.8.

The reg_lambda parameter applies L2 regularisation to leaf
weights. It penalises large squared weights and can help
control model complexity.

#### Validation results

| reg_lambda | Accuracy | Balanced accuracy | Macro-F1 | ATTACK precision | ATTACK recall | Training time (s) | Prediction time (s) | Model size (KB) | Total nodes |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0.868119 | 0.868563 | 0.868028 | 0.885334 | 0.858109 | 23.065 | 0.469 | 4771.18 | 80568 |
| 0.001 | 0.868211 | 0.868631 | 0.868115 | 0.885002 | 0.858728 | 21.770 | 0.426 | 4726.90 | 79828 |
| 0.01 | 0.868282 | 0.868714 | 0.868189 | 0.885293 | 0.858520 | 21.737 | 0.497 | 4628.35 | 78138 |
| 0.1 | 0.868094 | 0.868522 | 0.867999 | 0.885037 | 0.858426 | 21.783 | 0.472 | 4673.53 | 78900 |
| 1.0 | 0.868402 | 0.868838 | 0.868309 | 0.885481 | 0.858547 | 22.604 | 0.505 | 4612.31 | 77850 |
| 10.0 | 0.868082 | 0.868486 | 0.867984 | 0.884591 | 0.858963 | 22.732 | 0.428 | 4575.99 | 77238 |

#### Observations

- reg_lambda=1.0 achieved the highest accuracy (0.868402)
  and Macro-F1 (0.868309) among the tested values.
- reg_lambda=10.0 achieved the highest ATTACK recall
  (0.858963) and the smallest serialized model size
  (4575.99 KB).
- Increasing reg_lambda from 0 to 10 reduced total node
  count by approximately 4.1% and serialized model size
  by approximately 4.1%.
- The changes in classification metrics were small.
  L2 regularisation did not produce a substantial detection
  improvement under the tested configuration.
- The reg_lambda=1.0 result matches the earlier gamma=0
  experiment. This is consistent with XGBoost's default
  reg_lambda value being 1.0.

The reg_lambda=1.0 configuration is retained as the leading
candidate because it achieved the highest validation accuracy
and Macro-F1. The reg_lambda=10.0 configuration is an
alternative when smaller serialized model size and higher
ATTACK recall are prioritised.

Neither configuration is a proven global optimum. Further
hyperparameter evaluation and testing on the untouched test
partition are required before final model selection.

Serialized model size and node count are software-level
complexity indicators. They do not directly represent FPGA
LUT, FF, BRAM or DSP utilisation.

Results: `results/xgboost_reg_lambda_experiment.csv`


### 13.24 LightGBM Baseline

LightGBM was evaluated as an additional gradient-boosting
algorithm for binary intrusion detection. The experiment used
the same 30-feature reduced dataset and group-aware training
and validation partitions used in the other reduced-feature
experiments.

The baseline configuration used 100 estimators, a learning
rate of 0.1, 31 leaves per tree, a maximum depth of -1
(unlimited), feature_fraction=0.8, bagging_fraction=0.8,
bagging_freq=1 and max_bin=127.

#### Validation results

| Metric | Result |
|---|---:|
| Accuracy | 0.851469 |
| Balanced accuracy | 0.851906 |
| Macro-F1 | 0.851370 |
| ATTACK precision | 0.869270 |
| ATTACK recall | 0.841591 |
| Training time (s) | 5.981 |
| Prediction time (s) | 0.432 |
| Model size (KB) | 351.00 |
| Total nodes | 6100 |

The baseline achieved a Macro-F1 of 0.851370. It provided
a useful starting point for investigating the effect of
LightGBM hyperparameters on detection performance and
model complexity.

Results: results/lightgbm_baseline.csv


### 13.25 LightGBM: Number of Leaves (num_leaves)

The effect of the number of leaves per tree was investigated
using values 15, 31, 63, 127 and 255. The number of estimators
was fixed at 100 and the learning rate at 0.1. Other baseline
settings were retained.

#### Validation results

| num_leaves | Accuracy | Macro-F1 | ATTACK recall | Training time (s) | Model size (KB) | Total nodes |
|---:|---:|---:|---:|---:|---:|---:|
| 15 | 0.844453 | 0.844347 | 0.835186 | 5.070 | 179.66 | 2900 |
| 31 | 0.851469 | 0.851370 | 0.841591 | 6.675 | 351.00 | 6100 |
| 63 | 0.857291 | 0.857178 | 0.849447 | 7.187 | 691.48 | 12500 |
| 127 | 0.861906 | 0.861784 | 0.855271 | 9.569 | 1373.09 | 25300 |
| 255 | 0.865966 | 0.865840 | 0.860202 | 9.755 | 2738.87 | 50900 |

#### Observations

- Increasing num_leaves improved accuracy, Macro-F1 and
  ATTACK recall in the tested range.
- The configuration with 255 leaves achieved the highest
  Macro-F1 of 0.865840.
- Increasing the number of leaves also substantially
  increased the number of nodes and serialized model size.
- The improvement in detection performance therefore came
  with increased model complexity.

The 255-leaf configuration was retained for subsequent
experiments, subject to further depth and complexity
evaluation.

Results: results/lightgbm_num_leaves_experiment.csv


### 13.26 LightGBM: Number of Estimators (n_estimators)

The number of boosting estimators was investigated using
50, 100, 200 and 300. The number of leaves was fixed at
255 and the learning rate at 0.1.

#### Validation results

| n_estimators | Accuracy | Macro-F1 | ATTACK recall | Training time (s) | Prediction time (s) | Model size (KB) | Total nodes |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 50 | 0.861192 | 0.861066 | 0.855041 | 6.015 | 0.416 | 1375.55 | 25450 |
| 100 | 0.865966 | 0.865840 | 0.860202 | 11.210 | 0.996 | 2738.87 | 50900 |
| 200 | 0.868562 | 0.868442 | 0.862152 | 16.252 | 1.797 | 5426.16 | 101800 |
| 300 | 0.869901 | 0.869783 | 0.863396 | 22.686 | 2.397 | 8101.91 | 152700 |

#### Observations

- Increasing the number of estimators improved the
  validation metrics across the tested configurations.
- The 300-estimator model achieved the highest Macro-F1
  of 0.869783.
- Model size, node count and prediction time increased
  substantially with the number of estimators.
- The 200-estimator configuration may be worth considering
  as a compromise between performance and model complexity.

The 300-estimator configuration was retained for further
hyperparameter experiments.

Results: results/lightgbm_estimators_experiment.csv


### 13.27 LightGBM: Learning Rate (learning_rate)

The learning rate was investigated using values 0.03,
0.05, 0.1, 0.15 and 0.2. The number of estimators was
fixed at 300 and num_leaves at 255.

#### Validation results

| learning_rate | Accuracy | Macro-F1 | ATTACK recall | Training time (s) | Prediction time (s) | Model size (KB) | Total nodes |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.03 | 0.865886 | 0.865758 | 0.860344 | 31.983 | 3.793 | 8283.88 | 152700 |
| 0.05 | 0.867925 | 0.867801 | 0.862031 | 29.504 | 3.125 | 8204.64 | 152700 |
| 0.1 | 0.869901 | 0.869783 | 0.863396 | 19.062 | 2.426 | 8101.84 | 152700 |
| 0.15 | 0.870115 | 0.870002 | 0.863056 | 17.622 | 2.231 | 8043.05 | 152700 |
| 0.2 | 0.869704 | 0.869595 | 0.862026 | 22.180 | 1.924 | 8006.47 | 152700 |

#### Observations

- A learning rate of 0.15 achieved the highest accuracy
  (0.870115) and Macro-F1 (0.870002).
- A learning rate of 0.1 achieved the highest ATTACK
  recall (0.863396).
- The differences in classification metrics were small.
- The number of nodes remained constant because the
  number and structure of trees were unchanged in this
  experiment.
- Training time and serialized model size varied slightly
  between configurations.

The learning rate of 0.15 was selected as the leading
candidate for subsequent experiments, based on validation
accuracy and Macro-F1.

Results: results/lightgbm_learning_rate_experiment.csv


### 13.28 LightGBM: Minimum Child Samples (min_child_samples)

The effect of the minimum number of samples required in
a leaf was investigated using values 10, 20, 50, 100 and
200. The number of estimators was fixed at 300, learning
rate at 0.15 and num_leaves at 255.

#### Validation results

| min_child_samples | Accuracy | Macro-F1 | ATTACK recall | Training time (s) | Prediction time (s) | Model size (KB) | Total nodes |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 10 | 0.870021 | 0.869906 | 0.863160 | 20.966 | 1.932 | 8025.62 | 152700 |
| 20 | 0.870115 | 0.870002 | 0.863056 | 19.194 | 2.129 | 8043.05 | 152700 |
| 50 | 0.870195 | 0.870084 | 0.862930 | 19.038 | 2.358 | 8084.19 | 152700 |
| 100 | 0.870906 | 0.870791 | 0.864097 | 21.838 | 2.599 | 8127.08 | 152700 |
| 200 | 0.870972 | 0.870860 | 0.863774 | 23.445 | 2.755 | 8159.80 | 152700 |

#### Observations

- A value of 200 achieved the highest accuracy
  (0.870972) and Macro-F1 (0.870860).
- A value of 100 achieved the highest ATTACK recall
  (0.864097).
- The differences in classification performance were
  relatively small.
- All configurations produced the same total node count.
  Therefore, changing min_child_samples did not reduce
  the measured tree-node count in this experiment.

The value 200 was retained as the leading candidate for
subsequent experiments based on accuracy and Macro-F1.

Results: results/lightgbm_min_child_samples_experiment.csv


### 13.29 LightGBM: Maximum Tree Depth (max_depth)

The maximum tree depth was investigated using values
5, 6, 7, 8, 10 and -1. A value of -1 represents unlimited
depth. The number of estimators was fixed at 300,
learning rate at 0.15, num_leaves at 255 and
min_child_samples at 200.

#### Validation results

| max_depth | Accuracy | Macro-F1 | ATTACK recall | Training time (s) | Prediction time (s) | Model size (KB) | Total nodes | Total leaves |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 5 | 0.858613 | 0.858526 | 0.847595 | 12.170 | 1.243 | 933.67 | 16386 | 8343 |
| 6 | 0.862363 | 0.862264 | 0.853014 | 13.762 | 1.665 | 1637.55 | 29736 | 15018 |
| 7 | 0.865618 | 0.865520 | 0.856240 | 16.405 | 2.139 | 2663.21 | 49238 | 24769 |
| 8 | 0.867634 | 0.867535 | 0.858580 | 21.293 | 2.555 | 4034.39 | 75074 | 37687 |
| 10 | 0.870327 | 0.870223 | 0.862009 | 23.431 | 3.469 | 7028.06 | 131190 | 65745 |
| -1 | 0.870972 | 0.870860 | 0.863774 | 21.584 | 2.840 | 8159.78 | 152700 | 76500 |

#### Observations

- Unlimited depth achieved the highest Macro-F1
  (0.870860) among the tested configurations.
- A maximum depth of 10 achieved a Macro-F1 of 0.870223
  with approximately 14.1% fewer nodes than unlimited depth.
- A maximum depth of 8 reduced node count substantially,
  but also reduced Macro-F1 to 0.867535.
- Limiting tree depth therefore provides a way to
  investigate the trade-off between detection performance
  and model complexity.

Depth 10 is a potential compromise, while depth 8 is
a lower-complexity alternative. The unlimited-depth
configuration remains the highest-performing tested
configuration in this experiment.

Results: results/lightgbm_max_depth_experiment.csv


### 13.30 LightGBM: Minimum Split Gain (min_split_gain)

The effect of the minimum loss reduction required to
make a further tree split was investigated using
min_split_gain values 0, 0.01, 0.05, 0.1, 0.2, 0.5
and 1.0.

The number of estimators was fixed at 300, learning
rate at 0.15, num_leaves at 255, maximum depth at 8
and min_child_samples at 200. Other LightGBM settings
were kept unchanged.

#### Validation results

| min_split_gain | Accuracy | Macro-F1 | ATTACK recall | Training time (s) | Prediction time (s) | Model size (KB) | Total nodes |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0.867634 | 0.867535 | 0.858580 | 19.065 | 2.449 | 4034.42 | 75074 |
| 0.01 | 0.867725 | 0.867627 | 0.858547 | 19.364 | 2.536 | 3698.84 | 68836 |
| 0.05 | 0.867791 | 0.867695 | 0.858333 | 18.656 | 2.498 | 3676.72 | 68432 |
| 0.1 | 0.867802 | 0.867704 | 0.858629 | 18.488 | 2.574 | 3657.93 | 68062 |
| 0.2 | 0.867503 | 0.867403 | 0.858470 | 18.883 | 2.656 | 3635.63 | 67646 |
| 0.5 | 0.867208 | 0.867109 | 0.858169 | 17.867 | 2.532 | 3551.79 | 66062 |
| 1.0 | 0.867163 | 0.867062 | 0.858322 | 16.580 | 2.557 | 3505.57 | 65204 |

#### Observations

- min_split_gain=0.1 achieved the highest accuracy
  (0.867802) and Macro-F1 (0.867704) among the tested
  values.
- Increasing min_split_gain generally reduced the
  number of nodes and serialized model size.
- At min_split_gain=1.0, node count and model size
  were approximately 13.1% lower than at zero.
- The reductions in model complexity were accompanied
  by small changes in classification performance.
- The differences in Macro-F1 were small, so the
  observed advantage of 0.1 should not be interpreted
  as a statistically significant improvement.

The min_split_gain=0.1 configuration is retained as
the leading candidate for this experiment. A value of
1.0 is an alternative when lower model complexity is
prioritised.

These results apply to the fixed maximum depth of 8 used
in this experiment. The effect of min_split_gain may differ
when other tree configurations are used.

Results: results/lightgbm_min_split_gain_experiment.csv


### 13.31 LightGBM: Feature Fraction (feature_fraction)

The effect of feature_fraction was investigated using
values 0.5, 0.6, 0.7, 0.8, 0.9 and 1.0.

The number of estimators was fixed at 300, learning
rate at 0.15, num_leaves at 255, maximum depth at -1,
min_child_samples at 200 and min_split_gain at 0.
Other LightGBM settings were kept unchanged.

#### Validation results

| feature_fraction | Accuracy | Macro-F1 | ATTACK recall | Training time (s) | Prediction time (s) | Model size (KB) | Total nodes |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.5 | 0.870889 | 0.870779 | 0.863456 | 22.866 | 2.929 | 8178.68 | 152700 |
| 0.6 | 0.870681 | 0.870571 | 0.863165 | 22.588 | 2.797 | 8169.94 | 152700 |
| 0.7 | 0.871226 | 0.871110 | 0.864524 | 20.218 | 2.664 | 8164.93 | 152700 |
| 0.8 | 0.870972 | 0.870860 | 0.863774 | 20.408 | 2.632 | 8159.78 | 152700 |
| 0.9 | 0.870932 | 0.870820 | 0.863763 | 20.546 | 2.644 | 8157.88 | 152700 |
| 1.0 | 0.870806 | 0.870696 | 0.863390 | 21.771 | 2.771 | 8155.41 | 152700 |

#### Observations

- feature_fraction=0.7 achieved the highest accuracy
  (0.871226), Macro-F1 (0.871110) and ATTACK recall
  (0.864524) among the tested configurations.
- The performance differences between configurations
  were small. The improvement over feature_fraction=0.8
  should not be interpreted as statistically significant.
- All configurations produced the same total node count
  of 152700.
- Model sizes varied only slightly, from 8155.41 KB
  to 8178.68 KB.
- Reducing feature_fraction did not produce a meaningful
  reduction in the measured tree-node count or model size.

The value 0.7 is retained as the leading candidate for
this experiment based on its validation performance.
However, feature_fraction did not provide a meaningful
reduction in measured model complexity.

Results: results/lightgbm_feature_fraction_experiment.csv

Model files: models/lightgbm_feature_fraction/


### 13.32 XGBoost: Combined L1 and L2 Regularisation

The combined effect of L1 regularisation (reg_alpha) and
L2 regularisation (reg_lambda) was investigated using a
3 × 3 parameter grid.

The tested reg_alpha values were 0, 1 and 10, while the
reg_lambda values were also 0, 1 and 10.

The number of estimators was fixed at 300, maximum depth
at 8, learning rate at 0.2, minimum child weight at 7
and gamma at 0. Other XGBoost settings were kept
unchanged.

#### Validation results

| reg_alpha | reg_lambda | Accuracy | Macro-F1 | ATTACK recall | Training time (s) | Prediction time (s) | Model size (KB) | Total nodes |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 0.868119 | 0.868028 | 0.858109 | 24.663 | 0.458 | 4771.18 | 80568 |
| 0 | 1 | 0.868402 | 0.868309 | 0.858547 | 21.638 | 0.428 | 4612.31 | 77850 |
| 0 | 10 | 0.868082 | 0.867984 | 0.858963 | 24.631 | 0.448 | 4575.99 | 77238 |
| 1 | 0 | 0.867797 | 0.867705 | 0.857785 | 22.061 | 0.464 | 4735.06 | 80698 |
| 1 | 1 | 0.868408 | 0.868314 | 0.858717 | 20.885 | 0.376 | 4747.42 | 80934 |
| 1 | 10 | 0.867782 | 0.867683 | 0.858766 | 20.211 | 0.386 | 4551.01 | 77734 |
| 10 | 0 | 0.868059 | 0.867958 | 0.859369 | 25.525 | 0.457 | 4554.49 | 81832 |
| 10 | 1 | 0.868302 | 0.868203 | 0.859330 | 21.054 | 0.376 | 4484.15 | 80510 |
| 10 | 10 | 0.868048 | 0.867945 | 0.859511 | 20.283 | 0.368 | 4485.16 | 80444 |

#### Observations

- The combination reg_alpha=1 and reg_lambda=1
  achieved the highest accuracy (0.868408) and Macro-F1
  (0.868314) among the tested configurations.
- However, its Macro-F1 improvement over
  reg_alpha=0 and reg_lambda=1 was only 0.000005.
- The configuration reg_alpha=0 and reg_lambda=1
  produced 77850 nodes and a model size of 4612.31 KB,
  compared with 80934 nodes and 4747.42 KB for
  reg_alpha=1 and reg_lambda=1.
- The configuration reg_alpha=10 and reg_lambda=10
  achieved the highest ATTACK recall (0.859511).
- Increasing regularisation did not consistently improve
  classification performance or reduce model complexity.
- The measured differences are validation results and
  should not be interpreted as statistically significant.

The configuration with reg_alpha=0 and reg_lambda=1
is retained as the more practical candidate from this
experiment because it provides nearly identical
classification performance with fewer nodes and a
smaller model.

These results apply to the fixed XGBoost parameters used
in this experiment. Further evaluation is required before
selecting a final model for hardware implementation.

Results: results/xgboost_regularization_combined_experiment.csv

### 13.33 Consolidated Comparison of Selected Tuned Models

After the individual hyperparameter experiments, one representative
candidate was retained for each of the eleven evaluated algorithms.
The selected candidates use the reduced 30-feature input set.

The consolidated results are stored in:

`results/tuned_model_comparison.csv`

#### Validation performance

| Model | Selected candidate | Accuracy | Macro-F1 | ATTACK precision | ATTACK recall |
|---|---|---:|---:|---:|---:|
| LightGBM | 300 estimators, feature_fraction=0.7 | 0.871226 | 0.871110 | 0.885675 | 0.864524 |
| XGBoost | 300 estimators, depth=8, lr=0.2, alpha=0, lambda=1 | 0.868402 | 0.868309 | 0.885481 | 0.858547 |
| Random Forest | 200 trees, depth=21, max_features=0.5 | 0.864093 | 0.864008 | 0.882426 | 0.852882 |
| Decision Tree | depth=17, split=100, leaf=20 | 0.848491 | 0.848426 | 0.870082 | 0.833811 |
| Gradient Boosting | depth=5 | 0.846837 | 0.846738 | 0.864970 | 0.836764 |
| AdaBoost | 100 estimators, base depth=5, lr=1.0 | 0.837668 | 0.837491 | 0.850601 | 0.835246 |
| Extra Trees | 100 trees, depth=20, leaf=2 | 0.807977 | 0.807920 | 0.831760 | 0.791719 |
| KNN | k=15, distance weighting | 0.783600 | 0.783562 | 0.812067 | 0.762342 |
| Logistic Regression | C=0.01 | 0.737358 | 0.736520 | 0.741558 | 0.761465 |
| Linear SVM | C=0.01 | 0.736184 | 0.735267 | 0.739352 | 0.762720 |
| Gaussian Naive Bayes | var_smoothing=1e-11 | 0.684600 | 0.679755 | 0.670991 | 0.774746 |

KNN was evaluated using 20,000 training records and 10,000
validation records, rather than the complete validation set.
Its result is therefore not directly comparable with the
full-validation results of the other algorithms.

#### Interpretation

- LightGBM achieved the highest Macro-F1 (0.871110) among
  the selected candidates, followed by XGBoost (0.868309)
  and Random Forest (0.864008).
- The difference between LightGBM and XGBoost was small.
  These validation results alone do not establish a
  statistically significant performance advantage.
- Random Forest achieved competitive classification
  performance, but its 200-tree candidate has substantially
  more nodes and a larger model artifact than the selected
  boosting candidates.
- The simpler Decision Tree provides a useful reference
  for evaluating classification performance against model
  complexity.
- Accuracy and Macro-F1 should be considered together with
  ATTACK precision and recall. The operational cost of
  false positives and false negatives must also be considered.
- The comparison is based on candidate selection using the
  validation data. It is not an unbiased final performance
  estimate because repeated experiments were conducted on
  the same validation set.

#### Artifact status and reproducibility

The consolidated CSV records the selected configuration,
evaluation scope, performance metrics, model size, available
tree-complexity measurements, artifact path and verification
status for each candidate.

All eleven referenced model artifact files were checked
for existence. Independent reproduction and verification
were completed for several candidates; the verification
status column distinguishes these from candidates that
have only been saved or configuration-checked.

The saved artifacts are local working files. Their presence
in the repository directory does not mean they have been
committed to version control.

#### Current software-stage conclusion

LightGBM is currently the leading software candidate based
on validation Macro-F1. XGBoost and Random Forest remain
important alternatives for the hardware-software trade-off.

No final FPGA model has been selected. The final decision
will require examination of implementation feasibility,
LUT, FF, BRAM and DSP utilisation, achievable clock
frequency, hardware inference latency and communication
overhead.

The untouched test set must be reserved for the final
evaluation after the model and decision threshold have
been selected.

Results: `results/tuned_model_comparison.csv`

### LightGBM gain-based feature-selection experiment

**Date:** 16 December 2026

**Purpose**

A feature-selection experiment was conducted to investigate whether
the 30-feature LightGBM input could be reduced while retaining
classification performance. The objective was to examine the
trade-off between input dimensionality, predictive performance
and model complexity. The experiment does not assume that
fewer input features necessarily produce a smaller FPGA
implementation.

**Feature-ranking method**

The previously saved LightGBM model trained with
`feature_fraction=0.7` was used to rank the 30 input features
by gain importance. Gain importance measures the improvement
in the model's objective attributed to splits using a feature.

New LightGBM models were trained using the top 30, 25, 20,
15 and 10 ranked features.

The training and validation datasets contained 1,400,808
and 350,203 records, respectively. The same model
configuration was used for all five candidates:

- Objective: binary classification
- Number of estimators: 300
- Learning rate: 0.15
- Number of leaves: 255
- Maximum depth: unlimited
- Minimum child samples: 200
- Feature fraction: 0.7
- Bagging fraction: 0.8
- Bagging frequency: 1
- Maximum bin: 127
- Random state: 42

The untouched test set was not used.

**Feature ranking**

| Rank | Feature | Rank | Feature |
|---:|---|---:|---|
| 1 | Max | 16 | DNS |
| 2 | HTTPS | 17 | ack_flag_number |
| 3 | Time_To_Live | 18 | UDP |
| 4 | Min | 19 | TCP |
| 5 | IAT | 20 | IPv |
| 6 | Rate | 21 | ICMP |
| 7 | syn_flag_number | 22 | SSH |
| 8 | Std | 23 | ece_flag_number |
| 9 | psh_flag_number | 24 | Protocol Type |
| 10 | AVG | 25 | DHCP |
| 11 | Header_Length | 26 | cwr_flag_number |
| 12 | HTTP | 27 | IRC |
| 13 | fin_flag_number | 28 | IGMP |
| 14 | rst_flag_number | 29 | SMTP |
| 15 | Variance | 30 | Telnet |

**Validation results**

| Features | Accuracy | Balanced accuracy | Macro-F1 | ATTACK precision | ATTACK recall |
|---:|---:|---:|---:|---:|---:|
| 30 | 0.870818 | 0.871153 | 0.870709 | 0.885974 | 0.863248 |
| 25 | 0.870681 | 0.871016 | 0.870572 | 0.885852 | 0.863100 |
| 20 | 0.869404 | 0.869746 | 0.869296 | 0.884749 | 0.861681 |
| 15 | 0.866897 | 0.867154 | 0.866772 | 0.880861 | 0.861089 |
| 10 | 0.859116 | 0.859349 | 0.858981 | 0.873051 | 0.853852 |

**Training and model-complexity measurements**

| Features | Training time (s) | Prediction time (s) | Model size (KB) | Total nodes |
|---:|---:|---:|---:|---:|
| 30 | 22.66 | 2.843 | 8140.36 | 152700 |
| 25 | 22.02 | 2.800 | 8136.84 | 152700 |
| 20 | 24.02 | 2.860 | 8132.89 | 152700 |
| 15 | 20.73 | 2.811 | 8117.70 | 152700 |
| 10 | 14.56 | 2.752 | 8107.22 | 152700 |

Prediction time is the measured time for predicting the complete
350,203-record validation set. These timings are software
measurements on the development system and are not FPGA
inference latency measurements.

**Interpretation**

- The 30-feature candidate achieved the highest Macro-F1
  (0.870709) and ATTACK recall (0.863248) within this
  feature-selection experiment.
- The 25-feature candidate achieved a Macro-F1 of 0.870572
  and ATTACK recall of 0.863100. The differences from the
  30-feature candidate were very small.
- Reducing the input to 20, 15 and 10 features resulted in
  progressively lower Macro-F1 and ATTACK recall.
- The 25-feature candidate removes five low-ranked features
  while retaining nearly the same validation performance.
  This makes it a useful reduced-input candidate for further
  investigation.
- Model size decreased only slightly, from 8140.36 KB
  with 30 features to 8136.84 KB with 25 features.
- All five models contained exactly 152,700 nodes. Therefore,
  this experiment did not demonstrate a reduction in tree
  structure or model complexity from reducing the input
  feature count.
- Fewer input features may simplify feature extraction and
  input handling in a hardware design, but actual FPGA
  resource savings have not yet been measured.

The 30-feature result in this experiment (Macro-F1 0.870709)
is a newly retrained candidate and is distinct from the
previous feature-fraction experiment's saved 30-feature
result (Macro-F1 0.871110). The results belong to separate
training runs and should not be treated as identical
measurements.

Gain importance provides a ranking heuristic, not proof that
a feature is irrelevant. The results apply to this dataset,
split and LightGBM configuration. Repeated evaluation on
the same validation set also means these results are
model-selection results, not an unbiased final performance
estimate.

**Artifact status**

The following files were generated:

- `results/lightgbm_feature_selection.csv`
- `models/lightgbm_feature_selection/lightgbm_top_30_features.txt`
- `models/lightgbm_feature_selection/lightgbm_top_25_features.txt`
- `models/lightgbm_feature_selection/lightgbm_top_20_features.txt`
- `models/lightgbm_feature_selection/lightgbm_top_15_features.txt`
- `models/lightgbm_feature_selection/lightgbm_top_10_features.txt`

A JSON metadata file containing the selected features,
parameters, validation metrics and model measurements was
saved alongside each model.

The 25-feature model was independently loaded and verified
to contain 25 input features and 300 trees. The 30-feature
model was independently loaded and verified to contain
30 input features and 300 trees. The other three model
files were generated successfully, but have not yet been
independently checked in this verification step.

**Current decision**

Retain the 30-feature LightGBM candidate as the performance
reference and the 25-feature candidate as a reduced-input
alternative. Neither is declared the final FPGA classifier.
The final decision must consider classification performance,
feature-extraction requirements, hardware architecture,
LUT, FF, BRAM and DSP utilisation, timing and inference
latency.

Results: `results/lightgbm_feature_selection.csv`
