"""Reproduce E1 and render Figure 2 from the supplied course CSV."""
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
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import MaxNLocator
import numpy as np
import scipy
import sklearn

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STEM = Path(__file__).stem
DATA = ROOT / "data/wdbc.csv"
COURSE = ROOT / "scripts/run_experiments.py"
TABLES = HERE / (STEM + "_E1")
EXPORT = ROOT / "Figure/Drafts/02"
MODELS = ["Nearly unregularized", "L1", "L2", "Elastic Net"]
LABELS = ["近似无惩罚", "L1", "L2", "Elastic Net"]
COLORS = ["#66727D", "#356E98", "#328376", "#AD673F"]
MARKERS = ["o", "s", "^", "D"]
INK = "#26343F"
PALE = "#D9E1E5"


def run_e1():
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("course_experiments", COURSE)
    course = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(course)
    course.WDBC = DATA
    TABLES.mkdir(parents=True, exist_ok=True)
    course.e1(TABLES)
    return course


def read_table(name):
    with (TABLES / name).open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def extract():
    rows = read_table("E1-coefficients.csv")
    comparison = read_table("E1-comparison.csv")
    features = [row["feature"] for row in rows if row["model"] == MODELS[0]]
    lookup = {(row["feature"], row["model"]): row for row in rows}
    assert len(rows) == len(lookup) == 120 and len(features) == 30
    values = np.array([[float(lookup[f, m]["coefficient"]) for m in MODELS] for f in features])
    nonzero = np.array([[int(lookup[f, m]["nonzero"]) for m in MODELS] for f in features], dtype=bool)
    tests = {row["model"]: row for row in comparison if row["split"] == "locked_test"}
    assert np.isfinite(values).all()
    assert np.array_equal(nonzero, np.abs(values) > 1e-6)
    assert nonzero.sum(axis=0).tolist() == [int(tests[m]["nonzero"]) for m in MODELS]
    print("Nonzero:", nonzero.sum(axis=0).tolist())
    return values, nonzero, features


def color_limit(values):
    top = float(np.abs(values).max())
    tick = 10 ** np.floor(np.log10(top)) / 2
    return np.ceil(top / tick) * tick


def matrix_panel(fig, values, nonzero):
    cmap = LinearSegmentedColormap.from_list("signed", ["#28608A", "#F8FAFA", "#A83C35"])
    names = ["半径", "纹理", "周长", "面积", "平滑度", "紧致度",
             "凹陷度", "凹点", "对称性", "分形维数"] * 3
    for start, stop, x, width in ((0, 1, .143, .075), (1, 4, .237, .235)):
        ax = fig.add_axes([x, .205, width, .705])
        part = values[:, start:stop]
        limit = color_limit(part)
        mesh = ax.pcolormesh(part, vmin=-limit, vmax=limit, cmap=cmap,
                             edgecolors="white", linewidth=.22)
        ax.set(ylim=(30, 0), xticks=np.arange(stop-start)+.5,
               xticklabels=LABELS[start:stop], yticks=np.arange(30)+.5)
        ax.xaxis.tick_top()
        ax.tick_params(length=0, pad=3)
        ax.spines[:].set_visible(False)
        for edge in (10, 20):
            ax.axhline(edge, color="white", lw=1.5)
        yy, xx = np.where(~nonzero[:, start:stop])
        ax.scatter(xx+.5, yy+.5, s=8, facecolor="none", edgecolor="#58646E", lw=.65)
        if start == 0:
            ax.set_yticklabels(names, fontsize=6.2)
            for y in (.5, 2.5):
                ax.plot([-.088, -.026], [y, y], transform=ax.get_yaxis_transform(),
                        color="#805F4E", lw=1.25, clip_on=False)
            for y, group in zip((0, 10, 20), ("均值", "标准误", "最差值")):
                ax.plot([-.99, -.99], [y+.35, y+9.65], transform=ax.get_yaxis_transform(),
                        color="#AAB6BA", lw=.6, clip_on=False)
                ax.text(-1.32, y+5, group, rotation=90, ha="center", va="center",
                        transform=ax.get_yaxis_transform(), fontsize=6.6)
        else:
            ax.set_yticklabels([])
        cax = fig.add_axes([x + .006, .135, width - .012, .019])
        cb = fig.colorbar(mesh, cax=cax, orientation="horizontal", ticks=[-limit, 0, limit])
        cb.ax.tick_params(labelsize=6.4, length=2, pad=2)
        cb.outline.set_linewidth(.45)
    fig.text(.307, .058, "标准化系数", ha="center")
    fig.text(.308, .178, "○  按阈值计为零", ha="center", va="center", fontsize=6.6)


def count_panel(fig, counts):
    ax = fig.add_axes([.690, .640, .263, .260])
    ax.axvline(30, color="#AAB6BA", lw=.65, ls="--")
    for row, (count, color, marker) in enumerate(zip(counts, COLORS, MARKERS)):
        ax.hlines(row, 0, count, color=PALE, lw=1.15)
        ax.scatter(count, row, color=color, marker=marker, s=19, zorder=3)
        ax.annotate(str(count), (count, row), xytext=(5, 0), textcoords="offset points",
                    va="center", fontsize=7)
    ax.set(xlim=(0, 35), ylim=(3.55, -.55), xticks=[0, 10, 20, 30],
           yticks=range(4), yticklabels=LABELS, xlabel="非零系数数目")
    ax.tick_params(axis="y", length=0, pad=4)
    ax.spines[["top", "right", "left"]].set_visible(False)


def pair_axis(ax, values, rows):
    bound = color_limit(values[:, rows]) * 1.07
    ax.axvline(0, color="#AAB6BA", lw=.65, ls="--")
    for i, row in enumerate(rows):
        color, marker = COLORS[row], MARKERS[row]
        for j, fill in enumerate((color, "white")):
            ax.scatter(values[j, row], i + (-.195 if j == 0 else .195), s=15,
                       marker=marker, facecolors=fill, edgecolors=color, lw=.9, zorder=3)
    ax.set(xlim=(-bound, bound), ylim=(len(rows)-.46, -.54),
           yticks=range(len(rows)), yticklabels=[LABELS[i] for i in rows])
    ax.xaxis.set_major_locator(MaxNLocator(nbins=5, symmetric=True))
    ax.tick_params(axis="y", length=0, pad=4)
    ax.spines[["top", "right", "left"]].set_visible(False)


def pair_panel(fig, values, features):
    pair = values[[features.index("mean_radius"), features.index("mean_perimeter")], :]
    baseline = fig.add_axes([.690, .354, .263, .077])
    fitted = fig.add_axes([.690, .142, .263, .145])
    pair_axis(baseline, pair, [0])
    pair_axis(fitted, pair, [1, 2, 3])
    fitted.set_xlabel("标准化系数")
    for x, fill, label in ((.673, INK, "平均半径"), (.817, "white", "平均周长")):
        fig.add_artist(plt.Line2D([x], [.477], transform=fig.transFigure, marker="o",
                                 color=INK, markerfacecolor=fill, markersize=3.6))
        fig.text(x+.016, .477, label, va="center", fontsize=7)
    print("Mean radius and perimeter:", pair.tolist())


def render(values, nonzero, features):
    fonts = {font.name for font in font_manager.fontManager.ttflist}
    chinese = next(name for name in ("Microsoft YaHei", "Noto Sans CJK SC", "SimHei") if name in fonts)
    mpl.rcParams.update({
        "font.family": ["DejaVu Sans", chinese], "font.size": 7.3,
        "text.color": INK, "xtick.color": INK, "ytick.color": INK,
        "axes.labelcolor": INK, "axes.linewidth": .55, "pdf.fonttype": 42,
        "svg.fonttype": "none", "savefig.facecolor": "white",
        "xtick.major.size": 2.3, "xtick.major.width": .55,
    })
    fig = plt.figure(figsize=(178/25.4, 112/25.4), facecolor="white")
    matrix_panel(fig, values, nonzero)
    count_panel(fig, nonzero.sum(axis=0))
    pair_panel(fig, values, features)
    for x, y, letter in ((.024, .975, "A"), (.525, .975, "B"), (.525, .506, "C")):
        fig.text(x, y, letter, weight="bold", fontsize=11, va="top", color="black")
    EXPORT.mkdir(parents=True, exist_ok=True)
    fig.savefig(EXPORT / f"{STEM}.png", dpi=450)
    fig.savefig(EXPORT / f"{STEM}.pdf")
    fig.savefig(HERE / f"{STEM}.svg")
    plt.close(fig)
    return chinese


def main():
    course = run_e1()
    values, nonzero, features = extract()
    chinese = render(values, nonzero, features)
    settings = {
        "command": f"python Figure/Source/{STEM}.py",
        "input_sha256": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                         for p in (DATA, COURSE)},
        "python": sys.version.split()[0], "numpy": np.__version__, "scipy": scipy.__version__,
        "scikit-learn": sklearn.__version__, "matplotlib": mpl.__version__,
        "chinese_font": chinese, "seed": course.SEED, "nonzero_threshold": 1e-6,
    }
    (HERE / f"{STEM}_settings.json").write_text(json.dumps(settings, indent=2)+"\n", encoding="utf-8")


if __name__ == "__main__":
    main()
