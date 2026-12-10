"""Reproduce course E3 and draw the locked-test evaluation."""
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
from matplotlib.ticker import FormatStrFormatter, MultipleLocator
import numpy as np
import scipy
import sklearn

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAME = Path(__file__).stem
RESULTS = HERE / (NAME + "_E3")
COURSE = ROOT / "scripts/run_experiments.py"
DATA = ROOT / "data/wdbc.csv"
INK = "#26343F"
TEAL = "#328376"
RUST = "#A15244"
METRICS = {"auc": "ROC AUC", "sensitivity": "敏感度", "specificity": "特异度"}


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def compute():
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("course_experiments", COURSE)
    course = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(course)
    course.WDBC = DATA
    RESULTS.mkdir(parents=True, exist_ok=True)
    course.e3(RESULTS)
    metrics, = read(RESULTS / "E3-metrics.csv")
    intervals = {r["metric"]: r for r in read(RESULTS / "E3-bootstrap.csv")}
    tp, fn, fp, tn = (int(metrics[key]) for key in ("tp", "fn", "fp", "tn"))
    assert (tp + fn, fp + tn) == (42, 72)
    assert tp + fn + fp + tn == int(metrics["n"]) == 114
    assert float(metrics["sensitivity"]) == tp / (tp + fn)
    assert float(metrics["specificity"]) == tn / (tn + fp)
    for key in METRICS:
        row = intervals[key]
        lo, point, hi = (float(row[f]) for f in ("ci_low", "estimate", "ci_high"))
        assert 0 <= lo <= point <= hi <= 1
        assert point == float(metrics[key])
        assert int(row["n_bootstrap"]) == course.N_BOOTSTRAP
    print({k: intervals[k] for k in METRICS})
    print({"tp": tp, "fn": fn, "fp": fp, "tn": tn})
    return course, (tp, fn, fp, tn), intervals


def matrix(ax, counts, threshold):
    tp, fn, fp, tn = counts
    ax.set(xlim=(-.70, 3.19), ylim=(-.55, 2.92), aspect="equal")
    ax.axis("off")
    for x, label in ((.5, "恶性"), (1.5, "良性")):
        ax.text(x, 2.17, label, ha="center", va="center")
    ax.text(1, 2.66, "预测类别", ha="center", va="center", weight="medium")
    ax.text(-.58, 1, "实际类别", ha="center", va="center", rotation=90, weight="medium")
    for y, label in ((1.5, "恶性"), (.5, "良性")):
        ax.text(-.14, y, label, ha="right", va="center")
    for col, row, n, label, correct in (
        (0, 1, tp, "正确检出", True), (1, 1, fn, "漏判", False),
        (0, 0, fp, "误报", False), (1, 0, tn, "正确排除", True),
    ):
        ax.add_patch(Rectangle((col+.018, row+.018), .964, .964, lw=0,
                               facecolor="#D9EBE7" if correct else "#F4E2DD"))
        color = INK if correct else RUST
        ax.text(col+.5, row+.61, str(n), ha="center", va="center",
                fontsize=18, color=color, weight="medium")
        ax.text(col+.5, row+.26, label, ha="center", va="center", fontsize=6.6, color=color)
    for y, label, num, total in ((1.5, "敏感度", tp, tp+fn), (.5, "特异度", tn, fp+tn)):
        ax.text(2.16, y+.14, label, va="center", fontsize=6.8)
        ax.text(2.16, y-.15, f"{num}/{total}", va="center", fontsize=8.5, color=TEAL)
    ax.text(1, -.28, f"阈值 {threshold:g}", ha="center", va="center", fontsize=7)


def forest(ax, rows):
    ax.spines[["top", "left", "right"]].set_visible(False)
    ax.set(ylim=(2.65,-.65), yticks=range(3), yticklabels=list(METRICS.values()))
    ax.tick_params(axis="y", length=0, pad=5)
    ax.tick_params(axis="x", length=2.6, width=.55, pad=3)
    lower = min(float(rows[key]["ci_low"]) for key in METRICS)
    ax.set_xlim(np.floor((lower-.005)*20)/20, 1.007)
    ax.xaxis.set_major_locator(MultipleLocator(.05))
    ax.xaxis.set_major_formatter(FormatStrFormatter("%.2f"))
    ax.set_xlabel("指标值", labelpad=5)
    ax.axvline(1, color="#AAB6BA", lw=.65, ls="--", zorder=1)
    ax.text(1.09, -.75, "点估计 [95% 区间]", transform=ax.get_yaxis_transform(),
            va="bottom", fontsize=7.1, weight="medium")
    for y, key in enumerate(METRICS):
        row = rows[key]
        point, lo, hi = (float(row[f]) for f in ("estimate", "ci_low", "ci_high"))
        ax.axhline(y, color="#E5EBEE", lw=.5, zorder=0)
        ax.errorbar(point, y, xerr=[[point-lo], [hi-point]], fmt="o", markersize=4.2,
                    color=TEAL, lw=1.1, capsize=3, capthick=.9, zorder=3)
        ax.text(1.09, y, f"{point:.3f} [{lo:.3f}, {hi:.3f}]",
                transform=ax.get_yaxis_transform(), va="center", fontsize=7.4)


def render(counts, rows, threshold):
    fonts = {f.name for f in font_manager.fontManager.ttflist}
    font = next(f for f in ("Microsoft YaHei", "Noto Sans CJK SC", "SimHei") if f in fonts)
    mpl.rcParams.update({
        "font.family": ["DejaVu Sans", font], "font.size": 7.3,
        "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
        "axes.linewidth": .55, "pdf.fonttype": 42, "svg.fonttype": "none",
    })
    fig = plt.figure(figsize=(178/25.4, 88/25.4), facecolor="white")
    matrix(fig.add_axes([.037,.14,.399,.76]), counts, threshold)
    forest(fig.add_axes([.500,.238,.282,.543]), rows)
    for x, letter in ((.025,"A"),(.438,"B")):
        fig.text(x,.951,letter, color="black", weight="bold", fontsize=11, va="top")
    export = HERE.parent / "Drafts/05"
    export.mkdir(parents=True, exist_ok=True)
    for folder, ext in ((export,"pdf"),(export,"png"),(HERE,"svg")):
        fig.savefig(folder / f"{NAME}.{ext}", dpi=450)
    plt.close(fig)
    return font


if __name__ == "__main__":
    course, counts, intervals = compute()
    font = render(counts, intervals, course.THRESHOLD)
    files = [DATA, COURSE, *sorted(RESULTS.glob("*.csv"))]
    settings = dict(
        command=f"python Figure/Source/{NAME}.py", model="L2", C=1,
        seed=course.SEED, threshold=course.THRESHOLD, n_bootstrap=course.N_BOOTSTRAP,
        python=sys.version.split()[0], numpy=np.__version__, scipy=scipy.__version__,
        scikit_learn=sklearn.__version__, matplotlib=mpl.__version__, font=font,
        sha256={p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in files},
    )
    (HERE / f"{NAME}_settings.json").write_text(json.dumps(settings, indent=2)+"\n",
                                                encoding="utf-8")
