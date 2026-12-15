"""修复集中实训报告的表格割裂问题。

原因：相邻 <w:tbl> 之间没有 <w:p> 时，Word/WPS 打开会自动把表格合并成一张，
长摘要行再被分页切开。本脚本为任意版本补上分隔段落，并给周志表加防拆属性。

用法：python scripts/fix_training_layout.py [输入.docx] [输出.docx]
默认从交付包 01-报告 里取完好版本，写回 docs/report/ 下的正式文件。
"""
import io
import os
import sys
import zipfile

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.table import Table

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZIP = os.path.join(ROOT, "docs", "report", "软件工程232+2330142026+张伟.zip")
DEFAULT_IN = None  # None 表示从交付包读取
DEFAULT_OUT = os.path.join(ROOT, "docs", "report", "专业实训（集中）报告-软件工程232-2330142026-张伟.docx")


def is_week_table(tbl, parent):
    try:
        t = Table(tbl, parent)
        return len(t.rows) == 4 and len(t.columns) == 4
    except Exception:
        return False


def harden(t):
    """只禁止行内跨页拆分，不绑定整表（keepNext 会产生空白页）。"""
    for row in t.rows:
        trPr = row._tr.get_or_add_trPr()
        for h in list(trPr.findall(qn("w:trHeight"))):
            trPr.remove(h)
        if trPr.find(qn("w:cantSplit")) is None:
            trPr.append(OxmlElement("w:cantSplit"))


def main():
    inp = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_IN
    out = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_OUT

    if inp is None:
        with zipfile.ZipFile(ZIP) as z:
            name = [n for n in z.namelist() if "01-报告" in n and "专业实训（集中）" in n][0]
            doc = Document(io.BytesIO(z.read(name)))
    else:
        doc = Document(inp)

    body = doc.element.body
    # 1) 相邻表格之间补空段落（Word 合并表格的根因）
    inserted = 0
    children = list(body)
    for i in range(len(children) - 1):
        if children[i].tag == qn("w:tbl") and children[i + 1].tag == qn("w:tbl"):
            sep = OxmlElement("w:p")
            children[i].addnext(sep)
            children.insert(i + 1, sep)
            inserted += 1

    # 2) 周志表加 cantSplit + keepNext
    hardened = 0
    for el in list(body):
        if el.tag == qn("w:tbl") and is_week_table(el, doc.tables[0]._parent):
            harden(Table(el, doc.tables[0]._parent))
            hardened += 1

    # 2.5) 每张周志表从新页开始（一周一页），彻底避免一张表被分到两页
    for el in list(body):
        if el.tag != qn("w:tbl") or not is_week_table(el, doc.tables[0]._parent):
            continue
        prev = el.getprevious()
        if prev is None or prev.tag != qn("w:p"):
            prev = OxmlElement("w:p")
            el.addprevious(prev)
        pPr = prev.find(qn("w:pPr"))
        if pPr is None:
            pPr = OxmlElement("w:pPr")
            prev.insert(0, pPr)
        if pPr.find(qn("w:pageBreakBefore")) is None:
            pPr.insert(0, OxmlElement("w:pageBreakBefore"))

    # 3) 清理：连续空段落只留一个；删掉模板遗留的末尾分页符段
    removed_empty = 0
    removed_break = 0
    kids = list(body)
    for el in kids:
        if el.tag == qn("w:p"):
            has_page_break = any(x.get(qn("w:type")) == "page" for x in el.iter(qn("w:br")))
            has_text = bool("".join(n.text or "" for n in el.iter(qn("w:t"))).strip())
            if has_page_break and not has_text:
                body.remove(el)
                removed_break += 1
    kids = list(body)
    prev_empty = False
    for el in kids:
        if el.tag == qn("w:p"):
            is_empty = not "".join(n.text or "" for n in el.iter(qn("w:t"))).strip()
            if is_empty and prev_empty:
                body.remove(el)
                removed_empty += 1
                continue
            prev_empty = is_empty
        else:
            prev_empty = False

    doc.save(out)
    print(f"补分隔段落 {inserted} 个，防拆周志表 {hardened} 张，\n清理空段落 {removed_empty} 个、分页符段 {removed_break} 个 -> {out}")


if __name__ == "__main__":
    main()
