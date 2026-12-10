"""Render Figure 6 from the archived course E3 calibration table."""
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

HERE = Path(__file__).resolve().parent
NAME = Path(__file__).stem
DATA = HERE / "Fig05_B01_v01_E3" / "E3-calibration.csv"
OUT = HERE.parent / "Drafts/06"
TEAL, INK = "#328376", "#26343F"
LEVELS = [(1e6, r"$C = 10^6$"), (1, r"$C = 1$"), (.01, r"$C = 0.01$")]
OFFSETS = [
    [(7, 18), (2, 6), (-7, -9)],
    [(7, 8), (0, -13), (-8, 8), (8, -9), (-6, -14)],
    [(5, 8), (6, -6), (-5, 8), (-9, -8), (-5, -12)],
]


def load():
    with DATA.open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 15
    groups = []
    for c, _ in LEVELS:
        bins = sorted((r for r in rows if float(r["C"]) == c),
                      key=lambda r: float(r["lower"]))
        assert [(float(r["lower"]), float(r["upper"])) for r in bins] == [
            (i/5, (i+1)/5) for i in range(5)]
        assert sum(int(r["n"]) for r in bins) == 455
        assert sum(int(r["positives"]) for r in bins) == 170
        for row in bins:
            n, positives = int(row["n"]), int(row["positives"])
            assert 0 <= positives <= n
            if n:
                assert math.isclose(float(row["observed_fraction"]), positives/n)
                assert float(row["lower"]) <= float(row["mean_probability"]) <= float(row["upper"])
            else:
                assert not row["observed_fraction"] and not row["mean_probability"]
        assert len({(r["auc"], r["brier"]) for r in bins}) == 1
        groups.append(bins)
    return groups


def draw(groups):
    fonts = {f.name for f in font_manager.fontManager.ttflist}
    font = next(f for f in ("Microsoft YaHei", "Noto Sans CJK SC", "SimHei") if f in fonts)
    mpl.rcParams.update({
        "font.family": ["DejaVu Sans", font], "font.size": 7.3,
        "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK,
        "ytick.color": INK, "axes.linewidth": .55, "pdf.fonttype": 42,
        "svg.fonttype": "none",
    })
    fig = plt.figure(figsize=(178/25.4, 105/25.4), facecolor="white")
    width = .245
    height = width * 178 / 105
    major = [0, .2, .4, .6, .8, 1]
    limits = (-.035, 1.035)
    for i, (bins, (_, title)) in enumerate(zip(groups, LEVELS)):
        left = .106 + .299*i
        ax = fig.add_axes([left, .435, width, height])
        bar = fig.add_axes([left, .154, width, .207], sharex=ax)
        ax.set(xlim=limits, ylim=limits, aspect="equal", xticks=major, yticks=major)
        bar.set(xlim=limits, ylim=(0, 320), xticks=major, yticks=[0, 150, 300])
        for item in (ax, bar):
            item.spines[["top", "right"]].set_visible(False)
            item.tick_params(length=2.4, width=.55, pad=2.5)
            item.set_axisbelow(True)
            item.grid(axis="y", color="#E5EBEE", lw=.50)
            if i:
                item.tick_params(axis="y", labelleft=False)
        ax.tick_params(axis="x", labelbottom=False)
        bar.set_xticklabels(["0", ".2", ".4", ".6", ".8", "1"])
        ax.plot([0, 1], [0, 1], color="#9AA9AF", lw=.8, ls=(0, (4, 3)))
        nonempty = [r for r in bins if int(r["n"])]
        for row, (dx, dy) in zip(nonempty, OFFSETS[i], strict=True):
            x, y = float(row["mean_probability"]), float(row["observed_fraction"])
            if i == 2 and float(row["lower"]) == .4:
                ax.vlines(x, x, y, color=TEAL, lw=.8, alpha=.7)
            ax.scatter(x, y, s=19, c=TEAL, edgecolors="white", linewidths=.5, zorder=3)
            ax.annotate(f'n = {row["n"]}', (x, y), xytext=(dx, dy), textcoords="offset points",
                        fontsize=6.2, ha="left" if dx > 0 else "right" if dx < 0 else "center",
                        va="center", zorder=4)
        for row in bins:
            lower, upper = float(row["lower"]), float(row["upper"])
            bar.bar(lower + .012, int(row["n"]), width=upper-lower-.024, align="edge",
                    color="#A8CBC3", edgecolor="none")
        fig.text(left-.041, .946, "ABC"[i], color="black", weight="bold", fontsize=11, va="top")
        fig.text(left+width/2, .946, title, ha="center", va="top", fontsize=9.4)
        summary = f'ROC AUC {float(bins[0]["auc"]):.3f}   ·   Brier {float(bins[0]["brier"]):.3f}'
        fig.text(left+width/2, .890, summary, ha="center", va="top", fontsize=6.8)
    fig.text(.028, .435+height/2, "观察恶性比例", ha="center", va="center", rotation=90)
    fig.text(.028, .2575, "样本数", ha="center", va="center", rotation=90)
    fig.text(.5275, .061, "预测恶性概率", ha="center")
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{NAME}.png", dpi=450)
    fig.savefig(OUT / f"{NAME}.pdf")
    fig.savefig(HERE / f"{NAME}.svg")
    plt.close(fig)
    return font


if __name__ == "__main__":
    groups = load()
    font = draw(groups)
    settings = {
        "command": f"python Figure/Source/{NAME}.py",
        "E3_batch": "Fig05_B01_v01",
        "input": DATA.relative_to(HERE).as_posix(),
        "sha256": hashlib.sha256(DATA.read_bytes()).hexdigest(),
        "python": sys.version.split()[0],
        "matplotlib": mpl.__version__,
        "font": font,
    }
    (HERE / f"{NAME}_settings.json").write_text(json.dumps(settings, indent=2)+"\n", encoding="utf-8")
    print("Verified 15 bins, 455 observations and 170 positives per setting.")
