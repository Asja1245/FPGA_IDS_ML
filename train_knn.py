
import time
from pathlib import Path

import joblib
import pandas as pd
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)

BASE = Path("dataset/CICIoT2023/experiments/number10_binary")

TRAIN_SIZE = 20_000
VAL_SIZE = 10_000

print("Loading training data...")
train_df = pd.read_csv(BASE / "train_model.csv.gz")

print("Loading validation data...")
val_df = pd.read_csv(BASE / "validation.csv.gz")

# Select reproducible subsets.
train_sample = train_df.sample(
    n=TRAIN_SIZE,
    random_state=42
)

val_sample = val_df.sample(
    n=VAL_SIZE,
    random_state=42
)

# Remove target and constant Number feature.
X_train = train_sample.drop(columns=["Label", "Number"])
X_val = val_sample.drop(columns=["Label", "Number"])

# Encode binary labels.
y_train = train_sample["Label"].map({"BENIGN": 0, "ATTACK": 1})
y_val = val_sample["Label"].map({"BENIGN": 0, "ATTACK": 1})

assert y_train.notna().all()
assert y_val.notna().all()
assert list(X_train.columns) == list(X_val.columns)

print("\nTraining records:", len(X_train))
print("Validation records:", len(X_val))
print("Input features:", len(X_train.columns))

# Scale using training data only.
print("\nScaling features...")
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_val_scaled = scaler.transform(X_val)

model = KNeighborsClassifier(
    n_neighbors=5,
    weights="uniform",
    metric="euclidean",
    algorithm="brute",
    n_jobs=2
)

print("\nTraining KNN...")
start = time.perf_counter()
model.fit(X_train_scaled, y_train)
training_time = time.perf_counter() - start

print("Training completed.")

print("\nPredicting validation data...")
start = time.perf_counter()
predictions = model.predict(X_val_scaled)
prediction_time = time.perf_counter() - start

print("\n=== KNN RESULTS ===")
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

Path("models").mkdir(exist_ok=True)

joblib.dump(
    {"scaler": scaler, "model": model},
    "models/knn_number10.joblib"
)

print("\nModel saved to models/knn_number10.joblib")
