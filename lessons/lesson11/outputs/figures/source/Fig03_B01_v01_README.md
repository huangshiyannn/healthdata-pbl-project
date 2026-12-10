# Fig03_B01_v01 复现说明

在课程根目录运行 `python Figure/Source/Fig03_B01_v01.py`。输入为 `Figure/Source/Fig02_B01_v01_E1/E1-path.csv`，图 2 与图 3 使用同一次 E1 计算。脚本同时读取 `E1-comparison.csv`，核对 L1、L2 在 C=1 时的非零系数数目和平均绝对系数。输入校验值与绘图环境见同版本 settings.json。需要从原始课程数据复算时，先运行 `python Figure/Source/Fig02_B01_v01.py`。

A、B、C 分别读取 nonzero、mean_abs_coefficient 和 validation_auc。图中短竖虚线标出 C=1。C 的内嵌图放大高 AUC 区间，显示 C≥0.01 的候选设置。主图保留全部候选点。
