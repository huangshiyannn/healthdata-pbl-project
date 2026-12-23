# -*- coding: utf-8 -*-
"""09 骨架核查：按 Murcko 骨架核算三对集合的共享骨架，留存可复现依据。

说明：
- 骨架计算使用 RDKit MurckoScaffold.GetScaffoldForMol，未启用手性编码；
  未做盐形式拆分、互变异构体归一或质子化状态处理（与 01 数据集流程一致）。
- 无环或无支架的分子骨架记为空字符串（""，即空骨架情形）。
- 本脚本只读原始 CSV 与处理后数据，不拟合模型、不改动结果数值。

输入: data/raw/{train,valid,test}.csv
输出: outputs/tables/scaffold_summary.csv      三对集合共享骨架汇总
      outputs/tables/scaffold_shared_list.csv  共享骨架明细（按集合计数）
"""
import os
import pandas as pd
from rdkit import Chem
from rdkit.Chem.Scaffolds import MurckoScaffold

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, "data", "raw")
TAB = os.path.join(BASE, "outputs", "tables")
os.makedirs(TAB, exist_ok=True)

SPLITS = ["train", "valid", "test"]


def scaffold_smiles(smiles):
    """返回 Murcko 骨架 SMILES；无环/无支架记为空串；解析失败记 None。"""
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None
    scaf = MurckoScaffold.GetScaffoldForMol(mol)
    return Chem.MolToSmiles(scaf)


def main():
    frames = {}
    for sp in SPLITS:
        df = pd.read_csv(os.path.join(RAW, f"{sp}.csv"))
        df["scaffold"] = df["smiles"].apply(scaffold_smiles)
        frames[sp] = df

    # 解析失败记录（与 01 数据集剔除口径一致）
    invalid = {sp: int(frames[sp]["scaffold"].isna().sum()) for sp in SPLITS}

    # 每集合：骨架 -> 记录数；空骨架单列
    scaf_records = {}
    summary_rows = []
    for sp in SPLITS:
        d = frames[sp].dropna(subset=["scaffold"])
        counts = d.groupby("scaffold").size()
        scaf_records[sp] = counts
        n_mol = len(d)
        n_scaf = len(counts)
        n_empty = int(counts.get("", 0))
        summary_rows.append({
            "pair": sp,
            "n_molecules": n_mol,
            "n_scaffolds": n_scaf,
            "n_empty_scaffold_records": n_empty,
            "n_invalid_smiles": invalid[sp],
        })

    pairs = [("train", "valid"), ("train", "test"), ("valid", "test")]
    list_rows = []
    for a, b in pairs:
        shared = sorted(set(scaf_records[a].index) & set(scaf_records[b].index))
        shared_nonempty = [s for s in shared if s != ""]
        rec_a = int(scaf_records[a].loc[shared].sum())
        rec_b = int(scaf_records[b].loc[shared].sum())
        summary_rows.append({
            "pair": f"{a}-{b}",
            "n_molecules": "",
            "n_scaffolds": len(shared),
            "n_shared_nonempty": len(shared_nonempty),
            "n_empty_shared": int("" in shared),
            "n_records_in_shared": rec_a + rec_b,
        })
        for s in shared:
            list_rows.append({
                "pair": f"{a}-{b}",
                "scaffold": s if s != "" else "(empty)",
                f"n_{a}": int(scaf_records[a].loc[s]),
                f"n_{b}": int(scaf_records[b].loc[s]),
            })

    pd.DataFrame(summary_rows).to_csv(
        os.path.join(TAB, "scaffold_summary.csv"), index=False, encoding="utf-8-sig")
    pd.DataFrame(list_rows).to_csv(
        os.path.join(TAB, "scaffold_shared_list.csv"), index=False, encoding="utf-8-sig")

    print("=== 骨架核查汇总 ===")
    print(pd.DataFrame(summary_rows).to_string(index=False))
    print(f"\n解析失败 SMILES: {invalid}")


if __name__ == "__main__":
    main()
