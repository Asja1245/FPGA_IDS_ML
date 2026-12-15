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
