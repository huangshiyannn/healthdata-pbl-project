# Lesson 10：欠拟合与过拟合的识别（WDBC + 受控模拟）

## 研究问题
一个模型在验证集上的高分，有多少是真实泛化、有多少来自评价设计或数据环境？本课用 7 组对照实验（E1–E7）识别欠拟合/过拟合的征兆，定位信息泄露（预处理 fit 范围、特征筛选位置、按行 vs 按患者划分、反复使用同一留出集），并区分过拟合与跨中心分布变化。

## 不能回答的问题（边界）
- WDBC 为课程提供的历史样本记录，缺少患者分组与中心字段，分析以样本行为单位；结论只限于本数据与本划分下的方法比较，不支持临床部署或个体风险判断。
- E4、E5、E6、E7 均为受控模拟或随机标签实验，只用于演示泄露与分布变化的机制，不代表真实外部临床验证。
- E7 的新中心是人为反转中心代理指标与标签关系的模拟，不能据此推断真实医院间的泛化表现。

## 目录说明
| 路径 | 内容 |
|---|---|
| `data/` | WDBC 真实数据与两份模拟数据（null-omics、repeated-patients），字段、来源、边界与种子见 `data/README.md`、`data/manifest.json` |
| `src/` | 实验脚本 `run_experiments.py`、各图重绘脚本、课件生成脚本与 `requirements.txt` |
| `outputs/figures/` | 按实验分组的图（PNG/PDF/SVG）与配套结果 CSV；`figure-3-leakage/k5`、`k50` 为特征筛选数敏感性对照 |
| `report/` | 研究报告定稿（docx/pdf）、课程工作单结果表与论文三线表 |
| `materials/` | 学生工作单、实验设计、教师参考、课程计划与启动课件 |

## 复现步骤
1. 安装依赖：
   ```powershell
   python -m pip install -r src/requirements.txt
   ```
2. 运行全部实验（结果默认写到临时目录 `.tmp/lesson11/`，不覆盖定稿 `outputs/`）：
   ```powershell
   python src/run_experiments.py
   ```
3. 只跑单个实验：
   ```powershell
   python src/run_experiments.py --experiment E4
   ```
4. 重绘论文图表（依赖可选绘图环境，缺失时自动跳过校验）：
   ```powershell
   python src/plot_figures_2_3.py
   python src/plot_figures_4_7.py
   python src/plot_figure_5_v2.py
   python src/plot_figures_6_7_v2.py
   ```

## 证据链示例
- 结论：全数据特征筛选会读到验证标签，即使特征与标签完全无关也能得到高分；折内 Pipeline 筛选则回到随机水平。
- 输出：`outputs/figures/figure-3-leakage/E4-feature-selection.csv`（全数据筛选均值 AUC 0.844，折内筛选 0.496）。
- 代码：`src/run_experiments.py` 的 `e4()`、`src/plot_figures_2_3.py`。
- 数据：`data/null-omics.csv`（180 行 × 1000 个独立噪声特征，标签随机）与 `data/README.md` 字段说明。

## 关键对照结果（定稿报告）
| 实验 | 对照 | 结果 |
|---|---|---|
| E1 复杂度 | 决策树深度 2 → 不限 | 训练 AUC 0.967 → 1.000；验证 AUC 0.927 → 0.892 |
| E4 特征筛选泄露 | 全数据筛选 vs 折内筛选 | 平均 AUC 0.844 vs 0.496 |
| E5 划分单位 | 按行划分 vs 按患者划分 | 跨集合重叠 74.9 位患者、AUC 0.987；重叠 0、AUC 0.473 |
| E6 反复择优 | 200 候选择优 | 择优留出集 AUC 0.675；新模拟数据 AUC 0.500 |
| E7 分布变化 | 含中心代理指标模型 | 内部验证 AUC 0.9997 → 新中心 0.0005 |
