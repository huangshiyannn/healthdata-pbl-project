"""Run course E2 and render Figure 4."""
import csv
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle
import numpy as np
import scipy
import sklearn

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAME = Path(__file__).stem
RESULTS = HERE / (NAME + "_E2")
DATA = ROOT / "data/wdbc.csv"
COURSE = ROOT / "scripts/run_experiments.py"
STYLES = {"L1": ("#356E98", "s"), "L2": ("#328376", "^"),
          "Elastic Net": ("#AD673F", "D")}
INK, BLUE, GRAY = "#26343F", "#527F98", "#687682"


def read(name):
    with (RESULTS / name).open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def run():
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("course_experiments", COURSE)
    course = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(course)
    course.WDBC = DATA
    RESULTS.mkdir(parents=True, exist_ok=True)
    course.e2(RESULTS, course.C_GRID)
    grid = read("E2-cv-grid.csv")
    folds = read("E2-nested-folds.csv")
    winner, = [r for r in grid if int(r["selected"])]
    assert len(grid) == 12 and len({(r["model"], float(r["C"])) for r in grid}) == 12
    assert [int(r["fold"]) for r in folds] == list(range(1, 6))
    assert sum(int(r["n_outer"]) for r in folds) == 455
    assert float(winner["mean_auc"]) == max(float(r["mean_auc"]) for r in grid)
    return course, grid, folds, winner


def workflow(ax):
    ax.set(xlim=(0, 100), ylim=(0, 27))
    ax.axis("off")

    def blocks(x, y, n, face, edge):
        for i in range(n):
            ax.add_patch(Rectangle((x + 3.2*i, y), 2.67, 3.4,
                                   facecolor=face, edgecolor=edge, lw=.65))

    def arrow(a, b, color=BLUE):
        ax.annotate("", xy=b, xytext=a, arrowprops=dict(
            arrowstyle="-|>", color=color, lw=.8, shrinkA=0, shrinkB=0,
            mutation_scale=8))

    blocks(2, 15, 4, "#C2D7E2", BLUE)
    blocks(14.8, 15, 1, "#DDE2E5", GRAY)
    blocks(25, 15, 4, "#E4EDF2", BLUE)
    ax.text(9.7, 22.2, "开发集 · 外层五折", ha="center")
    ax.text(30.9, 22.2, "内层四折", ha="center")
    ax.plot([2, 2, 14.27, 14.27], [19, 20, 20, 19], color=BLUE, lw=.65)
    ax.plot([14.27, 20, 20], [20, 20, 16.7], color=BLUE, lw=.75)
    arrow((20, 16.7), (24, 16.7))
    arrow((38.5, 16.7), (45.2, 16.7))
    ax.text(50, 16.7, "选配置", ha="center", va="center")
    arrow((55, 16.7), (63.0, 16.7))
    ax.text(69, 16.7, "重拟合", ha="center", va="center")
    arrow((74, 16.7), (85.5, 16.7))
    ax.text(92, 16.7, "外层评分", ha="center", va="center")
    ax.plot([8.1, 8.1, 69], [15, 9.5, 9.5], color=BLUE, lw=.75)
    arrow((69, 9.5), (69, 13.5))
    ax.text(39, 10.1, "该轮全部外层训练数据", ha="center", va="bottom",
            fontsize=6.6, bbox=dict(facecolor="white", edgecolor="none", pad=1))
    ax.plot([16.1, 16.1, 92], [15, 3.5, 3.5], color=GRAY, lw=.75)
    arrow((92, 3.5), (92, 13.5), GRAY)
    ax.text(54, 4.1, "该轮外层留出折", ha="center", va="bottom",
            fontsize=6.6, color=GRAY)


def render(grid, folds, winner):
    fonts = {f.name for f in font_manager.fontManager.ttflist}
    font = next(f for f in ("Microsoft YaHei", "Noto Sans CJK SC", "SimHei") if f in fonts)
    mpl.rcParams.update({
        "font.family": ["DejaVu Sans", font], "font.size": 7.3,
        "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK,
        "ytick.color": INK, "axes.linewidth": .55, "pdf.fonttype": 42,
        "svg.fonttype": "none",
    })
    fig = plt.figure(figsize=(178/25.4, 112/25.4), facecolor="white")
    workflow(fig.add_axes([.083, .675, .87, .248]))
    b = fig.add_axes([.106, .180, .415, .395])
    c = fig.add_axes([.640, .180, .185, .395])
    for ax in (b, c):
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(length=2.5, width=.55, pad=3)
        ax.set_axisbelow(True)
    for name, (color, marker) in STYLES.items():
        rows = sorted((r for r in grid if r["model"] == name), key=lambda r: float(r["C"]))
        b.errorbar([float(r["C"]) for r in rows], [float(r["mean_auc"]) for r in rows],
                   yerr=[float(r["sd_auc"]) for r in rows], color=color, marker=marker,
                   ms=3.6, lw=1.05, elinewidth=.7, capsize=2, label=name)
    b.scatter(float(winner["C"]), float(winner["mean_auc"]), s=49, facecolors="none",
              edgecolors=INK, linewidths=.85, zorder=5)
    b.set_xscale("log")
    b.set(xticks=[.01,.1,1,10], xticklabels=["0.01","0.1","1","10"],
          xlabel="逆正则化强度 C（对数刻度）", ylabel="普通五折平均 ROC AUC")
    b.set_xlim(.0075, 13.5)
    b.minorticks_off()
    b.yaxis.set_major_locator(mpl.ticker.MaxNLocator(5))
    b.grid(axis="y", color="#E5EBEE", lw=.55)
    b.legend(loc="lower center", bbox_to_anchor=(.50, 1.035), frameon=False,
             ncol=3, handlelength=1.5, columnspacing=.85, fontsize=6.4)
    auc = np.array([float(r["outer_auc"]) for r in folds])
    mean, sd = auc.mean(), auc.std(ddof=1)
    c.axvline(mean, color="#8C9AA2", lw=.8, ls="--")
    for i, row in enumerate(folds):
        color, marker = STYLES[row["model"]]
        c.scatter(auc[i], i, color=color, marker=marker, s=22, zorder=3)
        c.text(1.09, i, f'{row["model"]} · {float(row["C"]):g}',
               transform=c.get_yaxis_transform(), va="center", fontsize=6.7)
    lower = np.floor((auc.min()-.002)*100)/100
    c.set(xlim=(lower, 1.002), ylim=(4.55,-.55), yticks=range(5),
          yticklabels=[f"折 {i}" for i in range(1,6)], xlabel="外层 ROC AUC")
    c.xaxis.set_major_locator(mpl.ticker.MaxNLocator(4, prune="both"))
    c.xaxis.set_major_formatter(mpl.ticker.FormatStrFormatter("%.3f"))
    c.tick_params(axis="y", length=0)
    c.spines["left"].set_visible(False)
    c.grid(axis="y", color="#E5EBEE", lw=.55)
    c.text(1.09, -.76, "内层选中配置", transform=c.get_yaxis_transform(),
           va="bottom", fontsize=6.7)
    fig.text(.641, .054, f"外层均值 ± 折间标准差  {mean:.4f} ± {sd:.4f}", fontsize=6.7)
    for x, y, label in ((.024,.961,"A"),(.024,.627,"B"),(.553,.627,"C")):
        fig.text(x,y,label, weight="bold", fontsize=11, color="black", va="top")
    out = HERE.parent / "Drafts/04"
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / f"{NAME}.png", dpi=450)
    fig.savefig(out / f"{NAME}.pdf")
    fig.savefig(HERE / f"{NAME}.svg")
    plt.close(fig)
    print("Selected:", winner)
    print("Outer folds:", [(r["model"], r["C"], r["outer_auc"]) for r in folds])
    print(f"Outer {mean:.4f} ± {sd:.4f}")
    return font


if __name__ == "__main__":
    course, grid, folds, winner = run()
    font = render(grid, folds, winner)
    settings = dict(command=f"python Figure/Source/{NAME}.py", seed=course.SEED,
                    C_grid=course.C_GRID, python=sys.version.split()[0], numpy=np.__version__,
                    scipy=scipy.__version__, scikit_learn=sklearn.__version__,
                    matplotlib=mpl.__version__, font=font)
    settings["sha256"] = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in (DATA, COURSE, *sorted(RESULTS.glob("*.csv")))}
    (HERE / f"{NAME}_settings.json").write_text(json.dumps(settings, indent=2)+"\n", encoding="utf-8")
