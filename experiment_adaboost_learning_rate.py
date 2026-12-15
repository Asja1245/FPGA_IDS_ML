import gc
import time
import joblib
import pandas as pd

from pathlib import Path
from sklearn.ensemble import AdaBoostClassifier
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

RESULTS_FILE = Path("results/adaboost_learning_rate_comparison.csv")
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

LEARNING_RATE_VALUES = [0.01, 0.05, 0.1, 0.5, 1.0]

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
print("Learning-rate values:", LEARNING_RATE_VALUES)

MODEL_DIR.mkdir(parents=True, exist_ok=True)
results = []

for learning_rate in LEARNING_RATE_VALUES:
    print(
        f"\nTraining AdaBoost: learning_rate={learning_rate}",
        flush=True,
    )

    base_tree = DecisionTreeClassifier(
        max_depth=3,
        random_state=42,
    )

    model = AdaBoostClassifier(
        estimator=base_tree,
        n_estimators=100,
        learning_rate=learning_rate,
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

    model_path = MODEL_DIR / (
        f"adaboost_learning_rate_{learning_rate}.joblib"
    )
    joblib.dump(model, model_path)
    model_size_kb = model_path.stat().st_size / 1024

    row = {
        "learning_rate": learning_rate,
        "n_estimators": 100,
        "actual_estimators": len(model.estimators_),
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
        f"Nodes: {total_nodes:,} | "
        f"Leaves: {total_leaves:,}"
    )
    print(
        f"Model size: {model_size_kb:.2f} KB | "
        f"Saved: {model_path}"
    )

    del model, y_pred, base_tree
    gc.collect()

print("\nExperiment completed.")
print("Results saved to:", RESULTS_FILE)
print(pd.DataFrame(results).to_string(index=False))
