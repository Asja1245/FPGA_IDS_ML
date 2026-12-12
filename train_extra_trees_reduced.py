import time
import joblib
import pandas as pd

from pathlib import Path
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.metrics import (
    accuracy_score,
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

X_train = train_df.drop(columns=["Label", "Number"] + REMOVED_FEATURES)
y_train = train_df["Label"].map({"BENIGN": 0, "ATTACK": 1})

X_validation = validation_df.drop(
    columns=["Label", "Number"] + REMOVED_FEATURES
)
y_validation = validation_df["Label"].map({"BENIGN": 0, "ATTACK": 1})

print("Training records:", len(X_train))
print("Validation records:", len(X_validation))
print("Original features: 38")
print("Removed features:", len(REMOVED_FEATURES))
print("Reduced features:", X_train.shape[1])
print("Removed:", REMOVED_FEATURES)

model = ExtraTreesClassifier(
    n_estimators=100,
    criterion="gini",
    max_depth=10,
    min_samples_split=2,
    min_samples_leaf=1,
    max_features="sqrt",
    n_jobs=4,
    random_state=42
)

print("\nTraining reduced-feature Extra Trees...", flush=True)

start = time.perf_counter()
model.fit(X_train, y_train)
training_time = time.perf_counter() - start

print("Training completed.", flush=True)

start = time.perf_counter()
y_pred = model.predict(X_validation)
prediction_time = time.perf_counter() - start

accuracy = accuracy_score(y_validation, y_pred)
macro_f1 = f1_score(y_validation, y_pred, average="macro")

print("\n--- Reduced-feature Extra Trees Results ---")
print("Accuracy:", accuracy)
print("Macro-F1:", macro_f1)
print("Training time (seconds):", round(training_time, 3))
print("Validation prediction time (seconds):", round(prediction_time, 3))
print(
    "Prediction time per record (ms):",
    round((prediction_time / len(X_validation)) * 1000, 6)
)

print("\nClassification Report:")
print(
    classification_report(
        y_validation,
        y_pred,
        target_names=["BENIGN", "ATTACK"],
        digits=4
    )
)

print("Confusion Matrix:")
print(confusion_matrix(y_validation, y_pred))

model_path = Path("models/extra_trees_number10_reduced.joblib")
joblib.dump(model, model_path)

print("\nModel saved:", model_path)
print("Model size (KB):", round(model_path.stat().st_size / 1024, 2))

print("Number of trees:", len(model.estimators_))
print("Maximum tree depth:", max(tree.get_depth() for tree in model.estimators_))
print("Total nodes:", sum(tree.tree_.node_count for tree in model.estimators_))
print("Total leaves:", sum(tree.get_n_leaves() for tree in model.estimators_))
