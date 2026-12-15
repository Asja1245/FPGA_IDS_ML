import gc
import time
import tempfile
from pathlib import Path

import joblib
import pandas as pd

from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
    precision_score,
    recall_score,
)

BASE = Path("dataset/CICIoT2023/experiments/number10_binary")
RESULTS_FILE = Path("results/knn_comparison.csv")

TRAIN_SIZE = 20_000
VAL_SIZE = 10_000

REMOVED_FEATURES = [
    "Tot size", "Tot sum", "LLC", "ARP",
    "ack_count", "syn_count", "fin_count", "rst_count",
]

NEIGHBOR_VALUES = [3, 5, 7, 11, 15]
WEIGHT_VALUES = ["uniform", "distance"]

print("Loading datasets...")
train_df = pd.read_csv(BASE / "train_model.csv.gz")
val_df = pd.read_csv(BASE / "validation.csv.gz")

train_sample = train_df.sample(n=TRAIN_SIZE, random_state=42)
val_sample = val_df.sample(n=VAL_SIZE, random_state=42)

X_train = train_sample.drop(columns=["Label", "Number"] + REMOVED_FEATURES)
X_val = val_sample.drop(columns=["Label", "Number"] + REMOVED_FEATURES)

y_train = train_sample["Label"].map({"BENIGN": 0, "ATTACK": 1})
y_val = val_sample["Label"].map({"BENIGN": 0, "ATTACK": 1})

assert y_train.notna().all()
assert y_val.notna().all()
assert list(X_train.columns) == list(X_val.columns)

print("Training records:", len(X_train))
print("Validation records:", len(X_val))
print("Input features:", len(X_train.columns))
print("Configurations:", len(NEIGHBOR_VALUES) * len(WEIGHT_VALUES))

print("\nScaling features...")
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_val_scaled = scaler.transform(X_val)

results = []

with tempfile.TemporaryDirectory() as temp_dir:
    for weights in WEIGHT_VALUES:
        for k in NEIGHBOR_VALUES:
            print(f"\nTraining KNN: k={k}, weights={weights}")

            model = KNeighborsClassifier(
                n_neighbors=k,
                weights=weights,
                metric="euclidean",
                algorithm="brute",
                n_jobs=2,
            )

            start = time.perf_counter()
            model.fit(X_train_scaled, y_train)
            training_time = time.perf_counter() - start

            start = time.perf_counter()
            predictions = model.predict(X_val_scaled)
            prediction_time = time.perf_counter() - start

            model_path = (
                Path(temp_dir) / f"knn_k{k}_{weights}.joblib"
            )
            joblib.dump(
                {"scaler": scaler, "model": model},
                model_path,
            )
            model_size_kb = model_path.stat().st_size / 1024

            row = {
                "n_neighbors": k,
                "weights": weights,
                "accuracy": accuracy_score(y_val, predictions),
                "balanced_accuracy": balanced_accuracy_score(
                    y_val, predictions
                ),
                "macro_f1": f1_score(
                    y_val, predictions, average="macro"
                ),
                "attack_precision": precision_score(
                    y_val, predictions, pos_label=1
                ),
                "attack_recall": recall_score(
                    y_val, predictions, pos_label=1
                ),
                "training_time_seconds": training_time,
                "prediction_time_seconds": prediction_time,
                "prediction_time_ms_per_record": (
                    prediction_time / len(X_val) * 1000
                ),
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

print("\nKNN experiment completed.")
print("Results saved to:", RESULTS_FILE)
print(pd.DataFrame(results).to_string(index=False))
