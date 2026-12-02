from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.ticker import FormatStrFormatter

folder = Path(__file__).resolve().parent
tree = pd.read_csv(folder / 'E1-complexity.csv')
learning = pd.read_csv(folder / 'E1-sample-features.csv')
assert list(tree.depth) == ['1', '2', '3', '5', '10', 'unlimited']
assert set(learning.noise_features) == {0, 300}
assert set(learning.n) == {40, 100, 200, 398}
assert learning.groupby(['n', 'noise_features']).size().eq(10).all()
means = learning.groupby(['n', 'noise_features'])[['train_auc', 'validation_auc']].mean()
paired = learning.pivot(index=['n', 'repeat'], columns='noise_features', values='validation_auc')
difference = (paired[0] - paired[300]).unstack('repeat')
assert difference.shape == (4, 10) and difference.notna().all().all()

font = Path('C:/Windows/Fonts/msyh.ttc')
font_manager.fontManager.addfont(font)
blue, orange, grey, ink, light = '#285680', '#B86D3B', '#747A82', '#202B35', '#E6EBF0'
plt.rcParams.update({
    'font.family': font_manager.FontProperties(fname=font).get_name(),
    'font.size': 8, 'axes.labelsize': 8, 'axes.labelcolor': ink,
    'text.color': ink, 'axes.edgecolor': ink, 'axes.linewidth': .65,
    'xtick.color': ink, 'ytick.color': ink, 'xtick.labelsize': 7.5,
    'ytick.labelsize': 7.5, 'pdf.fonttype': 42, 'svg.fonttype': 'path',
    'savefig.facecolor': 'white', 'axes.unicode_minus': False,
})
fig = plt.figure(figsize=(180 / 25.4, 105 / 25.4))
a = fig.add_axes([.103, .14, .347, .655])
b = fig.add_axes([.565, .515, .402, .280])
c = fig.add_axes([.565, .14, .402, .270], sharex=b)

def style(ax, ylabel):
    ax.spines[['top', 'right']].set_visible(False)
    ax.tick_params(length=2.8, width=.65, pad=3)
    ax.grid(axis='y', color=light, linewidth=.55)
    ax.set_axisbelow(True)
    ax.set_ylabel(ylabel, labelpad=5)

def heading(ax, label, title, y):
    x = ax.get_position().x0
    fig.text(x - .041, y, label, fontsize=11, weight='bold', va='baseline')
    fig.text(x, y, title, fontsize=9, weight='bold', va='baseline')

def line(ax, x, y, color, training=False, **kwargs):
    return ax.plot(x, y, color=color, linestyle=(0, (3, 2)) if training else '-',
                   marker='o', markerfacecolor='white' if training else color,
                   markeredgewidth=.8, markersize=3.5, linewidth=1.35, **kwargs)

for ax in (a, b):
    style(ax, 'AUC')
    ax.set_ylim(.85, 1.021)
    ax.set_yticks([.85, .90, .95, 1.00])
    ax.yaxis.set_major_formatter(FormatStrFormatter('%.2f'))
style(c, '验证 AUC 差值')
heading(a, 'a', '决策树复杂度曲线', .949)
heading(b, 'b', '样本量与噪声特征的学习曲线', .949)
heading(c, 'c', '原始特征减去加噪声的配对差', .448)

x = np.arange(len(tree))
line(a, x, tree.train_auc, grey, True, label='训练 AUC')
line(a, x, tree.validation_auc, blue, label='验证 AUC')
a.legend(loc='lower left', bbox_to_anchor=(-.01, 1.09), ncol=2,
         frameon=False, handlelength=2.05, columnspacing=1.5, borderaxespad=0)
a.set_xlim(-.48, 5.48)
a.set_xticks(x, ['1', '2', '3', '5', '10', '不限'])
a.set_xlabel('决策树最大深度', labelpad=6)
for lo, hi, name, color in [(-.30, .30, '欠拟合', grey), (.70, 2.30, '拟合较合适', blue),
                             (2.70, 5.30, '过拟合', orange)]:
    a.plot([lo, hi], [1.035, 1.035], transform=a.get_xaxis_transform(),
           color=color, linewidth=1.1, solid_capstyle='round', clip_on=False)
    a.text((lo+hi)/2, 1.045, name, transform=a.get_xaxis_transform(),
           ha='center', va='bottom', color=color, fontsize=7)
peak = tree.validation_auc.idxmax()
a.annotate(f'{tree.validation_auc[peak]:.3f}', (peak, tree.validation_auc[peak]),
           xytext=(11, -13), textcoords='offset points', ha='center', color=blue, fontsize=7)
a.annotate(f'{tree.validation_auc.iloc[-1]:.3f}', (x[-1], tree.validation_auc.iloc[-1]),
           xytext=(-1, -13), textcoords='offset points', ha='right', color=blue, fontsize=7)

samples = difference.index.to_numpy()
for noise, color in [(0, blue), (300, orange)]:
    values = means.xs(noise, level='noise_features').loc[samples]
    line(b, samples, values.train_auc, color, True)
    line(b, samples, values.validation_auc, color)
b.tick_params(labelbottom=False)
handles = [
    Line2D([0], [0], color=blue, lw=2, label='原始 30 特征'),
    Line2D([0], [0], color=orange, lw=2, label='另加 300 个噪声特征'),
    Line2D([0], [0], color=grey, lw=1.25, linestyle=(0, (3, 2)), marker='o',
           markerfacecolor='white', markersize=3.4, label='训练'),
    Line2D([0], [0], color=grey, lw=1.25, marker='o', markersize=3.4, label='验证'),
]
b.legend(handles=handles, loc='lower left', bbox_to_anchor=(-.01, 1.09), ncol=2,
         handlelength=2.05, columnspacing=1.4, labelspacing=.24, frameon=False, borderaxespad=0)

jitter = np.array([-9, 3, 7, -3, 9, -1, 5, -7, 1, -5])
for n, row in difference.iterrows():
    c.scatter(n + jitter, row.to_numpy(), color=orange, alpha=.43, s=12,
              linewidths=0, zorder=3)
delta = difference.mean(axis=1)
c.axhline(0, color=grey, lw=.8, linestyle=(0, (3, 2)), zorder=2)
line(c, samples, delta, blue, zorder=4)
c.set_xlim(19, 420)
c.set_xticks(samples)
c.set_xlabel('训练样本量', labelpad=6)
c.yaxis.set_major_formatter(FormatStrFormatter('%.2f'))
legend = [
    Line2D([], [], color=orange, alpha=.55, marker='o', linestyle='', markersize=3.5, label='单轮差值'),
    Line2D([], [], color=blue, marker='o', markersize=3.5, lw=1.15, label='10 轮均值'),
]
c.legend(handles=legend, loc='upper right', frameon=False, handlelength=1.4,
         labelspacing=.25, borderaxespad=.4, fontsize=7)
fig.canvas.draw()
assert np.allclose(b.get_position().bounds[::2], c.get_position().bounds[::2])
fig.savefig(folder / 'Figure-1.pdf')
fig.savefig(folder / 'Figure-1.svg')
fig.savefig(folder / 'Figure-1.png', dpi=450)
print(delta.to_string())
print('data points:', len(tree), len(learning), difference.size)


