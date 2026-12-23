# -*- coding: utf-8 -*-
"""08 组图汇总：按论文逻辑将分析结果重排为多面板组图，统一低饱和蓝灰色板。

数据全部取自 outputs/tables 与 data/processed，不重新拟合模型、不改动结果数值。
输出: outputs/figures/fig1_dataset.png ... fig5_stability_threshold.png
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import seaborn as sns
from sklearn.metrics import roc_curve
from scipy.stats import spearmanr

# ---------------------------------------------------------------- 样式与色板
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 9

# 蓝绿克制低饱和科研色板（#6986B6 蓝 / #B0E1EC 浅青 / #86C8DA 中青 /
# #EFB9C3 淡粉 / #FFD293 浅橙黄）
from matplotlib.colors import LinearSegmentedColormap
C_POS = "#6986B6"
C_NEG = "#B0E1EC"
C_LAV = "#86C8DA"
C_SOFT = "#A9D9E5"
C_PIN = "#EFB9C3"
C_ORG = "#FFD293"
C_LINE = ["#6986B6", "#B0E1EC", "#86C8DA", "#EFB9C3", "#FFD293", "#8FA8C9"]
C_BAR4 = ["#6986B6", "#B0E1EC", "#86C8DA", "#EFB9C3"]
CMAP_CORR = LinearSegmentedColormap.from_list(
    "corr", ["#EFB9C3", "#FFFFFF", "#6986B6"])
GRID = "#EAEAEA"
PANEL = ["A", "B", "C", "D", "E", "F"]

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC = os.path.join(BASE, "data", "processed")
TAB = os.path.join(BASE, "outputs", "tables")
FIG = os.path.join(BASE, "outputs", "figures")
os.makedirs(FIG, exist_ok=True)


def save_pair(fig, stem):
    """同时输出 300 dpi PNG（兜底）与 SVG 矢量（Word 高保真嵌入）。"""
    fig.savefig(os.path.join(FIG, stem + ".png"), dpi=300, bbox_inches="tight",
                facecolor="white")
    fig.savefig(os.path.join(FIG, stem + ".svg"), bbox_inches="tight",
                facecolor="white")

META = ["name", "smiles", "p_np", "split"]
DESC_CN = {
    "NumHDonors": "氢键供体数", "TPSA": "拓扑极性表面积",
    "NHOHCount": "NH/OH 基团数", "NumO": "氧原子数",
    "NOCount": "N/O 原子数", "NumHeteroatoms": "杂原子数",
    "NumHAcceptors": "氢键受体数", "MinPartialCharge": "最小部分电荷",
    "MaxPartialCharge": "最大部分电荷", "MolLogP": "脂水分配系数（logP）",
    "MolWt": "分子量", "NumChiralCenters": "手性中心数",
    "BalabanJ": "Balaban 连通性指数", "BertzCT": "Bertz 复杂性指数",
}


def style_ax(ax, panel=None, grid_axis="y"):
    """统一去边框、浅灰网格、面板字母。"""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    if grid_axis:
        ax.grid(axis=grid_axis, color=GRID, linestyle="--", linewidth=0.7, zorder=0)
    ax.tick_params(labelsize=8)
    if panel:
        ax.text(0.0, 1.02, panel, transform=ax.transAxes,
                fontweight="bold", fontsize=12, va="bottom", ha="left")


def cn(col):
    return DESC_CN.get(col, col)


# ---------------------------------------------------------------- 读取数据
desc = pd.read_csv(os.path.join(PROC, "bbbp_descriptors.csv"))
descriptors = [c for c in desc.columns if c not in META]
train = desc[desc.split == "train"]

grp = pd.read_csv(os.path.join(TAB, "descriptor_group_comparison.csv"))
met = pd.read_csv(os.path.join(TAB, "model_valid_metrics.csv"))
prob = pd.read_csv(os.path.join(TAB, "test_probabilities.csv"))
stab = pd.read_csv(os.path.join(TAB, "feature_stability.csv"))

va = met[met.stage == "valid"].sort_values("roc_auc", ascending=False).reset_index(drop=True)
te = met[met.stage == "test"].sort_values("roc_auc", ascending=False).reset_index(drop=True)


# ================================================================ 图1 数据划分与标签构成
def fig1_dataset():
    ct = desc.groupby(["split", "p_np"]).size().unstack(fill_value=0)
    ct = ct.reindex(["train", "valid", "test"])
    labels = ["训练集", "验证集", "测试集"]
    x = np.arange(len(labels))
    w = 0.36

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2))

    # A 样本数分组柱状
    ax = axes[0]
    ax.bar(x - w / 2, ct[0].values, w, label="不可穿透", color=C_NEG, zorder=3)
    ax.bar(x + w / 2, ct[1].values, w, label="可穿透", color=C_POS, zorder=3)
    for xi, (n0, n1) in enumerate(zip(ct[0].values, ct[1].values)):
        ax.text(xi - w / 2, n0 + 12, str(n0), ha="center", fontsize=8)
        ax.text(xi + w / 2, n1 + 12, str(n1), ha="center", fontsize=8)
    ax.set_xticks(x); ax.set_xticklabels(labels)
    ax.set_ylabel("化合物数量")
    ax.set_ylim(0, ct.values.max() * 1.18)
    ax.legend(fontsize=8, frameon=False, ncol=2, loc="upper right")
    style_ax(ax, "A")

    # B 标签占比堆叠横条
    ax = axes[1]
    share = ct.div(ct.sum(axis=1), axis=0) * 100
    left = np.zeros(len(labels))
    for col, color, lab in [(0, C_NEG, "不可穿透"), (1, C_POS, "可穿透")]:
        vals = share[col].values
        ax.barh(x, vals, left=left, color=color, label=lab, zorder=3)
        for xi, v, l in zip(x, vals, left):
            ax.text(l + v / 2, xi, f"{v:.1f}%", ha="center", va="center",
                    fontsize=8, color="white")
        left += vals
    ax.set_yticks(x); ax.set_yticklabels(labels)
    ax.set_xlim(0, 100); ax.set_xlabel("标签占比（%）")
    ax.invert_yaxis()
    ax.legend(fontsize=8, frameon=False, ncol=2, loc="lower center",
              bbox_to_anchor=(0.5, 1.02))
    style_ax(ax, "B", grid_axis="x")

    fig.tight_layout()
    save_pair(fig, "fig1_dataset")
    plt.close(fig)


# ================================================================ 图2 关键描述符组间差异
def fig2_boxplot():
    top6 = grp.head(6)["descriptor"].tolist()
    fig, axes = plt.subplots(2, 3, figsize=(12, 7.2))
    for ax, col, lab in zip(axes.ravel(), top6, PANEL[:6]):
        sns.boxplot(data=train, x="p_np", y=col, hue="p_np", ax=ax,
                    palette=[C_NEG, C_POS], width=0.5, fliersize=2.5,
                    linewidth=0.9, legend=False)
        unit = "（Å²）" if col == "TPSA" else ""
        ax.set_title(f"{lab}  {cn(col)}{unit}", fontsize=10)
        ax.set_xlabel("标签（0=不可穿透，1=可穿透）")
        ax.set_ylabel("")
        ax.set_xticks([0, 1]); ax.set_xticklabels(["0", "1"])
        style_ax(ax, grid_axis="y")
    fig.tight_layout()
    save_pair(fig, "fig2_boxplot")
    plt.close(fig)


# ================================================================ 图3 相关结构与组间效应
def fig3_corr_effect():
    corr = train[descriptors].corr(method="pearson")
    # B：|Cliff's δ| 前 10，按方向上色
    eff = grp.reindex(grp["cliffs_delta"].abs().sort_values(ascending=False).index).head(10)
    eff = eff.iloc[::-1].reset_index(drop=True)

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 6.2),
                             gridspec_kw={"width_ratios": [1.35, 1]})

    ax = axes[0]
    sns.heatmap(corr, ax=ax, cmap=CMAP_CORR, center=0, vmin=-1, vmax=1,
                square=True, linewidths=0.2, linecolor="white",
                cbar_kws={"shrink": 0.78, "label": "Pearson 相关系数"})
    ax.set_xticklabels(ax.get_xticklabels(), rotation=90, fontsize=7)
    ax.set_yticklabels(ax.get_yticklabels(), fontsize=7)
    style_ax(ax, "A", grid_axis="")

    ax = axes[1]
    y = np.arange(len(eff))
    colors = [C_POS if d >= 0 else C_SOFT for d in eff["cliffs_delta"]]
    ax.barh(y, eff["cliffs_delta"].abs(), color=colors, zorder=3)
    ax.set_yticks(y); ax.set_yticklabels([cn(d) for d in eff["descriptor"]], fontsize=8)
    ax.set_xlabel("|Cliff's δ|（组间效应量）")
    ax.set_xlim(0, max(0.6, eff["cliffs_delta"].abs().max() * 1.15))
    for yi, d in zip(y, eff["cliffs_delta"]):
        ax.text(abs(d) + 0.01, yi, f"{d:+.2f}", va="center", fontsize=7.5)
    legend = [Patch(facecolor=C_POS, label="穿透组更高"),
              Patch(facecolor=C_SOFT, label="不穿透组更高")]
    ax.legend(handles=legend, fontsize=8, frameon=False, loc="lower right")
    style_ax(ax, "B", grid_axis="x")

    fig.tight_layout()
    save_pair(fig, "fig3_corr_effect")
    plt.close(fig)


# ================================================================ 图4 模型判别性能
def fig4_performance():
    metrics_show = ["roc_auc", "pr_auc", "balanced_accuracy", "f1"]
    metrics_cn = {"roc_auc": "ROC-AUC", "pr_auc": "AP",
                  "balanced_accuracy": "平衡准确率", "f1": "F1"}
    top6 = va.head(6)
    te_lookup = {(r["model"], r["feature_space"]): r for _, r in te.iterrows()}
    top8 = te.head(8).copy()
    top8["label"] = top8["model"] + "-" + top8["feature_space"]

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.6),
                             gridspec_kw={"width_ratios": [1.15, 1]})

    # A ROC 曲线（测试集概率，图例标测试集 AUC）
    ax = axes[0]
    for i, (_, r) in enumerate(top6.iterrows()):
        key = (r["model"], r["feature_space"])
        sub = prob[(prob.model == r["model"]) &
                   (prob.feature_space == r["feature_space"])]
        fpr, tpr, _ = roc_curve(sub["p_np"], sub["prob"])
        auc_te = te_lookup[key]["roc_auc"]
        space = "描述符" if r["feature_space"] == "desc" else "指纹"
        ax.plot(fpr, tpr, color=C_LINE[i % len(C_LINE)], linewidth=1.6,
                label=f"{r['model']}（{space}）AUC={auc_te:.3f}")
    ax.plot([0, 1], [0, 1], color="#BBBBBB", linestyle="--", linewidth=1)
    ax.set_xlabel("假阳性率"); ax.set_ylabel("真阳性率")
    ax.set_xlim(-0.02, 1.02); ax.set_ylim(-0.02, 1.02)
    ax.legend(fontsize=7.5, frameon=False, loc="lower right")
    style_ax(ax, "A", grid_axis="")

    # B 指标分组柱状
    ax = axes[1]
    x = np.arange(len(top8))
    w = 0.2
    for j, m in enumerate(metrics_show):
        ax.bar(x + (j - 1.5) * w, top8[m].values, w,
               color=C_BAR4[j], label=metrics_cn[m], zorder=3)
    ax.set_xticks(x); ax.set_xticklabels(top8["label"], rotation=32,
                                         ha="right", fontsize=7)
    ax.set_ylabel("得分"); ax.set_ylim(0, 1.14)
    ax.legend(fontsize=8, frameon=False, ncol=2, loc="upper right")
    style_ax(ax, "B")

    fig.tight_layout()
    save_pair(fig, "fig4_performance")
    plt.close(fig)


# ================================================================ 图5 稳定性、一致性与阈值
def fig5_stability_threshold():
    top12 = stab.sort_values("rf_mean_rank").head(12).reset_index(drop=True)

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.4),
                             gridspec_kw={"width_ratios": [1.25, 1, 1.1]})

    # A 特征进前十频率
    ax = axes[0]
    y = np.arange(len(top12))
    ax.barh(y - 0.2, top12["rf_top10_freq"], height=0.4,
            color=C_POS, label="随机森林", zorder=3)
    ax.barh(y + 0.2, top12["lr_top10_freq"], height=0.4,
            color=C_LAV, label="逻辑回归", zorder=3)
    ax.set_yticks(y); ax.set_yticklabels([cn(d) for d in top12["descriptor"]], fontsize=8)
    ax.invert_yaxis()
    ax.set_xlim(0, 1.12); ax.set_xlabel("进入前十的重抽样频率")
    for yi, v in zip(y - 0.2, top12["rf_top10_freq"]):
        ax.text(v + 0.01, yi, f"{v:.2f}", va="center", fontsize=7)
    for yi, v in zip(y + 0.2, top12["lr_top10_freq"]):
        ax.text(v + 0.01, yi, f"{v:.2f}", va="center", fontsize=7)
    ax.legend(fontsize=8, frameon=False, ncol=2, loc="lower right")
    style_ax(ax, "A", grid_axis="x")

    # B 排名对照散点：未标注点浅灰，重点标注点深蓝突出，标签加引线对点
    ax = axes[1]
    rho = spearmanr(stab["lr_mean_rank"], stab["rf_mean_rank"]).statistic
    labeled = stab[stab.rf_mean_rank <= 8]
    unlabeled = stab[stab.rf_mean_rank > 8]
    ax.scatter(unlabeled["lr_mean_rank"], unlabeled["rf_mean_rank"],
               s=40, color="#C9D6E4", zorder=2, edgecolor="white", linewidth=0.4)
    ax.scatter(labeled["lr_mean_rank"], labeled["rf_mean_rank"],
               s=55, color=C_POS, zorder=3, edgecolor="white", linewidth=0.6)
    # 标签手动避让，避免中部与右下点标签互相遮挡
    OFFSET = {
        "TPSA": (6, -12, "left"),
        "MinPartialCharge": (-8, -8, "right"),
        "NumHDonors": (-8, -10, "right"),
        "NumHeteroatoms": (-10, 10, "right"),
        "NOCount": (10, -12, "left"),
        "MolLogP": (12, -14, "left"),
        "NHOHCount": (-8, 6, "right"),
        "NumHAcceptors": (8, -4, "left"),
        "MaxPartialCharge": (-8, 8, "right"),
    }
    for _, r in labeled.iterrows():
        dx, dy, ha = OFFSET.get(
            r["descriptor"], (-8, 5, "right") if r["lr_mean_rank"] >= 15 else (8, 5, "left"))
        ax.annotate(cn(r["descriptor"]), (r["lr_mean_rank"], r["rf_mean_rank"]),
                    xytext=(dx, dy), textcoords="offset points", fontsize=7.5, ha=ha,
                    arrowprops=dict(arrowstyle="-", color="#8899AA", lw=0.6),
                    bbox=dict(boxstyle="round,pad=0.12", fc="white",
                              ec="none", alpha=0.85))
    ax.set_xlim(0, 29)
    ax.set_xlabel("逻辑回归平均排名（按 |系数|）")
    ax.set_ylabel("随机森林平均排名（按重要性）")
    ax.set_title(f"Spearman ρ={rho:.2f}", fontsize=9)
    style_ax(ax, "B", grid_axis="")

    # C 阈值-敏感度/特异度
    ax = axes[2]
    curve_models = [("RandomForest", "fp", "随机森林-指纹"),
                    ("SVM-RBF", "fp", "SVM-指纹")]
    for i, (m, sp, short) in enumerate(curve_models):
        sub = prob[(prob.model == m) & (prob.feature_space == sp)]
        fpr, tpr, thr = roc_curve(sub["p_np"], sub["prob"])
        spec = 1 - fpr
        ax.plot(thr, tpr, color=C_LINE[i], linewidth=1.6,
                label=f"{short} 敏感度")
        ax.plot(thr, spec, color=C_LINE[i], linewidth=1.4, linestyle="--",
                label=f"{short} 特异度")
    ax.set_xlabel("决策阈值"); ax.set_ylabel("得分")
    ax.set_xlim(0, 1); ax.set_ylim(0, 1.05)
    ax.legend(fontsize=7.5, frameon=False, loc="center left",
              bbox_to_anchor=(1.01, 0.5))
    style_ax(ax, "C", grid_axis="")

    fig.tight_layout()
    save_pair(fig, "fig5_stability_threshold")
    plt.close(fig)


if __name__ == "__main__":
    fig1_dataset()
    fig2_boxplot()
    fig3_corr_effect()
    fig4_performance()
    fig5_stability_threshold()
    print("composite figures saved:",
          [f for f in os.listdir(FIG) if f.startswith("fig")])
