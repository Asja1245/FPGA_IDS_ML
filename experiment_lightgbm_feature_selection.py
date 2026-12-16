import csv
import json
import time
from pathlib import Path

import lightgbm as lgb
import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
    precision_score,
    recall_score,
)

TRAIN_PATH = "dataset/CICIoT2023/experiments/number10_binary/train_model.csv.gz"
VALIDATION_PATH = "dataset/CICIoT2023/experiments/number10_binary/validation.csv.gz"
RANKING_MODEL_PATH = "models/lightgbm_feature_fraction/feature_fraction_0.7.txt"

OUTPUT_PATH = Path("results/lightgbm_feature_selection.csv")
MODEL_DIR = Path("models/lightgbm_feature_selection")

REMOVED_FEATURES = [
    "Tot size", "Tot sum", "LLC", "ARP",
    "ack_count", "syn_count", "fin_count", "rst_count"
]

FEATURE_COUNTS = [30, 25, 20, 15, 10]

PARAMETERS = {
    "objective": "binary",
    "metric": "binary_logloss",
    "n_estimators": 300,
    "learning_rate": 0.15,
    "num_leaves": 255,
    "max_depth": -1,
    "min_child_samples": 200,
    "min_split_gain": 0,
    "feature_fraction": 0.7,
    "bagging_fraction": 0.8,
    "bagging_freq": 1,
    "max_bin": 127,
    "n_jobs": 4,
    "random_state": 42,
    "verbosity": -1,
}


def count_nodes(booster):
    model_data = booster.dump_model()
    total = 0

    for tree in model_data["tree_info"]:
        stack = [tree["tree_structure"]]

        while stack:
            node = stack.pop()
            total += 1

            if "left_child" in node:
                stack.append(node["left_child"])
                stack.append(node["right_child"])

    return total


if OUTPUT_PATH.exists():
    raise FileExistsError(f"Output already exists: {OUTPUT_PATH}")

MODEL_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

print("Loading training and validation datasets...", flush=True)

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

if y_train.isna().any() or y_validation.isna().any():
    raise ValueError("Unexpected target labels.")

if list(X_train.columns) != list(X_validation.columns):
    raise ValueError("Training and validation features do not match.")

print("Training records:", len(X_train))
print("Validation records:", len(X_validation))
print("Available features:", X_train.shape[1])

print("\nLoading existing LightGBM model for feature ranking...")

ranking_model = lgb.Booster(model_file=RANKING_MODEL_PATH)

model_names = ranking_model.feature_name()
dataset_names = list(X_train.columns)

if len(model_names) != len(dataset_names):
    raise ValueError("Ranking model and dataset feature counts differ.")

# Map LightGBM's sanitized names back to the original dataset names.
name_mapping = dict(zip(model_names, dataset_names))

importance = pd.DataFrame({
    "Model_Feature": model_names,
    "Gain_Importance": ranking_model.feature_importance(
        importance_type="gain"
    ),
})

importance["Dataset_Feature"] = importance["Model_Feature"].map(
    name_mapping
)

if importance["Dataset_Feature"].isna().any():
    raise ValueError("Could not map all model features to dataset columns.")

ranked_features = (
    importance.sort_values(
        "Gain_Importance",
        ascending=False
    )["Dataset_Feature"]
    .tolist()
)

print("\nFeature ranking by gain importance:")
for rank, feature in enumerate(ranked_features, 1):
    print(f"{rank:2}. {feature}")

all_results = []

for count in FEATURE_COUNTS:
    selected_features = ranked_features[:count]

    model_path = MODEL_DIR / f"lightgbm_top_{count}_features.txt"
    metadata_path = MODEL_DIR / f"lightgbm_top_{count}_features.json"

    if model_path.exists() or metadata_path.exists():
        raise FileExistsError(
            f"Model output already exists for {count} features."
        )

    print(f"\n===== Training with {count} features =====", flush=True)

    model = lgb.LGBMClassifier(**PARAMETERS)

    start = time.perf_counter()
    model.fit(X_train[selected_features], y_train)
    training_time = time.perf_counter() - start

    start = time.perf_counter()
    y_pred = model.predict(X_validation[selected_features])
    prediction_time = time.perf_counter() - start

    metrics = {
        "accuracy": accuracy_score(y_validation, y_pred),
        "balanced_accuracy": balanced_accuracy_score(
            y_validation, y_pred
        ),
        "macro_f1": f1_score(
            y_validation, y_pred, average="macro"
        ),
        "attack_precision": precision_score(
            y_validation, y_pred, zero_division=0
        ),
        "attack_recall": recall_score(
            y_validation, y_pred, zero_division=0
        ),
    }

    booster = model.booster_
    booster.save_model(str(model_path))

    model_size_kb = model_path.stat().st_size / 1024
    total_nodes = count_nodes(booster)

    row = {
        "Feature_Count": count,
        **metrics,
        "Training_Time_s": training_time,
        "Prediction_Time_s": prediction_time,
        "Model_Size_KB": model_size_kb,
        "Total_Nodes": total_nodes,
        "Selected_Features": ";".join(selected_features),
    }

    all_results.append(row)

    metadata = {
        "feature_count": count,
        "selected_features": selected_features,
        "parameters": PARAMETERS,
        "metrics": metrics,
        "training_time_seconds": training_time,
        "prediction_time_seconds": prediction_time,
        "model_size_kb": model_size_kb,
        "total_nodes": total_nodes,
        "ranking_method": "LightGBM gain importance",
        "ranking_source": RANKING_MODEL_PATH,
    }

    with metadata_path.open("w") as f:
        json.dump(metadata, f, indent=4)

    print(f"Accuracy: {metrics['accuracy']:.6f}")
    print(f"Balanced accuracy: {metrics['balanced_accuracy']:.6f}")
    print(f"Macro-F1: {metrics['macro_f1']:.6f}")
    print(f"ATTACK precision: {metrics['attack_precision']:.6f}")
    print(f"ATTACK recall: {metrics['attack_recall']:.6f}")
    print(f"Training time: {training_time:.2f} seconds")
    print(f"Prediction time: {prediction_time:.3f} seconds")
    print(f"Model size: {model_size_kb:.2f} KB")
    print(f"Total nodes: {total_nodes}")

fields = list(all_results[0].keys())

with OUTPUT_PATH.open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(all_results)

print("\n===== FEATURE SELECTION SUMMARY =====")

for row in all_results:
    print(
        f"{row['Feature_Count']} features | "
        f"Accuracy: {row['accuracy']:.6f} | "
        f"Macro-F1: {row['macro_f1']:.6f} | "
        f"ATTACK recall: {row['attack_recall']:.6f} | "
        f"Nodes: {row['Total_Nodes']:,} | "
        f"Size: {row['Model_Size_KB']:.2f} KB"
    )

print("\nResults saved:", OUTPUT_PATH)
print("Models and metadata saved in:", MODEL_DIR)
