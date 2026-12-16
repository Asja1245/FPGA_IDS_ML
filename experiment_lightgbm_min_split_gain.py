import csv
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
OUTPUT_PATH = Path("results/lightgbm_min_split_gain_experiment.csv")

REMOVED_FEATURES = [
    "Tot size", "Tot sum", "LLC", "ARP",
    "ack_count", "syn_count", "fin_count", "rst_count"
]

VALUES = [0, 0.01, 0.05, 0.1, 0.2, 0.5, 1.0]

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

print("Training records:", len(X_train))
print("Validation records:", len(X_validation))
print("Features:", X_train.shape[1])

results = []

for gain in VALUES:
    print(f"\n===== Testing min_split_gain={gain} =====", flush=True)

    model = lgb.LGBMClassifier(
        objective="binary",
        metric="binary_logloss",
        n_estimators=300,
        learning_rate=0.15,
        num_leaves=255,
        max_depth=8,
        min_child_samples=200,
        min_split_gain=gain,
        feature_fraction=0.8,
        bagging_fraction=0.8,
        bagging_freq=1,
        max_bin=127,
        n_jobs=4,
        random_state=42,
        verbosity=-1
    )

    start = time.perf_counter()
    model.fit(X_train, y_train)
    training_time = time.perf_counter() - start

    start = time.perf_counter()
    y_pred = model.predict(X_validation)
    prediction_time = time.perf_counter() - start

    booster = model.booster_
    model_dump = booster.dump_model()

    total_nodes = 0
    total_leaves = 0

    for tree in model_dump["tree_info"]:
        stack = [tree["tree_structure"]]
        while stack:
            node = stack.pop()
            total_nodes += 1

            if "left_child" in node:
                stack.append(node["left_child"])
                stack.append(node["right_child"])
            else:
                total_leaves += 1

    model_size_kb = len(booster.model_to_string().encode("utf-8")) / 1024

    row = {
        "min_split_gain": gain,
        "n_estimators": 300,
        "learning_rate": 0.15,
        "num_leaves": 255,
        "max_depth": 8,
        "min_child_samples": 200,
        "accuracy": accuracy_score(y_validation, y_pred),
        "balanced_accuracy": balanced_accuracy_score(y_validation, y_pred),
        "macro_f1": f1_score(y_validation, y_pred, average="macro"),
        "attack_precision": precision_score(y_validation, y_pred, zero_division=0),
        "attack_recall": recall_score(y_validation, y_pred, zero_division=0),
        "training_time_seconds": training_time,
        "prediction_time_seconds": prediction_time,
        "model_size_kb": model_size_kb,
        "total_nodes": total_nodes,
        "total_leaves": total_leaves,
    }

    results.append(row)

    print(f"Accuracy: {row['accuracy']:.6f}")
    print(f"Macro-F1: {row['macro_f1']:.6f}")
    print(f"ATTACK recall: {row['attack_recall']:.6f}")
    print(f"Training time: {training_time:.3f} seconds")
    print(f"Prediction time: {prediction_time:.3f} seconds")
    print(f"Model size: {model_size_kb:.2f} KB")
    print(f"Total nodes: {total_nodes}")
    print(f"Total leaves: {total_leaves}")

OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

with OUTPUT_PATH.open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
    writer.writeheader()
    writer.writerows(results)

print("\nResults saved:", OUTPUT_PATH)
