import gc
import time
import joblib
import pandas as pd

from pathlib import Path
from sklearn.ensemble import ExtraTreesClassifier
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

RESULTS_FILE = Path("results/extra_trees_leaf_comparison.csv")
MODEL_DIR = Path("models")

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

LEAF_VALUES = [1, 2, 4, 8, 16]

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

print("Training records:", len(X_train))
print("Validation records:", len(X_validation))
print("Input features:", X_train.shape[1])
print("Minimum leaf values:", LEAF_VALUES)

MODEL_DIR.mkdir(parents=True, exist_ok=True)
results = []

for min_samples_leaf in LEAF_VALUES:
    print(
        f"\nTraining Extra Trees: "
        f"min_samples_leaf={min_samples_leaf}",
        flush=True,
    )

    model = ExtraTreesClassifier(
        n_estimators=100,
        criterion="gini",
        max_depth=20,
        min_samples_split=2,
        min_samples_leaf=min_samples_leaf,
        max_features="sqrt",
        n_jobs=4,
        random_state=42,
    )

    start = time.perf_counter()
    model.fit(X_train, y_train)
    training_time = time.perf_counter() - start

    start = time.perf_counter()
    y_pred = model.predict(X_validation)
    prediction_time = time.perf_counter() - start

    total_nodes = sum(
        tree.tree_.node_count for tree in model.estimators_
    )
    total_leaves = sum(
        tree.get_n_leaves() for tree in model.estimators_
    )
    actual_max_depth = max(
        tree.get_depth() for tree in model.estimators_
    )

    model_path = MODEL_DIR / (
        f"extra_trees_leaf_{min_samples_leaf}.joblib"
    )
    joblib.dump(model, model_path)
    model_size_kb = model_path.stat().st_size / 1024

    row = {
        "min_samples_leaf": min_samples_leaf,
        "accuracy": accuracy_score(y_validation, y_pred),
        "balanced_accuracy": balanced_accuracy_score(
            y_validation, y_pred
        ),
        "macro_f1": f1_score(
            y_validation, y_pred, average="macro"
        ),
        "attack_precision": precision_score(
            y_validation, y_pred, pos_label=1
        ),
        "attack_recall": recall_score(
            y_validation, y_pred, pos_label=1
        ),
        "training_time_seconds": training_time,
        "prediction_time_seconds": prediction_time,
        "actual_max_tree_depth": actual_max_depth,
        "total_nodes": total_nodes,
        "total_leaves": total_leaves,
        "model_size_kb": model_size_kb,
    }

    results.append(row)
    pd.DataFrame(results).to_csv(RESULTS_FILE, index=False)

    print(
        f"Accuracy: {row['accuracy']:.6f} | "
        f"Macro-F1: {row['macro_f1']:.6f} | "
        f"Attack recall: {row['attack_recall']:.6f}"
    )
    print(
        f"Training: {training_time:.2f}s | "
        f"Prediction: {prediction_time:.2f}s | "
        f"Actual max depth: {actual_max_depth} | "
        f"Nodes: {total_nodes:,} | "
        f"Leaves: {total_leaves:,}"
    )
    print(
        f"Model size: {model_size_kb:.2f} KB | "
        f"Saved: {model_path}"
    )

    del model, y_pred
    gc.collect()

print("\nExperiment completed.")
print("Results saved to:", RESULTS_FILE)
print(pd.DataFrame(results).to_string(index=False))
