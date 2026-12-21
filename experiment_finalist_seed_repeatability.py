import csv
import json
import time
from pathlib import Path

import pandas as pd
import xgboost as xgb
import lightgbm as lgb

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

OUTPUT_PATH = Path("results/finalist_seed_repeatability.csv")
MODEL_DIR = Path("models/finalist_seed_repeatability")

SEEDS = [21, 42, 123, 7, 99]

REMOVED_FEATURES = [
    "Tot size", "Tot sum", "LLC", "ARP",
    "ack_count", "syn_count", "fin_count", "rst_count",
]

if OUTPUT_PATH.exists():
    raise FileExistsError(f"Output already exists: {OUTPUT_PATH}")

if MODEL_DIR.exists() and any(MODEL_DIR.iterdir()):
    raise FileExistsError(f"Model directory is not empty: {MODEL_DIR}")

print("Loading datasets...", flush=True)

train_df = pd.read_csv(TRAIN_PATH)
validation_df = pd.read_csv(VALIDATION_PATH)

X_train = train_df.drop(columns=["Label", "Number"] + REMOVED_FEATURES)
y_train = train_df["Label"].map({"BENIGN": 0, "ATTACK": 1})

X_validation = validation_df.drop(
    columns=["Label", "Number"] + REMOVED_FEATURES
)
y_validation = validation_df["Label"].map({"BENIGN": 0, "ATTACK": 1})

if y_train.isna().any() or y_validation.isna().any():
    raise ValueError("Unexpected target labels found.")

if list(X_train.columns) != list(X_validation.columns):
    raise ValueError("Training and validation features do not match.")

if len(X_train.columns) != 30:
    raise ValueError(f"Expected 30 features, found {len(X_train.columns)}")

print("Training records:", len(X_train))
print("Validation records:", len(X_validation))
print("Features:", X_train.shape[1])
print("Seeds:", SEEDS)

MODEL_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

fields = [
    "algorithm",
    "seed",
    "accuracy",
    "balanced_accuracy",
    "macro_f1",
    "attack_precision",
    "attack_recall",
    "training_time_seconds",
    "prediction_time_seconds",
    "model_size_kb",
    "total_nodes",
    "total_leaves",
    "max_actual_depth",
]

results = []


def measure_tree_complexity(model, algorithm):
    total_nodes = 0
    total_leaves = 0
    max_actual_depth = 0

    if algorithm == "XGBoost":
        booster = model.get_booster()

        for tree_json in booster.get_dump(dump_format="json"):
            tree = json.loads(tree_json)
            stack = [(tree, 0)]

            while stack:
                node, depth = stack.pop()
                total_nodes += 1
                max_actual_depth = max(max_actual_depth, depth)

                children = node.get("children", [])

                if not children:
                    total_leaves += 1
                else:
                    stack.extend(
                        (child, depth + 1) for child in children
                    )

    else:
        model_dump = model.booster_.dump_model()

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

    return total_nodes, total_leaves, max_actual_depth


for seed in SEEDS:

    configurations = [
        (
            "XGBoost",
            xgb.XGBClassifier(
                objective="binary:logistic",
                eval_metric="logloss",
                n_estimators=300,
                max_depth=14,
                learning_rate=0.1,
                min_child_weight=5,
                gamma=0,
                reg_alpha=1,
                reg_lambda=1,
                subsample=0.8,
                colsample_bytree=0.8,
                max_bin=1024,
                tree_method="hist",
                n_jobs=4,
                random_state=seed,
                verbosity=0,
            ),
        ),
        (
            "LightGBM",
            lgb.LGBMClassifier(
                objective="binary",
                metric="binary_logloss",
                n_estimators=500,
                learning_rate=0.15,
                num_leaves=191,
                max_depth=12,
                min_child_samples=200,
                min_split_gain=0.1,
                feature_fraction=0.7,
                bagging_fraction=0.8,
                bagging_freq=1,
                max_bin=255,
                n_jobs=4,
                random_state=seed,
                verbosity=-1,
            ),
        ),
    ]

    for algorithm, model in configurations:

        print(
            f"\n===== {algorithm}, seed={seed} =====",
            flush=True
        )

        start = time.perf_counter()
        model.fit(X_train, y_train)
        training_time = time.perf_counter() - start

        start = time.perf_counter()
        predictions = model.predict(X_validation)
        prediction_time = time.perf_counter() - start

        model_path = MODEL_DIR / f"{algorithm.lower()}_seed_{seed}"

        if algorithm == "XGBoost":
            model_path = model_path.with_suffix(".json")
            model.save_model(model_path)
            model_size_kb = model_path.stat().st_size / 1024
        else:
            model_path = model_path.with_suffix(".txt")
            model.booster_.save_model(str(model_path))
            model_size_kb = model_path.stat().st_size / 1024

        total_nodes, total_leaves, max_depth = measure_tree_complexity(
            model, algorithm
        )

        row = {
            "algorithm": algorithm,
            "seed": seed,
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
            "max_actual_depth": max_depth,
        }

        results.append(row)

        print(f"Accuracy: {row['accuracy']:.6f}")
        print(f"Macro-F1: {row['macro_f1']:.6f}")
        print(f"Balanced accuracy: {row['balanced_accuracy']:.6f}")
        print(f"ATTACK precision: {row['attack_precision']:.6f}")
        print(f"ATTACK recall: {row['attack_recall']:.6f}")
        print(f"Training time: {training_time:.2f} seconds")
        print(f"Prediction time: {prediction_time:.2f} seconds")
        print(f"Model size: {model_size_kb:.2f} KB")
        print(f"Nodes: {total_nodes}")
        print(f"Leaves: {total_leaves}")
        print(f"Maximum actual depth: {max_depth}")

        # Save progress after every completed model.
        with OUTPUT_PATH.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(results)

print("\n===== SEED REPEATABILITY SUMMARY =====")

for algorithm in ["XGBoost", "LightGBM"]:
    print(f"\n{algorithm}")

    for row in results:
        if row["algorithm"] == algorithm:
            print(
                f"Seed={row['seed']}: "
                f"Macro-F1={row['macro_f1']:.6f}, "
                f"ATTACK recall={row['attack_recall']:.6f}, "
                f"Nodes={row['total_nodes']}, "
                f"Size={row['model_size_kb']:.2f} KB"
            )

print("\nResults saved to:", OUTPUT_PATH)
print("Models saved in:", MODEL_DIR)
