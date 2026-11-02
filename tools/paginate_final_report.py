from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import shutil

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt


SOURCE = Path(r"C:\Users\Sid Grey\Downloads\Final_REPORT_Enhanced_Complete.docx")
OUTPUT = Path(r"C:\Users\Sid Grey\Documents\New project\Final_REPORT_Enhanced_Complete_Paginated.docx")


def find_paragraph(doc: Document, exact_text: str) -> int:
    for i, paragraph in enumerate(doc.paragraphs):
        if paragraph.text.strip() == exact_text:
            return i
    raise ValueError(f"paragraph not found: {exact_text}")


def ensure_section_break_before_intro(doc: Document) -> None:
    intro_idx = find_paragraph(doc, "1. INTRODUCTION")
    previous = doc.paragraphs[intro_idx - 1]
    p_pr = previous._p.get_or_add_pPr()
    if p_pr.find(qn("w:sectPr")) is not None:
        return

    final_sect = doc.element.body.find(qn("w:sectPr"))
    if final_sect is None:
        raise RuntimeError("final section properties not found")
    p_pr.append(deepcopy(final_sect))


def clear_footer(footer) -> None:
    for paragraph in footer.paragraphs:
        paragraph.clear()
    if not footer.paragraphs:
        footer.add_paragraph()


def add_page_field(paragraph) -> None:
    run_begin = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    run_begin._r.append(fld_begin)

    run_instr = paragraph.add_run()
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    run_instr._r.append(instr)

    run_sep = paragraph.add_run()
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    run_sep._r.append(fld_sep)

    display = paragraph.add_run("1")
    display.font.size = Pt(10)

    run_end = paragraph.add_run()
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run_end._r.append(fld_end)


def set_page_numbering(section, fmt: str | None = None, start: int | None = None) -> None:
    sect_pr = section._sectPr
    pg_num = sect_pr.find(qn("w:pgNumType"))
    if pg_num is None:
        pg_num = OxmlElement("w:pgNumType")
        sect_pr.append(pg_num)
    if fmt is not None:
        pg_num.set(qn("w:fmt"), fmt)
    if start is not None:
        pg_num.set(qn("w:start"), str(start))
    elif qn("w:start") in pg_num.attrib:
        del pg_num.attrib[qn("w:start")]


def apply_footers(doc: Document) -> None:
    # After splitting before Chapter 1, sections 0-3 are front matter and
    # section 4 is the main report body.
    for idx, section in enumerate(doc.sections):
        section.footer.is_linked_to_previous = False
        section.different_first_page_header_footer = False
        set_page_numbering(section, fmt="lowerRoman" if idx < 4 else "decimal", start=1 if idx in (0, 4) else None)
        clear_footer(section.footer)
        paragraph = section.footer.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_page_field(paragraph)


def update_front_page_reference_tables(doc: Document) -> None:
    # Existing list-of-figures/list-of-tables values used physical page numbers.
    # With eight Roman-numbered front-matter pages, body references restart at 1,
    # so the displayed reference equals old physical page minus 8.
    for table_idx in (0, 1):
        table = doc.tables[table_idx]
        for row in table.rows[1:]:
            cell = row.cells[-1]
            text = cell.text.strip()
            if not text.isdigit():
                continue
            new_value = str(max(1, int(text) - 8))
            for paragraph in cell.paragraphs:
                paragraph.clear()
            cell.paragraphs[0].add_run(new_value)


def set_update_fields_on_open(doc: Document) -> None:
    settings = doc.settings.element
    update = settings.find(qn("w:updateFields"))
    if update is None:
        update = OxmlElement("w:updateFields")
        settings.append(update)
    update.set(qn("w:val"), "true")


def paginate() -> Path:
    shutil.copyfile(SOURCE, OUTPUT)
    doc = Document(OUTPUT)
    ensure_section_break_before_intro(doc)
    doc.save(OUTPUT)

    doc = Document(OUTPUT)
    apply_footers(doc)
    update_front_page_reference_tables(doc)
    set_update_fields_on_open(doc)
    doc.save(OUTPUT)
    return OUTPUT


if __name__ == "__main__":
    print(paginate())
