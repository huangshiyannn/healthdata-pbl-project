"""Figure 7: proposed patient-grouped validation, with archived WDBC evidence."""
import csv
import hashlib
import json
import sys
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyArrowPatch

HERE = Path(__file__).resolve().parent
NAME = Path(__file__).stem
OUT = HERE.parent / "Drafts/07"
FOLDS = HERE / "Fig04_B01_v01_E2/E2-nested-folds.csv"
CAL = HERE / "Fig05_B01_v01_E3/E3-calibration.csv"
WORKSHEET = HERE.parents[1] / "student-worksheet.md"
INK, BLUE, GRAY, TEAL = "#26343F", "#356E98", "#687682", "#328376"


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def evidence():
    assert all(term in WORKSHEET.read_text(encoding="utf-8-sig") for term in
               ("120 位患者", "5,000 个测量特征"))
    folds = read(FOLDS)
    configurations = {(r["model"], float(r["C"])) for r in folds}
    selected, = [r for r in read(CAL) if float(r["C"]) == .01 and float(r["lower"]) == .4]
    predicted, observed, auc = (float(selected[k]) for k in
                                 ("mean_probability", "observed_fraction", "auc"))
    n = int(selected["n"])
    assert int(selected["positives"]) / n == observed
    return (f"{len(folds)} 轮选出 {len(configurations)} 种配置（图 4C）",
            f"AUC {auc:.3f} · 预测 {predicted:.1%} · 观察 {observed:.1%}（n = {n}，图 6C）")


def canvas(fig, bounds):
    ax = fig.add_axes(bounds, xlim=(0, 100), ylim=(0, 100))
    ax.axis("off")
    return ax


def text(ax, x, y, label, size=7.6, color=INK, align="center", weight="normal"):
    ax.text(x, y, label, fontsize=size, color=color, ha=align, va="center", weight=weight)


def arrow(ax, start, end, color=BLUE):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=8,
                                lw=.85, color=color, shrinkA=0, shrinkB=0))


def patient_groups(ax):
    text(ax, 48, 91, "120 位患者 · 5,000 个特征", 8.4)
    for x, n, color in [(20, 3, BLUE), (40, 2, BLUE), (60, 3, BLUE), (82, 2, GRAY)]:
        ys = [73-7*i for i in range(n)]
        ax.plot([x, x], [ys[0], ys[-1]], color=color, lw=.7, zorder=1)
        ax.scatter([x]*n, ys, color=color, edgecolor="white", linewidth=.55, s=22, zorder=2)
    for left, right, center, color in [(13, 67, 40, BLUE), (75, 89, 82, GRAY)]:
        ax.plot([left,left,right,right], [52,48,48,52], lw=.75, color=color)
        arrow(ax, (center,48), (center,38), color)
    text(ax, 40, 29, "训练患者", color=BLUE)
    text(ax, 82, 29, "留出患者", color=GRAY)
    text(ax, 49, 12, "按患者分组 · 兼顾阳性分布", 7.1)


def nested(ax, note):
    ax.axhspan(41, 91, facecolor="#F1F6F8", linewidth=0)
    text(ax, 3, 83, "外层训练患者", 7.1, BLUE, "left", "bold")
    text(ax, 3, 66, "内层训练折", 7.5, align="left")
    text(ax, 3, 53, "填补／标准化／筛选", 6.6, align="left")
    text(ax, 36, 66, "内层验证", 7.5)
    text(ax, 36, 53, "选配置／定阈值", 6.6)
    text(ax, 64, 66, "重拟合", 7.5)
    text(ax, 64, 53, "全部外层训练患者", 6.6)
    text(ax, 90, 66, "外层评分", 7.5)
    arrow(ax, (20,66), (27,66))
    arrow(ax, (46,66), (55,66))
    arrow(ax, (73,66), (82,66))
    text(ax, 3, 29, "外层留出患者", 7.0, GRAY, "left")
    ax.plot([19,90],[29,29], color=GRAY, lw=.8)
    arrow(ax, (90,29), (90,57), GRAY)
    text(ax, 3, 8, note, 7.0, BLUE, "left")


def deployment(ax, note):
    steps = [
        (14, "全部开发数据", "选配置 · 定阈值 · 重拟合", BLUE),
        (37, "锁定流程", "变量 · 预处理 · 模型 · 阈值", BLUE),
        (61, "独立目标队列", "不同中心或后续时期", TEAL),
        (86, "报告表现", "AUC · 敏感度／特异度\n校准及分箱人数 · 95% 区间", TEAL),
    ]
    for x, label, detail, color in steps:
        ax.scatter(x,64,s=33,facecolor=color,edgecolor="white",linewidth=.65,zorder=3)
        text(ax, x, 87, label, 8, INK, weight="bold")
        text(ax, x, 40, detail, 7.0)
    for a,b,color in [(14,37,BLUE),(37,61,GRAY),(61,86,TEAL)]:
        arrow(ax,(a+1,64),(b-1,64),color)
    text(ax, 86, 8, note, 7.0, TEAL, "right")


def main():
    e2, e3 = evidence()
    fonts = {f.name for f in font_manager.fontManager.ttflist}
    font = next(f for f in ("Microsoft YaHei", "Noto Sans CJK SC", "SimHei") if f in fonts)
    mpl.rcParams.update({"font.family":["DejaVu Sans",font], "pdf.fonttype":42,
                         "svg.fonttype":"none", "savefig.facecolor":"white"})
    fig = plt.figure(figsize=(178/25.4,105/25.4), facecolor="white")
    patient_groups(canvas(fig,[.048,.451,.301,.453]))
    nested(canvas(fig,[.392,.451,.575,.453]),e2)
    deployment(canvas(fig,[.055,.065,.900,.297]),e3)
    for x,y,label in ((.025,.955,"A"),(.373,.955,"B"),(.025,.390,"C")):
        fig.text(x,y,label,va="top",size=11,weight="bold",color="black")
    OUT.mkdir(parents=True,exist_ok=True)
    for folder, ext in ((OUT,"pdf"),(OUT,"png"),(HERE,"svg")):
        fig.savefig(folder / f"{NAME}.{ext}",dpi=450)
    plt.close(fig)
    settings = dict(command=f"python Figure/Source/{NAME}.py", python=sys.version.split()[0],
                    matplotlib=mpl.__version__, font=font, evidence=[e2,e3],
                    sha256={p.relative_to(HERE.parents[1]).as_posix():
                            hashlib.sha256(p.read_bytes()).hexdigest() for p in (WORKSHEET,FOLDS,CAL)})
    (HERE/f"{NAME}_settings.json").write_text(json.dumps(settings,ensure_ascii=False,indent=2)+"\n",
                                             encoding="utf-8")
    print(e2, e3, sep="\n")


if __name__ == "__main__":
    main()
