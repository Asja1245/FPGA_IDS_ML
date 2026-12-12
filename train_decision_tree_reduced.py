import time
from pathlib import Path

import joblib
import pandas as pd
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)

BASE = Path("dataset/CICIoT2023/experiments/number10_binary")

# One representative retained from each exact redundancy group.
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
print("Removed:", DROP_FEATURES)

model = DecisionTreeClassifier(
    criterion="gini",
    max_depth=10,
    min_samples_split=2,
    min_samples_leaf=1,
    random_state=42
)

print("\nTraining reduced-feature Decision Tree...")
start = time.perf_counter()
model.fit(X_train, y_train)
training_time = time.perf_counter() - start

print("Training completed.")

print("\nPredicting validation data...")
start = time.perf_counter()
predictions = model.predict(X_val)
prediction_time = time.perf_counter() - start

print("\n=== REDUCED DECISION TREE RESULTS ===")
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

print("\n=== TREE COMPLEXITY ===")
print("Tree depth:", model.get_depth())
print("Number of nodes:", model.tree_.node_count)
print("Number of leaves:", model.get_n_leaves())

Path("models").mkdir(exist_ok=True)
joblib.dump(model, "models/decision_tree_number10_reduced.joblib")

print("\nModel saved to models/decision_tree_number10_reduced.joblib")
