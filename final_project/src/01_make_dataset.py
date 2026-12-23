"""01 构建 BBBP 建模数据集：RDKit 理化描述符 + Morgan 指纹。

输入: data/raw/{train,valid,test}.csv
输出: data/processed/bbbp_descriptors.csv
      data/processed/bbbp_fingerprints.csv
"""
import os
import numpy as np
import pandas as pd
from rdkit import Chem
from rdkit.Chem import Descriptors, Lipinski, AllChem

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, "data", "raw")
OUT = os.path.join(BASE, "data", "processed")
os.makedirs(OUT, exist_ok=True)

SPLIT_FILES = {"train": "train.csv", "valid": "valid.csv", "test": "test.csv"}
FP_BITS = 1024
FP_RADIUS = 2


def atom_count(mol, symbol):
    return sum(1 for a in mol.GetAtoms() if a.GetSymbol() == symbol)


def halogen_count(mol):
    hal = {"F", "Cl", "Br", "I"}
    return sum(1 for a in mol.GetAtoms() if a.GetSymbol() in hal)


def desc_row(mol):
    return {
        "MolWt": Descriptors.MolWt(mol),
        "MolLogP": Descriptors.MolLogP(mol),
        "MolMR": Descriptors.MolMR(mol),
        "TPSA": Descriptors.TPSA(mol),
        "LabuteASA": Descriptors.LabuteASA(mol),
        "NumHDonors": Lipinski.NumHDonors(mol),
        "NumHAcceptors": Lipinski.NumHAcceptors(mol),
        "NumRotatableBonds": Lipinski.NumRotatableBonds(mol),
        "NumAromaticRings": Lipinski.NumAromaticRings(mol),
        "NumAliphaticRings": Lipinski.NumAliphaticRings(mol),
        "NumSaturatedRings": Lipinski.NumSaturatedRings(mol),
        "RingCount": Descriptors.RingCount(mol),
        "HeavyAtomCount": Lipinski.HeavyAtomCount(mol),
        "NHOHCount": Lipinski.NHOHCount(mol),
        "NOCount": Lipinski.NOCount(mol),
        "FractionCSP3": Lipinski.FractionCSP3(mol),
        "BalabanJ": Descriptors.BalabanJ(mol),
        "BertzCT": Descriptors.BertzCT(mol),
        "NumN": atom_count(mol, "N"),
        "NumO": atom_count(mol, "O"),
        "NumS": atom_count(mol, "S"),
        "NumHalogen": halogen_count(mol),
        "NumChiralCenters": len(Chem.FindMolChiralCenters(mol, includeUnassigned=True)),
        "NumValenceElectrons": Descriptors.NumValenceElectrons(mol),
        "MaxPartialCharge": Descriptors.MaxPartialCharge(mol),
        "MinPartialCharge": Descriptors.MinPartialCharge(mol),
        "NumHeteroatoms": Lipinski.NumHeteroatoms(mol),
        "NumBridgeheadAtoms": Descriptors.NumBridgeheadAtoms(mol),
        "Kappa1": Descriptors.Kappa1(mol),
    }


def morgan_fp(mol):
    fp = AllChem.GetMorganFingerprintAsBitVect(mol, radius=FP_RADIUS, nBits=FP_BITS)
    return np.array(fp)


def main():
    frames = []
    for split, fn in SPLIT_FILES.items():
        d = pd.read_csv(os.path.join(RAW, fn))
        d["split"] = split
        frames.append(d)
    df = pd.concat(frames, ignore_index=True)

    bad = []
    desc_records = []
    fp_records = []
    for _, r in df.iterrows():
        mol = Chem.MolFromSmiles(r["smiles"])
        if mol is None:
            bad.append((r["name"], r["smiles"]))
            continue
        d = desc_row(mol)
        d["name"] = r["name"]
        d["smiles"] = r["smiles"]
        d["p_np"] = int(r["p_np"])
        d["split"] = r["split"]
        desc_records.append(d)
        fp_records.append([r["name"], int(r["p_np"]), r["split"], *morgan_fp(mol)])

    desc_df = pd.DataFrame(desc_records)
    fp_cols = [f"fp_{i}" for i in range(FP_BITS)]
    fp_df = pd.DataFrame(fp_records, columns=["name", "p_np", "split", *fp_cols])

    desc_df.to_csv(os.path.join(OUT, "bbbp_descriptors.csv"), index=False, encoding="utf-8-sig")
    fp_df.to_csv(os.path.join(OUT, "bbbp_fingerprints.csv"), index=False, encoding="utf-8-sig")

    print("rows:", len(df), "parsed:", len(desc_df), "invalid:", len(bad))
    if bad:
        print("invalid:", bad)
    print(desc_df.groupby("split")["p_np"].value_counts().unstack(fill_value=0))
    print("descriptor missing:", int(desc_df.isna().sum().sum()))
    print("descriptor columns:", len(desc_df.columns) - 4)


if __name__ == "__main__":
    main()
