import time
from pathlib import Path

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    confusion_matrix,
)

BASE = Path("dataset/CICIoT2023/experiments/number10_binary")
RESULTS_FILE = Path("results/random_forest_depth_comparison.csv")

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

MAX_DEPTHS = [6, 8, 10, 12, 15]
N_ESTIMATORS = 100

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

print("\n=== EXPERIMENT CONFIGURATION ===")
print("Training records:", len(X_train))
print("Validation records:", len(X_val))
print("Input features:", len(X_train.columns))
print("Number of trees:", N_ESTIMATORS)
print("Maximum depths:", MAX_DEPTHS)
print("Criterion: gini")
print("Maximum features: sqrt")
print("Minimum samples split: 2")
print("Minimum samples leaf: 1")
print("Number of parallel jobs: 4")
print("Random state: 42")

columns = [
    "Maximum_Depth",
    "Accuracy",
    "Balanced_Accuracy",
    "Macro_F1",
    "BENIGN_Precision",
    "BENIGN_Recall",
    "ATTACK_Precision",
    "ATTACK_Recall",
    "Training_Time_s",
    "Prediction_Time_s",
    "Total_Nodes",
    "Total_Leaves",
    "TN",
    "FP",
    "FN",
    "TP",
]

RESULTS_FILE.parent.mkdir(exist_ok=True)
pd.DataFrame(columns=columns).to_csv(RESULTS_FILE, index=False)

for depth in MAX_DEPTHS:
    print(f"\n{'=' * 55}")
    print(f"Training Random Forest: max_depth={depth}")
    print("=" * 55)

    model = RandomForestClassifier(
        n_estimators=N_ESTIMATORS,
        criterion="gini",
        max_depth=depth,
        min_samples_split=2,
        min_samples_leaf=1,
        max_features="sqrt",
        n_jobs=4,
        random_state=42,
    )

    start = time.perf_counter()
    model.fit(X_train, y_train)
    training_time = time.perf_counter() - start

    start = time.perf_counter()
    predictions = model.predict(X_val)
    prediction_time = time.perf_counter() - start

    tn, fp, fn, tp = confusion_matrix(
        y_val, predictions, labels=[0, 1]
    ).ravel()

    total_nodes = sum(tree.tree_.node_count for tree in model.estimators_)
    total_leaves = sum(tree.get_n_leaves() for tree in model.estimators_)

    result = {
        "Maximum_Depth": depth,
        "Accuracy": accuracy_score(y_val, predictions),
        "Balanced_Accuracy": balanced_accuracy_score(y_val, predictions),
        "Macro_F1": f1_score(y_val, predictions, average="macro"),
        "BENIGN_Precision": precision_score(
            y_val, predictions, pos_label=0, zero_division=0
        ),
        "BENIGN_Recall": recall_score(
            y_val, predictions, pos_label=0, zero_division=0
        ),
        "ATTACK_Precision": precision_score(
            y_val, predictions, pos_label=1, zero_division=0
        ),
        "ATTACK_Recall": recall_score(
            y_val, predictions, pos_label=1, zero_division=0
        ),
        "Training_Time_s": training_time,
        "Prediction_Time_s": prediction_time,
        "Total_Nodes": total_nodes,
        "Total_Leaves": total_leaves,
        "TN": tn,
        "FP": fp,
        "FN": fn,
        "TP": tp,
    }

    pd.DataFrame([result]).to_csv(
        RESULTS_FILE, mode="a", header=False, index=False
    )

    print("Accuracy:", round(result["Accuracy"], 6))
    print("Balanced accuracy:", round(result["Balanced_Accuracy"], 6))
    print("Macro-F1:", round(result["Macro_F1"], 6))
    print("Training time (s):", round(training_time, 3))
    print("Prediction time (s):", round(prediction_time, 3))
    print("Total nodes:", total_nodes)
    print("Total leaves:", total_leaves)
    print("Confusion matrix:")
    print([[tn, fp], [fn, tp]])

    del model

print("\nExperiment completed.")
print("Results saved to:", RESULTS_FILE)
