import csv
import json
import time
from pathlib import Path

import lightgbm as lgb
import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
    precision_score,
    recall_score,
)

TRAIN_PATH = "dataset/CICIoT2023/experiments/number10_binary/train_model.csv.gz"
VALIDATION_PATH = "dataset/CICIoT2023/experiments/number10_binary/validation.csv.gz"

OUTPUT_PATH = Path("results/lightgbm_feature_fraction_experiment.csv")
RESULTS_PATH = Path("models/lightgbm_feature_fraction")

REMOVED_FEATURES = [
    "Tot size", "Tot sum", "LLC", "ARP",
    "ack_count", "syn_count", "fin_count", "rst_count"
]

FEATURE_FRACTIONS = [0.5, 0.6, 0.7, 0.8, 0.9, 1.0]

if OUTPUT_PATH.exists():
    raise FileExistsError(f"Output already exists: {OUTPUT_PATH}")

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

print("Training records:", len(X_train))
print("Validation records:", len(X_validation))
print("Features:", X_train.shape[1])

RESULTS_PATH.mkdir(parents=True, exist_ok=True)
OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

all_results = []

for fraction in FEATURE_FRACTIONS:
    print(f"\n===== Testing feature_fraction={fraction} =====", flush=True)

    model = lgb.LGBMClassifier(
        objective="binary",
        metric="binary_logloss",
        n_estimators=300,
        learning_rate=0.15,
        num_leaves=255,
        max_depth=-1,
        min_child_samples=200,
        min_split_gain=0,
        feature_fraction=fraction,
        bagging_fraction=0.8,
        bagging_freq=1,
        max_bin=127,
        n_jobs=4,
        random_state=42,
        verbosity=-1,
    )

    start = time.perf_counter()
    model.fit(X_train, y_train)
    training_time = time.perf_counter() - start

    start = time.perf_counter()
    y_pred = model.predict(X_validation)
    prediction_time = time.perf_counter() - start

    metrics = {
        "accuracy": accuracy_score(y_validation, y_pred),
        "balanced_accuracy": balanced_accuracy_score(y_validation, y_pred),
        "macro_f1": f1_score(y_validation, y_pred, average="macro"),
        "attack_precision": precision_score(
            y_validation, y_pred, zero_division=0
        ),
        "attack_recall": recall_score(
            y_validation, y_pred, zero_division=0
        ),
    }

    booster = model.booster_
    model_json = booster.dump_model()
    total_nodes = 0

    for tree in model_json["tree_info"]:
        stack = [tree["tree_structure"]]
        while stack:
            node = stack.pop()
            total_nodes += 1
            if "left_child" in node:
                stack.append(node["left_child"])
                stack.append(node["right_child"])

    model_path = RESULTS_PATH / f"feature_fraction_{fraction}.txt"
    booster.save_model(str(model_path))
    model_size_kb = model_path.stat().st_size / 1024

    row = {
        "feature_fraction": fraction,
        **metrics,
        "training_time_seconds": training_time,
        "prediction_time_seconds": prediction_time,
        "model_size_kb": model_size_kb,
        "total_nodes": total_nodes,
    }

    all_results.append(row)

    print(f"Accuracy: {metrics['accuracy']:.6f}")
    print(f"Balanced accuracy: {metrics['balanced_accuracy']:.6f}")
    print(f"Macro-F1: {metrics['macro_f1']:.6f}")
    print(f"ATTACK precision: {metrics['attack_precision']:.6f}")
    print(f"ATTACK recall: {metrics['attack_recall']:.6f}")
    print(f"Training time: {training_time:.3f} seconds")
    print(f"Prediction time: {prediction_time:.3f} seconds")
    print(f"Model size: {model_size_kb:.2f} KB")
    print(f"Total nodes: {total_nodes}")

fields = list(all_results[0].keys())

with OUTPUT_PATH.open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(all_results)

print("\n===== FEATURE FRACTION SUMMARY =====")

for row in all_results:
    print(
        f"fraction={row['feature_fraction']}: "
        f"accuracy={row['accuracy']:.6f}, "
        f"macro_f1={row['macro_f1']:.6f}, "
        f"attack_recall={row['attack_recall']:.6f}, "
        f"nodes={row['total_nodes']}, "
        f"size={row['model_size_kb']:.2f} KB"
    )

print("\nResults saved:", OUTPUT_PATH)
print("Models saved in:", RESULTS_PATH)
