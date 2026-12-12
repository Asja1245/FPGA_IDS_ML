import time
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)

BASE = Path("dataset/CICIoT2023/experiments/number10_binary")

DROP_FEATURES = [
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

X_train = train_df.drop(columns=["Label", "Number"] + DROP_FEATURES)
X_val = val_df.drop(columns=["Label", "Number"] + DROP_FEATURES)

y_train = train_df["Label"].map({"BENIGN": 0, "ATTACK": 1})
y_val = val_df["Label"].map({"BENIGN": 0, "ATTACK": 1})

assert y_train.notna().all()
assert y_val.notna().all()
assert list(X_train.columns) == list(X_val.columns)

print("\n=== DATASET INFORMATION ===")
print("Training records:", len(X_train))
print("Validation records:", len(X_val))
print("Original features: 38")
print("Removed features:", len(DROP_FEATURES))
print("Reduced features:", len(X_train.columns))

model = RandomForestClassifier(
    n_estimators=100,
    criterion="gini",
    max_depth=10,
    min_samples_split=2,
    min_samples_leaf=1,
    max_features="sqrt",
    n_jobs=4,
    random_state=42,
)

print("\nTraining reduced-feature Random Forest...")
start = time.perf_counter()
model.fit(X_train, y_train)
training_time = time.perf_counter() - start

print("Training completed.")

print("\nPredicting validation data...")
start = time.perf_counter()
predictions = model.predict(X_val)
prediction_time = time.perf_counter() - start

print("\n=== REDUCED RANDOM FOREST RESULTS ===")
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

print("\n=== FOREST COMPLEXITY ===")
print("Number of trees:", len(model.estimators_))
print("Maximum tree depth:", max(tree.get_depth() for tree in model.estimators_))
print("Total nodes:", sum(tree.tree_.node_count for tree in model.estimators_))
print("Total leaves:", sum(tree.get_n_leaves() for tree in model.estimators_))

Path("models").mkdir(exist_ok=True)
joblib.dump(model, "models/random_forest_number10_reduced.joblib")

print("\nModel saved to models/random_forest_number10_reduced.joblib")
