"""02 探索性分析：描述符组间比较、多重校正、EDA 图表。

组间检验仅在训练集上进行，测试集保持锁定。
输入: data/processed/bbbp_descriptors.csv
输出: outputs/tables/descriptor_group_comparison.csv
      组图由 08_composite_figures.py 统一生成
"""
import os
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC = os.path.join(BASE, "data", "processed")
TAB = os.path.join(BASE, "outputs", "tables")
FIG = os.path.join(BASE, "outputs", "figures")
os.makedirs(TAB, exist_ok=True)
os.makedirs(FIG, exist_ok=True)

META = ["name", "smiles", "p_np", "split"]

DESC_CN = {
    "NumHDonors": "氢键供体数",
    "TPSA": "拓扑极性表面积（Å²）",
    "NHOHCount": "NH/OH 基团数",
    "NumO": "氧原子数",
    "NOCount": "N/O 原子数",
    "NumHeteroatoms": "杂原子数",
    "NumHAcceptors": "氢键受体数",
    "MinPartialCharge": "最小部分电荷",
    "MaxPartialCharge": "最大部分电荷",
    "MolLogP": "脂水分配系数（logP）",
    "MolWt": "分子量",
    "NumChiralCenters": "手性中心数",
    "BalabanJ": "Balaban 连通性指数",
    "BertzCT": "Bertz 复杂性指数",
}


def bh_fdr(pvals):
    p = np.asarray(pvals, dtype=float)
    n = len(p)
    order = np.argsort(p)
    q = np.empty(n)
    prev = 1.0
    for rank, idx in enumerate(order[::-1], start=1):
        i = n - rank + 1
        val = min(prev, p[idx] * n / i)
        q[idx] = val
        prev = val
    return np.clip(q, 0, 1)


def cliffs_delta(x, y):
    n1, n2 = len(x), len(y)
    u, _ = stats.mannwhitneyu(x, y, alternative="two-sided")
    return (u / (n1 * n2)) - (1 - u / (n1 * n2))


def main():
    df = pd.read_csv(os.path.join(PROC, "bbbp_descriptors.csv"))
    descriptors = [c for c in df.columns if c not in META]
    train = df[df.split == "train"]
    y = train["p_np"].values

    rows = []
    for col in descriptors:
        x1 = train.loc[train.p_np == 1, col].values
        x0 = train.loc[train.p_np == 0, col].values
        u, p = stats.mannwhitneyu(x1, x0, alternative="two-sided")
        rows.append({
            "descriptor": col,
            "n_pos": len(x1),
            "n_neg": len(x0),
            "mean_pos": np.mean(x1), "sd_pos": np.std(x1, ddof=1),
            "mean_neg": np.mean(x0), "sd_neg": np.std(x0, ddof=1),
            "median_pos": np.median(x1), "median_neg": np.median(x0),
            "U": u, "p_value": p,
            "cliffs_delta": cliffs_delta(x1, x0),
        })
    res = pd.DataFrame(rows)
    res["q_value_BH"] = bh_fdr(res["p_value"].values)
    res = res.sort_values("p_value").reset_index(drop=True)
    res.to_csv(os.path.join(TAB, "descriptor_group_comparison.csv"),
               index=False, encoding="utf-8-sig")

    print("=== 训练集组间比较（按 p 值排序）===")
    print(res[["descriptor", "mean_pos", "mean_neg", "p_value", "q_value_BH", "cliffs_delta"]]
          .head(12).to_string(index=False))
    sig = res[res.q_value_BH < 0.05]
    print(f"\nFDR<0.05 的描述符: {len(sig)} / {len(descriptors)}")

    # 图 1–3 由 08_composite_figures.py 统一生成，此处不再单独保存旧图。
    plt.close("all")


if __name__ == "__main__":
    main()
