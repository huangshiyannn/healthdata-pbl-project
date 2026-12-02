from pathlib import Path
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, Rectangle
from matplotlib.ticker import FormatStrFormatter

root = Path(__file__).resolve().parents[1]
import run_experiments as course

blue, orange, grey, ink, faint = '#285680','#B86D3B','#747A82','#202B35','#E6EBF0'
pale = {blue:'#EEF4FA', orange:'#FAF1EA', grey:'#F4F5F6'}
font = Path('C:/Windows/Fonts/msyh.ttc')
font_manager.fontManager.addfont(font)
plt.rcParams.update({'font.family':font_manager.FontProperties(fname=font).get_name(),
 'font.size':8,'axes.labelsize':8,'axes.edgecolor':ink,'axes.linewidth':.65,
 'text.color':ink,'axes.labelcolor':ink,'xtick.color':ink,'ytick.color':ink,
 'axes.unicode_minus':False,'pdf.fonttype':42,'svg.fonttype':'path'})

def canvas(height):
    return plt.figure(figsize=(180/25.4,height/25.4))

def heading(fig,x,y,letter,title):
    fig.text(x,y,letter,fontsize=11,weight='bold')
    fig.text(x+.04,y,title,fontsize=9,weight='bold')

def diagram(fig, bounds):
    ax=fig.add_axes(bounds)
    ax.set(xlim=(0,1),ylim=(0,1))
    ax.axis('off')
    return ax

def label(ax,x,y,t,color=ink,size=8,bold=False,ha='center'):
    ax.text(x,y,t,ha=ha,va='center',color=color,fontsize=size,
            weight='bold' if bold else 'normal',linespacing=1.35)

def box(ax,x,y,w,h,t,color=blue,size=8):
    ax.add_patch(FancyBboxPatch((x-w/2,y-h/2),w,h,boxstyle='round,pad=0.005,rounding_size=0.012',
                                ec=color,fc=pale[color],lw=.75))
    label(ax,x,y,t,color,size)

def arrow(ax,x,y,x2,y2,color=grey):
    ax.annotate('',(x2,y2),(x,y),arrowprops=dict(arrowstyle='-|>',lw=.85,color=color,
                shrinkA=0,shrinkB=0,mutation_scale=8))

def axis(ax,ylabel,fmt):
    ax.spines[['top','right']].set_visible(False)
    ax.set_ylabel(ylabel,labelpad=5)
    ax.tick_params(length=2.8,width=.65,labelsize=7.5)
    ax.grid(axis='y',color=faint,lw=.55)
    ax.set_axisbelow(True)
    ax.yaxis.set_major_formatter(FormatStrFormatter(fmt))

def save(fig,n):
    dest=root/f'figure-{n}'
    for suffix in ('pdf','svg','png'):
        fig.savefig(dest/f'Figure-{n}.{suffix}',dpi=450,facecolor='white')
    plt.close(fig)

for n in range(4,8):
    (root/f'figure-{n}').mkdir(exist_ok=True)
for n,experiment in [(4,course.e5),(5,course.e6),(6,course.e7)]:
    experiment(root/f'figure-{n}')

e5=pd.read_csv(root/'figure-4/E5-patient-split.csv')
methods=['row_split_leaky','group_split']
assert e5.groupby('method').repeat.nunique().reindex(methods).eq(10).all() and len(e5)==20
fig=canvas(115)
heading(fig,.055,.943,'a','两种划分方式下，同一患者的记录如何分配')
a=diagram(fig,[.097,.585,.856,.300])
for center,title,layout,accent in [
    (.235,'按行划分',[(3,1),(4,0),(1,3)],orange),
    (.765,'按患者划分',[(4,0),(4,0),(0,4)],blue)]:
    label(a,center,.91,title,accent,8.5,True)
    for dx,t in [(-.036,'训练集'),(.124,'验证集')]:
        label(a,center+dx,.69,t,grey,7.5)
    for j,(train,valid) in enumerate(layout):
        y=.51-j*.18
        label(a,center-.19,y,'患者'+'甲乙丙'[j],grey,7.3,ha='left')
        color=accent if train and valid else grey
        for dx,count in [(-.036,train),(.124,valid)]:
            if train and valid:
                a.add_patch(FancyBboxPatch((center+dx-.063,y-.047),.126,.094,
                            boxstyle='round,pad=0.003,rounding_size=.009',fc='none',ec=accent,lw=.64))
            for k in range(count):
                a.add_patch(Rectangle((center+dx+(k-1.5)*.026-.009,y-.024),.018,.048,
                                      fc=color,ec='none',alpha=.83))
a.plot([.50,.50],[.12,.91],color=faint,lw=.75)
b=fig.add_axes([.103,.13,.348,.345])
c=fig.add_axes([.582,.13,.348,.345])
heading(fig,.055,.524,'b','训练集与验证集的患者重叠')
heading(fig,.534,.524,'c','两种划分方式的验证表现')
for ax,col,ylabel,fmt in [(b,'overlap_patients','跨集合患者数','%.0f'),(c,'auc','验证 AUC','%.2f')]:
    axis(ax,ylabel,fmt)
    ax.set(xlim=(-.48,1.48),xticks=[0,1],xticklabels=['按行划分','按患者划分'])
    for j,(method,color) in enumerate(zip(methods,(orange,blue))):
        y=e5.loc[e5.method==method].sort_values('repeat')[col].to_numpy()
        ax.scatter(j+np.linspace(-.15,.10,10),y,s=16,color=color,alpha=.55,linewidths=0,zorder=3)
        ax.scatter(j+.20,y.mean(),s=32,marker='D',color=color,edgecolor='white',linewidth=.6,zorder=4)
b.set(ylim=(-5,100),yticks=[0,25,50,75,100])
c.set(ylim=(0,1.05),yticks=[0,.25,.5,.75,1])
c.axhline(.5,ls=(0,(3,2)),lw=.8,color=grey)
save(fig,4)

e6=pd.read_csv(root/'figure-5/E6-repeated-selection.csv')
assert len(e6)==500 and e6.groupby('candidates').repeat.nunique().eq(100).all()
assert e6.groupby('repeat').apply(lambda d:d.sort_values('candidates').reused_holdout_auc.is_monotonic_increasing,
                                  include_groups=False).all()
m=e6.groupby('candidates')[['reused_holdout_auc','fresh_audit_auc']].mean()
assert list(m.index)==[1,5,20,100,200]
fig=canvas(105)
heading(fig,.055,.917,'a','择优与评价使用的数据')
heading(fig,.435,.917,'b','入选候选在两份数据上的 AUC')
a=diagram(fig,[.051,.15,.334,.677])
for y,t,col in [(.845,'生成随机候选预测\n预测分数与标签无关',grey),
                (.51,'择优留出集 · 80 条记录\n从前 k 个候选中选 AUC 最高者',orange),
                (.175,'新模拟数据 · 400 条记录\n评价同一个入选候选',blue)]:
    box(a,.50,y,.93,.205,t,col,7.4)
for y in (.735,.40):
    arrow(a,.50,y,.50,y-.111)
b=fig.add_axes([.492,.153,.468,.626])
axis(b,'平均 AUC','%.2f')
b.set_xscale('log')
b.set(xlim=(.88,365),ylim=(.455,.71),yticks=[.50,.55,.60,.65,.70])
b.set_xticks(m.index,[str(n) for n in m.index])
b.minorticks_off()
b.set_xlabel('参与择优的候选数',labelpad=6)
b.axhline(.50,ls=(0,(3,2)),color=grey,lw=.75)
for col,color,marker,name,opened in [
    ('reused_holdout_auc',orange,'o','择优留出集',False),
    ('fresh_audit_auc',blue,'s','新模拟数据',True)]:
    b.plot(m.index,m[col],color=color,marker=marker,ms=4.2,mfc='white' if opened else color,
           lw=1.35,label=name)
    b.annotate(f'{m[col].iloc[-1]:.3f}',(200,m[col].iloc[-1]),xytext=(5,4),
               textcoords='offset points',color=color,fontsize=7.1,va='bottom')
b.legend(loc='lower left',bbox_to_anchor=(0,1.015),ncol=2,frameon=False,borderaxespad=0)
save(fig,5)

e7=pd.read_csv(root/'figure-6/E7-domain-shift.csv').pivot(index='model',columns='cohort',values='auc')
assert e7.shape==(2,2) and e7.notna().all().all()
fig=canvas(105)
heading(fig,.055,.917,'a','指标与标签的生成关系')
heading(fig,.492,.917,'b','两个固定模型的跨中心表现')
a=diagram(fig,[.055,.16,.399,.61])
for x,t in [(.48,'原中心'),(.82,'新中心')]:
    label(a,x,.91,t+'（模拟）',grey,7.5,True)
for y,t,vals in [(.66,'疾病指标',['同向 ↑','同向 ↑']),(.37,'中心代理指标',['同向 ↑','反向 ↓'])]:
    label(a,.02,y,t,ink,7.5,ha='left')
    for x,val in zip((.48,.82),vals):
        box(a,x,y,.285,.175,val,blue if val.startswith('同') else orange,8)
label(a,.03,.13,'箭头表示与标签的关联方向',grey,7,ha='left')
b=fig.add_axes([.563,.153,.382,.619])
axis(b,'AUC','%.2f')
b.grid(False)
b.set(xlim=(-.34,1.35),ylim=(-.06,1.06),yticks=[0,.25,.5,.75,1],
      xticks=[0,1],xticklabels=['内部验证','模拟新中心'])
b.axhline(.5,ls=(0,(3,2)),color=grey,lw=.75)
for name,color,marker,title in [
    ('both_markers',orange,'o','含中心代理的双指标模型'),
    ('biological_only',blue,'s','仅用疾病指标模型')]:
    y=e7.loc[name,['internal','shifted_simulated_site']].to_numpy()
    b.plot([0,1],y,color=color,marker=marker,ms=4.5,mfc=color if marker=='o' else 'white',lw=1.4,label=title)
    for x,v in enumerate(y):
        dx=-7 if x==0 else 7
        b.annotate(f'{v:.4f}',(x,v),xytext=(dx,0),textcoords='offset points',color=color,
                   ha='right' if x==0 else 'left',va='center',fontsize=7.2)
b.legend(loc='lower left',bbox_to_anchor=(0,1.015),frameon=False,borderaxespad=0,fontsize=7.2)
save(fig,6)

fig=canvas(110)
heading(fig,.048,.921,'a','按患者划分')
heading(fig,.322,.921,'b','在开发集内分组交叉验证')
heading(fig,.729,.921,'c','重训与评价')
a=diagram(fig,[.047,.098,.909,.745])
a.plot([.269,.269],[.25,.99],color=faint,lw=.75)
a.plot([.726,.726],[.25,.99],color=faint,lw=.75)
box(a,.112,.87,.21,.115,'预测新患者',grey)
box(a,.112,.675,.21,.145,'原始记录按患者归组\n划分在增强之前',blue,7.4)
box(a,.112,.46,.21,.115,'开发集',blue)
box(a,.112,.145,.21,.115,'锁定测试集',grey)
arrow(a,.112,.808,.112,.753)
arrow(a,.112,.597,.112,.523,blue)
a.plot([.112,.000,.000,.112],[.597,.597,.237,.237],color=grey,lw=.82)
arrow(a,.112,.237,.112,.209)
label(a,.112,.333,'按患者划分 · 图 4',grey,7)
arrow(a,.223,.46,.297,.46,blue)
a.plot([.245,.245],[.46,.745],color=blue,lw=.82)
arrow(a,.245,.745,.297,.745,blue)
box(a,.50,.745,.385,.214,'训练折\n数据增强，拟合预处理与模型\n预处理包括标准化与特征选择',blue,7.4)
box(a,.50,.46,.385,.205,'验证折\n应用训练折拟合的变换及模型\n用验证标签计算 AUC',grey,7.4)
arrow(a,.50,.632,.50,.568,blue)
box(a,.50,.255,.385,.105,'汇总各折 AUC，比较模型和参数',blue,7.3)
arrow(a,.50,.351,.50,.312,blue)
label(a,.50,.94,'拟合范围 · 图 3     患者分组 · 图 4',grey,7)
box(a,.86,.75,.245,.125,'确定模型和参数',blue,7.6)
a.plot([.698,.710,.710],[.255,.255,.75],color=blue,lw=.82)
arrow(a,.710,.75,.732,.75,blue)
box(a,.86,.46,.245,.148,'用全部开发集\n重训完整流程',blue,7.6)
arrow(a,.86,.683,.86,.54,blue)
box(a,.86,.145,.245,.115,'锁定测试集评价 1 次',blue,7.5)
arrow(a,.86,.38,.86,.208,blue)
arrow(a,.223,.145,.731,.145,grey)
label(a,.50,.109,'测试集仅进入最终评价 · 图 5',grey,7)
label(a,.50,.015,'若目标包括新中心，另用独立目标中心数据评估 · 图 6',grey,7.1)
save(fig,7)

print('E5\n',e5.groupby('method')[['overlap_patients','auc']].mean().to_string())
print('E6\n',m.to_string())
print('E7\n',e7.to_string())


