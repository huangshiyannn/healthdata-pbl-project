"""04 可靠性检查：测试集 bootstrap 区间、特征稳定性、误差分析。

输入: data/processed/bbbp_descriptors.csv, bbbp_fingerprints.csv
输出: outputs/tables/bootstrap_test_metrics.csv
      outputs/tables/feature_stability.csv
      outputs/tables/misclassified_test.csv
      组图由 08_composite_figures.py 统一生成
"""
import os
import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score, f1_score, balanced_accuracy_score, confusion_matrix
from scipy.stats import spearmanr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC = os.path.join(BASE, "data", "processed")
TAB = os.path.join(BASE, "outputs", "tables")
FIG = os.path.join(BASE, "outputs", "figures")
RANDOM = 42
N_BOOT = 2000
N_STAB = 100

META = ["name", "smiles", "p_np", "split"]


def point_metrics(y, prob, thr=0.5):
    pred = (prob >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred).ravel()
    return {
        "roc_auc": roc_auc_score(y, prob),
        "sensitivity": tp / (tp + fn),
        "specificity": tn / (tn + fp),
        "f1": f1_score(y, pred),
        "balanced_accuracy": balanced_accuracy_score(y, pred),
    }


def bootstrap_metrics(y, prob, n_boot=N_BOOT, seed=RANDOM):
    rng = np.random.default_rng(seed)
    n = len(y)
    store = {k: [] for k in ["roc_auc", "sensitivity", "specificity", "f1", "balanced_accuracy"]}
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        if len(np.unique(y[idx])) < 2:
            continue
        m = point_metrics(y[idx], prob[idx])
        for k in store:
            store[k].append(m[k])
    summary = {}
    for k, v in store.items():
        summary[k] = (np.percentile(v, 2.5), np.percentile(v, 97.5))
    return summary


def main():
    desc = pd.read_csv(os.path.join(PROC, "bbbp_descriptors.csv"))
    fp = pd.read_csv(os.path.join(PROC, "bbbp_fingerprints.csv"))
    desc_cols = [c for c in desc.columns if c not in META]
    fp_cols = [c for c in fp.columns if c not in ["name", "p_np", "split"]]

    def xy(df, cols, split):
        s = df[df.split == split]
        return s[cols].values, s["p_np"].values, s["name"].values

    Xd_tr, y_tr, _ = xy(desc, desc_cols, "train")
    Xd_va, y_va, _ = xy(desc, desc_cols, "valid")
    Xd_te, y_te, names_te = xy(desc, desc_cols, "test")
    Xf_tr, _, _ = xy(fp, fp_cols, "train")
    Xf_te, y_te_f, _ = xy(fp, fp_cols, "test")

    # 候选模型：RF-fp（验证集最佳）、RF-desc（集成可解释）、LR-desc（线性可解释）
    models = {
        "RandomForest-fp": Pipeline([("m", RandomForestClassifier(n_estimators=500,
                                                                 random_state=RANDOM, n_jobs=-1))]),
        "RandomForest-desc": Pipeline([("m", RandomForestClassifier(n_estimators=500,
                                                                    random_state=RANDOM, n_jobs=-1))]),
        "LogReg-L2-desc": Pipeline([("sc", StandardScaler()),
                                    ("m", LogisticRegression(C=1.0, penalty="l2", max_iter=2000,
                                                             random_state=RANDOM))]),
    }
    train_data = {"RandomForest-fp": (Xf_tr, y_tr),
                  "RandomForest-desc": (Xd_tr, y_tr),
                  "LogReg-L2-desc": (Xd_tr, y_tr)}
    test_data = {"RandomForest-fp": (Xf_te, y_te_f),
                 "RandomForest-desc": (Xd_te, y_te),
                 "LogReg-L2-desc": (Xd_te, y_te)}

    boot_rows = []
    test_probs = {}
    for mname, model in models.items():
        Xtr, ytr = train_data[mname]
        Xte, yte = test_data[mname]
        model.fit(Xtr, ytr)
        prob = model.predict_proba(Xte)[:, 1]
        test_probs[mname] = prob
        base = point_metrics(yte, prob)
        ci = bootstrap_metrics(yte, prob)
        row = {"model": mname}
        for k in base:
            row[k] = base[k]
            row[f"{k}_ci_low"] = ci[k][0]
            row[f"{k}_ci_high"] = ci[k][1]
        boot_rows.append(row)
    boot_df = pd.DataFrame(boot_rows)
    boot_df.to_csv(os.path.join(TAB, "bootstrap_test_metrics.csv"), index=False, encoding="utf-8-sig")
    print("=== 测试集 bootstrap 95% 区间 ===")
    print(boot_df[["model", "roc_auc", "roc_auc_ci_low", "roc_auc_ci_high",
                   "sensitivity", "specificity", "balanced_accuracy"]].to_string(index=False))

    # 特征稳定性：训练集 bootstrap，LR-desc 与 RF-desc
    rng = np.random.default_rng(RANDOM)
    n = len(y_tr)
    lr_ranks = np.zeros((N_STAB, len(desc_cols)))
    rf_ranks = np.zeros((N_STAB, len(desc_cols)))
    lr_nonzero = np.zeros(len(desc_cols))

    for b in range(N_STAB):
        idx = rng.integers(0, n, n)
        lr = Pipeline([("sc", StandardScaler()),
                       ("m", LogisticRegression(C=1.0, penalty="l2", max_iter=2000,
                                                 random_state=RANDOM))])
        rf = RandomForestClassifier(n_estimators=300, random_state=RANDOM, n_jobs=-1)
        lr.fit(Xd_tr[idx], y_tr[idx])
        rf.fit(Xd_tr[idx], y_tr[idx])
        coef = np.abs(lr.named_steps["m"].coef_[0])
        imp = rf.feature_importances_
        lr_ranks[b] = len(desc_cols) - pd.Series(coef).rank().values
        rf_ranks[b] = len(desc_cols) - pd.Series(imp).rank().values
        lr_nonzero += (coef > 1e-6).astype(int)

    lr_mean_rank = lr_ranks.mean(axis=0)
    rf_mean_rank = rf_ranks.mean(axis=0)
    lr_top10_freq = (lr_ranks < 10).mean(axis=0)
    rf_top10_freq = (rf_ranks < 10).mean(axis=0)
    stab = pd.DataFrame({
        "descriptor": desc_cols,
        "lr_mean_rank": lr_mean_rank,
        "rf_mean_rank": rf_mean_rank,
        "lr_top10_freq": lr_top10_freq,
        "rf_top10_freq": rf_top10_freq,
        "lr_nonzero_freq": lr_nonzero / N_STAB,
    })
    rho, p_rho = spearmanr(lr_mean_rank, rf_mean_rank)
    stab = stab.sort_values("rf_mean_rank").reset_index(drop=True)
    stab.to_csv(os.path.join(TAB, "feature_stability.csv"), index=False, encoding="utf-8-sig")
    print(f"\nLR 与 RF 特征排名 Spearman 相关: rho={rho:.3f}, p={p_rho:.2e}")
    print("=== 稳定性 Top10（按 RF 平均排名）===")
    print(stab.head(10).to_string(index=False))

    # 误差分析：RF-fp 测试集误判
    best_prob = test_probs["RandomForest-fp"]
    pred = (best_prob >= 0.5).astype(int)
    mis = pd.DataFrame({
        "name": names_te, "p_np": y_te, "prob": best_prob, "pred": pred,
    })
    mis = mis[mis.p_np != mis.pred].sort_values("prob")
    desc_te = desc[desc.split == "test"].set_index("name").loc[mis["name"]].reset_index()
    mis = mis.merge(desc_te[["name", "MolWt", "MolLogP", "TPSA", "NumHDonors",
                             "NumHAcceptors", "NumRotatableBonds"]], on="name", how="left")
    mis.to_csv(os.path.join(TAB, "misclassified_test.csv"), index=False, encoding="utf-8-sig")
    print(f"\n测试集误判: {len(mis)} 例（FN={((mis.p_np==1)&(mis.pred==0)).sum()}, "
          f"FP={((mis.p_np==0)&(mis.pred==1)).sum()}）")

    # 图 5（稳定性、排名对照）由 08_composite_figures.py 统一生成，此处不再单独保存旧图。
    _ = stab, lr_mean_rank, rf_mean_rank, rho


if __name__ == "__main__":
    main()
