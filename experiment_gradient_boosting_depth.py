import time
import pandas as pd

from pathlib import Path
from sklearn.ensemble import GradientBoostingClassifier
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
RESULTS_FILE = Path("results/gradient_boosting_depth_comparison.csv")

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

DEPTH_VALUES = [1, 2, 3, 4, 5]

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
print("Depth values:", DEPTH_VALUES)

results = []

for depth in DEPTH_VALUES:
    print(f"\nTraining Gradient Boosting: max_depth={depth}", flush=True)

    model = GradientBoostingClassifier(
        n_estimators=100,
        learning_rate=0.1,
        max_depth=depth,
        min_samples_split=2,
        min_samples_leaf=1,
        random_state=42,
    )

    start = time.perf_counter()
    model.fit(X_train, y_train)
    training_time = time.perf_counter() - start

    start = time.perf_counter()
    y_pred = model.predict(X_validation)
    prediction_time = time.perf_counter() - start

    total_nodes = sum(
        estimator.tree_.node_count
        for estimator_group in model.estimators_
        for estimator in estimator_group
    )

    total_leaves = sum(
        estimator.tree_.n_leaves
        for estimator_group in model.estimators_
        for estimator in estimator_group
    )

    row = {
        "max_depth": depth,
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
        "total_nodes": total_nodes,
        "total_leaves": total_leaves,
    }

    results.append(row)

    print(
        f"Accuracy: {row['accuracy']:.6f} | "
        f"Macro-F1: {row['macro_f1']:.6f} | "
        f"Attack recall: {row['attack_recall']:.6f}"
    )
    print(
        f"Training: {training_time:.2f}s | "
        f"Prediction: {prediction_time:.2f}s | "
        f"Nodes: {total_nodes:,} | Leaves: {total_leaves:,}"
    )

    pd.DataFrame(results).to_csv(RESULTS_FILE, index=False)

    del model

print("\nExperiment completed.")
print("Results saved to:", RESULTS_FILE)
print(pd.DataFrame(results).to_string(index=False))
