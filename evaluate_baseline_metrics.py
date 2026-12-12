import gc
import joblib
import numpy as np
import pandas as pd

from pathlib import Path
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    auc,
    precision_recall_curve,
    average_precision_score,
    confusion_matrix
)

VALIDATION_PATH = (
    "dataset/CICIoT2023/experiments/"
    "number10_binary/validation.csv.gz"
)

OUTPUT_PATH = "results/baseline_detailed_metrics.csv"

MODELS = [
    ("Logistic Regression", "models/logistic_regression_number10.joblib"),
    ("Decision Tree", "models/decision_tree_number10.joblib"),
    ("Random Forest", "models/random_forest_number10.joblib"),
    ("Linear SVM", "models/linear_svm_number10.joblib"),
    ("Gaussian Naive Bayes", "models/naive_bayes_number10.joblib"),
    ("Gradient Boosting", "models/gradient_boosting_number10.joblib"),
    ("Extra Trees", "models/extra_trees_number10.joblib"),
    ("AdaBoost", "models/adaboost_number10.joblib"),
]

print("Loading validation dataset...", flush=True)

validation_df = pd.read_csv(VALIDATION_PATH)

X_validation = validation_df.drop(columns=["Label", "Number"])
y_validation = validation_df["Label"].map(
    {"BENIGN": 0, "ATTACK": 1}
).to_numpy()

print("Validation records:", len(X_validation))
print("Input features:", X_validation.shape[1])
print("Models to evaluate:", len(MODELS))

results = []

for name, model_path in MODELS:

    print(f"\nEvaluating {name}...", flush=True)

    model = joblib.load(model_path)

    y_pred = model.predict(X_validation)

    if hasattr(model, "predict_proba"):
        classes = model.classes_
        positive_index = np.where(classes == 1)[0][0]
        y_score = model.predict_proba(X_validation)[:, positive_index]

    elif hasattr(model, "decision_function"):
        y_score = model.decision_function(X_validation)

    else:
        raise ValueError(
            f"{name} does not provide probability or decision scores."
        )

    tn, fp, fn, tp = confusion_matrix(
        y_validation, y_pred, labels=[0, 1]
    ).ravel()

    accuracy = accuracy_score(y_validation, y_pred)
    balanced_accuracy = balanced_accuracy_score(
        y_validation, y_pred
    )

    precision = precision_score(
        y_validation, y_pred, pos_label=1
    )

    recall = recall_score(
        y_validation, y_pred, pos_label=1
    )

    f1 = f1_score(
        y_validation, y_pred, pos_label=1
    )

    macro_f1 = f1_score(
        y_validation, y_pred, average="macro"
    )

    fpr = fp / (fp + tn)
    fnr = fn / (fn + tp)

    roc_auc = roc_auc_score(y_validation, y_score)

    pr_precision, pr_recall, _ = precision_recall_curve(
        y_validation, y_score
    )

    pr_auc = auc(pr_recall[::-1], pr_precision[::-1])

    average_precision = average_precision_score(
        y_validation, y_score
    )

    row = {
        "Model": name,
        "Accuracy": accuracy,
        "Balanced_Accuracy": balanced_accuracy,
        "Precision_ATTACK": precision,
        "Recall_ATTACK": recall,
        "F1_ATTACK": f1,
        "Macro_F1": macro_f1,
        "FPR": fpr,
        "FNR": fnr,
        "ROC_AUC": roc_auc,
        "PR_AUC": pr_auc,
        "Average_Precision": average_precision,
        "TN": tn,
        "FP": fp,
        "FN": fn,
        "TP": tp
    }

    results.append(row)

    pd.DataFrame(results).to_csv(OUTPUT_PATH, index=False)

    print("Accuracy:", round(accuracy, 6))
    print("Balanced Accuracy:", round(balanced_accuracy, 6))
    print("FPR:", round(fpr, 6))
    print("FNR:", round(fnr, 6))
    print("ROC-AUC:", round(roc_auc, 6))
    print("PR-AUC:", round(pr_auc, 6))
    print("Confusion Matrix:")
    print([[tn, fp], [fn, tp]])

    del model, y_pred, y_score
    gc.collect()

print("\nAll models evaluated.")
print("Detailed results saved to:", OUTPUT_PATH)

print("\nFinal comparison:")
print(
    pd.DataFrame(results)[
        ["Model", "Accuracy", "Balanced_Accuracy",
         "Macro_F1", "FPR", "FNR", "ROC_AUC", "PR_AUC"]
    ].to_string(index=False)
)
