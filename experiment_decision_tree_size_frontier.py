import csv
import time
from pathlib import Path

import pandas as pd
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
    precision_score,
    recall_score,
)

TRAIN_PATH = Path(
    "dataset/CICIoT2023/experiments/number10_binary/train_model.csv.gz"
)
VALIDATION_PATH = Path(
    "dataset/CICIoT2023/experiments/number10_binary/validation.csv.gz"
)

OUTPUT_PATH = Path("results/decision_tree_size_frontier.csv")
MODEL_DIR = Path("models/decision_tree_size_frontier")

REMOVED_FEATURES = [
    "Tot size", "Tot sum", "LLC", "ARP",
    "ack_count", "syn_count", "fin_count", "rst_count",
]

MAX_LEAF_VALUES = [64, 128, 256, 512, 1024, 2048, 4096, None]

MAX_DEPTH = 17
MIN_SAMPLES_SPLIT = 100
MIN_SAMPLES_LEAF = 20

if OUTPUT_PATH.exists():
    raise FileExistsError(f"Output already exists: {OUTPUT_PATH}")

if MODEL_DIR.exists() and any(MODEL_DIR.iterdir()):
    raise FileExistsError(f"Model directory is not empty: {MODEL_DIR}")

print("Loading training data...", flush=True)
train_df = pd.read_csv(TRAIN_PATH)

print("Loading validation data...", flush=True)
val_df = pd.read_csv(VALIDATION_PATH)

X_train = train_df.drop(
    columns=["Label", "Number"] + REMOVED_FEATURES
)
X_val = val_df.drop(
    columns=["Label", "Number"] + REMOVED_FEATURES
)

y_train = train_df["Label"].map({"BENIGN": 0, "ATTACK": 1})
y_val = val_df["Label"].map({"BENIGN": 0, "ATTACK": 1})

if list(X_train.columns) != list(X_val.columns):
    raise ValueError("Training and validation features do not match.")

if len(X_train.columns) != 30:
    raise ValueError(f"Expected 30 features, found {len(X_train.columns)}")

if y_train.isna().any() or y_val.isna().any():
    raise ValueError("Unexpected target labels found.")

print("Training records:", len(X_train))
print("Validation records:", len(X_val))
print("Features:", X_train.shape[1])

MODEL_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

results = []

for max_leaf_nodes in MAX_LEAF_VALUES:

    print(
        f"\n===== Testing max_leaf_nodes={max_leaf_nodes} =====",
        flush=True
    )

    model = DecisionTreeClassifier(
        criterion="gini",
        max_depth=MAX_DEPTH,
        min_samples_split=MIN_SAMPLES_SPLIT,
        min_samples_leaf=MIN_SAMPLES_LEAF,
        max_leaf_nodes=max_leaf_nodes,
        random_state=42,
    )

    start = time.perf_counter()
    model.fit(X_train, y_train)
    training_time = time.perf_counter() - start

    start = time.perf_counter()
    predictions = model.predict(X_val)
    prediction_time = time.perf_counter() - start

    row = {
        "Max_Leaf_Nodes": (
            "unlimited" if max_leaf_nodes is None else max_leaf_nodes
        ),
        "Accuracy": accuracy_score(y_val, predictions),
        "Balanced_Accuracy": balanced_accuracy_score(y_val, predictions),
        "Macro_F1": f1_score(y_val, predictions, average="macro"),
        "ATTACK_Precision": precision_score(
            y_val, predictions, pos_label=1, zero_division=0
        ),
        "ATTACK_Recall": recall_score(
            y_val, predictions, pos_label=1, zero_division=0
        ),
        "Training_Time_s": training_time,
        "Prediction_Time_s": prediction_time,
        "Actual_Depth": model.get_depth(),
        "Nodes": model.tree_.node_count,
        "Leaves": model.get_n_leaves(),
    }

    model_path = MODEL_DIR / (
        "unlimited.joblib"
        if max_leaf_nodes is None
        else f"max_leaves_{max_leaf_nodes}.joblib"
    )

    import joblib
    joblib.dump(model, model_path)

    row["Model_Size_KB"] = model_path.stat().st_size / 1024

    results.append(row)

    print(f"Accuracy: {row['Accuracy']:.6f}")
    print(f"Macro-F1: {row['Macro_F1']:.6f}")
    print(f"Balanced accuracy: {row['Balanced_Accuracy']:.6f}")
    print(f"ATTACK precision: {row['ATTACK_Precision']:.6f}")
    print(f"ATTACK recall: {row['ATTACK_Recall']:.6f}")
    print(f"Training time: {training_time:.3f} seconds")
    print(f"Prediction time: {prediction_time:.3f} seconds")
    print(f"Actual depth: {model.get_depth()}")
    print(f"Nodes: {model.tree_.node_count}")
    print(f"Leaves: {model.get_n_leaves()}")
    print(f"Model size: {row['Model_Size_KB']:.2f} KB")

    # Save progress after every completed configuration.
    with OUTPUT_PATH.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)

print("\n===== EXPERIMENT SUMMARY =====")

for row in results:
    print(
        f"Max leaves={row['Max_Leaf_Nodes']}: "
        f"Macro-F1={row['Macro_F1']:.6f}, "
        f"ATTACK recall={row['ATTACK_Recall']:.6f}, "
        f"nodes={row['Nodes']}, "
        f"leaves={row['Leaves']}, "
        f"size={row['Model_Size_KB']:.2f} KB"
    )

print("\nResults saved to:", OUTPUT_PATH)
print("Models saved in:", MODEL_DIR)

