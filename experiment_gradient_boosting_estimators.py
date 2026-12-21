import time
import pandas as pd
import traceback

from pathlib import Path
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
    precision_score,
    recall_score,
)

from experiment_timer import ExperimentTimer
from experiment_notifier import notify_experiment

EXPERIMENT_NAME = "Gradient Boosting Estimator Count"

TRAIN_PATH = Path(
    "dataset/CICIoT2023/experiments/number10_binary/train_model.csv.gz"
)
VALIDATION_PATH = Path(
    "dataset/CICIoT2023/experiments/number10_binary/validation.csv.gz"
)
RESULTS_FILE = Path("results/gradient_boosting_estimators_comparison.csv")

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

ESTIMATOR_VALUES = [50, 100, 150, 200]


def run_experiment():
    print("Loading datasets...", flush=True)

    train_df = pd.read_csv(TRAIN_PATH)
    validation_df = pd.read_csv(VALIDATION_PATH)

    X_train = train_df.drop(columns=["Label", "Number"] + REMOVED_FEATURES)
    y_train = train_df["Label"].map({"BENIGN": 0, "ATTACK": 1})

    X_validation = validation_df.drop(
        columns=["Label", "Number"] + REMOVED_FEATURES
    )
    y_validation = validation_df["Label"].map(
        {"BENIGN": 0, "ATTACK": 1}
    )

    print("Training records:", len(X_train))
    print("Validation records:", len(X_validation))
    print("Input features:", X_train.shape[1])
    print("Estimator values:", ESTIMATOR_VALUES)

    results = []

    for n_estimators in ESTIMATOR_VALUES:
        print(
            f"\nTraining Gradient Boosting: n_estimators={n_estimators}",
            flush=True,
        )

        model = GradientBoostingClassifier(
            n_estimators=n_estimators,
            learning_rate=0.1,
            max_depth=5,
            min_samples_split=2,
            min_samples_leaf=1,
            random_state=42,
        )

        start = time.perf_counter()
        model.fit(X_train, y_train)
        training_time = time.perf_counter() - start

        start = time.perf_counter()
        y_pred = model.predict(X_validation)
        prediction_time = time.perf_counter() - start

        total_nodes = sum(
            estimator.tree_.node_count
            for estimator_group in model.estimators_
            for estimator in estimator_group
        )

        total_leaves = sum(
            estimator.tree_.n_leaves
            for estimator_group in model.estimators_
            for estimator in estimator_group
        )

        row = {
            "n_estimators": n_estimators,
            "accuracy": accuracy_score(y_validation, y_pred),
            "balanced_accuracy": balanced_accuracy_score(
                y_validation, y_pred
            ),
            "macro_f1": f1_score(
                y_validation, y_pred, average="macro"
            ),
            "attack_precision": precision_score(
                y_validation, y_pred, pos_label=1
            ),
            "attack_recall": recall_score(
                y_validation, y_pred, pos_label=1
            ),
            "training_time_seconds": training_time,
            "prediction_time_seconds": prediction_time,
            "total_nodes": total_nodes,
            "total_leaves": total_leaves,
        }

        results.append(row)

        print(
            f"Accuracy: {row['accuracy']:.6f} | "
            f"Macro-F1: {row['macro_f1']:.6f} | "
            f"Attack recall: {row['attack_recall']:.6f}"
        )
        print(
            f"Training: {training_time:.2f}s | "
            f"Prediction: {prediction_time:.2f}s | "
            f"Nodes: {total_nodes:,} | Leaves: {total_leaves:,}"
        )

        # Save after each completed run, so completed results survive interruption.
        pd.DataFrame(results).to_csv(RESULTS_FILE, index=False)

        del model

    print("\nExperiment completed.")
    print("Results saved to:", RESULTS_FILE)
    print(pd.DataFrame(results).to_string(index=False))


def main():
    timer = ExperimentTimer(EXPERIMENT_NAME)
    timer.start()

    try:
        run_experiment()
    except Exception:
        error_details = traceback.format_exc()
        print("\nEXPERIMENT FAILED:\n", error_details, flush=True)
        timer.stop()
        notify_experiment(
            EXPERIMENT_NAME,
            success=False,
            details="Experiment failed. Check the WSL terminal for the error.",
        )
        raise
    else:
        timer.stop()
        elapsed = timer.elapsed()
        hours = int(elapsed // 3600)
        minutes = int((elapsed % 3600) // 60)
        seconds = int(elapsed % 60)

        notify_experiment(
            EXPERIMENT_NAME,
            success=True,
            details=(
                f"All runs finished. Results saved to CSV. "
                f"Total runtime: {hours:02}:{minutes:02}:{seconds:02}"
            ),
        )


if __name__ == "__main__":
    main()
