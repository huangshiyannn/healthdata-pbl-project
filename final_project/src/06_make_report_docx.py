# -*- coding: utf-8 -*-
"""将论文底稿 markdown 排版为课程论文 Word（三线表、中文字体、图片锚点插入）。"""
import re
from pathlib import Path

from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.opc.part import Part
from docx.opc.packuri import PackURI
from lxml import etree

ASVG_NS = "http://schemas.microsoft.com/office/drawing/2016/SVG/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
IMAGE_RT = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"

ROOT = Path(__file__).resolve().parent.parent
MD = ROOT / "report" / "论文底稿.md"
FIG = ROOT / "outputs" / "figures"
OUT = ROOT / "report" / "BBBP穿透预测_课程论文.docx"

# 表号 -> (图片文件名, 图题) ；图紧跟对应表格之后
FIG_MAP = {
    1: [("fig1_dataset.png", "图 1 各划分样本数与标签构成。A 各集合样本数分组柱状；B 各集合标签占比堆叠横条。")],
    2: [("fig2_boxplot.png", "图 2 穿透组与不穿透组主要描述符箱线图。A 氢键供体数；B 拓扑极性表面积（Å²）；C NH/OH 基团数；D 氧原子数；E N/O 原子数；F 杂原子数。"),
        ("fig3_corr_effect.png", "图 3 描述符相关结构与组间效应量。A 29 个理化描述符 Pearson 相关热图；B 组间 Cliff's δ 效应量条形。")],
    4: [("fig4_performance.png", "图 4 各模型 ROC 曲线与主要指标对比。A 验证集 ROC-AUC 前六配置的 ROC 曲线（图例 AUC 为测试集值）；B 测试集 ROC-AUC 前八配置的主要评价指标分组柱状。")],
    6: [("fig5_stability_threshold.png", "图 5 特征稳定性、模型排名对照与决策阈值敏感性。A 特征进入前十的重抽样频率；B 逻辑回归与随机森林平均排名对照散点（Spearman 相关）；C 测试集全阈值下敏感度与特异度描述性曲线，验证集所选阈值见表 7。")],
}
WIDE_FIG = {"fig2_boxplot.png", "fig3_corr_effect.png",
            "fig4_performance.png", "fig5_stability_threshold.png"}

CN_SONG = "宋体"
CN_HEI = "黑体"
CN_FANG = "仿宋"
EN_FONT = "Times New Roman"


def set_run(run, cn=CN_SONG, en=EN_FONT, size=10.5, bold=False, color=(0, 0, 0)):
    run.font.name = en
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor(*color)
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), cn)
    rfonts.set(qn("w:ascii"), en)
    rfonts.set(qn("w:hAnsi"), en)


def clear_bold_md(text):
    return text.replace("**", "")


CITE_RE = re.compile(r"\[(\d+(?:[,\-–]\d+)*)\]")


def add_citation_runs(p, text, cn=CN_SONG, size=10.5, bold=False):
    """普通文本按段写入，[n]/[n,m] 形式的引用编号设为上标。"""
    text = clear_bold_md(text)
    pos = 0
    for m in CITE_RE.finditer(text):
        if m.start() > pos:
            r = p.add_run(text[pos:m.start()])
            set_run(r, cn=cn, size=size, bold=bold)
        r = p.add_run("[" + m.group(1) + "]")
        set_run(r, cn=cn, size=size, bold=bold)
        r.font.superscript = True
        pos = m.end()
    if pos < len(text):
        r = p.add_run(text[pos:])
        set_run(r, cn=cn, size=size, bold=bold)


def add_body_paragraph(doc, text, indent=True, size=10.5, cn=CN_SONG, bold=False,
                       align=WD_ALIGN_PARAGRAPH.JUSTIFY, line=1.5):
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.line_spacing = line
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    if indent:
        pf.first_line_indent = Pt(size * 2)
    add_citation_runs(p, text, cn=cn, size=size, bold=bold)
    return p


def add_heading(doc, text, level):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    if level == 1:
        pf.space_before = Pt(12)
        pf.space_after = Pt(6)
        size = 12
    else:
        pf.space_before = Pt(6)
        pf.space_after = Pt(3)
        size = 10.5
    run = p.add_run(clear_bold_md(text))
    set_run(run, cn=CN_HEI, size=size, bold=True)
    return p


def set_table_borders(table, header_rows=1):
    tbl = table._tbl
    tblPr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge, val, sz in [("top", "single", 12), ("bottom", "single", 12),
                          ("left", "none", 0), ("right", "none", 0),
                          ("insideH", "none", 0), ("insideV", "none", 0)]:
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), val)
        e.set(qn("w:sz"), str(sz))
        e.set(qn("w:space"), "0")
        e.set(qn("w:color"), "000000")
        borders.append(e)
    tblPr.append(borders)
    for r in table.rows[:header_rows]:
        for cell in r.cells:
            tc = cell._tc
            tcPr = tc.get_or_add_tcPr()
            tcb = OxmlElement("w:tcBorders")
            bottom = OxmlElement("w:bottom")
            bottom.set(qn("w:val"), "single")
            bottom.set(qn("w:sz"), "4")
            bottom.set(qn("w:space"), "0")
            bottom.set(qn("w:color"), "000000")
            tcb.append(bottom)
            tcPr.append(tcb)


def fill_table(doc, rows):
    ncol = max(len(r) for r in rows)
    table = doc.add_table(rows=len(rows), cols=ncol)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    for i, row in enumerate(rows):
        for j in range(ncol):
            cell = table.cell(i, j)
            cell.text = ""
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.0
            if j == 0:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            val = row[j] if j < len(row) else ""
            run = p.add_run(clear_bold_md(val))
            set_run(run, cn=CN_SONG, size=9, bold=(i == 0))
    set_table_borders(table)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(0)
    return table


def add_figure(doc, fname, caption):
    width = Cm(15) if fname in WIDE_FIG else Cm(13.5)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run()
    run.add_picture(str(FIG / fname), width=width)
    svg_path = FIG / fname.replace(".png", ".svg")
    if svg_path.exists():
        svg_part = Part(
            PackURI("/word/media/" + svg_path.name),
            "image/svg+xml", svg_path.read_bytes(), doc.part.package)
        svg_rId = doc.part.relate_to(svg_part, IMAGE_RT)
        blip = run._r.findall('.//{%s}blip' % A_NS)[0]
        svg_el = etree.SubElement(blip, "{%s}svgBlip" % ASVG_NS)
        svg_el.set("{%s}embed" % R_NS, svg_rId)
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_before = Pt(0)
    cap.paragraph_format.space_after = Pt(6)
    run = cap.add_run(caption)
    set_run(run, cn=CN_HEI, size=9, bold=True)


def parse_table_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def is_separator(row):
    return all(re.fullmatch(r":?-{2,}:?", c or "---") for c in row)


def main():
    lines = MD.read_text(encoding="utf-8").splitlines()
    elements = []
    i = 0
    pending_title = None
    while i < len(lines):
        line = lines[i].rstrip()
        if not line.strip():
            i += 1
            continue
        if line.startswith("# "):
            elements.append(("title", line[2:].strip()))
        elif line.startswith("## "):
            elements.append(("h1", line[3:].strip()))
        elif line.startswith("### "):
            elements.append(("h2", line[4:].strip()))
        elif re.match(r"^\*\*表 \d+", line) or (re.match(r"^\*\*B\.\d", line) and line.strip().endswith("**")):
            pending_title = clear_bold_md(line)
        elif line.lstrip().startswith("|"):
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                row = parse_table_row(lines[i])
                if not is_separator(row):
                    rows.append(row)
                i += 1
            elements.append(("table_block", pending_title, rows))
            pending_title = None
            continue
        elif line.startswith("**关键词**"):
            elements.append(("kw", clear_bold_md(line)))
        elif re.match(r"^\d+\.\s", line):
            elements.append(("list", clear_bold_md(line)))
        else:
            elements.append(("para", line))
        i += 1

    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.5)
    sec.bottom_margin = Cm(2.5)
    sec.left_margin = Cm(2.5)
    sec.right_margin = Cm(2.5)

    normal = doc.styles["Normal"]
    normal.font.name = EN_FONT
    normal.font.size = Pt(10.5)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), CN_SONG)

    footer_p = sec.footer.paragraphs[0]
    footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer_p.add_run()
    fld1 = OxmlElement("w:fldChar"); fld1.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve"); instr.text = "PAGE"
    fld2 = OxmlElement("w:fldChar"); fld2.set(qn("w:fldCharType"), "end")
    run._r.append(fld1); run._r.append(instr); run._r.append(fld2)
    set_run(run, cn=CN_SONG, size=9)

    in_refs = False
    for el in elements:
        kind = el[0]
        if kind == "title":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(10)
            run = p.add_run(clear_bold_md(el[1]))
            set_run(run, cn=CN_HEI, size=18, bold=True)
            ap = doc.add_paragraph()
            ap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            ap.paragraph_format.space_after = Pt(2)
            ar = ap.add_run("作者：黄诗妍　学号：32320232203033")
            set_run(ar, cn=CN_SONG, size=10.5)
            cp = doc.add_paragraph()
            cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            cp.paragraph_format.space_after = Pt(10)
            cr = cp.add_run("厦门大学药学院 2023 级药学专业　课程：健康大数据与生物医药实践")
            set_run(cr, cn=CN_SONG, size=9)
        elif kind == "h1":
            in_refs = el[1].startswith("参考文献")
            add_heading(doc, el[1], 1)
        elif kind == "h2":
            add_heading(doc, el[1], 2)
        elif kind == "kw":
            p = doc.add_paragraph()
            p.paragraph_format.line_spacing = 1.5
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            label, _, rest = el[1].partition("：")
            r1 = p.add_run(label + "：")
            set_run(r1, cn=CN_HEI, size=9, bold=True)
            r2 = p.add_run(rest)
            set_run(r2, cn=CN_FANG, size=9)
        elif kind == "table_block":
            title, rows = el[1], el[2]
            if title:
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(6)
                p.paragraph_format.space_after = Pt(2)
                run = p.add_run(title)
                set_run(run, cn=CN_HEI, size=9, bold=True)
            fill_table(doc, rows)
            m = re.search(r"表 (\d+)", title or "")
            num = int(m.group(1)) if m else None
            for fname, caption in FIG_MAP.get(num, []):
                add_figure(doc, fname, caption)
        elif kind == "list":
            add_body_paragraph(doc, el[1], indent=True)
        elif kind == "para":
            if in_refs:
                p = doc.add_paragraph()
                pf = p.paragraph_format
                pf.line_spacing = 1.0
                pf.space_before = Pt(0)
                pf.space_after = Pt(2)
                pf.left_indent = Pt(21)
                pf.first_line_indent = Pt(-21)
                run = p.add_run(clear_bold_md(el[1]))
                set_run(run, cn=CN_SONG, size=9)
            else:
                add_body_paragraph(doc, el[1])

    doc.save(OUT)
    print("saved:", OUT)


if __name__ == "__main__":
    main()
