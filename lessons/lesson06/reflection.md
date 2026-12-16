# 项目反思（lesson06）

## 尝试过但失败 / 走不通的方案
- 早期直接在症状特征上跑 Bernoulli 朴素贝叶斯，未检查特征冗余与重复样本，指标受重复/相似向量影响；后冻结六特征分析口径，单独做重复样本对照实验，并把训练/验证/锁定测试集分开评价。
- 曾把概率输出当成校准良好的诊断概率，对照校准曲线后在报告中明确：朴素贝叶斯的条件独立假设并不严格成立，概率只作方法演示。

## 修改与理由
- 将数据准备、工具函数、分析 notebook 分离到 `src/`，指标表、预测表、阈值与校准图归入 `outputs/`，使每个评价结果都能回溯到对应脚本与输入特征。
- 锁定测试集仅在协议确定后评价一次，避免反复看测试集调参造成泄漏。

## 证据链自检
- 报告结论 → outputs → src → data：已打通。诊断表现与阈值/校准结论对应 `outputs/` 中指标表、预测表与 `fig1–fig3`，代码为 `src/naive-bayes-lab.ipynb`、`src/prepare_data.py`、`src/lab_utils.py`，输入为 `data/` 下炎症/肾病数据与字段说明。
- 是否存在只放截图、无源文件的图：否，图均由脚本生成。

## 局限与下一步
- 教学数据为小样本二分类，特征间条件独立假设并不严格成立；结果不支持临床诊断部署，也不外推到其他人群。
- 本研究不能回答的问题：不能证明模型可用于真实临床筛查，也不能比较在更大人群上的稳健性。
- 后续可改进方向：加入特征冗余与条件依赖的量化诊断，尝试概率校准方法，并在独立样本上复核阈值稳定性。

## 干净环境复现记录
- 环境：隔离 Python 3.13 虚拟环境，安装 numpy/pandas/scikit-learn/matplotlib/ipykernel，未复用本机已有包；绘图使用无头 Agg 后端。
- 已跑通：`src/naive-bayes-lab.ipynb` 顺序执行 A–C 与迁移标签对照。训练 72（阴性 37/阳性 35）、验证 24（12/12）；验证集 Bernoulli NB 在 0.5 阈值下 accuracy/sensitivity/specificity/AUC 均为 1.0（brier 0.0118、log_loss 0.0872），与归档 `metrics_train_validation_frozen.csv` 一致；额外复制 5 份腰痛副本后 accuracy 0.75、sensitivity 0.5833、specificity 0.9167、AUC 0.9653，与 `duplicate_lumbar_validation_metrics.csv` 一致；手算后验 0.9866 与 sklearn 概率吻合。
- 失败点与处理：入库时数据被平铺在 `data/`、notebook 仍引用旧 `scripts/` 目录；已将训练/验证/测试特征归入 `data/student/`、标签与清单归入 `data/teacher/`，并把 notebook 的仓库定位与 `src` 入路径对齐。锁定测试段按教学流程保持关闭（`OPEN_LOCKED_TEST=False`），未读取测试标签。

## 同伴复现记录
- 复现人 / 日期：____（待同伴回填）
- 是否在另一台电脑跑通：____（待同伴回填）
- 失败点与处理：____（待同伴回填）
