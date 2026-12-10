"""Draw Figure 3 directly from the archived E1 regularization path."""
import csv
import hashlib
import json
import sys
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np

HERE = Path(__file__).resolve().parent
STEM = Path(__file__).stem
E1 = HERE / "Fig02_B01_v01_E1"
MODELS = ("L1", "L2")
GRID = [0.001, 0.003, 0.01, 0.03, 0.1, 0.3, 1, 3, 10, 100]
COLORS = ("#356E98", "#328376")
MARKERS = ("s", "^")
INK = "#26343F"


def load():
    with (E1 / "E1-path.csv").open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    with (E1 / "E1-comparison.csv").open(encoding="utf-8-sig", newline="") as file:
        checks = {r["model"]: r for r in csv.DictReader(file) if r["split"] == "locked_test"}
    series = {}
    for model in MODELS:
        selected = sorted((r for r in rows if r["model"] == model), key=lambda r: float(r["C"]))
        assert [float(row["C"]) for row in selected] == GRID
        point = selected[GRID.index(1)]
        for field in ("nonzero", "mean_abs_coefficient"):
            assert float(point[field]) == float(checks[model][field]), (model, field)
        series[model] = selected
    assert len(rows) == 20
    return series


def plot_path(ax, series, field, xlim, ylim, ticks, ylabel, decades=True):
    ax.set_xscale("log")
    ax.set(xlim=xlim, ylim=ylim, yticks=ticks, ylabel=ylabel)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#E5EBEE", lw=.50)
    ax.axvline(1, color="#A1AFB7", lw=.65, linestyle=(0, (3, 3)), zorder=1)
    if decades:
        ax.set_xticks([.001, .01, .1, 1, 10, 100],
                      [r"$10^{-3}$", r"$10^{-2}$", r"$10^{-1}$", "1", "10", "100"])
    ax.minorticks_off()
    lines = []
    for model, color, marker in zip(MODELS, COLORS, MARKERS):
        y = [float(row[field]) for row in series[model]]
        line, = ax.plot(GRID, y, color=color, marker=marker, markersize=3.8, lw=1.15,
                        markerfacecolor=color if model == "L1" else "white",
                        markeredgewidth=.9, linestyle="-" if model == "L1" else "--",
                        label=model)
        lines.append(line)
    return lines


def render(series):
    fonts = {font.name for font in font_manager.fontManager.ttflist}
    chinese = next(name for name in ("Microsoft YaHei", "Noto Sans CJK SC", "SimHei") if name in fonts)
    mpl.rcParams.update({
        "font.family": ["DejaVu Sans", chinese], "font.size": 7.3,
        "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
        "axes.linewidth": .55, "xtick.major.size": 2.5, "ytick.major.size": 2.5,
        "pdf.fonttype": 42, "svg.fonttype": "none", "savefig.facecolor": "white",
    })
    fig = plt.figure(figsize=(178/25.4, 112/25.4), facecolor="white")
    a = fig.add_axes([.101, .627, .367, .240])
    b = fig.add_axes([.594, .627, .367, .240])
    c = fig.add_axes([.101, .147, .860, .337])
    xlim = (.00074, 140)
    lines = plot_path(a, series, "nonzero", xlim, (-1.6, 32), [0,10,20,30], "非零系数数目")
    plot_path(b, series, "mean_abs_coefficient", xlim, (-.10, 3.48), [0,1,2,3], "平均绝对系数")
    plot_path(c, series, "validation_auc", xlim, (.465, 1.025), [.50,.60,.70,.80,.90,1], "验证集 ROC AUC")
    c.axhline(.5, color="#A1AFB7", lw=.65, linestyle=(0, (3, 3)), zorder=1)
    c.yaxis.set_major_formatter(mpl.ticker.FormatStrFormatter("%.2f"))
    c.set_xlabel("逆正则化强度 C（对数刻度）", labelpad=5)
    inset = c.inset_axes([.47, .18, .48, .57], facecolor="white")
    plot_path(inset, series, "validation_auc", (.008, 125), (.970, 1.001),
              [.97,.98,.99,1], "", decades=False)
    inset.set_xticks([.01,.1,1,10,100], ["0.01","0.1","1","10","100"])
    inset.tick_params(labelsize=5.8, length=2, pad=2)
    inset.set_title("高 AUC 区间", fontsize=6.4, loc="left", pad=3)
    fig.legend(lines, MODELS, loc="upper center", bbox_to_anchor=(.53,.975),
               ncol=2, frameon=False, handlelength=2.8, columnspacing=2.2)
    for x, y, letter in ((.025,.926,"A"),(.517,.926,"B"),(.025,.548,"C")):
        fig.text(x, y, letter, fontsize=11, weight="bold", va="top", color="black")
    out = HERE.parent / "Drafts/03"
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / f"{STEM}.png", dpi=450)
    fig.savefig(out / f"{STEM}.pdf")
    fig.savefig(HERE / f"{STEM}.svg")
    plt.close(fig)
    return chinese


def main():
    series = load()
    chinese = render(series)
    files = [E1 / "E1-path.csv", E1 / "E1-comparison.csv",
             HERE / "Fig02_B01_v01_settings.json"]
    settings = {
        "command": f"python Figure/Source/{STEM}.py",
        "E1_batch": "Fig02_B01_v01",
        "input_sha256": {p.relative_to(HERE).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                         for p in files},
        "python": sys.version.split()[0], "numpy": np.__version__,
        "matplotlib": mpl.__version__, "chinese_font": chinese,
    }
    (HERE / f"{STEM}_settings.json").write_text(json.dumps(settings, indent=2)+"\n", encoding="utf-8")
    print("Verified 20 path rows and C=1 agreement with Figure 2.")


if __name__ == "__main__":
    main()
