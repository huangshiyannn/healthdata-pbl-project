# Lesson 11：正则化与验证策略（WDBC）

## 研究问题
内部高分能否说明模型会在新患者中稳定工作？本课沿课件主线比较 L1、L2、Elastic Net 与正则化强度对系数结构和预测表现的影响，区分「参与挑选的交叉验证得分」与「嵌套交叉验证的外层评价」，并在固定阈值指标、bootstrap 区间与校准图上补充 AUC 之外的证据。

## 不能回答的问题（边界）
- WDBC 为课程公开样本记录，缺少患者分组与中心字段，分析以样本行为单位；结论只限于本数据与本划分下的方法比较，不支持临床部署或个体风险判断。
- 校准分析基于开发集 455 例的五折留出预测，部分概率分箱样本量很少，单个分箱偏差易受样本构成影响。
- 现有结果均来自同一数据来源，不能回答不同中心或后续时期的泛化表现；外部验证尚未完成。

## 目录说明
| 路径 | 内容 |
|---|---|
| `data/` | WDBC 公开数据（`wdbc.csv`）及字段、来源、边界说明；`manifest.json` 记录种子与版本 |
| `src/` | 实验脚本 `run_experiments.py`、课件生成 `build_slides.py`、表格重建 `build_tables.py` 与 `requirements.txt` |
| `outputs/figures/final/` | 终稿 7 张图（PNG/PDF） |
| `outputs/figures/source/` | 绘图脚本、SVG、设置 JSON、复现说明与各图配套结果 CSV |
| `outputs/tables/` | 正文三张 Markdown 表格（表 1–3） |
| `report/` | 研究报告定稿（docx/pdf）与完整稿 Markdown |
| `materials/` | 学生工作单、教师参考、课程计划、实验设计、报告模板与启动课件 |
| `learning-materials/` | 本课自学参考视频与文章清单 |

## 复现步骤
1. 安装依赖：
   ```powershell
   python -m pip install -r src/requirements.txt
   ```
2. 运行全部实验（结果写入临时目录 `.tmp/lesson12/default/`，不覆盖定稿 `outputs/`）：
   ```powershell
   python src/run_experiments.py
   ```
3. 只跑单个实验：
   ```powershell
   python src/run_experiments.py --experiment E1
   ```
4. 重建正文表格（沿用归档结果）：
   ```powershell
   python src/build_tables.py
   ```

## 证据链示例
- 结论：L1 把部分系数压为零（稀疏），L2 收缩全部系数幅度；近似无惩罚模型系数偏大。
- 输出：`outputs/figures/source/Fig02_B01_v01_E1/E1-comparison.csv`、`E1-coefficients.csv`、`E1-path.csv`。
- 代码：`src/run_experiments.py` 的 `e1()`。
- 数据：`data/wdbc.csv`（30 个细胞核特征）与 `data/README.md` 字段说明。

## 关键对照结果（定稿报告）
| 实验 | 对照 | 结果 |
|---|---|---|
| E1 锁定测试 | 近似无惩罚 / L1 / L2 / Elastic Net | AUC 0.9828 / 0.9960 / 0.9954 / 0.9967；非零系数 30 / 14 / 30 / 25 |
| E2 调参评价 | 普通五折选参 vs 嵌套交叉验证 | 五折选中 L2 C=1，均值 0.9958（sd 0.0052）；外层均值 0.9916（sd 0.0057），五轮选出五种配置 |
| E3 阈值与区间 | 固定 L2（C=1）锁定测试 114 例 | AUC 0.995（95% CI 0.985–1.000）；敏感度 0.952（0.875–1.000）；特异度 0.986（0.952–1.000）；TP40 / FP1 / TN71 / FN2 |
| E3 校准 | 三种 L2 强度（开发集五折预测） | Brier：近似无惩罚 0.039、C=1 为 0.019、C=0.01 为 0.047 |
