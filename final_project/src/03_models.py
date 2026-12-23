"""03 建模与对照：基线/线性/集成模型，验证集选模型，锁定测试集评价。

输入: data/processed/bbbp_descriptors.csv, bbbp_fingerprints.csv
输出: outputs/tables/cv_summary.csv
      outputs/tables/model_valid_metrics.csv
      outputs/tables/test_predictions.csv
      outputs/tables/test_probabilities.csv
      组图由 08_composite_figures.py 统一生成
"""
import os
import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.naive_bayes import GaussianNB, BernoulliNB
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.metrics import (roc_auc_score, average_precision_score, f1_score,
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
os.makedirs(TAB, exist_ok=True)
os.makedirs(FIG, exist_ok=True)

META = ["name", "smiles", "p_np", "split"]
RANDOM = 42


def eval_metrics(y, prob, thr=0.5):
    pred = (prob >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred).ravel()
    return {
        "roc_auc": roc_auc_score(y, prob),
        "pr_auc": average_precision_score(y, prob),
        "accuracy": (tp + tn) / len(y),
        "sensitivity": tp / (tp + fn),
        "specificity": tn / (tn + fp),
        "f1": f1_score(y, pred),
        "balanced_accuracy": balanced_accuracy_score(y, pred),
    }


def make_models():
    return {
        "NaiveBayes": {
            "desc": Pipeline([("sc", StandardScaler()), ("m", GaussianNB())]),
            "fp": Pipeline([("m", BernoulliNB())]),
        },
        "LDA": {
            "desc": Pipeline([("sc", StandardScaler()),
                              ("m", LinearDiscriminantAnalysis(solver="svd"))]),
            "fp": Pipeline([("sc", StandardScaler()),
                            ("m", LinearDiscriminantAnalysis(solver="svd"))]),
        },
        "LogReg-L2": {
            "desc": Pipeline([("sc", StandardScaler()),
                              ("m", LogisticRegression(C=1.0, penalty="l2",
                                                       max_iter=2000, random_state=RANDOM))]),
            "fp": Pipeline([("sc", StandardScaler()),
                            ("m", LogisticRegression(C=1.0, penalty="l2",
                                                     max_iter=2000, random_state=RANDOM))]),
        },
        "LogReg-L1": {
            "desc": Pipeline([("sc", StandardScaler()),
                              ("m", LogisticRegression(C=1.0, penalty="l1", solver="liblinear",
                                                       max_iter=2000, random_state=RANDOM))]),
            "fp": Pipeline([("sc", StandardScaler()),
                            ("m", LogisticRegression(C=1.0, penalty="l1", solver="liblinear",
                                                     max_iter=2000, random_state=RANDOM))]),
        },
        "SVM-RBF": {
            "desc": Pipeline([("sc", StandardScaler()),
                              ("m", SVC(C=1.0, kernel="rbf", probability=True,
                                        random_state=RANDOM))]),
            "fp": Pipeline([("sc", StandardScaler()),
                            ("m", SVC(C=1.0, kernel="rbf", probability=True,
                                      random_state=RANDOM))]),
        },
        "RandomForest": {
            "desc": Pipeline([("m", RandomForestClassifier(n_estimators=500,
                                                           random_state=RANDOM, n_jobs=-1))]),
            "fp": Pipeline([("m", RandomForestClassifier(n_estimators=500,
                                                          random_state=RANDOM, n_jobs=-1))]),
        },
        "GradientBoosting": {
            "desc": Pipeline([("m", GradientBoostingClassifier(n_estimators=300,
                                                               random_state=RANDOM))]),
            "fp": Pipeline([("m", GradientBoostingClassifier(n_estimators=300,
                                                             random_state=RANDOM))]),
        },
    }


def load_features():
    desc = pd.read_csv(os.path.join(PROC, "bbbp_descriptors.csv"))
    fp = pd.read_csv(os.path.join(PROC, "bbbp_fingerprints.csv"))
    desc_cols = [c for c in desc.columns if c not in META]
    fp_cols = [c for c in fp.columns if c not in ["name", "p_np", "split"]]
    return desc, fp, desc_cols, fp_cols


def split_xy(df, cols, split):
    sub = df[df.split == split]
    return sub[cols].values, sub["p_np"].values, sub["name"].values


def main():
    desc, fp, desc_cols, fp_cols = load_features()
    Xd_tr, y_tr, _ = split_xy(desc, desc_cols, "train")
    Xd_va, y_va, _ = split_xy(desc, desc_cols, "valid")
    Xd_te, y_te, names_te = split_xy(desc, desc_cols, "test")
    Xf_tr, _, _ = split_xy(fp, fp_cols, "train")
    Xf_va, y_va_f, _ = split_xy(fp, fp_cols, "valid")
    Xf_te, y_te_f, _ = split_xy(fp, fp_cols, "test")

    models = make_models()
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM)
    cv_rows, valid_rows = [], []
    test_probs = {}

    for mname, spaces in models.items():
        for space, Xtr, Xva, Xte, yva, yte in [
            ("desc", Xd_tr, Xd_va, Xd_te, y_va, y_te),
            ("fp", Xf_tr, Xf_va, Xf_te, y_va_f, y_te_f),
        ]:
            model = spaces[space]
            # 5 折交叉验证（训练集内）
            cv_prob = cross_val_predict(model, Xtr, y_tr, cv=skf, method="predict_proba")[:, 1]
            cv_auc = roc_auc_score(y_tr, cv_prob)
            cv_fpr = []
            for tr_idx, va_idx in skf.split(Xtr, y_tr):
                m = spaces[space]
                m.fit(Xtr[tr_idx], y_tr[tr_idx])
                p = m.predict_proba(Xtr[va_idx])[:, 1]
                cv_fpr.append(roc_auc_score(y_tr[va_idx], p))
            cv_rows.append({"model": mname, "feature_space": space,
                            "cv_roc_auc": cv_auc,
                            "cv_auc_mean": np.mean(cv_fpr), "cv_auc_sd": np.std(cv_fpr, ddof=1)})

            model.fit(Xtr, y_tr)
            p_va = model.predict_proba(Xva)[:, 1]
            m_va = eval_metrics(yva, p_va)
            m_va.update({"model": mname, "feature_space": space, "stage": "valid"})
            valid_rows.append(m_va)

            p_te = model.predict_proba(Xte)[:, 1]
            m_te = eval_metrics(yte, p_te)
            m_te.update({"model": mname, "feature_space": space, "stage": "test"})
            valid_rows.append(m_te)
            test_probs[(mname, space)] = p_te

    cv_df = pd.DataFrame(cv_rows)
    cv_df.to_csv(os.path.join(TAB, "cv_summary.csv"), index=False, encoding="utf-8-sig")
    met_df = pd.DataFrame(valid_rows)
    met_df.to_csv(os.path.join(TAB, "model_valid_metrics.csv"), index=False, encoding="utf-8-sig")

    va = met_df[met_df.stage == "valid"].sort_values("roc_auc", ascending=False)
    print("=== 验证集 ROC-AUC 排序 ===")
    print(va[["model", "feature_space", "roc_auc", "pr_auc", "balanced_accuracy",
              "sensitivity", "specificity"]].to_string(index=False))
    te = met_df[met_df.stage == "test"].sort_values("roc_auc", ascending=False)
    print("\n=== 测试集 ROC-AUC 排序 ===")
    print(te[["model", "feature_space", "roc_auc", "pr_auc", "balanced_accuracy",
              "sensitivity", "specificity"]].to_string(index=False))

    # 最佳模型（按验证集 AUC）在测试集的预测留存
    best = va.iloc[0]
    best_key = (best["model"], best["feature_space"])
    pred_df = pd.DataFrame({
        "name": names_te, "p_np": y_te,
        "prob": test_probs[best_key],
        "pred": (test_probs[best_key] >= 0.5).astype(int),
    })
    pred_df.to_csv(os.path.join(TAB, "test_predictions.csv"), index=False, encoding="utf-8-sig")

    prob_rows = []
    for (mname, space), p in test_probs.items():
        for nm, yv, pv in zip(names_te, y_te, p):
            prob_rows.append({"name": nm, "p_np": yv, "model": mname,
                              "feature_space": space, "prob": pv})
    pd.DataFrame(prob_rows).to_csv(
        os.path.join(TAB, "test_probabilities.csv"), index=False, encoding="utf-8-sig")
    print("\n最佳模型(按验证集):", best_key)

    # 图 4（ROC 与指标对比）由 08_composite_figures.py 统一生成，此处不再单独保存旧图。
    _ = va, te, test_probs


if __name__ == "__main__":
    main()
