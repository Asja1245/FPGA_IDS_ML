import time
from pathlib import Path

import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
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

C_VALUES = [0.01, 0.1, 1, 10, 100]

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

for C in C_VALUES:
    print(f"\n{'=' * 55}")
    print(f"Testing Logistic Regression: C={C}")
    print("=" * 55)

    model = Pipeline([
        ("scaler", StandardScaler()),
        ("classifier", LogisticRegression(
            C=C,
            solver="lbfgs",
            max_iter=100,
            tol=1e-3,
            random_state=42,
        )),
    ])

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

    iterations = model.named_steps["classifier"].n_iter_[0]

    results.append({
        "C": C,
        "Accuracy": accuracy,
        "Macro_F1": macro_f1,
        "ATTACK_Precision": attack_precision,
        "ATTACK_Recall": attack_recall,
        "Training_Time_s": training_time,
        "Prediction_Time_s": prediction_time,
        "Iterations": iterations,
    })

    print(f"Accuracy: {accuracy:.6f}")
    print(f"Macro-F1: {macro_f1:.6f}")
    print(f"ATTACK precision: {attack_precision:.6f}")
    print(f"ATTACK recall: {attack_recall:.6f}")
    print(f"Training time: {training_time:.3f} s")
    print(f"Prediction time: {prediction_time:.3f} s")
    print(f"Iterations: {iterations}")

Path("results").mkdir(exist_ok=True)
output = Path("results/logistic_regression_C_comparison.csv")

pd.DataFrame(results).to_csv(output, index=False)

print("\n=== EXPERIMENT SUMMARY ===")
print(pd.DataFrame(results).to_string(index=False))
print(f"\nResults saved to {output}")
