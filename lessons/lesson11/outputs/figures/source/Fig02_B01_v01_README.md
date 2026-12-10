# Fig02_B01_v01 复现说明

在课程根目录运行 `python Figure/Source/Fig02_B01_v01.py`。输入为 `data/wdbc.csv` 和课程原脚本 `scripts/run_experiments.py`。绘图脚本仅在运行时指定 CSV 路径，并调用原脚本的 E1。软件版本、字体和文件 SHA-256 见同版本的 settings.json。PNG 和 PDF 输出至 `Figure/Drafts/02`，SVG 输出至 `Figure/Source`。

同版本 E1 目录含课程原始输出。图 A、C 使用 E1-coefficients.csv，图 B 的计数与 E1-comparison.csv 交叉核对。E1-path.csv 留作同一次运行的路径结果。全部数值按原精度保存。

图 2｜不同正则化惩罚下的逻辑回归系数。（A）四种模型在标准化尺度上的 30 个特征系数。近似无惩罚模型与其余三种模型各用一条色标。空心圆表示绝对值不超过 10⁻⁶ 的系数，短线标出平均半径与平均周长。（B）各模型的非零系数数目。（C）平均半径（实心）和平均周长（空心）的带符号系数，两排横轴分别标示各自范围。四个模型均使用同一批 341 条训练样本。
