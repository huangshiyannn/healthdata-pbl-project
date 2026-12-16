"""Build the three manuscript tables from the archived course results."""
import csv
import json
import math
import statistics
from pathlib import Path

COURSE = Path(__file__).resolve().parents[1]
FIG = COURSE / "outputs" / "figures" / "source"
OUT = COURSE / "outputs" / "tables"


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def settings(version):
    return json.loads((FIG / f"{version}_settings.json").read_text(encoding="utf-8"))


def table(title, headers, records, numeric=(), note=""):
    def line(values):
        return "| " + " | ".join(map(str, values)) + " |"
    alignment = ["---:" if i in numeric else "---" for i in range(len(headers))]
    return "\n".join([f"# {title}", "", line(headers), line(alignment),
                      *(line(row) for row in records), "", f"**表注。** {note}", ""])


def methods():
    e1, e2, e3 = map(settings, ["Fig02_B01_v01", "Fig04_B01_v01", "Fig05_B01_v01"])
    fields = ("python", "numpy", "scipy")
    assert all(e1[key] == e2[key] == e3[key] for key in fields)
    assert e1["scikit-learn"] == e2["scikit_learn"] == e3["scikit_learn"]
    assert e1["seed"] == e2["seed"] == e3["seed"]
    with (FIG / "Fig01_B02_v01_data.csv").open(encoding="utf-8-sig", newline="") as f:
        composition = {row[0]: tuple(map(int, row[1:])) for row in list(csv.reader(f))[1:5]}
    assert all(sum(composition[key][j] for key in ("train", "validation", "locked_test"))
               == composition["all"][j] for j in range(2))

    def cohort(pair):
        benign, malignant = pair
        return f"{benign + malignant}（{malignant}/{benign}）"

    train, val = composition["train"], composition["validation"]
    develop = tuple(map(sum, zip(train, val)))
    cohorts = [("全体", composition["all"]), ("开发集", develop),
               ("训练集", train), ("验证集", val), ("锁定测试集", composition["locked_test"])]
    grid = "、".join(f"{c:g}" for c in e2["C_grid"])
    p = FIG / "Fig02_B01_v01_E1" / "E1-path.csv"
    path = "、".join(f"{float(row['C']):g}" for row in rows(p) if row["model"] == "L1")
    return table("表 1｜数据与实验设置", ["项目", "设置"], [
        ("数据与结局", "课程提供的 WDBC 数据（data/wdbc.csv）。一行是一份样本，恶性为阳性。30 个连续特征进入模型。"),
        ("样本数（恶性/良性）", "，".join(f"{name} {cohort(counts)}" for name, counts in cohorts) + "。"),
        ("划分", f"按样本和良恶性标签分层，随机种子 {e1['seed']}。先留出锁定测试集，再将开发集分为训练集和验证集。"),
        ("模型与预处理", "逻辑回归。排除样本编号和旧划分列。标准化在相应训练集或训练折拟合。"),
        ("E1 · 固定配置", "近似无惩罚使用 L2、C = 10⁶。L1、L2、Elastic Net 均使用 C = 1，Elastic Net 的 L1 混合比例为 0.5。模型在训练集拟合，预设配置在锁定测试集比较。"),
        ("E1 · 正则化路径", f"L1、L2 的候选 C 为 {path}。在训练集拟合，在验证集计算 ROC AUC。"),
        ("E2 · 模型选择与内部评价", f"仅使用开发集。三种惩罚各比较 C = {grid}，以 ROC AUC 选参。普通五折和嵌套验证外层五折共用划分，内层分层四折。"),
        ("E3 · 锁定测试", f"固定 L2、C = {e3['C']}，在训练集拟合，于锁定测试集评价。分类阈值 {e3['threshold']:g}。对标签和预测概率进行 {e3['n_bootstrap']:,} 次有效成对重采样，报告 95% bootstrap 百分位区间。"),
        ("E3 · 校准", "L2 的 C = 10⁶、1、0.01。使用开发集五折留出预测，按预测概率分五个等宽箱，比较校准并计算 ROC AUC 与 Brier 分数。"),
        ("实际计算环境", f"Python {e3['python']}，NumPy {e3['numpy']}，SciPy {e3['scipy']}，scikit-learn {e3['scikit_learn']}。")
    ], note="开发集包括训练集与验证集。C 越小，正则化惩罚越强。对应图 1、图 3–6。")


def locked_test():
    p = FIG / "Fig02_B01_v01_E1" / "E1-comparison.csv"
    selected = [row for row in rows(p) if row["split"] == "locked_test"]
    assert [row["model"] for row in selected] == ["Nearly unregularized", "L1", "L2", "Elastic Net"]
    result = []
    for row in selected:
        tp, fn, tn, fp = (int(row[k]) for k in ("tp", "fn", "tn", "fp"))
        assert (tp + fn, tn + fp, int(row["n"])) == (42, 72, 114)
        sensitivity, specificity = (float(row[k]) for k in ("sensitivity", "specificity"))
        assert math.isclose(sensitivity, tp/(tp+fn)) and math.isclose(specificity, tn/(tn+fp))
        label = "近似无惩罚（L2）" if row["model"] == "Nearly unregularized" else row["model"]
        c = "10⁶" if float(row["C"]) == 1e6 else f"{float(row['C']):g}"
        result.append((label, c, "0.5" if label == "Elastic Net" else "—", row["nonzero"],
                       f"{float(row['mean_abs_coefficient']):.3f}", f"{float(row['auc']):.4f}",
                       f"{tp}/{tp+fn}（{sensitivity:.3f}）", f"{tn}/{tn+fp}（{specificity:.3f}）"))
    return table("表 2｜四种预设模型的锁定测试对照",
                 ["模型", "C", "L1 混合比例", "非零系数数目", "平均绝对系数", "ROC AUC", "敏感度 n/N（比例）", "特异度 n/N（比例）"],
                 result, range(1, 8),
                 "四个模型均在同一训练集（341 条）拟合，并在同一锁定测试集（114 条，恶性 42 条、良性 72 条）评价。非零系数指标准化系数绝对值大于 10⁻⁶。敏感度和特异度使用阈值 0.5，ROC AUC 使用预测概率。破折号表示无须单列 Elastic Net 混合比例。对应图 2，与图 5 的固定 L2 结果使用相同模型配置和划分。")


def nested():
    p = FIG / "Fig04_B01_v01_E2" / "E2-nested-folds.csv"
    folds = rows(p)
    assert [int(row["fold"]) for row in folds] == list(range(1, 6))
    assert all((int(row["n_train"]), int(row["n_outer"])) == (364, 91) for row in folds)
    scores = [float(row["outer_auc"]) for row in folds]
    result = [(row["fold"], row["model"], f"{float(row['C']):g}",
               f"{float(row['inner_best_auc']):.4f}", f"{float(row['outer_auc']):.4f}")
              for row in folds]
    result.append(("外层均值 ± 样本标准差", "—", "—", "—",
                   f"**{statistics.mean(scores):.4f} ± {statistics.stdev(scores):.4f}**"))
    return table("表 3｜嵌套交叉验证逐折结果",
                 ["外层折", "内层选中惩罚", "C", "内层四折平均 ROC AUC", "外层留出 ROC AUC"],
                 result, (2, 3, 4),
                 "仅使用开发集（455 条），每轮在 364 条外层训练样本内进行内层四折选参，随后在 91 条外层留出样本上评价。Elastic Net 的 L1 混合比例为 0.5。汇总采用五个未舍入的外层得分，标准差以 n − 1 为分母。对应图 4C。")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for i, content in enumerate((methods(), locked_test(), nested()), start=1):
        path = OUT / f"Table{i:02}_B01_v01.md"
        path.write_text(content, encoding="utf-8")
        print(path.name)
