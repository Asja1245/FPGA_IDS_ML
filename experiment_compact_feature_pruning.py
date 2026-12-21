import csv
import time
from pathlib import Path

import joblib
import lightgbm as lgb
import pandas as pd

from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
    precision_score,
    recall_score,
)

TRAIN_PATH = Path(
    "dataset/CICIoT2023/experiments/number10_binary/train_model.csv.gz"
)
VALIDATION_PATH = Path(
    "dataset/CICIoT2023/experiments/number10_binary/validation.csv.gz"
)

OUTPUT_PATH = Path("results/compact_feature_pruning.csv")
MODEL_DIR = Path("models/compact_feature_pruning")

REMOVED_FEATURES = [
    "Tot size", "Tot sum", "LLC", "ARP",
    "ack_count", "syn_count", "fin_count", "rst_count",
]

TOP_K_VALUES = [30, 20, 15, 10, 8]

DT_REFERENCE_PATH = Path(
    "models/decision_tree_size_frontier/max_leaves_1024.joblib"
)
LGB_REFERENCE_PATH = Path(
    "models/lightgbm_compact/trees_100_leaves_31.txt"
)

if OUTPUT_PATH.exists():
    raise FileExistsError(f"Output already exists: {OUTPUT_PATH}")

if MODEL_DIR.exists() and any(MODEL_DIR.iterdir()):
    raise FileExistsError(f"Model directory is not empty: {MODEL_DIR}")

print("Loading datasets...", flush=True)

train_df = pd.read_csv(TRAIN_PATH)
validation_df = pd.read_csv(VALIDATION_PATH)

X_train = train_df.drop(
    columns=["Label", "Number"] + REMOVED_FEATURES
)
X_validation = validation_df.drop(
    columns=["Label", "Number"] + REMOVED_FEATURES
)

y_train = train_df["Label"].map({"BENIGN": 0, "ATTACK": 1})
y_validation = validation_df["Label"].map({"BENIGN": 0, "ATTACK": 1})

if y_train.isna().any() or y_validation.isna().any():
    raise ValueError("Unexpected target labels found.")

if list(X_train.columns) != list(X_validation.columns):
    raise ValueError("Training and validation features do not match.")

if X_train.shape[1] != 30:
    raise ValueError(f"Expected 30 features, found {X_train.shape[1]}")

print("Training records:", len(X_train))
print("Validation records:", len(X_validation))
print("Original features:", X_train.shape[1])

print("\nLoading reference models...", flush=True)

dt_reference = joblib.load(DT_REFERENCE_PATH)
lgb_reference = lgb.Booster(model_file=str(LGB_REFERENCE_PATH))

dt_importance = dt_reference.tree_.compute_feature_importances(
    normalize=False
)

dt_ranking = sorted(
    zip(X_train.columns, dt_importance),
    key=lambda item: item[1],
    reverse=True,
)

lgb_importance = lgb_reference.feature_importance(
    importance_type="split"
)

lgb_ranking = sorted(
    zip(X_train.columns, lgb_importance),
    key=lambda item: item[1],
    reverse=True,
)

rankings = {
    "DecisionTree": [feature for feature, score in dt_ranking],
    "LightGBM": [feature for feature, score in lgb_ranking],
}

print("\nDT top features:", rankings["DecisionTree"][:10])
print("LGB top features:", rankings["LightGBM"][:10])

MODEL_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

results = []

for model_name in ["DecisionTree", "LightGBM"]:
    for k in TOP_K_VALUES:

        selected_features = rankings[model_name][:k]

        print(
            f"\n===== {model_name}: top {k} features =====",
            flush=True,
        )

        X_train_subset = X_train[selected_features]
        X_validation_subset = X_validation[selected_features]

        if model_name == "DecisionTree":
            model = DecisionTreeClassifier(
                criterion="gini",
                max_depth=17,
                min_samples_split=100,
                min_samples_leaf=20,
                max_leaf_nodes=1024,
                random_state=42,
            )
        else:
            model = lgb.LGBMClassifier(
                objective="binary",
                metric="binary_logloss",
                n_estimators=100,
                learning_rate=0.15,
                num_leaves=31,
                max_depth=12,
                min_child_samples=200,
                min_split_gain=0.1,
                feature_fraction=0.7,
                bagging_fraction=0.8,
                bagging_freq=1,
                max_bin=255,
                n_jobs=4,
                random_state=42,
                verbosity=-1,
            )

        start = time.perf_counter()
        model.fit(X_train_subset, y_train)
        training_time = time.perf_counter() - start

        start = time.perf_counter()
        predictions = model.predict(X_validation_subset)
        prediction_time = time.perf_counter() - start

        total_nodes = 0
        total_leaves = 0
        max_actual_depth = 0

        if model_name == "DecisionTree":
            total_nodes = model.tree_.node_count
            total_leaves = model.get_n_leaves()
            max_actual_depth = model.get_depth()

            model_path = MODEL_DIR / f"dt_top_{k}.joblib"
            joblib.dump(model, model_path)

            model_size_kb = model_path.stat().st_size / 1024

        else:
            booster = model.booster_
            model_dump = booster.dump_model()

            for tree in model_dump["tree_info"]:
                stack = [(tree["tree_structure"], 0)]

                while stack:
                    node, depth = stack.pop()
                    total_nodes += 1
                    max_actual_depth = max(max_actual_depth, depth)

                    if "left_child" in node:
                        stack.append((node["left_child"], depth + 1))
                        stack.append((node["right_child"], depth + 1))
                    else:
                        total_leaves += 1

            model_path = MODEL_DIR / f"lgb_top_{k}.txt"
            booster.save_model(str(model_path))
            model_size_kb = model_path.stat().st_size / 1024

        row = {
            "model": model_name,
            "top_k_features": k,
            "selected_features": "|".join(selected_features),
            "accuracy": accuracy_score(y_validation, predictions),
            "balanced_accuracy": balanced_accuracy_score(
                y_validation, predictions
            ),
            "macro_f1": f1_score(
                y_validation, predictions, average="macro"
            ),
            "attack_precision": precision_score(
                y_validation, predictions, zero_division=0
            ),
            "attack_recall": recall_score(
                y_validation, predictions, zero_division=0
            ),
            "training_time_seconds": training_time,
            "prediction_time_seconds": prediction_time,
            "model_size_kb": model_size_kb,
            "total_nodes": total_nodes,
            "total_leaves": total_leaves,
            "max_actual_depth": max_actual_depth,
        }

        results.append(row)

        print(f"Accuracy: {row['accuracy']:.6f}")
        print(f"Macro-F1: {row['macro_f1']:.6f}")
        print(f"Balanced accuracy: {row['balanced_accuracy']:.6f}")
        print(f"ATTACK precision: {row['attack_precision']:.6f}")
        print(f"ATTACK recall: {row['attack_recall']:.6f}")
        print(f"Training time: {training_time:.2f} seconds")
        print(f"Prediction time: {prediction_time:.2f} seconds")
        print(f"Nodes: {total_nodes}")
        print(f"Leaves: {total_leaves}")
        print(f"Model size: {model_size_kb:.2f} KB")

        with OUTPUT_PATH.open("w", newline="") as f:
            writer = csv.DictWriter(
                f, fieldnames=list(results[0].keys())
            )
            writer.writeheader()
            writer.writerows(results)

print("\n===== FEATURE PRUNING SUMMARY =====")

for row in results:
    print(
        f"{row['model']}, top {row['top_k_features']}: "
        f"Macro-F1={row['macro_f1']:.6f}, "
        f"ATTACK recall={row['attack_recall']:.6f}, "
        f"nodes={row['total_nodes']}, "
        f"size={row['model_size_kb']:.2f} KB"
    )

print("\nResults saved to:", OUTPUT_PATH)
print("Models saved in:", MODEL_DIR)
