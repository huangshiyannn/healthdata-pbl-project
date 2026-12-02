from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.ticker import FormatStrFormatter, NullLocator

folder = Path(__file__).resolve().parents[1] / 'figure-5'
data = pd.read_csv(folder / 'E6-repeated-selection.csv')
assert not data.duplicated(['repeat', 'candidates']).any()
assert len(data) == 500 and data.groupby('candidates').repeat.nunique().eq(100).all()
data['difference'] = data.reused_holdout_auc - data.fresh_audit_auc
means = data.groupby('candidates')[['reused_holdout_auc','fresh_audit_auc','difference']].mean()
assert list(means.index) == [1,5,20,100,200]

font = Path('C:/Windows/Fonts/msyh.ttc')
font_manager.fontManager.addfont(font)
blue, orange, grey, ink, grid = '#285680','#B86D3B','#747A82','#202B35','#E6EBF0'
plt.rcParams.update({'font.family':font_manager.FontProperties(fname=font).get_name(),
    'font.size':8,'axes.labelsize':8,'axes.edgecolor':ink,'axes.linewidth':.65,
    'text.color':ink,'axes.labelcolor':ink,'xtick.color':ink,'ytick.color':ink,
    'axes.unicode_minus':False,'pdf.fonttype':42,'svg.fonttype':'path'})
fig = plt.figure(figsize=(180/25.4,110/25.4))
a = fig.add_axes([.116,.505,.846,.325])
b = fig.add_axes([.116,.140,.846,.236],sharex=a)

for ax, ylabel in [(a,'平均 AUC'), (b,'配对 AUC 差值')]:
    ax.spines[['top','right']].set_visible(False)
    ax.set_xscale('log')
    ax.set_xticks(means.index, [str(k) for k in means.index])
    ax.set_xlim(.79, 690)
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_ylabel(ylabel,labelpad=7)
    ax.yaxis.set_major_formatter(FormatStrFormatter('%.2f'))
    ax.tick_params(length=2.8,width=.65,labelsize=7.5)
    ax.set_axisbelow(True)
    ax.grid(False)

for letter, title, y in [('a','同一入选候选在两份数据上的平均 AUC',.950),
                         ('b','单轮模拟的 AUC 配对差',.437)]:
    fig.text(.064,y,letter,weight='bold',fontsize=11)
    fig.text(.116,y,title,weight='bold',fontsize=9)
fig.text(.116,.885,'在 80 条留出记录上择优，将同一入选候选放到 400 条新模拟记录上评价。',
         fontsize=7.5,color=grey)

a.set(ylim=(.45,.72),yticks=[.45,.50,.55,.60,.65,.70])
a.tick_params(labelbottom=False)
a.axhline(.5,color=grey,lw=.85,ls=(0,(3,2)))
for column,color,marker,label in [('reused_holdout_auc',orange,'o','择优留出集'),
                                  ('fresh_audit_auc',blue,'s','新模拟数据')]:
    values = means[column]
    a.plot(means.index,values,color=color,marker=marker,lw=1.5,ms=4.5,
           mfc='white' if marker=='s' else color,mew=.9,zorder=3)
    a.annotate(f'{label}  {values.iloc[-1]:.3f}',(200,values.iloc[-1]),xytext=(9,1),
               textcoords='offset points',color=color,fontsize=7.7,va='bottom',
               bbox=dict(facecolor='white',edgecolor='none',pad=.35))

b.axhline(0,color=grey,lw=.85,ls=(0,(3,2)))
rng = np.random.default_rng(1111)
for k, group in data.groupby('candidates'):
    x = k * 10**rng.uniform(-.082,.082,len(group))
    b.scatter(x,group.difference,s=7,color='#7190AB',alpha=.38,linewidths=0,zorder=2)
b.scatter(means.index,means.difference,marker='D',s=28,color=blue,edgecolor='white',linewidth=.65,zorder=3)
b.annotate(f'{means.difference.loc[200]:+.3f}',(200,means.difference.loc[200]),xytext=(14,-5),
           textcoords='offset points',color=blue,fontsize=7.7,va='bottom',
           bbox=dict(facecolor='white',edgecolor='none',pad=.35))
lower = np.floor(data.difference.min()*10)/10
upper = np.ceil(data.difference.max()*10)/10
b.set(ylim=(lower,upper),yticks=np.arange(lower,upper+.01,.10))
b.set_xlabel('参与择优的候选数',labelpad=6)
fig.text(.956,.437,'留出集 AUC − 新数据 AUC',ha='right',fontsize=7.5,color=grey)
fig.canvas.draw()
assert np.allclose(a.get_position().bounds[::2],b.get_position().bounds[::2])
assert np.allclose(a.transData.transform(np.c_[means.index,np.zeros(5)])[:,0],
                   b.transData.transform(np.c_[means.index,np.zeros(5)])[:,0])

for suffix in ('pdf','svg','png'):
    fig.savefig(folder/f'Figure-5-v2.{suffix}',dpi=450,facecolor='white')
print(means.to_string())
print('Difference range:',data.difference.min(),data.difference.max())


