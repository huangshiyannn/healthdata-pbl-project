# Fig06_B01_v01 复现说明

在课程根目录运行 `python Figure/Source/Fig06_B01_v01.py`。输入为图 5 同批的 `Figure/Source/Fig05_B01_v01_E3/E3-calibration.csv`，校验值与绘图环境见同版 settings.json。若需从 WDBC CSV 重算校准表，先运行 `python Figure/Source/Fig05_B01_v01.py`。图 6 的 PDF 和 PNG 位于 `Figure/Drafts/06`，SVG 位于 `Figure/Source`。

上排以 mean_probability 与 observed_fraction 定位非空箱。下排以 lower、upper 和 n 绘制计数。候选设置内核对样本总数、阳性总数和逐箱观察比例，AUC 与 Brier 直接读取 E3 原始输出。
