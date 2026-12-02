from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch
from matplotlib.ticker import FormatStrFormatter

root = Path(__file__).resolve().parents[1]
f2, f3 = root / 'figure-2', root / 'figure-3'
font = Path('C:/Windows/Fonts/msyh.ttc')
font_manager.fontManager.addfont(font)
blue, orange, grey, ink, light = '#285680', '#B86D3B', '#747A82', '#202B35', '#E6EBF0'
plt.rcParams.update({'font.family':font_manager.FontProperties(fname=font).get_name(),
                     'font.size':8, 'axes.labelsize':8, 'axes.edgecolor':ink,
                     'axes.linewidth':.65, 'text.color':ink, 'axes.labelcolor':ink,
                     'xtick.color':ink, 'ytick.color':ink, 'axes.unicode_minus':False,
                     'pdf.fonttype':42, 'svg.fonttype':'path'})

def canvas(height):
    return plt.figure(figsize=(180/25.4, height/25.4))

def heading(fig, x, y, letter, title):
    fig.text(x, y, letter, fontsize=11, weight='bold')
    fig.text(x+.039, y, title, fontsize=9, weight='bold')

def style(ax, ylabel, fmt):
    ax.spines[['top','right']].set_visible(False)
    ax.set_ylabel(ylabel, labelpad=5)
    ax.tick_params(length=2.8, width=.65, labelsize=7.5)
    ax.grid(axis='y', color=light, lw=.55)
    ax.set_axisbelow(True)
    ax.yaxis.set_major_formatter(FormatStrFormatter(fmt))

def save(fig, folder, number):
    for suffix in ('pdf','svg','png'):
        fig.savefig(folder / f'Figure-{number}.{suffix}', dpi=450, facecolor='white')
    plt.close(fig)

cv = pd.read_csv(f2/'E2-cv.csv').pivot(index=['repeat','fold'], columns='model', values='auc')
deletion = pd.read_csv(f2/'E2-case-deletion.csv')
assert cv.shape == (25,2) and cv.notna().all().all() and len(deletion)==398
xcol = 'mean_absolute_probability_change'
deletion['delta'] = deletion.validation_auc - deletion.baseline_auc
top = deletion.sort_values([xcol,'removed_train_index'], ascending=[False,True]).head(3)
counts = deletion.groupby([xcol,'delta']).size().reset_index(name='count')
assert counts['count'].sum()==398
fig = canvas(105)
a = fig.add_axes([.104,.181,.323,.636])
b = fig.add_axes([.548,.181,.416,.636])
heading(fig,.058,.909,'a','相同验证折上的模型比较')
heading(fig,.500,.909,'b','逐条删除训练记录后的预测变化')
style(a,'验证折 AUC','%.2f')
rng = np.random.default_rng(1111)
offset = rng.uniform(-.11,.11,len(cv))
for i, row in enumerate(cv.itertuples()):
    a.plot([offset[i],1+offset[i]],[row.tree,row.logistic],color='#C9D1D8',lw=.58,zorder=1)
for i,(model,color) in enumerate([('tree',grey),('logistic',blue)]):
    values=cv[model]
    a.scatter(i+offset,values,s=14,color=color,alpha=.72,linewidths=0,zorder=2)
    a.errorbar(i+.23,values.mean(),yerr=values.std(),fmt='D',ms=4.5,mfc=color,mec='white',
               ecolor=color,capsize=3,lw=1.1,zorder=3)
a.set(xlim=(-.28,1.43),ylim=(.865,1.016),xticks=[0,1],xticklabels=['不限深度决策树','标准化＋逻辑回归'])
a.text(.03,.055,'25 个验证折 · 均值 ± 标准差',transform=a.transAxes,fontsize=7,color=grey)
style(b,'验证 AUC 变化','%.2f')
b.set_xlabel('验证预测概率的平均绝对变化',labelpad=7)
b.set_xlim(-.020, .152)
b.set_xticks(np.arange(0, .15, .02))
b.axhline(0,color=grey,lw=.8,ls=(0,(3,2)))
b.scatter(counts[xcol],counts.delta,s=4*counts['count'],color=blue,alpha=.32,linewidths=0)
b.scatter(top[xcol],top.delta,s=40,facecolor='none',edgecolor=orange,lw=1.05,zorder=4)
for (_,row), offset in zip(top.iterrows(), [(8,1),(8,-16),(8,20)]):
    b.annotate(f"索引 {int(row.removed_train_index)}",(row[xcol],row.delta),
               xytext=offset,textcoords='offset points',fontsize=7,color=orange,
               va='center',arrowprops=dict(arrowstyle='-',color=orange,lw=.55))
origin=int(counts.loc[(counts[xcol]==0)&(counts.delta==0),'count'].iloc[0])
b.annotate(f'{origin} 次预测无变化',(0,0),xytext=(28,-24),textcoords='offset points',
           fontsize=7,color=grey,arrowprops=dict(arrowstyle='-',color=grey,lw=.55))
lo,hi=deletion.delta.min(),deletion.delta.max()
b.set_ylim(min(lo,-.01)-.009,hi+.032)
b.text(.03,.94,'点面积与重合次数成正比',transform=b.transAxes,va='top',fontsize=7,color=grey)
save(fig,f2,2)
print(cv.agg(['mean','std','min','max']).to_string())
print(top.to_string(index=False), 'origin', origin)

scaling=pd.read_csv(f3/'E3-scaling.csv').set_index('scaler_fit')
def round_means(path):
    raw=pd.read_csv(path)
    assert raw.groupby(['repeat','method']).fold.nunique().eq(5).all()
    result=raw.groupby(['repeat','method']).auc.mean().unstack()
    assert result.shape==(20,2) and result.notna().all().all()
    return result

runs={k:round_means((f3 if k==20 else f3/f'k{k}')/'E4-feature-selection.csv') for k in (5,20,50)}
default=runs[20]
g,p='global_selection_leaky','fold_pipeline'
deltas=pd.DataFrame({k:result[g]-result[p] for k,result in runs.items()})
fig=canvas(125)
a=fig.add_axes([.061,.555,.389,.325])
b=fig.add_axes([.061,.111,.389,.325])
c=fig.add_axes([.550,.567,.410,.313])
d=fig.add_axes([.550,.111,.410,.332])
heading(fig,.051,.940,'a','标准化器读取了哪些记录')
heading(fig,.051,.481,'b','特征筛选发生在哪里')
heading(fig,.508,.940,'c','默认保留 20 个特征')
heading(fig,.508,.481,'d','筛选数量与验证 AUC 差值')
for ax in (a,b):
    ax.set(xlim=(0,1),ylim=(0,1))
    ax.axis('off')

def label(ax,x,y,t,color=ink,size=7,weight='normal'):
    ax.text(x,y,t,ha='center',va='center',color=color,fontsize=size,weight=weight)

def box(ax,x,y,w,h,t,color,fill,size=7):
    ax.add_patch(FancyBboxPatch((x-w/2,y-h/2),w,h,boxstyle='round,pad=0.009,rounding_size=0.018',
                                ec=color,fc=fill,lw=.7))
    label(ax,x,y,t,color,size)

def arrow(ax,x,y,x2,y2,color=grey):
    ax.annotate('',(x2,y2),(x,y),arrowprops=dict(arrowstyle='-|>',lw=.75,color=color,
                                               shrinkA=0,shrinkB=0,mutation_scale=8))

for x,key,header,features,color,fill in [
    (.235,'all_X_leaky','全部记录拟合','训练＋验证特征',orange,'#FAF1EA'),
    (.765,'training_only','仅训练记录拟合','训练特征',blue,'#EEF4FA')]:
    row=scaling.loc[key]
    label(a,x,.94,header,color,7.5,'bold')
    box(a,x,.73,.405,.16,features,color,fill)
    arrow(a,x,.64,x,.52,color)
    box(a,x,.42,.405,.18,f"拟合标准化器 · {int(row.n_seen)} 条",color,fill,6.6)
    label(a,x,.195,f"验证 AUC  {row.auc:.4f}",color,8,'bold')
label(a,.5,.005,'逻辑回归用训练标签拟合，在同一验证集评价',grey,6.5)

label(b,.5,.95,'180 条记录 × 1,000 个噪声特征',ink,7.2,'bold')
for y,title,left,right,color,fill in [
    (.66,'全数据筛选','全部特征与标签\n先筛选','再做五折 CV\n折内标准化与拟合',orange,'#FAF1EA'),
    (.28,'训练折内筛选','先划分五折\n只用训练折拟合','特征筛选 → 标准化\n→ 逻辑回归',blue,'#EEF4FA')]:
    b.text(.015,y+.135,title,ha='left',va='bottom',color=color,fontsize=7.2,weight='bold')
    box(b,.217,y,.405,.215,left,color,fill,6.8)
    arrow(b,.435,y,.561,y,color)
    box(b,.785,y,.405,.215,right,color,fill,6.6)
label(b,.5,.031,'折内流程的验证标签仅用于计算 AUC',grey,6.5)

style(c,'五折平均 AUC','%.2f')
c.axhline(.5,ls=(0,(3,2)),lw=.8,color=grey)
ofs=np.random.default_rng(1111).uniform(-.085,.085,20)
for j,(_,row) in enumerate(default.iterrows()):
    c.plot([ofs[j],1+ofs[j]],[row[g],row[p]],color='#CDD5DB',lw=.60,zorder=1)
for i,(method,color) in enumerate([(g,orange),(p,blue)]):
    y=default[method]
    c.scatter(i+ofs,y,s=13,color=color,alpha=.62,linewidths=0,zorder=3)
    c.scatter(i+.21,y.mean(),s=31,marker='D',color=color,edgecolor='white',linewidth=.6,zorder=4)
c.set(xlim=(-.23,1.55),ylim=(min(.45,default.min().min()-.037),max(.92,default.max().max()+.04)),
      xticks=[0,1],xticklabels=['全数据筛选','训练折内筛选'])
style(d,'验证 AUC 差值','%.2f')
d.axhline(0,color=grey,lw=.8,ls=(0,(3,2)))
ofs=np.random.default_rng(1111).uniform(-.15,.15,20)
for j,k in enumerate(deltas):
    y=deltas[k]
    d.scatter(j+ofs,y,color=orange,s=13,alpha=.46,linewidths=0,zorder=3)
    d.scatter(j+.26,y.mean(),marker='D',s=30,color=blue,edgecolor='white',linewidth=.6,zorder=4)
d.set(xlim=(-.37,2.65),ylim=(min(-.04,deltas.min().min()-.04),deltas.max().max()+.056),
      xticks=[0,1,2],xticklabels=['5','20（默认）','50'])
d.set_xlabel('保留特征数 k',labelpad=5)
d.text(.03,.93,'全数据筛选 − 训练折内筛选',transform=d.transAxes,va='top',fontsize=7,color=grey)
assert np.allclose(c.get_position().bounds[::2],d.get_position().bounds[::2])
save(fig,f3,3)
print(scaling.to_string())
print(default.mean().to_string())
print(deltas.mean().to_string())



