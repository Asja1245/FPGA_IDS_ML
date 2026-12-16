import time
from pathlib import Path

import pandas as pd
import xgboost as xgb

from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
    classification_report,
    confusion_matrix
)

TRAIN_PATH = "dataset/CICIoT2023/experiments/number10_binary/train_model.csv.gz"
VALIDATION_PATH = "dataset/CICIoT2023/experiments/number10_binary/validation.csv.gz"

REMOVED_FEATURES = [
    "Tot size",
    "Tot sum",
    "LLC",
    "ARP",
    "ack_count",
    "syn_count",
    "fin_count",
    "rst_count"
]

print("Loading datasets...", flush=True)

train_df = pd.read_csv(TRAIN_PATH)
validation_df = pd.read_csv(VALIDATION_PATH)

X_train = train_df.drop(
    columns=["Label", "Number"] + REMOVED_FEATURES
)
y_train = train_df["Label"].map({"BENIGN": 0, "ATTACK": 1})

X_validation = validation_df.drop(
    columns=["Label", "Number"] + REMOVED_FEATURES
)
y_validation = validation_df["Label"].map({"BENIGN": 0, "ATTACK": 1})

if y_train.isna().any() or y_validation.isna().any():
    raise ValueError("Unexpected target labels found.")

print("Training records:", len(X_train))
print("Validation records:", len(X_validation))
print("Number of features:", X_train.shape[1])
print("Training class distribution:")
print(y_train.value_counts().sort_index())

print("\nXGBoost version:", xgb.__version__)

model = xgb.XGBClassifier(
    objective="binary:logistic",
    eval_metric="logloss",
    n_estimators=100,
    max_depth=6,
    learning_rate=0.1,
    subsample=0.8,
    colsample_bytree=0.8,
    tree_method="hist",
    max_bin=128,
    n_jobs=4,
    random_state=42,
    verbosity=1
)

print("\nTraining XGBoost baseline...", flush=True)

start = time.perf_counter()
model.fit(X_train, y_train)
training_time = time.perf_counter() - start

print("Training completed.", flush=True)

print("\nPredicting validation dataset...", flush=True)

start = time.perf_counter()
y_pred = model.predict(X_validation)
prediction_time = time.perf_counter() - start

accuracy = accuracy_score(y_validation, y_pred)
balanced_accuracy = balanced_accuracy_score(y_validation, y_pred)
macro_f1 = f1_score(y_validation, y_pred, average="macro")

print("\n===== XGBOOST BASELINE RESULTS =====")
print("Accuracy:", round(accuracy, 6))
print("Balanced accuracy:", round(balanced_accuracy, 6))
print("Macro-F1:", round(macro_f1, 6))
print("Training time (seconds):", round(training_time, 3))
print("Prediction time (seconds):", round(prediction_time, 3))
print(
    "Prediction time per record (ms):",
    round(prediction_time / len(X_validation) * 1000, 6)
)

print("\nClassification report:")
print(
    classification_report(
        y_validation,
        y_pred,
        target_names=["BENIGN", "ATTACK"],
        digits=4
    )
)

print("Confusion matrix:")
print(confusion_matrix(y_validation, y_pred))

model_path = Path("models/xgboost_number10_reduced.json")
model_path.parent.mkdir(parents=True, exist_ok=True)
model.save_model(model_path)

print("\nModel saved:", model_path)
print("Model size (KB):", round(model_path.stat().st_size / 1024, 2))
print("Number of trees:", model.get_booster().num_boosted_rounds())
