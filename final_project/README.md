# 基于分子理化描述符与指纹的血脑屏障穿透性预测

课程：健康大数据与生物医药实践（人工智能与数据科学：生物医药中的方法与实践）
姓名：黄诗妍

## 1. 研究问题

在公开基准数据上，仅凭分子结构（理化描述符、Morgan 指纹）能否对血脑屏障（BBB）穿透做出区分度较好的二分类预测？比较两类特征空间与六类学习方法的表现，考察结构特征的组间差异、跨重采样稳定性与模型间一致性，并在不平衡条件下检验阈值选择与误判类型。本研究为关联与预测分析，不推断因果，结论限于本公开数据集与本划分条件。

## 2. 数据来源与获取

- 数据集：MoleculeNet 中的 BBBP（Blood-Brain Barrier Penetration）二分类基准。
- 原始标签来源：Martins 等 2012 年对 BBB 穿透的贝叶斯建模研究（见论文参考文献 3）。
- 获取方式：经 Hugging Face 公开镜像数据集 `katielink/moleculenet-benchmark` 的 `bbbp` 子集下载，包含 `train.csv`、`valid.csv`、`test.csv` 三个划分文件；经本地 Murcko 骨架核算，三对集合之间仍有共享骨架，未确认该划分满足严格骨架互斥。如镜像不可用，可在 Hugging Face 检索 `moleculenet-benchmark` 或从 MoleculeNet 官方渠道获取同名 BBBP 数据。
- 许可：镜像标注 apache-2.0；本研究仅用于课程方法训练，未上传本人课题的未公开实验数据或其他敏感信息。

### 2.1 字段字典

| 字段 | 含义 |
|---|---|
| name | 化合物名称或编号 |
| smiles | 分子结构 SMILES 字符串 |
| p_np | 标签，1 = 可穿透 BBB，0 = 不可穿透 |
| split | 集合划分：train / valid / test |

### 2.2 样本规模

原始记录共 2038 条。经 RDKit 解析 SMILES 后，7 条因结构写法无法解析而剔除，最终纳入 2031 个分子。

| 集合 | 样本数 | 穿透(1) | 不穿透(0) | 正例比例 |
|---|---:|---:|---:|---:|
| 训练集 | 1634 | 1286 | 348 | 78.7% |
| 验证集 | 205 | 145 | 60 | 70.7% |
| 测试集 | 192 | 122 | 70 | 63.5% |
| 合计 | 2031 | 1553 | 478 | 76.5% |

## 3. 目录结构与提交材料对照

```
final_project/
├── data/
│   ├── raw/                 # 原始 train/valid/test CSV
│   └── processed/           # 描述符与指纹数据集
├── src/                     # 分析与排版脚本（按编号顺序运行）
│   ├── 01_make_dataset.py
│   ├── 02_eda.py
│   ├── 03_models.py
│   ├── 04_reliability.py
│   ├── 05_threshold.py
│   ├── 06_make_report_docx.py
│   ├── 07_upload_media.py
│   ├── 08_composite_figures.py
│   └── 09_scaffold_check.py
├── outputs/
│   ├── figures/             # 论文组图 1–5（PNG + SVG）
│   └── tables/              # 论文各结果表（CSV，数值以此为准）
├── report/
│   ├── 黄诗妍期末课程论文.docx   # 完整论文 Word
│   ├── 黄诗妍期末课程论文.pdf    # 完整论文 PDF
│   ├── 论文底稿.md              # 论文 Markdown 底稿
│   └── BBBP_参考文献.ris        # 参考文献导出
├── slides/
│   └── BBBP_课程汇报V6.pptx     # 课堂汇报 PPT
├── requirements.txt
├── requirements-lock.txt    # 实际环境全量版本导出留痕
└── README.md
```

对照课程最终提交清单：

| 提交项 | 位置 |
|---|---|
| 1. 完整论文：Word 和 PDF 各一份 | `report/黄诗妍期末课程论文.docx`、`report/黄诗妍期末课程论文.pdf` |
| 2. 数据或数据获取说明 | `data/`（原始与处理后数据）、本 README 第 2 节字段字典与获取方式；论文附录 B 为数据字典与复现说明 |
| 3. 课堂汇报 PPT | `slides/BBBP_课程汇报V6.pptx` |
| 4. AI 使用与核验说明 | 论文附录 A（已纳入论文） |
| 5. 所有材料放入本人 git repo | 即本仓库 `final_project/` 目录 |

## 4. 环境与依赖

Python 3.13.16；直接依赖见 `requirements.txt`，本地 venv 全量版本（含间接依赖）导出留痕见 `requirements-lock.txt`：

```
numpy==2.5.5
pandas==2.3.3
scipy==1.18.1
scikit-learn==1.8.0
rdkit==2026.9.3
matplotlib==3.11.2
seaborn==0.13.2
python-docx==1.2.0
lxml==6.2.1
```

安装：`python -m pip install -r requirements.txt`

脚本内项目根路径由 `__file__` 相对定位，不依赖本机绝对路径，在其他机器复现时直接按目录运行即可。

## 5. 复现步骤

1. 将原始三个划分 CSV 置于 `data/raw/`；
2. 运行 `src/01_make_dataset.py`，生成描述符与指纹数据集到 `data/processed/`；
3. 运行 `src/02_eda.py`，完成探索性分析与组间检验，输出描述符比较表；
4. 运行 `src/03_models.py`，完成建模、五折交叉验证与锁定测试集评价，输出指标表与全量测试概率；
5. 运行 `src/04_reliability.py`，完成自助区间、特征稳定性与误差分析，输出稳定性表；
6. 运行 `src/05_threshold.py`，完成阈值对照，输出阈值指标表；
7. 运行 `src/09_scaffold_check.py`，核算三集合 Murcko 骨架共享情况；
8. 运行 `src/08_composite_figures.py`，由结果表汇总生成论文组图 1–5；
9. 运行 `src/06_make_report_docx.py`，由底稿生成论文 Word。

## 6. 可靠性与合规说明

- 标准化等预处理参数仅在训练折拟合，测试集不参与特征选择、调参与阈值确定；测试集在最终评价前保持锁定。
- 对代表模型做 2000 次测试集自助重抽样估计 95% 区间；训练集 100 次自助重抽样考察特征稳定性；误判样本逐一核查。
- 论文中的数值与 `outputs/tables/` 下 CSV 一一对应；参考文献逐条检索核验，未采用未经核实的引用。
- 本研究使用公开基准数据，不包含本人课题样品的实测性质，结果不外推至临床部署或个体风险判断。
