import csv
import json
import time
from pathlib import Path

import pandas as pd
import xgboost as xgb

from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
    precision_score,
    recall_score,
)

TRAIN_PATH = "dataset/CICIoT2023/experiments/number10_binary/train_model.csv.gz"
VALIDATION_PATH = "dataset/CICIoT2023/experiments/number10_binary/validation.csv.gz"
OUTPUT_PATH = Path("results/xgboost_grow_policy_experiment.csv")
LEAF_VALUES = [256, 512, 1024]
REMOVED_FEATURES = [
    "Tot size", "Tot sum", "LLC", "ARP",
    "ack_count", "syn_count", "fin_count", "rst_count"
]

if OUTPUT_PATH.exists():
    raise FileExistsError(f"{OUTPUT_PATH} already exists.")

print("Loading datasets...", flush=True)
train_df = pd.read_csv(TRAIN_PATH)
validation_df = pd.read_csv(VALIDATION_PATH)

X_train = train_df.drop(columns=["Label", "Number"] + REMOVED_FEATURES)
y_train = train_df["Label"].map({"BENIGN": 0, "ATTACK": 1})
X_validation = validation_df.drop(columns=["Label", "Number"] + REMOVED_FEATURES)
y_validation = validation_df["Label"].map({"BENIGN": 0, "ATTACK": 1})

if y_train.isna().any() or y_validation.isna().any():
    raise ValueError("Unexpected target labels found.")

print("Training records:", len(X_train))
print("Validation records:", len(X_validation))
print("Features:", X_train.shape[1])

fields = [
    "n_estimators", "grow_policy", "max_leaves",
    "accuracy", "balanced_accuracy", "macro_f1",
    "attack_precision", "attack_recall",
    "training_time_seconds", "prediction_time_seconds",
    "model_size_kb", "total_nodes"
]
results = []

for leaves in LEAF_VALUES:
    print(f"\n===== Testing lossguide max_leaves={leaves} =====", flush=True)

    model = xgb.XGBClassifier(
        objective="binary:logistic",
        eval_metric="logloss",
        n_estimators=300,
        max_depth=0,
        grow_policy="lossguide",
        max_leaves=leaves,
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
        random_state=42,
        verbosity=0
    )

    start = time.perf_counter()
    model.fit(X_train, y_train)
    training_time = time.perf_counter() - start

    start = time.perf_counter()
    y_pred = model.predict(X_validation)
    prediction_time = time.perf_counter() - start

    booster = model.get_booster()
    model_path = Path(f"models/xgboost_grow_policy_leaves{leaves}.json")
    model.save_model(model_path)
    model_size_kb = len(booster.save_raw(raw_format="json")) / 1024

    total_nodes = 0
    for tree_json in booster.get_dump(dump_format="json"):
        tree = json.loads(tree_json)
        stack = [tree]
        while stack:
            node = stack.pop()
            total_nodes += 1
            stack.extend(node.get("children", []))

    row = {
        "n_estimators": 300,
        "grow_policy": "lossguide",
        "max_leaves": leaves,
        "accuracy": accuracy_score(y_validation, y_pred),
        "balanced_accuracy": balanced_accuracy_score(y_validation, y_pred),
        "macro_f1": f1_score(y_validation, y_pred, average="macro"),
        "attack_precision": precision_score(y_validation, y_pred, zero_division=0),
        "attack_recall": recall_score(y_validation, y_pred, zero_division=0),
        "training_time_seconds": training_time,
        "prediction_time_seconds": prediction_time,
        "model_size_kb": model_size_kb,
        "total_nodes": total_nodes
    }
    results.append(row)

    for key, value in row.items():
        if isinstance(value, float):
            print(f"{key}: {value:.6f}")
        else:
            print(f"{key}: {value}")

with OUTPUT_PATH.open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(results)

print("\nResults saved:", OUTPUT_PATH)
