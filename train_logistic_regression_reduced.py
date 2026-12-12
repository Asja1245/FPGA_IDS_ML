import time
from pathlib import Path

import joblib
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)

BASE = Path("dataset/CICIoT2023/experiments/number10_binary")

REMOVED_FEATURES = [
    "Tot size",
    "Tot sum",
    "LLC",
    "ARP",
    "ack_count",
    "syn_count",
    "fin_count",
    "rst_count",
]

print("Loading training data...")
train_df = pd.read_csv(BASE / "train_model.csv.gz")

print("Loading validation data...")
val_df = pd.read_csv(BASE / "validation.csv.gz")

X_train = train_df.drop(columns=["Label", "Number"])
X_val = val_df.drop(columns=["Label", "Number"])

# Verify that all intended features exist.
assert all(feature in X_train.columns for feature in REMOVED_FEATURES)
assert all(feature in X_val.columns for feature in REMOVED_FEATURES)

original_feature_count = len(X_train.columns)

# Remove the eight redundant features.
X_train = X_train.drop(columns=REMOVED_FEATURES)
X_val = X_val.drop(columns=REMOVED_FEATURES)

y_train = train_df["Label"].map({"BENIGN": 0, "ATTACK": 1})
y_val = val_df["Label"].map({"BENIGN": 0, "ATTACK": 1})

assert y_train.notna().all()
assert y_val.notna().all()
assert list(X_train.columns) == list(X_val.columns)

print("\nTraining records:", len(X_train))
print("Validation records:", len(X_val))
print("Original features:", original_feature_count)
print("Removed features:", len(REMOVED_FEATURES))
print("Reduced features:", len(X_train.columns))
print("Removed:", REMOVED_FEATURES)

model = Pipeline([
    ("scaler", StandardScaler()),
    ("classifier", LogisticRegression(
        solver="lbfgs",
        max_iter=100,
        tol=1e-3,
        random_state=42
    ))
])

print("\nTraining reduced-feature Logistic Regression...")
start = time.perf_counter()
model.fit(X_train, y_train)
training_time = time.perf_counter() - start

print("Training completed.")

print("\nPredicting validation data...")
start = time.perf_counter()
predictions = model.predict(X_val)
prediction_time = time.perf_counter() - start

print("\n=== REDUCED-FEATURE LOGISTIC REGRESSION RESULTS ===")
print("Accuracy:", accuracy_score(y_val, predictions))
print("Macro-F1:", f1_score(y_val, predictions, average="macro"))
print("Training time (seconds):", round(training_time, 3))
print("Validation prediction time (seconds):", round(prediction_time, 3))
print(
    "Prediction time per record (ms):",
    round(prediction_time / len(X_val) * 1000, 6)
)

print("\nClassification report:")
print(classification_report(
    y_val,
    predictions,
    labels=[0, 1],
    target_names=["BENIGN", "ATTACK"],
    digits=4
))

print("Confusion matrix (BENIGN, ATTACK):")
print(confusion_matrix(y_val, predictions, labels=[0, 1]))

Path("models").mkdir(parents=True, exist_ok=True)
joblib.dump(model, "models/logistic_regression_number10_reduced.joblib")

print("\nModel saved to models/logistic_regression_number10_reduced.joblib")
