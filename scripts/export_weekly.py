"""把 docs/report/周志/第NN周.md 汇编成一份 Word 文档。

用法：python scripts/export_weekly.py
产物：docs/report/16篇周志汇编.docx

只处理本项目周志用到的 Markdown 子集：标题、加粗行、有序/无序列表、行内加粗与行内代码。
"""
import os
import re
import glob
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "docs", "report", "周志")
OUT = os.path.join(ROOT, "docs", "report", "16篇周志汇编.docx")


def add_inline(paragraph, text):
    """把 **加粗** 和 `代码` 渲染成不同 run。"""
    parts = re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", text)
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            run = paragraph.add_run(part[2:-2])
            run.bold = True
        elif part.startswith("`") and part.endswith("`"):
            run = paragraph.add_run(part[1:-1])
            run.font.name = "Consolas"
            run.font.size = Pt(9)
            run.font.color.rgb = RGBColor(0x13, 0xB7, 0xA5)
        else:
            paragraph.add_run(part)


def render(doc, md_path, week_no):
    # 周次行（标题已改成文章标题，周次单独标一行）
    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = meta.add_run(f"第 {week_no:02d} 周")
    r.font.size = Pt(10.5)
    r.font.color.rgb = RGBColor(0x90, 0x93, 0x99)

    lines = open(md_path, encoding="utf-8").read().splitlines()
    for raw in lines:
        line = raw.rstrip()
        if not line.strip():
            continue
        if line.startswith("# "):
            p = doc.add_heading(line[2:].strip(), level=1)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif line.startswith("## "):
            doc.add_heading(line[3:].strip(), level=2)
        elif line.startswith("**") and line.endswith("**") and line.count("**") == 2:
            p = doc.add_paragraph()
            r = p.add_run(line[2:-2])
            r.bold = True
        elif re.match(r"^\d+\.\s", line):
            p = doc.add_paragraph(style="List Number")
            add_inline(p, re.sub(r"^\d+\.\s", "", line))
        elif line.startswith("- "):
            p = doc.add_paragraph(style="List Bullet")
            add_inline(p, line[2:])
        else:
            p = doc.add_paragraph()
            p.paragraph_format.first_line_indent = Pt(21)
            add_inline(p, line)
        # 正文统一行距与字号
        for run in doc.paragraphs[-1].runs:
            if run.font.size is None:
                run.font.size = Pt(10.5)
    doc.add_page_break()


def main():
    files = sorted(glob.glob(os.path.join(SRC, "第*周.md")))
    if not files:
        raise SystemExit("找不到周志文件：" + SRC)
    doc = Document()
    doc.core_properties.title = "软件工程综合实训周志（16 篇）"
    doc.core_properties.author = "软件工程 232 张伟（2330142026）"
    style = doc.styles["Normal"]
    style.font.name = "宋体"
    style.font.size = Pt(10.5)

    cover = doc.add_paragraph()
    cover.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cover.add_run("\n\n软件工程综合实训周志\n\n慧医数字医疗应用系统\n\n")
    r.bold = True
    r.font.size = Pt(20)
    info = doc.add_paragraph()
    info.alignment = WD_ALIGN_PARAGRAPH.CENTER
    info.add_run("专业班级：软件工程 232\n学    号：2330142026\n姓    名：张伟\n指导教师：（由学院填写）\n")
    doc.add_page_break()

    for i, f in enumerate(files, start=1):
        render(doc, f, i)
    doc.save(OUT)
    print(f"已生成：{OUT}（{len(files)} 篇）")


if __name__ == "__main__":
    main()
