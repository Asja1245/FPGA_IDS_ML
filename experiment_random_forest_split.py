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
)

BASE = Path("dataset/CICIoT2023/experiments/number10_binary")
OUTPUT = Path("results/random_forest_split_comparison.csv")

REMOVED_FEATURES = [
    "Tot size", "Tot sum", "LLC", "ARP",
    "ack_count", "syn_count", "fin_count", "rst_count",
]

SPLIT_VALUES = [5, 10, 20, 50, 100]

print("Loading training data...")
train_df = pd.read_csv(BASE / "train_model.csv.gz")

print("Loading validation data...")
val_df = pd.read_csv(BASE / "validation.csv.gz")

X_train = train_df.drop(
    columns=["Label", "Number", *REMOVED_FEATURES]
)
X_val = val_df.drop(
    columns=["Label", "Number", *REMOVED_FEATURES]
)

y_train = train_df["Label"].map({"BENIGN": 0, "ATTACK": 1})
y_val = val_df["Label"].map({"BENIGN": 0, "ATTACK": 1})

assert list(X_train.columns) == list(X_val.columns)
assert y_train.notna().all() and y_val.notna().all()

print("\n=== EXPERIMENT CONFIGURATION ===")
print("Training records:", len(X_train))
print("Validation records:", len(X_val))
print("Input features:", len(X_train.columns))
print("Trees: 100")
print("Maximum depth: 21")
print("Minimum samples leaf: 2")
print("Maximum features: 0.5")
print("Criterion: gini")
print("Minimum samples split values:", SPLIT_VALUES)
print("Random state: 42")
print("Parallel jobs: 4")

columns = [
    "N_Estimators",
    "Max_Depth",
    "Min_Samples_Split",
    "Min_Samples_Leaf",
    "Max_Features",
    "Accuracy",
    "Balanced_Accuracy",
    "Macro_F1",
    "ATTACK_Precision",
    "ATTACK_Recall",
    "Training_Time_s",
    "Prediction_Time_s",
    "Total_Nodes",
    "Total_Leaves",
]

OUTPUT.parent.mkdir(exist_ok=True)
pd.DataFrame(columns=columns).to_csv(OUTPUT, index=False)

for split_size in SPLIT_VALUES:
    print(f"\n{'=' * 55}")
    print(f"Testing min_samples_split={split_size}")
    print("=" * 55)

    model = RandomForestClassifier(
        n_estimators=100,
        criterion="gini",
        max_depth=21,
        min_samples_split=split_size,
        min_samples_leaf=2,
        max_features=0.5,
        n_jobs=4,
        random_state=42,
    )

    start = time.perf_counter()
    model.fit(X_train, y_train)
    training_time = time.perf_counter() - start

    start = time.perf_counter()
    predictions = model.predict(X_val)
    prediction_time = time.perf_counter() - start

    accuracy = accuracy_score(y_val, predictions)
    balanced_accuracy = balanced_accuracy_score(y_val, predictions)
    macro_f1 = f1_score(y_val, predictions, average="macro")
    attack_precision = precision_score(
        y_val, predictions, pos_label=1, zero_division=0
    )
    attack_recall = recall_score(
        y_val, predictions, pos_label=1, zero_division=0
    )

    total_nodes = sum(
        tree.tree_.node_count for tree in model.estimators_
    )
    total_leaves = sum(
        tree.get_n_leaves() for tree in model.estimators_
    )

    result = {
        "N_Estimators": 100,
        "Max_Depth": 21,
        "Min_Samples_Split": split_size,
        "Min_Samples_Leaf": 2,
        "Max_Features": 0.5,
        "Accuracy": accuracy,
        "Balanced_Accuracy": balanced_accuracy,
        "Macro_F1": macro_f1,
        "ATTACK_Precision": attack_precision,
        "ATTACK_Recall": attack_recall,
        "Training_Time_s": training_time,
        "Prediction_Time_s": prediction_time,
        "Total_Nodes": total_nodes,
        "Total_Leaves": total_leaves,
    }

    pd.DataFrame([result]).to_csv(
        OUTPUT, mode="a", header=False, index=False
    )

    print(f"Accuracy: {accuracy:.6f}")
    print(f"Balanced accuracy: {balanced_accuracy:.6f}")
    print(f"Macro-F1: {macro_f1:.6f}")
    print(f"ATTACK precision: {attack_precision:.6f}")
    print(f"ATTACK recall: {attack_recall:.6f}")
    print(f"Training time: {training_time:.3f} s")
    print(f"Prediction time: {prediction_time:.3f} s")
    print(f"Total nodes: {total_nodes:,}")
    print(f"Total leaves: {total_leaves:,}")

    del model

print("\n=== EXPERIMENT COMPLETED ===")
print("Results saved to:", OUTPUT)
print(pd.read_csv(OUTPUT).to_string(index=False))
