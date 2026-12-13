import time
from pathlib import Path

import pandas as pd
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score

BASE = Path("dataset/CICIoT2023/experiments/number10_binary")

REMOVED_FEATURES = [
    "Tot size", "Tot sum", "LLC", "ARP",
    "ack_count", "syn_count", "fin_count", "rst_count",
]

SPLIT_VALUES = [2, 5, 10, 20, 50, 100]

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

for split_size in SPLIT_VALUES:
    print(f"\n{'=' * 55}")
    print(f"Testing Decision Tree: min_samples_split={split_size}")
    print("=" * 55)

    model = DecisionTreeClassifier(
        criterion="gini",
        max_depth=17,
        min_samples_split=split_size,
        min_samples_leaf=20,
        random_state=42,
    )

    start = time.perf_counter()
    model.fit(X_train, y_train)
    training_time = time.perf_counter() - start

    start = time.perf_counter()
    predictions = model.predict(X_val)
    prediction_time = time.perf_counter() - start

    results.append({
        "Min_Samples_Split": split_size,
        "Min_Samples_Leaf": 20,
        "Max_Depth": 17,
        "Accuracy": accuracy_score(y_val, predictions),
        "Macro_F1": f1_score(y_val, predictions, average="macro"),
        "ATTACK_Precision": precision_score(y_val, predictions, pos_label=1),
        "ATTACK_Recall": recall_score(y_val, predictions, pos_label=1),
        "Training_Time_s": training_time,
        "Prediction_Time_s": prediction_time,
        "Actual_Depth": model.get_depth(),
        "Nodes": model.tree_.node_count,
        "Leaves": model.get_n_leaves(),
    })

    print(f"Accuracy: {results[-1]['Accuracy']:.6f}")
    print(f"Macro-F1: {results[-1]['Macro_F1']:.6f}")
    print(f"ATTACK precision: {results[-1]['ATTACK_Precision']:.6f}")
    print(f"ATTACK recall: {results[-1]['ATTACK_Recall']:.6f}")
    print(f"Training time: {training_time:.3f} s")
    print(f"Prediction time: {prediction_time:.3f} s")
    print(f"Actual depth: {model.get_depth()}")
    print(f"Nodes: {model.tree_.node_count}")
    print(f"Leaves: {model.get_n_leaves()}")

Path("results").mkdir(exist_ok=True)
output = Path("results/decision_tree_split_comparison.csv")
pd.DataFrame(results).to_csv(output, index=False)

print("\n=== EXPERIMENT SUMMARY ===")
print(pd.DataFrame(results).to_string(index=False))
print(f"\nResults saved to {output}")
