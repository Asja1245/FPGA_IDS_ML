
import pandas as pd
from pathlib import Path
import json
import re

RESULTS_DIR = Path("results")
OUTPUT_FILE = RESULTS_DIR / "standardized_experiment_summary.csv"

# Analysis-only files are not model-performance experiment rows.
EXCLUDE_FILES = {
    "feature_correlation_matrix.csv",
    "highly_correlated_feature_pairs.csv",
    "compact_model_feature_usage.csv",
}

# Map source column variations to one standard metric name.
ALIASES = {
    "accuracy": "Accuracy",
    "balanced_accuracy": "Balanced_Accuracy",
    "macro_f1": "Macro_F1",
    "attack_precision": "Attack_Precision",
    "attack_recall": "Attack_Recall",
    "precision_attack": "Attack_Precision",
    "recall_attack": "Attack_Recall",
    "precision_attack": "Attack_Precision",
    "f1_attack": "Attack_F1",
    "attack_f1": "Attack_F1",
    "benign_precision": "Benign_Precision",
    "benign_recall": "Benign_Recall",
    "benign_f1": "Benign_F1",
    "roc_auc": "ROC_AUC",
    "pr_auc": "PR_AUC",
    "average_precision": "Average_Precision",
    "fpr": "False_Positive_Rate",
    "fnr": "False_Negative_Rate",
    "training_time_seconds": "Training_Time_s",
    "training_time_s": "Training_Time_s",
    "training_time": "Training_Time_s",
    "prediction_time_seconds": "Prediction_Time_s",
    "prediction_time_s": "Prediction_Time_s",
    "prediction_time": "Prediction_Time_s",
    "model_size_kb": "Model_Size_KB",
    "total_nodes": "Node_Count",
    "number_of_nodes": "Node_Count",
    "nodes": "Node_Count",
    "total_leaves": "Leaf_Count",
    "number_of_leaves": "Leaf_Count",
    "leaves": "Leaf_Count",
    "actual_depth": "Actual_Depth",
    "actual_max_tree_depth": "Actual_Depth",
    "max_actual_depth": "Actual_Depth",
    "number_of_features": "Feature_Count",
    "feature_count": "Feature_Count",
    "features": "Feature_Count",
    "number_of_trees": "Tree_Count",
    "number_of_estimators": "Estimator_Count",
    "n_estimators": "Estimator_Count",
    "actual_estimators": "Actual_Estimator_Count",
    "number_of_records": "Record_Count",
    "test_records": "Record_Count",
    "validation_samples": "Validation_Record_Count",
    "training_samples": "Training_Record_Count",
    "iterations": "Iteration_Count",
    "tn": "True_Negatives",
    "fp": "False_Positives",
    "fn": "False_Negatives",
    "tp": "True_Positives",
}

METRIC_FIELDS = set(ALIASES.values())

def normalize_column(col):
    key = re.sub(r"[^a-z0-9]+", "_", str(col).strip().lower()).strip("_")
    return ALIASES.get(key, None)

def infer_algorithm(filename):
    name = filename.lower()

    algorithms = [
        "decision_tree",
        "random_forest",
        "extra_trees",
        "gradient_boosting",
        "adaboost",
        "lightgbm",
        "xgboost",
        "linear_svm",
        "logistic_regression",
        "naive_bayes",
        "knn",
    ]

    for algorithm in algorithms:
        if algorithm in name:
            return algorithm.replace("_", " ").title()

    if "baseline_detailed_metrics" in name or name == "model_comparison.csv":
        return "Multiple Models"

    if name == "tuned_model_comparison.csv":
        return "Multiple Models"

    if name == "final_test_model_comparison.csv":
        return "Multiple Models"

    if "seed_repeatability" in name:
        return "Seed Repeatability"

    return "Unknown"

def infer_experiment_type(filename):
    name = filename.lower()

    if "final_test" in name:
        return "Final Test"
    if "seed_repeatability" in name:
        return "Seed Repeatability"
    if "feature_reduction" in name or "feature_pruning" in name:
        return "Feature Reduction"
    if "feature_selection" in name:
        return "Feature Selection"
    if "size_frontier" in name or "compact" in name:
        return "Model Size / Compactness"
    if "comparison" in name:
        return "Parameter Comparison"
    if "baseline" in name:
        return "Baseline"
    if "consolidated" in name:
        return "Consolidated Comparison"
    return "Experiment"

frames = []
source_count = 0
excluded_count = 0

for csv_file in sorted(RESULTS_DIR.glob("*.csv")):

    if csv_file.name in EXCLUDE_FILES:
        excluded_count += 1
        print(f"Excluded analysis file: {csv_file.name}")
        continue

    if csv_file.name in {
        "all_experiments_consolidated.csv",
        OUTPUT_FILE.name,
    }:
        continue

    try:
        df = pd.read_csv(csv_file)

        if df.empty:
            print(f"Skipping empty file: {csv_file.name}")
            continue

        source_count += 1

        for row_index, row in df.iterrows():

            standardized = {
                "Source_CSV": csv_file.name,
                "Source_Row": row_index + 1,
                "Algorithm": infer_algorithm(csv_file.name),
                "Experiment_Type": infer_experiment_type(csv_file.name),
                "Model": None,
                "Candidate": None,
                "Evaluation_Scope": None,
                "Feature_Count": None,
                "Accuracy": None,
                "Balanced_Accuracy": None,
                "Macro_F1": None,
                "Attack_Precision": None,
                "Attack_Recall": None,
                "Attack_F1": None,
                "ROC_AUC": None,
                "PR_AUC": None,
                "False_Positive_Rate": None,
                "False_Negative_Rate": None,
                "Training_Time_s": None,
                "Prediction_Time_s": None,
                "Model_Size_KB": None,
                "Node_Count": None,
                "Leaf_Count": None,
                "Actual_Depth": None,
                "Tree_Count": None,
                "Estimator_Count": None,
                "Actual_Estimator_Count": None,
                "Record_Count": None,
                "Training_Record_Count": None,
                "Validation_Record_Count": None,
                "Iteration_Count": None,
                "True_Negatives": None,
                "False_Positives": None,
                "False_Negatives": None,
                "True_Positives": None,
            }

            parameters = {}

            for column, value in row.items():

                key = str(column).strip().lower()

                # Preserve model and candidate labels.
                if key == "model":
                    standardized["Model"] = value
                    continue

                if key == "candidate":
                    standardized["Candidate"] = value
                    continue

                if key in {"evaluation_scope", "split", "dataset"}:
                    standardized["Evaluation_Scope"] = value
                    continue

                metric = normalize_column(column)

                if metric:
                    standardized[metric] = value
                else:
                    # Keep all unrecognized columns as parameter/context data.
                    parameters[column] = value

                        # For multi-model and compact feature-pruning files,
            # Model may specify the algorithm.
                        # For multi-model and compact feature-pruning files,
            # Model may specify the algorithm.
            if standardized["Model"] and standardized["Algorithm"] == "Multiple Models":
                standardized["Algorithm"] = standardized["Model"]

            # Seed-repeatability rows store the actual algorithm in Parameters.
            if standardized["Algorithm"] == "Seed Repeatability":
                standardized["Algorithm"] = parameters.get("algorithm", "Unknown")
            if csv_file.name == "compact_feature_pruning.csv":
                standardized["Algorithm"] = standardized["Model"]
                        # Normalize algorithm names to canonical labels.
            algorithm_aliases = {
                "DecisionTree": "Decision Tree",
                "Lightgbm": "LightGBM",
                "Xgboost": "XGBoost",
                "Adaboost": "AdaBoost",
                "Knn": "KNN",
                "Linear Svm": "Linear SVM",
                "XGBoost depth 14": "XGBoost",
                "LightGBM 500": "LightGBM",
                "KNN (K=5)": "KNN",
                "Gaussian Naive Bayes": "Naive Bayes (Gaussian)",
                "Naive Bayes": "Naive Bayes (Gaussian)",
            }

            standardized["Algorithm"] = algorithm_aliases.get(
                standardized["Algorithm"],
                standardized["Algorithm"]
            )
                                   # Infer evaluation scope from source filename when not recorded.
            if pd.isna(standardized["Evaluation_Scope"]):
                filename = csv_file.name.lower()

                if "final_test" in filename:
                    standardized["Evaluation_Scope"] = "Final Test"
                else:
                    standardized["Evaluation_Scope"] = "Validation (inferred)"
            standardized["Parameters"] = json.dumps(
                parameters,
                default=str,
                ensure_ascii=False
            )

            frames.append(standardized)

        print(f"Processed {csv_file.name}: {len(df)} rows")

    except Exception as error:
        print(f"ERROR processing {csv_file.name}: {error}")

if not frames:
    raise RuntimeError("No experiment rows were standardized.")

result = pd.DataFrame(frames)
result.to_csv(OUTPUT_FILE, index=False)

print("\n===== STANDARDIZATION COMPLETE =====")
print(f"Source CSV files processed: {source_count}")
print(f"Analysis-only files excluded: {excluded_count}")
print(f"Standardized experiment rows: {len(result)}")
print(f"Standardized columns: {len(result.columns)}")
print(f"Output: {OUTPUT_FILE}")

print("\nRows by algorithm:")
print(result["Algorithm"].value_counts().to_string())

print("\nRows by experiment type:")
print(result["Experiment_Type"].value_counts().to_string())

print("\nRows containing Macro-F1:")
print(result["Macro_F1"].notna().sum())

print("\nRows containing Attack Recall:")
print(result["Attack_Recall"].notna().sum())
