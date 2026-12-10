"""Render the WDBC sample flow, class composition and training correlations."""

import csv
import importlib.util
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Patch, PathPatch, Rectangle
from matplotlib.path import Path as PlotPath
from matplotlib.ticker import PercentFormatter


SOURCE = Path(__file__).resolve().parent
ROOT = SOURCE.parents[1]
STEM = Path(__file__).stem
DATA = ROOT / "data" / "wdbc.csv"
MM = 25.4


def load_data():
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location(
        "course_experiments", ROOT / "scripts" / "run_experiments.py"
    )
    course = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(course)
    course.WDBC = DATA
    x, y, features = course.load_wdbc()
    train, validation, development, test = course.split_wdbc(y)
    selections = (np.arange(len(y)), train, validation, test)
    counts = np.array([np.bincount(y[index], minlength=2) for index in selections])
    assert counts.sum(axis=1).tolist() == [569, 341, 114, 114]
    assert np.array_equal(counts[0], counts[1:].sum(axis=0))
    assert len(development) == len(train) + len(validation)
    correlation = np.corrcoef(x[train], rowvar=False)
    assert correlation.shape == (30, 30) and np.isfinite(correlation).all()
    return counts, correlation, features


def ribbon(ax, a, b, width, color):
    x0, y0 = a
    x1, y1 = b
    midpoint = (x0 + x1) / 2
    points = [
        (x0, y0), (midpoint, y0), (midpoint, y1), (x1, y1),
        (x1, y1 - width), (midpoint, y1 - width), (midpoint, y0 - width),
        (x0, y0 - width), (x0, y0),
    ]
    codes = [PlotPath.MOVETO] + [PlotPath.CURVE4] * 3 + [PlotPath.LINETO]
    codes += [PlotPath.CURVE4] * 3 + [PlotPath.CLOSEPOLY]
    ax.add_patch(PathPatch(PlotPath(points, codes), facecolor=color, edgecolor="none"))


def sample_flow(ax, counts):
    n_all, n_train, n_val, n_test = counts.sum(axis=1)
    n_dev = n_train + n_val
    unit = 1 / n_all
    height = {n: n * unit for n in (n_all, n_dev, n_train, n_val, n_test)}
    x0, x1, x2, node = 0.11, 0.47, 0.78, 0.020
    root, dev, test, train, val = 0.95, 0.99, 0.025, 1.04, 0.30
    ribbon(ax, (x0 + node, root), (x1, dev), height[n_dev], "#B9CEDA")
    ribbon(ax, (x0 + node, root - height[n_dev]), (x1, test), height[n_test], "#D5DAE0")
    ribbon(ax, (x1 + node, dev), (x2, train), height[n_train], "#8EB3C5")
    ribbon(ax, (x1 + node, dev - height[n_train]), (x2, val), height[n_val], "#CDDFE6")
    nodes = [
        (x0, root, n_all, "WDBC", "#49677A"),
        (x1, dev, n_dev, "开发集", "#557F94"),
        (x1, test, n_test, "锁定测试集", "#79858E"),
        (x2, train, n_train, "训练集", "#3E738C"),
        (x2, val, n_val, "验证集", "#6F9AAB"),
    ]
    for x, top, count, label, color in nodes:
        ax.add_patch(Rectangle((x, top - height[count]), node, height[count], color=color, lw=0))
        y = top - height[count] / 2
        if x == x1 and label == "开发集":
            ax.text(x + node/2, top + .064, f"{label}  {count}", ha="center", va="bottom")
        elif label == "锁定测试集":
            ax.text(x + node/2, top - height[count] - .046, f"{label}  {count}", ha="center", va="top")
        elif x == x0:
            ax.text(x - .022, y, f"{label}\n{count}", ha="right", va="center")
        else:
            ax.text(x + node + .024, y, f"{label}\n{count}", va="center")
    ax.set(xlim=(-.09, 1.09), ylim=(-.31, 1.22))
    ax.axis("off")


def composition(ax, counts):
    position = [3.45, 2, 1, 0]
    colors = ["#DCE7ED", "#AD5C4F"]
    ratios = counts / counts.sum(axis=1, keepdims=True)
    for col, color in enumerate(colors):
        start = ratios[:, :col].sum(axis=1)
        ax.barh(position, ratios[:, col], left=start, height=.56, color=color, linewidth=0)
        for y, left, width, count in zip(position, start, ratios[:, col], counts[:, col]):
            ax.text(left + width / 2, y, str(count), ha="center", va="center",
                    color="#26343F" if col == 0 else "white", fontsize=8)
    ax.axhline(2.73, color="#D8DEE2", lw=.5)
    ax.set(yticks=position, yticklabels=["全体", "训练集", "验证集", "锁定测试集"],
           xlim=(0, 1), ylim=(-.53, 4.0), xticks=[0, .5, 1])
    ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.set_xlabel("组内比例", labelpad=4)
    ax.tick_params(axis="y", length=0, pad=5)
    ax.tick_params(axis="x", length=2.5, width=.55, pad=3)
    ax.spines[["left", "top", "right"]].set_visible(False)
    ax.legend(handles=[Patch(color=c, label=l) for c, l in zip(colors, ["良性", "恶性"])],
              loc="lower left", bbox_to_anchor=(0, 1.06), ncol=2, borderaxespad=0,
              frameon=False, handlelength=1.25, columnspacing=1.2)


def heatmap(fig, ax, matrix):
    names = ["半径", "纹理", "周长", "面积", "平滑度", "紧致度",
             "凹陷度", "凹点", "对称性", "分形维数"] * 3
    cmap = LinearSegmentedColormap.from_list(
        "correlation", ["#28608A", "#F8FAFA", "#A83C35"]
    )
    cmap.set_bad("#FFFFFF")
    masked = np.ma.masked_where(np.triu(np.ones(matrix.shape, dtype=bool), 1), matrix)
    mesh = ax.pcolormesh(masked, cmap=cmap, vmin=-1, vmax=1, shading="flat")
    ax.set(xlim=(0, 30), ylim=(30, 0), aspect="equal",
           xticks=np.arange(30) + .5, yticks=np.arange(30) + .5,
           xticklabels=names, yticklabels=names)
    ax.tick_params(axis="both", length=0, labelsize=5.8, pad=2.0)
    plt.setp(ax.get_xticklabels(), rotation=90)
    ax.spines[:].set_visible(False)
    for edge in (10, 20):
        ax.plot([0, edge], [edge, edge], color="white", lw=.95)
        ax.plot([edge, edge], [edge, 30], color="white", lw=.95)
    for start, label in zip((0, 10, 20), ("均值", "标准误", "最差值")):
        lo, hi = start + .35, start + 9.65
        ax.plot([-4.55, -4.55], [lo, hi], color="#9CAAB1", lw=.55, clip_on=False)
        ax.text(-5.35, start + 5, label, rotation=90, ha="center", va="center", clip_on=False)
        ax.plot([lo, hi], [34.65, 34.65], color="#9CAAB1", lw=.55, clip_on=False)
        ax.text(start + 5, 35.55, label, ha="center", va="top", clip_on=False)
    bar_ax = fig.add_axes([.762, .78, .179, .022])
    bar = fig.colorbar(mesh, cax=bar_ax, orientation="horizontal", ticks=[-1, 0, 1])
    bar.ax.set_xticklabels(["−1", "0", "+1"])
    bar.ax.tick_params(labelsize=7, length=2.3, width=.55, pad=2.4)
    bar.ax.set_title("Pearson r", fontsize=8, pad=4)
    bar.outline.set_linewidth(.45)


def main():
    counts, matrix, features = load_data()
    fonts = {font.name for font in font_manager.fontManager.ttflist}
    chinese = next(name for name in ("Microsoft YaHei", "Noto Sans CJK SC", "SimHei") if name in fonts)
    matplotlib.rcParams.update({
        "font.family": ["DejaVu Sans", chinese], "font.size": 7.3,
        "text.color": "#26343F", "xtick.color": "#26343F", "ytick.color": "#26343F",
        "axes.labelcolor": "#26343F", "axes.linewidth": .55, "pdf.fonttype": 42,
        "svg.fonttype": "none", "savefig.facecolor": "white",
    })
    draft = ROOT / "Figure" / "Drafts" / "01"
    draft.mkdir(parents=True, exist_ok=True)
    fig = plt.figure(figsize=(178 / MM, 112 / MM), facecolor="white")
    sample_flow(fig.add_axes([.050, .567, .382, .340]), counts)
    composition(fig.add_axes([.116, .182, .278, .261]), counts)
    size = .721
    heatmap(fig, fig.add_axes([.518, .195, size * 112 / 178, size]), matrix)
    for x, y, label in ((.024, .962, "A"), (.024, .516, "B"), (.453, .962, "C")):
        fig.text(x, y, label, weight="bold", fontsize=11, va="top", color="black")
    fig.savefig(draft / f"{STEM}.png", dpi=450)
    fig.savefig(draft / f"{STEM}.pdf")
    fig.savefig(SOURCE / f"{STEM}.svg")
    plt.close(fig)
    with (SOURCE / f"{STEM}_data.csv").open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(["split", "benign", "malignant"])
        writer.writerows(zip(("all", "train", "validation", "locked_test"), *counts.T))
        writer.writerow([])
        writer.writerow(["training_pearson_r", *features])
        writer.writerows(zip(features, *matrix.T))
    print(counts.tolist())
    for i, j in ((20, 22), (0, 2), (0, 3)):
        print(features[i], features[j], f"{matrix[i, j]:.4f}")


if __name__ == "__main__":
    main()
