# 数据说明

## wdbc.csv（真实公开数据，本课默认）

Breast Cancer Wisconsin (Diagnostic)，由 sklearn 内置版本导出：569 条乳腺肿块细针穿刺图像的细胞核特征记录，30 个连续特征，恶性 212 条、良性 357 条。一行是一份样本，不是一个细胞。表中没有患者分组或中心字段。

- `sample_id`：课程生成的编号，不作为特征。
- `malignant`：1 = 恶性（与 sklearn 原标签方向相反）。
- `split`：随数据附带的旧分层划分列，本课实验不使用；脚本按 `SEED=42` 重新划分。
- 其余 30 列（`mean_*`、`*_error`、`worst_*`）为特征，定义见 sklearn 数据说明。

### 本课划分（SEED=42，按标签分层）

| 集合 | 样本数 | 用途 |
|---|---:|---|
| 训练集 | 341 | 拟合模型与折内预处理 |
| 验证集 | 114 | 开发过程中读表现、比较候选配置 |
| 锁定测试集 | 114 | 最终评价，不参与选参与预处理拟合 |

来源：https://archive.ics.uci.edu/dataset/17/breast+cancer+wisconsin+diagnostic （DOI 10.24432/C5DW2B，CC BY 4.0；Wolberg、Street、Mangasarian）。sklearn 加载说明：https://scikit-learn.org/stable/modules/generated/sklearn.datasets.load_breast_cancer.html 。

## 备选数据：Golub 白血病表达谱

第 3、4、6 课使用过的白血病表达谱：72 份样本（ALL 47 / AML 25）× 7129 个探针，典型的“样本少、特征多”。学生可换用此数据按同样问题重做 E1–E3；脚本默认不读取，来源与字段说明见该课程目录下的 `README.md`。

## 边界

- 本课各项评价均来自 WDBC，数据表缺少患者分组与中心信息，结果只支持同一数据来源内的方法与验证策略比较。
- 不据此推断跨中心或后续时期的泛化表现，外部验证尚未完成。
