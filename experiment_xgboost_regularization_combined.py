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
OUTPUT_PATH = Path("results/xgboost_regularization_combined_depth12_experiment.csv")

REG_ALPHA_VALUES = [0, 1, 10]
REG_LAMBDA_VALUES = [0, 1, 10]

N_ESTIMATORS = 300
MAX_DEPTH = 12
LEARNING_RATE = 0.1
MIN_CHILD_WEIGHT = 5
GAMMA = 0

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

X_validation = validation_df.drop(
    columns=["Label", "Number"] + REMOVED_FEATURES
)
y_validation = validation_df["Label"].map({"BENIGN": 0, "ATTACK": 1})

if y_train.isna().any() or y_validation.isna().any():
    raise ValueError("Unexpected target labels found.")

print("Training records:", len(X_train))
print("Validation records:", len(X_validation))
print("Features:", X_train.shape[1])
print("Estimators:", N_ESTIMATORS)
print("Maximum depth:", MAX_DEPTH)
print("Learning rate:", LEARNING_RATE)
print("Minimum child weight:", MIN_CHILD_WEIGHT)
print("Gamma:", GAMMA)

fields = [
    "n_estimators", "max_depth", "learning_rate",
    "min_child_weight", "gamma", "reg_alpha", "reg_lambda",
    "accuracy", "balanced_accuracy", "macro_f1",
    "attack_precision", "attack_recall",
    "training_time_seconds", "prediction_time_seconds",
    "model_size_kb", "total_nodes"
]

results = []

for reg_alpha in REG_ALPHA_VALUES:
    for reg_lambda in REG_LAMBDA_VALUES:
        print(
            f"\n===== Testing reg_alpha={reg_alpha}, "
            f"reg_lambda={reg_lambda} =====",
            flush=True
        )

        model = xgb.XGBClassifier(
            objective="binary:logistic",
            eval_metric="logloss",
            n_estimators=N_ESTIMATORS,
            max_depth=MAX_DEPTH,
            learning_rate=LEARNING_RATE,
            min_child_weight=MIN_CHILD_WEIGHT,
            gamma=GAMMA,
            reg_alpha=reg_alpha,
            reg_lambda=reg_lambda,
            subsample=0.8,
            colsample_bytree=0.8,
            tree_method="hist",
            max_bin=128,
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
        model_size_kb = len(
            booster.save_raw(raw_format="json")
        ) / 1024

        total_nodes = 0
        for tree_json in booster.get_dump(dump_format="json"):
            tree = json.loads(tree_json)
            stack = [tree]

            while stack:
                node = stack.pop()
                total_nodes += 1
                stack.extend(node.get("children", []))

        row = {
            "n_estimators": N_ESTIMATORS,
            "max_depth": MAX_DEPTH,
            "learning_rate": LEARNING_RATE,
            "min_child_weight": MIN_CHILD_WEIGHT,
            "gamma": GAMMA,
            "reg_alpha": reg_alpha,
            "reg_lambda": reg_lambda,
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
            "total_nodes": total_nodes
        }

        results.append(row)

        print("Accuracy:", round(row["accuracy"], 6))
        print("Balanced accuracy:", round(row["balanced_accuracy"], 6))
        print("Macro-F1:", round(row["macro_f1"], 6))
        print("ATTACK precision:", round(row["attack_precision"], 6))
        print("ATTACK recall:", round(row["attack_recall"], 6))
        print("Training time:", round(training_time, 3), "seconds")
        print("Prediction time:", round(prediction_time, 3), "seconds")
        print("Model size:", round(model_size_kb, 2), "KB")
        print("Total nodes:", total_nodes, flush=True)

with OUTPUT_PATH.open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(results)

print("\n===== COMBINED REGULARISATION SUMMARY =====")

for row in sorted(
    results, key=lambda item: item["macro_f1"], reverse=True
):
    print(
        f"alpha={row['reg_alpha']}, "
        f"lambda={row['reg_lambda']}: "
        f"Accuracy={row['accuracy']:.6f}, "
        f"Macro-F1={row['macro_f1']:.6f}, "
        f"ATTACK recall={row['attack_recall']:.6f}, "
        f"Nodes={row['total_nodes']}, "
        f"Size={row['model_size_kb']:.2f} KB"
    )

print("\nResults saved:", OUTPUT_PATH)
