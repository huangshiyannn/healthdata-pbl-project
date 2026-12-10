# Fig05_B01_v01 复现说明

从课程根目录运行 `python Figure/Source/Fig05_B01_v01.py`。脚本读取 `data/wdbc.csv`，调用课程原脚本 `scripts/run_experiments.py` 中的 E3。软件版本、分析设置和 SHA-256 见同版 settings.json。

E3 子目录保存原始输出。A 读取 E3-metrics.csv 的混淆计数，并核算敏感度与特异度。B 读取 E3-bootstrap.csv 的点估计和百分位区间，并与 E3-metrics.csv 核对。E3-calibration.csv 保留给图 6。PDF 和 PNG 保存至 Figure/Drafts/05，可编辑 SVG 保存至 Figure/Source。

**图 5｜固定 L2 模型在锁定测试集上的判别表现与不确定性。** 模型采用 C = 1，在 341 条训练样本上拟合，于 114 条锁定测试样本上评价，其中恶性 42 条、良性 72 条。（A）阈值为 0.5 时的混淆矩阵。行表示实际类别，列表示预测类别，格内数字为样本数。（B）ROC AUC、敏感度和特异度的点估计及 95% bootstrap 百分位区间。区间基于测试样本标签与对应预测概率的 2,000 次有效成对重采样。
