"""05 阈值选择：验证集 Youden J 选阈值，锁定后评价测试集；与 0.5 阈值对照。

输入: data/processed/bbbp_descriptors.csv, bbbp_fingerprints.csv
输出: outputs/tables/threshold_metrics.csv
      组图由 08_composite_figures.py 统一生成
"""
import os
import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (roc_curve, roc_auc_score, f1_score,
                             balanced_accuracy_score, confusion_matrix)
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
META = ["name", "smiles", "p_np", "split"]


def metrics_at(y, prob, thr):
    pred = (prob >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred).ravel()
    return {
        "roc_auc": roc_auc_score(y, prob),
        "sensitivity": tp / (tp + fn),
        "specificity": tn / (tn + fp),
        "f1": f1_score(y, pred),
        "balanced_accuracy": balanced_accuracy_score(y, pred),
        "threshold": thr,
    }


def youden_threshold(y, prob):
    fpr, tpr, thr = roc_curve(y, prob)
    return thr[np.argmax(tpr - fpr)]


def main():
    desc = pd.read_csv(os.path.join(PROC, "bbbp_descriptors.csv"))
    fp = pd.read_csv(os.path.join(PROC, "bbbp_fingerprints.csv"))
    desc_cols = [c for c in desc.columns if c not in META]
    fp_cols = [c for c in fp.columns if c not in ["name", "p_np", "split"]]

    def xy(df, cols, split):
        s = df[df.split == split]
        return s[cols].values, s["p_np"].values

    Xd_tr, y_tr = xy(desc, desc_cols, "train")
    Xd_va, y_va = xy(desc, desc_cols, "valid")
    Xd_te, y_te = xy(desc, desc_cols, "test")
    Xf_tr, _ = xy(fp, fp_cols, "train")
    Xf_va, y_va_f = xy(fp, fp_cols, "valid")
    Xf_te, y_te_f = xy(fp, fp_cols, "test")

    candidates = {
        "RandomForest-fp": (Pipeline([("m", RandomForestClassifier(n_estimators=500,
                                                                    random_state=RANDOM, n_jobs=-1))]),
                            Xf_tr, Xf_va, Xf_te, y_va_f, y_te_f),
        "RandomForest-desc": (Pipeline([("m", RandomForestClassifier(n_estimators=500,
                                                                     random_state=RANDOM, n_jobs=-1))]),
                              Xd_tr, Xd_va, Xd_te, y_va, y_te),
        "SVM-RBF-fp": (Pipeline([("sc", StandardScaler()),
                                 ("m", SVC(C=1.0, kernel="rbf", probability=True,
                                           random_state=RANDOM))]),
                       Xf_tr, Xf_va, Xf_te, y_va_f, y_te_f),
        "LogReg-L2-desc": (Pipeline([("sc", StandardScaler()),
                                    ("m", LogisticRegression(C=1.0, penalty="l2", max_iter=2000,
                                                             random_state=RANDOM))]),
                           Xd_tr, Xd_va, Xd_te, y_va, y_te),
    }

    rows = []
    thr_curves = {}
    for mname, (model, Xtr, Xva, Xte, yva, yte) in candidates.items():
        model.fit(Xtr, y_tr)
        p_va = model.predict_proba(Xva)[:, 1]
        p_te = model.predict_proba(Xte)[:, 1]
        t_star = youden_threshold(yva, p_va)
        m05 = metrics_at(yte, p_te, 0.5)
        mt = metrics_at(yte, p_te, t_star)
        rows.append({"model": mname, "rule": "threshold=0.5", **m05})
        rows.append({"model": mname, "rule": f"Youden t*={t_star:.3f}", **mt})
        thr_curves[mname] = (yte, p_te)

    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(TAB, "threshold_metrics.csv"), index=False, encoding="utf-8-sig")
    print(out[["model", "rule", "roc_auc", "sensitivity", "specificity", "f1",
               "balanced_accuracy"]].round(3).to_string(index=False))

    # 图 5 中的阈值敏感性面板由 08_composite_figures.py 统一生成，此处不再单独保存旧图。
    _ = thr_curves


if __name__ == "__main__":
    main()
