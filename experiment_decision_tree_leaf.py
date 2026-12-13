import time
from pathlib import Path

import pandas as pd
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
)

BASE = Path("dataset/CICIoT2023/experiments/number10_binary")

REMOVED_FEATURES = [
    "Tot size", "Tot sum", "LLC", "ARP",
    "ack_count", "syn_count", "fin_count", "rst_count",
]

LEAF_VALUES = [1, 2, 5, 10, 20, 50]

MAX_DEPTH = 17

print("Loading training data...")
train_df = pd.read_csv(BASE / "train_model.csv.gz")

print("Loading validation data...")
val_df = pd.read_csv(BASE / "validation.csv.gz")

X_train = train_df.drop(columns=["Label", "Number", *REMOVED_FEATURES])
X_val = val_df.drop(columns=["Label", "Number", *REMOVED_FEATURES])

y_train = train_df["Label"].map({"BENIGN": 0, "ATTACK": 1})
y_val = val_df["Label"].map({"BENIGN": 0, "ATTACK": 1})

assert list(X_train.columns) == list(X_val.columns)
assert y_train.notna().all() and y_val.notna().all()

results = []

for leaf_size in LEAF_VALUES:
    print(f"\n{'=' * 55}")
    print(f"Testing Decision Tree: min_samples_leaf={leaf_size}")
    print("=" * 55)

    model = DecisionTreeClassifier(
        criterion="gini",
        max_depth=MAX_DEPTH,
        min_samples_split=2,
        min_samples_leaf=leaf_size,
        random_state=42,
    )

    start = time.perf_counter()
    model.fit(X_train, y_train)
    training_time = time.perf_counter() - start

    start = time.perf_counter()
    predictions = model.predict(X_val)
    prediction_time = time.perf_counter() - start

    accuracy = accuracy_score(y_val, predictions)
    macro_f1 = f1_score(y_val, predictions, average="macro")
    attack_precision = precision_score(y_val, predictions, pos_label=1)
    attack_recall = recall_score(y_val, predictions, pos_label=1)

    results.append({
        "Max_Depth": MAX_DEPTH,
        "Min_Samples_Leaf": leaf_size,
        "Accuracy": accuracy,
        "Macro_F1": macro_f1,
        "ATTACK_Precision": attack_precision,
        "ATTACK_Recall": attack_recall,
        "Training_Time_s": training_time,
        "Prediction_Time_s": prediction_time,
        "Actual_Depth": model.get_depth(),
        "Nodes": model.tree_.node_count,
        "Leaves": model.get_n_leaves(),
    })

    print(f"Accuracy: {accuracy:.6f}")
    print(f"Macro-F1: {macro_f1:.6f}")
    print(f"ATTACK precision: {attack_precision:.6f}")
    print(f"ATTACK recall: {attack_recall:.6f}")
    print(f"Training time: {training_time:.3f} s")
    print(f"Prediction time: {prediction_time:.3f} s")
    print(f"Actual depth: {model.get_depth()}")
    print(f"Nodes: {model.tree_.node_count}")
    print(f"Leaves: {model.get_n_leaves()}")

Path("results").mkdir(exist_ok=True)
output = Path("results/decision_tree_leaf_comparison.csv")

pd.DataFrame(results).to_csv(output, index=False)

print("\n=== EXPERIMENT SUMMARY ===")
print(pd.DataFrame(results).to_string(index=False))
print(f"\nResults saved to {output}")
