# Fig04_B01_v01 复现说明

从课程根目录运行 `python Figure/Source/Fig04_B01_v01.py`。脚本读取 `data/wdbc.csv`，调用原课程脚本 `scripts/run_experiments.py` 的 E2 并使用其默认候选网格。运行设置、软件版本和输入输出 SHA-256 见同版 settings.json。

E2 子目录保留原始输出。面板 A 示意一个外层轮次。面板 B 取 E2-cv-grid.csv 的均值、样本标准差和选中标记，黑色外圈标出选中配置。面板 C 取 E2-nested-folds.csv 的逐折 AUC 与模型配置，竖虚线标示外层均值。PNG 与 PDF 输出至 Figure/Drafts/04，SVG 输出至 Figure/Source。
