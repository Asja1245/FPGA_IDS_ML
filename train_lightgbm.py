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

MODEL_PATH = Path("models/lightgbm_number10_reduced.txt")
OUTPUT_PATH = Path("results/lightgbm_baseline.csv")

REMOVED_FEATURES = [
    "Tot size", "Tot sum", "LLC", "ARP",
    "ack_count", "syn_count", "fin_count", "rst_count"
]

if MODEL_PATH.exists() or OUTPUT_PATH.exists():
    raise FileExistsError("LightGBM baseline output already exists.")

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

model = lgb.LGBMClassifier(
    objective="binary",
    metric="binary_logloss",
    n_estimators=100,
    learning_rate=0.1,
    num_leaves=31,
    max_depth=-1,
    feature_fraction=0.8,
    bagging_fraction=0.8,
    bagging_freq=1,
    max_bin=127,
    n_jobs=4,
    random_state=42,
    verbosity=-1
)

print("\nTraining LightGBM...", flush=True)

start = time.perf_counter()
model.fit(X_train, y_train)
training_time = time.perf_counter() - start

print("Training completed.", flush=True)

start = time.perf_counter()
y_pred = model.predict(X_validation)
prediction_time = time.perf_counter() - start

metrics = {
    "accuracy": accuracy_score(y_validation, y_pred),
    "balanced_accuracy": balanced_accuracy_score(y_validation, y_pred),
    "macro_f1": f1_score(y_validation, y_pred, average="macro"),
    "attack_precision": precision_score(y_validation, y_pred, zero_division=0),
    "attack_recall": recall_score(y_validation, y_pred, zero_division=0),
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

MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

booster.save_model(str(MODEL_PATH))
model_size_kb = MODEL_PATH.stat().st_size / 1024

row = {
    "n_estimators": 100,
    "learning_rate": 0.1,
    "num_leaves": 31,
    "max_depth": -1,
    "max_bin": 127,
    **metrics,
    "training_time_seconds": training_time,
    "prediction_time_seconds": prediction_time,
    "model_size_kb": model_size_kb,
    "total_nodes": total_nodes,
}

fields = list(row.keys())

with OUTPUT_PATH.open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerow(row)

print("\n===== LIGHTGBM BASELINE RESULTS =====")
for name, value in metrics.items():
    print(f"{name}: {value:.6f}")

print("Training time:", round(training_time, 3), "seconds")
print("Prediction time:", round(prediction_time, 3), "seconds")
print("Model size:", round(model_size_kb, 2), "KB")
print("Total nodes:", total_nodes)
print("Model saved:", MODEL_PATH)
print("Results saved:", OUTPUT_PATH)
