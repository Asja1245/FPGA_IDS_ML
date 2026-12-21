from collections import Counter
from pathlib import Path

import joblib
import lightgbm as lgb
import pandas as pd

FEATURES_PATH = Path(
    "dataset/CICIoT2023/experiments/number10_binary/train_model.csv.gz"
)

DT_PATH = Path("models/decision_tree_size_frontier/max_leaves_1024.joblib")
LGB_PATH = Path("models/lightgbm_compact/trees_100_leaves_31.txt")

OUTPUT_PATH = Path("results/compact_model_feature_usage.csv")

REMOVED_FEATURES = [
    "Tot size", "Tot sum", "LLC", "ARP",
    "ack_count", "syn_count", "fin_count", "rst_count"
]

print("Loading feature names...", flush=True)

df = pd.read_csv(FEATURES_PATH, nrows=1)
feature_names = df.drop(
    columns=["Label", "Number"] + REMOVED_FEATURES
).columns.tolist()

print("Number of features:", len(feature_names))

results = []

# Decision Tree: count split usage
print("\nAnalyzing compact Decision Tree...", flush=True)

dt_model = joblib.load(DT_PATH)
dt_counts = Counter()

for feature_index in dt_model.tree_.feature:
    if feature_index >= 0:
        dt_counts[feature_names[feature_index]] += 1

for feature in feature_names:
    results.append({
        "model": "DecisionTree_1024leaves",
        "feature": feature,
        "split_count": dt_counts[feature],
    })

print("DT total split nodes:", sum(dt_counts.values()))
print("DT unique features used:", sum(c > 0 for c in dt_counts.values()))

# LightGBM: count split usage
print("\nAnalyzing compact LightGBM...", flush=True)

lgb_model = lgb.Booster(model_file=str(LGB_PATH))
lgb_counts = Counter(lgb_model.feature_name())

importance = lgb_model.feature_importance(
    importance_type="split"
)

lgb_counts = Counter({
    feature_names[i]: int(importance[i])
    for i in range(len(feature_names))
})

for feature in feature_names:
    results.append({
        "model": "LightGBM_100trees_31leaves",
        "feature": feature,
        "split_count": lgb_counts[feature],
    })

print("LGB total split nodes:", sum(lgb_counts.values()))
print("LGB unique features used:", sum(c > 0 for c in lgb_counts.values()))

OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

result_df = pd.DataFrame(results)
result_df.to_csv(OUTPUT_PATH, index=False)

print("\n===== FEATURE USAGE RANKING =====")

for model_name in result_df["model"].unique():
    print(f"\n{model_name}")
    subset = result_df[result_df["model"] == model_name]
    subset = subset.sort_values("split_count", ascending=False)

    print(subset.to_string(index=False))

print("\nResults saved to:", OUTPUT_PATH)
