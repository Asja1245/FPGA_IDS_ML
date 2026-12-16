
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

OUTPUT_PATH = Path("results/lightgbm_min_child_samples_tuned_experiment.csv")
MODEL_DIR = Path("models/lightgbm_min_child_samples_tuned")

REMOVED_FEATURES = [
    "Tot size", "Tot sum", "LLC", "ARP",
    "ack_count", "syn_count", "fin_count", "rst_count"
]

MIN_CHILD_SAMPLES_VALUES = [100, 200, 300, 500, 800]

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

MODEL_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

results = []

for min_child_samples in MIN_CHILD_SAMPLES_VALUES:
    print(
        f"\n===== Testing min_child_samples={min_child_samples} =====",
        flush=True
    )

    model = lgb.LGBMClassifier(
        objective="binary",
        metric="binary_logloss",
        n_estimators=500,
        learning_rate=0.15,
        num_leaves=191,
        max_depth=12,
        min_child_samples=min_child_samples,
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

    model_path = MODEL_DIR / f"min_child_samples_{min_child_samples}.txt"
    booster.save_model(str(model_path))
    model_size_kb = model_path.stat().st_size / 1024

    row = {
        "min_child_samples": min_child_samples,
        "accuracy": accuracy_score(y_validation, y_pred),
        "balanced_accuracy": balanced_accuracy_score(
            y_validation, y_pred
        ),
        "macro_f1": f1_score(
            y_validation, y_pred, average="macro"
        ),
        "attack_precision": precision_score(
            y_validation, y_pred, zero_division=0
        ),
        "attack_recall": recall_score(
            y_validation, y_pred, zero_division=0
        ),
        "training_time_seconds": training_time,
        "prediction_time_seconds": prediction_time,
        "model_size_kb": model_size_kb,
        "total_nodes": total_nodes,
        "total_leaves": total_leaves,
    }

    results.append(row)

    print(f"Accuracy: {row['accuracy']:.6f}")
    print(f"Macro-F1: {row['macro_f1']:.6f}")
    print(f"ATTACK precision: {row['attack_precision']:.6f}")
    print(f"ATTACK recall: {row['attack_recall']:.6f}")
    print(f"Training time: {training_time:.3f} seconds")
    print(f"Prediction time: {prediction_time:.3f} seconds")
    print(f"Model size: {model_size_kb:.2f} KB")
    print(f"Total nodes: {total_nodes}")
    print(f"Total leaves: {total_leaves}")

with OUTPUT_PATH.open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
    writer.writeheader()
    writer.writerows(results)

print("\n===== SUMMARY =====")

for row in results:
    print(
        f"min_child_samples={row['min_child_samples']}: "
        f"accuracy={row['accuracy']:.6f}, "
        f"macro_f1={row['macro_f1']:.6f}, "
        f"attack_recall={row['attack_recall']:.6f}, "
        f"nodes={row['total_nodes']}, "
        f"size={row['model_size_kb']:.2f} KB"
    )

print("\nResults saved:", OUTPUT_PATH)
print("Models saved in:", MODEL_DIR)
