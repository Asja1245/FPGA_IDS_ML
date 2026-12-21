import csv
import time
from pathlib import Path

import joblib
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

TEST_PATH = "dataset/CICIoT2023/experiments/number10_binary/test.csv.gz"
OUTPUT_PATH = Path("results/final_test_model_comparison.csv")

REMOVED_FEATURES = [
    "Tot size", "Tot sum", "LLC", "ARP",
    "ack_count", "syn_count", "fin_count", "rst_count"
]

MODELS = {
    "Decision Tree": {
        "path": "models/decision_tree_depth17_split100_leaf20.joblib",
        "type": "joblib",
    },
    "XGBoost depth 14": {
        "path": "models/xgboost_final_depth14.json",
        "type": "xgboost",
    },
    "LightGBM 500": {
        "path": "models/lightgbm_n_estimators_tuned/n_estimators_500.txt",
        "type": "lightgbm",
    },
}

print("Loading untouched test dataset...", flush=True)

test_df = pd.read_csv(TEST_PATH)

X_test = test_df.drop(
    columns=["Label", "Number"] + REMOVED_FEATURES
)

y_test = test_df["Label"].map({"BENIGN": 0, "ATTACK": 1})

if y_test.isna().any():
    raise ValueError("Unexpected target labels found.")

print("Test records:", len(X_test))
print("Features:", X_test.shape[1])
print("BENIGN:", int((y_test == 0).sum()))
print("ATTACK:", int((y_test == 1).sum()))

results = []

for name, info in MODELS.items():

    print(f"\n===== Evaluating {name} =====", flush=True)

    if info["type"] == "joblib":
        model = joblib.load(info["path"])["model"]

    elif info["type"] == "xgboost":
        model = xgb.XGBClassifier()
        model.load_model(info["path"])

    elif info["type"] == "lightgbm":
        model = lgb.Booster(model_file=info["path"])

    start = time.perf_counter()

    if info["type"] == "lightgbm":
        y_pred = (model.predict(X_test) >= 0.5).astype(int)
    else:
        y_pred = model.predict(X_test)

    prediction_time = time.perf_counter() - start

    row = {
        "Model": name,
        "Accuracy": accuracy_score(y_test, y_pred),
        "Balanced_Accuracy": balanced_accuracy_score(y_test, y_pred),
        "Macro_F1": f1_score(y_test, y_pred, average="macro"),
        "ATTACK_Precision": precision_score(
            y_test, y_pred, zero_division=0
        ),
        "ATTACK_Recall": recall_score(
            y_test, y_pred, zero_division=0
        ),
        "Prediction_Time_s": prediction_time,
        "Test_Records": len(X_test),
    }

    results.append(row)

    for metric, value in row.items():
        if isinstance(value, float):
            print(f"{metric}: {value:.6f}")
        else:
            print(f"{metric}: {value}")

with OUTPUT_PATH.open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=results[0].keys())
    writer.writeheader()
    writer.writerows(results)

print("\nFinal test results saved:", OUTPUT_PATH)

