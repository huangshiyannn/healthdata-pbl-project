# -*- coding: utf-8 -*-
"""批量上传论文图到当前幻灯片，汇总 file_token 到 tokens.json。"""
import json
import shutil
import subprocess
from pathlib import Path

PID = "Qq9XsBSUDlnw7YdIVlkctpAnnVd"
ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "outputs" / "figures"
OUT = ROOT / "slides" / "tokens.json"

KNOWN = {"fig1_split_label.png": "AEhDbMCFZoZnGQx5aPRcienanxd"}

cli = shutil.which("lark-cli")
if not cli:
    raise SystemExit("lark-cli not found in PATH")

tokens = dict(KNOWN)
for p in sorted(FIG.glob("*.png")):
    if p.name in tokens:
        continue
    rel = f"outputs/figures/{p.name}"
    r = subprocess.run(
        [cli, "slides", "+media-upload", "--file", rel, "--presentation", PID],
        cwd=str(ROOT), capture_output=True, encoding="utf-8", errors="strict",
    )
    if r.returncode != 0:
        print("FAIL", p.name, r.stderr)
        continue
    data = json.loads(r.stdout)
    tokens[p.name] = data["data"]["file_token"]
    print("OK", p.name, data["data"]["file_token"])

OUT.write_text(json.dumps(tokens, ensure_ascii=False, indent=2), encoding="utf-8")
print("saved", OUT)
