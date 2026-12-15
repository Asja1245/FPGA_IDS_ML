import gc
import time
import joblib
import pandas as pd

from pathlib import Path
from sklearn.naive_bayes import GaussianNB
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
    precision_score,
    recall_score,
)

BASE = Path("dataset/CICIoT2023/experiments/number10_binary")

RESULTS_FILE = Path("results/naive_bayes_smoothing_comparison.csv")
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

VAR_SMOOTHING_VALUES = [
    1e-12,
    1e-11,
    1e-10,
    1e-9,
    1e-8,
    1e-7,
    1e-6,
]

print("Loading datasets...", flush=True)

train_df = pd.read_csv(BASE / "train_model.csv.gz")
validation_df = pd.read_csv(BASE / "validation.csv.gz")

X_train = train_df.drop(columns=["Label", "Number"] + REMOVED_FEATURES)
X_validation = validation_df.drop(
    columns=["Label", "Number"] + REMOVED_FEATURES
)

y_train = train_df["Label"].map({"BENIGN": 0, "ATTACK": 1})
y_validation = validation_df["Label"].map({"BENIGN": 0, "ATTACK": 1})

assert y_train.notna().all()
assert y_validation.notna().all()
assert list(X_train.columns) == list(X_validation.columns)

print("Training records:", len(X_train))
print("Validation records:", len(X_validation))
print("Input features:", X_train.shape[1])
print("var_smoothing values:", VAR_SMOOTHING_VALUES)

MODEL_DIR.mkdir(parents=True, exist_ok=True)
results = []

for smoothing in VAR_SMOOTHING_VALUES:
    print(
        f"\nTraining GaussianNB: var_smoothing={smoothing}",
        flush=True,
    )

    model = GaussianNB(var_smoothing=smoothing)

    start = time.perf_counter()
    model.fit(X_train, y_train)
    training_time = time.perf_counter() - start

    start = time.perf_counter()
    predictions = model.predict(X_validation)
    prediction_time = time.perf_counter() - start

    model_path = MODEL_DIR / (
        f"naive_bayes_smoothing_{smoothing}.joblib"
    )

    joblib.dump(model, model_path)
    model_size_kb = model_path.stat().st_size / 1024

    row = {
        "var_smoothing": smoothing,
        "accuracy": accuracy_score(y_validation, predictions),
        "balanced_accuracy": balanced_accuracy_score(
            y_validation, predictions
        ),
        "macro_f1": f1_score(
            y_validation, predictions, average="macro"
        ),
        "attack_precision": precision_score(
            y_validation, predictions, pos_label=1
        ),
        "attack_recall": recall_score(
            y_validation, predictions, pos_label=1
        ),
        "training_time_seconds": training_time,
        "prediction_time_seconds": prediction_time,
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
        f"Model size: {model_size_kb:.2f} KB"
    )

    del model, predictions
    gc.collect()

print("\nExperiment completed.")
print("Results saved to:", RESULTS_FILE)
print(pd.DataFrame(results).to_string(index=False))
