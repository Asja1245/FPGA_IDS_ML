import pandas as pd
import numpy as np
from pathlib import Path
from collections import defaultdict

DATASET = Path("dataset/CICIoT2023/processed")
CHUNK_SIZE = 200_000

# Group statistics by Number and Label
stats = defaultdict(lambda: {
    "total": 0,
    "within_1_percent": 0,
    "within_10_percent": 0,
    "above_1_01": 0,
    "max_product": 0.0,
    "max_rate": 0.0,
    "max_iat": 0.0
})

for file in sorted(DATASET.glob("Merged*.csv")):
    print("Processing:", file.name)

    for chunk in pd.read_csv(
        file,
        usecols=["Rate", "IAT", "Number", "Label"],
        chunksize=CHUNK_SIZE
    ):
        rate = chunk["Rate"].to_numpy()
        iat = chunk["IAT"].to_numpy()

        valid = (
            np.isfinite(rate)
            & np.isfinite(iat)
            & (iat > 0)
        )

        if not valid.any():
            continue

        data = chunk.loc[valid, ["Rate", "IAT", "Number", "Label"]].copy()
        data["Product"] = data["Rate"] * data["IAT"]

        data["Within_1"] = (data["Product"] - 1).abs() <= 0.01
        data["Within_10"] = (data["Product"] - 1).abs() <= 0.10
        data["Above_1_01"] = data["Product"] > 1.01

        for (number, label), group in data.groupby(["Number", "Label"]):
            key = (number, label)
            s = stats[key]

            s["total"] += len(group)
            s["within_1_percent"] += int(group["Within_1"].sum())
            s["within_10_percent"] += int(group["Within_10"].sum())
            s["above_1_01"] += int(group["Above_1_01"].sum())

            idx = group["Product"].idxmax()
            max_product = float(group.loc[idx, "Product"])

            if max_product > s["max_product"]:
                s["max_product"] = max_product
                s["max_rate"] = float(group.loc[idx, "Rate"])
                s["max_iat"] = float(group.loc[idx, "IAT"])

print("\n=== DEVIATIONS GROUPED BY NUMBER ===")

number_summary = defaultdict(lambda: {
    "total": 0,
    "within_1": 0,
    "within_10": 0,
    "above_1_01": 0,
    "max_product": 0.0
})

for (number, label), s in stats.items():
    n = number_summary[number]
    n["total"] += s["total"]
    n["within_1"] += s["within_1_percent"]
    n["within_10"] += s["within_10_percent"]
    n["above_1_01"] += s["above_1_01"]
    n["max_product"] = max(n["max_product"], s["max_product"])

for number in sorted(number_summary):
    s = number_summary[number]
    print(
        f"Number={number}: "
        f"records={s['total']}, "
        f"within_1%={s['within_1']}, "
        f"within_10%={s['within_10']}, "
        f"above_1.01={s['above_1_01']}, "
        f"max_product={s['max_product']:.6f}"
    )

print("\n=== LABELS WITH MOST PRODUCTS ABOVE 1.01 ===")

label_summary = defaultdict(lambda: {
    "total": 0,
    "above_1_01": 0,
    "max_product": 0.0
})

for (number, label), s in stats.items():
    x = label_summary[label]
    x["total"] += s["total"]
    x["above_1_01"] += s["above_1_01"]
    x["max_product"] = max(x["max_product"], s["max_product"])

for label, s in sorted(
    label_summary.items(),
    key=lambda item: item[1]["above_1_01"],
    reverse=True
)[:20]:
    print(
        f"{label}: "
        f"records={s['total']}, "
        f"above_1.01={s['above_1_01']}, "
        f"max_product={s['max_product']:.6f}"
    )

print("\n=== 15 LARGEST PRODUCTS BY NUMBER AND LABEL ===")

top = sorted(
    stats.items(),
    key=lambda item: item[1]["max_product"],
    reverse=True
)[:15]

for (number, label), s in top:
    print(
        f"Number={number}, Label={label}, "
        f"max_product={s['max_product']:.6f}, "
        f"Rate={s['max_rate']:.6f}, "
        f"IAT={s['max_iat']:.10f}"
    )
