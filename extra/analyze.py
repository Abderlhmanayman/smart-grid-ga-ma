import pandas as pd

r = pd.read_csv("../results/results.csv")
r = r[r.algorithm.isin(["GA", "MA"])].copy()
r["generations"] = r["generations"].astype(int)
keys = ["scenario", "algorithm", "generations"]

# 1) الزمن: median بدل mean (مش بيتأثر بالقيم الشاذة)
time_tbl = r.groupby(keys)["time_sec"].agg(
    time_median="median", time_mean="mean", time_max="max").round(4)

# 2) الـ peak: mean / std / min من الـ runs الفردية
peak_tbl = r.groupby(keys)["peak_grid"].agg(
    peak_mean="mean", peak_std="std", peak_min="min").round(3)

# 3) عدد الـ evaluations
eval_tbl = r.groupby(keys)["evaluations"].mean().round(0).rename("evaluations_mean")

out = pd.concat([time_tbl, peak_tbl, eval_tbl], axis=1).reset_index()
out.to_csv("../results/extra_metrics.csv", index=False)
pd.set_option("display.width", 200, "display.max_rows", 100)
print(out.to_string(index=False))

# أي run زمنه شاذ (أكبر من 3 أضعاف الـ median بتاع مجموعته)
med = r.groupby(keys)["time_sec"].transform("median")
bad = r[r.time_sec > 3 * med]
print("\nRuns بزمن شاذ:", len(bad))
print(bad[keys + ["seed", "time_sec"]].to_string(index=False))