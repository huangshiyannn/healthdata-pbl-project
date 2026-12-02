from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, Rectangle
from matplotlib.ticker import FormatStrFormatter

root = Path(__file__).resolve().parents[1]
font = Path('C:/Windows/Fonts/msyh.ttc')
font_manager.fontManager.addfont(font)
blue, orange, grey, ink, faint = '#285680', '#B86D3B', '#747A82', '#202B35', '#E6EBF0'
plt.rcParams.update({
    'font.family': font_manager.FontProperties(fname=font).get_name(), 'font.size': 8,
    'text.color': ink, 'axes.labelcolor': ink, 'axes.edgecolor': ink, 'axes.linewidth': .65,
    'xtick.color': ink, 'ytick.color': ink, 'pdf.fonttype': 42, 'svg.fonttype': 'path',
})

def canvas():
    return plt.figure(figsize=(180/25.4, 110/25.4))

def heading(fig, x, y, letter, title):
    fig.text(x, y, letter, fontsize=11, weight='bold')
    fig.text(x+.036, y, title, fontsize=9, weight='bold')

def diagram(fig, bounds):
    ax = fig.add_axes(bounds)
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.axis('off')
    return ax

def label(ax, x, y, words, color=ink, size=7.5, bold=False, ha='center'):
    ax.text(x, y, words, color=color, fontsize=size,
            weight='bold' if bold else 'normal', ha=ha, va='center', linespacing=1.4)

def route(ax, points, color=blue, dashed=False):
    style = (0, (3, 2)) if dashed else '-'
    if len(points) > 2:
        x, y = zip(*points[:-1])
        ax.plot(x, y, color=color, lw=.9, ls=style, solid_joinstyle='round')
    ax.annotate('', xy=points[-1], xytext=points[-2],
                arrowprops=dict(arrowstyle='-|>', color=color, linewidth=.9,
                                linestyle=style, mutation_scale=8, shrinkA=0, shrinkB=0))

def card(ax, left, bottom, width, height, face='white', edge=faint):
    ax.add_patch(FancyBboxPatch((left, bottom), width, height,
                 boxstyle='round,pad=0,rounding_size=0.012', fc=face, ec=edge, lw=.8))

def save(fig, n):
    for suffix in ('pdf', 'svg', 'png'):
        fig.savefig(root / f'figure-{n}' / f'Figure-{n}-v2.{suffix}', dpi=450, facecolor='white')
    plt.close(fig)

source = pd.read_csv(root / 'figure-6/E7-domain-shift.csv')
auc = source.pivot(index='model', columns='cohort', values='auc')
assert set(auc.index) == {'both_markers', 'biological_only'}
assert set(auc.columns) == {'internal', 'shifted_simulated_site'}
assert auc.notna().all().all() and source.auc.between(0, 1).all()
fig = canvas()
heading(fig, .064, .946, 'a', '指标与标签的生成关系')
heading(fig, .064, .654, 'b', '两个固定模型的跨中心 AUC')
bounds = (.115, .846)
xrange = (-.36, 1.65)
a = diagram(fig, [bounds[0], .714, bounds[1], .178])
a.set_xlim(xrange)
for y in (.470, .065):
    a.plot([-.31, 1.35], [y, y], color=faint, lw=.7)
for x, center in [(0,'原中心（模拟）'), (1,'新中心（模拟）')]:
    label(a, x, .88, center, size=7.8, bold=True)
label(a, -.32, .66, '疾病指标', ha='left', size=7.2)
label(a, -.32, .26, '中心代理指标', ha='left', size=7.2)
for x in (0, 1):
    label(a, x, .66, '同向 ↑', blue)
label(a, 0, .26, '同向 ↑', blue)
label(a, 1, .26, '反向 ↓', orange, bold=True)

b = fig.add_axes([bounds[0], .125, bounds[1], .456])
b.spines[['top', 'right']].set_visible(False)
b.set(xlim=xrange, ylim=(-.055, 1.055), ylabel='AUC', yticks=[0,.25,.5,.75,1])
b.set_xticks([0,1], ['内部验证', '模拟新中心'])
b.tick_params(labelsize=7.5, length=2.8, width=.65)
b.yaxis.set_major_formatter(FormatStrFormatter('%.2f'))
b.axhline(.5, color=grey, lw=.8, ls=(0,(3,2)))
for model, color, marker, name in [
    ('both_markers', orange, 'o', '双指标（含中心代理）'),
    ('biological_only', blue, 's', '仅用疾病指标'),
]:
    values = auc.loc[model, ['internal', 'shifted_simulated_site']].to_numpy()
    b.plot([0, 1], values, color=color, marker=marker, lw=1.5, ms=5,
           mfc='white' if marker=='s' else color, mew=1)
    for x, val in enumerate(values):
        words = f'{val:.4f}' if x == 0 else f'{name}  {val:.4f}'
        b.annotate(words, (x, val), xytext=(-9 if x == 0 else 9, 0),
                   textcoords='offset points', ha='right' if x == 0 else 'left',
                   va='center', color=color, fontsize=7.7)
fig.canvas.draw()
for x in (0, 1):
    assert abs(a.transData.transform((x, 0))[0] - b.transData.transform((x, 0))[0]) < .01
save(fig, 6)

fig = canvas()
heading(fig, .047, .936, 'a', '按患者划分')
heading(fig, .298, .936, 'b', '开发集内分组交叉验证')
heading(fig, .763, .936, 'c', '重训与最终评价')
ax = diagram(fig, [.047,.070,.910,.777])
label(ax,.105,.935,'每位患者可有多条记录',grey)
for x in (.064,.146):
    for i in range(3):
        ax.add_patch(Rectangle((x+(i-1)*.016-.005,.817),.010,.041,fc=blue,ec='none'))
    ax.plot([x-.023,x-.023,x+.023,x+.023],[.811,.793,.793,.811],color=grey,lw=.70)
label(ax,.107,.727,'同一患者的记录整体分配',grey,7)
card(ax,.012,.515,.191,.105,'#EEF4FA',blue)
label(ax,.107,.571,'增强前按患者划分',blue,7.8,True)
route(ax,[(.107,.694),(.107,.624)])
label(ax,.122,.465,'依据：图 4',grey,7,ha='left')
label(ax,.234,.615,'开发集',blue,7)
route(ax,[(.203,.568),(.268,.568)])
route(ax,[(.107,.512),(.107,.180)],grey,True)
label(ax,.107,.141,'锁定测试集',grey,8,True)

card(ax,.302,.329,.449,.630,'white','#D1DAE2')
label(ax,.513,.910,'训练折内拟合 · 图 3',grey,7.2)
card(ax,.338,.661,.376,.194,'#EEF4FA','#A8BCD0')
card(ax,.338,.405,.376,.176,'white','#C6CDD3')
label(ax,.361,.804,'训练折',blue,8,True,'left')
label(ax,.361,.732,'仅在训练折增强\n拟合标准化、特征选择与模型',ink,7.4,ha='left')
label(ax,.361,.537,'验证折',blue,8,True,'left')
label(ax,.361,.465,'应用已拟合的变换与模型\n用验证标签计算 AUC',ink,7.4,ha='left')
route(ax,[(.268,.568),(.268,.758),(.338,.758)])
route(ax,[(.268,.568),(.268,.491),(.338,.491)])
route(ax,[(.538,.661),(.538,.583)])
label(ax,.555,.621,'传递已拟合的变换与模型',blue,6.9,ha='left')
route(ax,[(.526,.405),(.526,.383)])
label(ax,.526,.352,'汇总各折 AUC，选择模型和参数',blue,7.4,True)

card(ax,.806,.641,.191,.174,'#EEF4FA','#A8BCD0')
label(ax,.9015,.728,'用全部开发集\n重训完整流程',blue,7.7,True)
route(ax,[(.526,.329),(.526,.270),(.776,.270),(.776,.728),(.806,.728)])
label(ax,.900,.558,'已确定的模型',blue,7)
route(ax,[(.902,.641),(.902,.584)])
route(ax,[(.902,.532),(.902,.215)])
card(ax,.806,.087,.191,.124,blue,blue)
label(ax,.9015,.149,'锁定测试集评价 1 次','white',7.4,True)
route(ax,[(.176,.149),(.806,.149)],grey,True)
label(ax,.512,.096,'测试集仅进入最终评价 · 图 5',grey,7)
label(ax,.505,.005,'若预测目标包括新中心，另用独立目标中心数据评估（图 6）',grey,7.2)
save(fig, 7)
print(auc.to_string())


