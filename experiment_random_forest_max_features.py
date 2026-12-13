import time
from pathlib import Path

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score

BASE = Path("dataset/CICIoT2023/experiments/number10_binary")

REMOVED_FEATURES = [
    "Tot size", "Tot sum", "LLC", "ARP",
    "ack_count", "syn_count", "fin_count", "rst_count",
]

MAX_FEATURE_VALUES = ["sqrt", "log2", 0.25, 0.5]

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

for max_features in MAX_FEATURE_VALUES:
    print(f"\n{'=' * 55}")
    print(f"Testing Random Forest: max_features={max_features}")
    print("=" * 55)

    model = RandomForestClassifier(
        n_estimators=100,
        criterion="gini",
        max_depth=21,
        min_samples_split=2,
        min_samples_leaf=1,
        max_features=max_features,
        n_jobs=4,
        random_state=42,
    )

    start = time.perf_counter()
    model.fit(X_train, y_train)
    training_time = time.perf_counter() - start

    start = time.perf_counter()
    predictions = model.predict(X_val)
    prediction_time = time.perf_counter() - start

    total_nodes = sum(tree.tree_.node_count for tree in model.estimators_)
    total_leaves = sum(tree.get_n_leaves() for tree in model.estimators_)

    row = {
        "Max_Features": str(max_features),
        "Accuracy": accuracy_score(y_val, predictions),
        "Macro_F1": f1_score(y_val, predictions, average="macro"),
        "ATTACK_Precision": precision_score(y_val, predictions, pos_label=1),
        "ATTACK_Recall": recall_score(y_val, predictions, pos_label=1),
        "Training_Time_s": training_time,
        "Prediction_Time_s": prediction_time,
        "Total_Nodes": total_nodes,
        "Total_Leaves": total_leaves,
    }
    results.append(row)

    print(f"Accuracy: {row['Accuracy']:.6f}")
    print(f"Macro-F1: {row['Macro_F1']:.6f}")
    print(f"ATTACK precision: {row['ATTACK_Precision']:.6f}")
    print(f"ATTACK recall: {row['ATTACK_Recall']:.6f}")
    print(f"Training time: {training_time:.3f} s")
    print(f"Prediction time: {prediction_time:.3f} s")
    print(f"Total nodes: {total_nodes:,}")
    print(f"Total leaves: {total_leaves:,}")

Path("results").mkdir(exist_ok=True)
output = Path("results/random_forest_max_features_comparison.csv")
pd.DataFrame(results).to_csv(output, index=False)

print("\n=== EXPERIMENT SUMMARY ===")
print(pd.DataFrame(results).to_string(index=False))
print(f"\nResults saved to {output}")
