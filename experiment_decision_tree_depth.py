import time
from pathlib import Path

import pandas as pd
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
)

BASE = Path("dataset/CICIoT2023/experiments/number10_binary")
RESULTS_FILE = Path("results/decision_tree_depth_experiment_19.csv")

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

DEPTHS = [19]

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
print("Maximum depths:", DEPTHS)
print("Criterion: gini")
print("Minimum samples split: 2")
print("Minimum samples leaf: 1")
print("Random state: 42")

RESULTS_FILE.parent.mkdir(exist_ok=True)

columns = [
    "Max_Depth",
    "Actual_Depth",
    "Accuracy",
    "Balanced_Accuracy",
    "Macro_F1",
    "BENIGN_Precision",
    "BENIGN_Recall",
    "ATTACK_Precision",
    "ATTACK_Recall",
    "ATTACK_F1",
    "Training_Time_s",
    "Prediction_Time_s",
    "Number_of_Nodes",
    "Number_of_Leaves",
    "TN",
    "FP",
    "FN",
    "TP",
]

# Start a fresh results file for this complete experiment.
pd.DataFrame(columns=columns).to_csv(RESULTS_FILE, index=False)

for depth in DEPTHS:
    depth_label = "unlimited" if depth is None else str(depth)

    print(f"\n{'=' * 55}")
    print(f"Training Decision Tree: max_depth={depth_label}")
    print("=" * 55)

    model = DecisionTreeClassifier(
        criterion="gini",
        max_depth=depth,
        min_samples_split=2,
        min_samples_leaf=1,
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

    row = {
        "Max_Depth": depth_label,
        "Actual_Depth": model.get_depth(),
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
        "ATTACK_F1": f1_score(
            y_val, predictions, pos_label=1, zero_division=0
        ),
        "Training_Time_s": training_time,
        "Prediction_Time_s": prediction_time,
        "Number_of_Nodes": model.tree_.node_count,
        "Number_of_Leaves": model.get_n_leaves(),
        "TN": tn,
        "FP": fp,
        "FN": fn,
        "TP": tp,
    }

    # Save after every depth so completed results are retained.
    pd.DataFrame([row]).to_csv(
        RESULTS_FILE,
        mode="a",
        header=False,
        index=False,
    )

    print("Accuracy:", round(row["Accuracy"], 6))
    print("Macro-F1:", round(row["Macro_F1"], 6))
    print("Training time:", round(training_time, 3), "seconds")
    print("Prediction time:", round(prediction_time, 3), "seconds")
    print("Actual tree depth:", model.get_depth())
    print("Number of nodes:", model.tree_.node_count)
    print("Number of leaves:", model.get_n_leaves())
    print("Confusion matrix [TN FP; FN TP]:", [[tn, fp], [fn, tp]])

    del model, predictions

print("\n=== EXPERIMENT COMPLETED ===")
print("Results saved to:", RESULTS_FILE)

results = pd.read_csv(RESULTS_FILE)
print("\n", results.to_string(index=False))
