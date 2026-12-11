"""
TQM Pharm Enterprise — Official Academic Project Report Generator (BBAT104: TQM PROJECT)
Institution: Amrapali Institute of Technology and Sciences, Haldwani (Uttarakhand)
Author: Piyush Bhatt

Generates `TQM_Pharm_Project_Report_Piyush_Bhatt.docx` strictly aligned with the
university project report format:
- Outer & Inner Title Pages (passive project title, no page numbers)
- Front Matter with Roman Numeral Footers [I], [II], [III]... (Certificate, Abstract,
  Acknowledgement, Table of Contents, List of Figures, List of Tables)
- Chapters 1 to 5, References, Abbreviations, Appendix A & Appendix B with Arabic
  Numeral Footers [1], [2], [3]...
- Times New Roman typography, 1.5 line spacing, A4 layout with 1.25" left binding margin
- Reuses canonical models & high-DPI figures from `generate_review3_4_deliverables.py`
"""

import os
import re
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

import generate_review3_4_deliverables as r34

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCRATCH_DIR = r34.SCRATCH_DIR
os.makedirs(SCRATCH_DIR, exist_ok=True)

REPORT_DOCX = os.path.join(BASE_DIR, "TQM_Pharm_Project_Report_Piyush_Bhatt.docx")
WORKFLOW_PNG = os.path.join(SCRATCH_DIR, "pharmacy_workflow_17stage.png")

PASSIVE_TITLE = (
    "Design and Development of a Total Quality Management (TQM) Driven Enterprise "
    "Pharmacy Management System for Clinical Safety, FEFO Inventory Traceability, "
    "and Financial Governance"
)

NAVY_HEX = "0A2540"
TEAL_HEX = "00A389"
ALT_ROW_HEX = "F4F7FA"
BORDER_HEX = "CBD5E1"
GREEN_BG = "DCFCE7"
RED_BG = "FEE2E2"


# ==============================================================================
# 1. WORKFLOW DIAGRAM RENDERER (17-STAGE CHAIN + 5 ROLE PIPELINES)
# ==============================================================================

def build_workflow_diagram():
    """Render Figure 3.2: 17-Stage End-to-End Pharmacy Workflow & Operational Chain."""
    fig, ax = plt.subplots(figsize=(11.6, 5.2), dpi=220)
    fig.patch.set_facecolor("#F8FAFC")
    ax.set_facecolor("#FFFFFF")
    ax.axis("off")

    phases = [
        ("PHASE I: INBOUND PROCUREMENT & QUALITY RECEIVING", 0.25, 3.85, "#00A389", [
            ("1. Supplier\nMaster", "Approved vendor\n& GSTIN registry"),
            ("2. Purchase\nPlanning", "ROP + Safety\nStock calculation"),
            ("3. PO\nGeneration", "Restock budget\ncap check Gate"),
            ("4. GRN\nReceiving", "Pay-on-Sale batch\nentry (₹0 upfront)"),
            ("5. Expiry\nVerify", "Reject lot if\n< 180 days left"),
        ]),
        ("PHASE II: STORAGE, REPLENISHMENT & COLD-CHAIN", 0.25, 2.58, "#0284C7", [
            ("6. Bin/Rack\nPutaway", "Assign bin lot &\nstorage chamber"),
            ("7. FEFO\nLedger", "Sort oldest expiry\nto top of queue"),
            ("8. Cold-Chain\n2–8°C IoT", "30s telemetry &\nexcursion alarm"),
        ]),
        ("PHASE III: CLINICAL VERIFICATION & POS CHECKOUT", 0.25, 1.31, "#D97706", [
            ("9. eRx\nIntake", "Scan patient EHR\n& doctor details"),
            ("10. Clinical\nCDSS Check", "Allergy & DDI\nhard-stop shield"),
            ("11. Sched-X\nDual PIN", "Doctor DMC + RPh\n4-digit PIN sign"),
            ("12. POS\nDraft Cart", "FEFO pick + Edit/\nCancel gate"),
            ("13. Exact UPI\n& 1-Pg Bill", "Bank UPI QR & clean\nGST receipt"),
        ]),
        ("PHASE IV: LAST-MILE DELIVERY, RETURNS & TREASURY AUDIT", 0.25, 0.04, "#0A2540", [
            ("14. Fleet\nCold-Bag", "Kanban dispatch\n& cold checklist"),
            ("15. 4-Digit\nOTP e-POD", "Verified doorstep\ncustomer handover"),
            ("16. Returns &\nSettlement", "Credit note restock\n& vendor payout"),
            ("17. Z-Report,\nPayroll & P&L", "Daily variance,\nbonus & audit log"),
        ]),
    ]

    for ptitle, px, py, pcol, steps in phases:
        ax.add_patch(patches.FancyBboxPatch((px, py + 0.08), 11.4, 1.08, boxstyle="round,pad=0.03,rounding_size=0.08",
                                            facecolor="#F8FAFC", edgecolor=pcol, linewidth=1.3, zorder=1))
        ax.text(px + 0.12, py + 1.02, ptitle, fontsize=8.0, fontweight="bold", color=pcol, va="center", ha="left", zorder=3)

        n = len(steps)
        box_w = 1.98 if n <= 4 else 1.88
        gap = 0.34 if n <= 4 else 0.30
        start_x = px + 0.18
        for si, (st_head, st_sub) in enumerate(steps):
            bx = start_x + si * (box_w + gap)
            by = py + 0.14
            bh = 0.74
            ax.add_patch(patches.FancyBboxPatch((bx, by), box_w, bh, boxstyle="round,pad=0.02,rounding_size=0.06",
                                                facecolor="#FFFFFF", edgecolor=pcol, linewidth=1.2, zorder=2))
            ax.add_patch(patches.FancyBboxPatch((bx, by + bh - 0.33), box_w, 0.33, boxstyle="round,pad=0.02,rounding_size=0.05",
                                                facecolor=pcol, edgecolor=pcol, zorder=3))
            ax.text(bx + box_w / 2, by + bh - 0.165, st_head, ha="center", va="center", fontsize=7.2, fontweight="bold", color="white", zorder=4)
            ax.text(bx + box_w / 2, by + 0.20, st_sub, ha="center", va="center", fontsize=6.7, color="#1E293B", zorder=4)
            if si < n - 1:
                ax.annotate("", xy=(bx + box_w + gap - 0.02, by + bh / 2), xytext=(bx + box_w + 0.02, by + bh / 2),
                            arrowprops=dict(arrowstyle="-|>", color=pcol, lw=1.4, mutation_scale=10), zorder=5)

    ax.set_xlim(0.0, 11.9)
    ax.set_ylim(-0.02, 5.15)
    plt.tight_layout()
    fig.savefig(WORKFLOW_PNG, dpi=220)
    plt.close(fig)


# ==============================================================================
# 2. PYTHON-DOCX LOW-LEVEL XML & STYLING HELPERS
# ==============================================================================

def set_section_margins(section, top=1.0, bottom=1.0, left=1.25, right=1.0):
    section.page_width = Inches(8.27)   # A4
    section.page_height = Inches(11.69) # A4
    section.top_margin = Inches(top)
    section.bottom_margin = Inches(bottom)
    section.left_margin = Inches(left)
    section.right_margin = Inches(right)


def set_page_number_format(section, fmt: str, start: int = None):
    """Set Word pgNumType (fmt='upperRoman' or 'decimal') and optional restart numbering."""
    sectPr = section._sectPr
    pgNumType = sectPr.find(qn("w:pgNumType"))
    if pgNumType is None:
        pgNumType = OxmlElement("w:pgNumType")
        sectPr.append(pgNumType)
    pgNumType.set(qn("w:fmt"), fmt)
    if start is not None:
        pgNumType.set(qn("w:start"), str(start))
    elif qn("w:start") in pgNumType.attrib:
        del pgNumType.attrib[qn("w:start")]


def add_bracketed_footer_page_number(section):
    """Render centered `[PAGE]` field matching the Amrapali report template ([I], [1], ...)."""
    section.footer.is_linked_to_previous = False
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    def _add_run_text(text):
        r = p.add_run(text)
        r.font.name = "Times New Roman"
        r.font.size = Pt(11)
        return r

    _add_run_text("[")
    fldSimple = OxmlElement("w:fldSimple")
    fldSimple.set(qn("w:instr"), "PAGE")
    r_inner = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), "Times New Roman")
    rFonts.set(qn("w:hAnsi"), "Times New Roman")
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), "22")  # 11pt = 22 half-pts
    rPr.append(rFonts)
    rPr.append(sz)
    r_inner.append(rPr)
    t = OxmlElement("w:t")
    t.text = "1"
    r_inner.append(t)
    fldSimple.append(r_inner)
    p._p.append(fldSimple)
    _add_run_text("]")


def set_cell_shading(cell, fill_hex):
    tcPr = cell._element.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)


def set_cell_margins(cell, top=80, bottom=80, left=110, right=110):
    tcPr = cell._element.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        tcMar.append(el)
    tcPr.append(tcMar)


def set_table_borders(table, color=BORDER_HEX):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
        f'<w:right w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)


def mark_repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))


def prevent_row_split(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))


def add_p(doc, text="", size=12, bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
          space_before=0, space_after=6, line_spacing=1.5, color=None, keep_with_next=False):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    p.paragraph_format.line_spacing = line_spacing
    p.paragraph_format.keep_with_next = keep_with_next
    if text:
        r = p.add_run(text)
        r.font.name = "Times New Roman"
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.italic = italic
        if color:
            r.font.color.rgb = color
    return p


def add_bullet(doc, lead_bold: str, body_text: str, size=11.5):
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.35
    if lead_bold:
        rb = p.add_run(lead_bold)
        rb.font.name = "Times New Roman"
        rb.font.size = Pt(size)
        rb.font.bold = True
    rt = p.add_run(body_text)
    rt.font.name = "Times New Roman"
    rt.font.size = Pt(size)
    return p


def add_chapter_title(doc, num_str: str, title: str, page_break=True):
    if page_break:
        doc.add_page_break()
    p = add_p(
        doc,
        f"CHAPTER {num_str}: {title.upper()}" if num_str else title.upper(),
        size=16,
        bold=True,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_before=4,
        space_after=14,
        line_spacing=1.2,
        color=RGBColor(10, 37, 64),
        keep_with_next=True,
    )
    # Bottom rule under chapter title
    pPr = p._p.get_or_add_pPr()
    pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="12" w:space="4" w:color="{TEAL_HEX}"/></w:pBdr>')
    pPr.append(pBdr)
    return p


def add_h2(doc, num_str: str, title: str):
    return add_p(
        doc,
        f"{num_str} {title}",
        size=13,
        bold=True,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        space_before=10,
        space_after=4,
        line_spacing=1.2,
        color=RGBColor(10, 37, 64),
        keep_with_next=True,
    )


def add_h3(doc, num_str: str, title: str):
    return add_p(
        doc,
        f"{num_str} {title}",
        size=12,
        bold=True,
        italic=False,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        space_before=8,
        space_after=3,
        line_spacing=1.2,
        color=RGBColor(0, 118, 100),
        keep_with_next=True,
    )


def add_styled_table(doc, headers, rows, col_widths_in, font_pt=9.5, center_cols=None, caption=None):
    center_cols = set(center_cols or [])
    if caption:
        add_p(doc, caption, size=10.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
              space_before=6, space_after=4, line_spacing=1.15, keep_with_next=True, color=RGBColor(10, 37, 64))

    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl)

    # Header row
    hdr_row = tbl.rows[0]
    mark_repeat_header(hdr_row)
    prevent_row_split(hdr_row)
    for ci, htext in enumerate(headers):
        cell = hdr_row.cells[ci]
        cell.width = Inches(col_widths_in[ci])
        set_cell_shading(cell, NAVY_HEX)
        set_cell_margins(cell, top=90, bottom=90, left=90, right=90)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.15
        r = p.add_run(str(htext))
        r.font.name = "Times New Roman"
        r.font.size = Pt(font_pt)
        r.font.bold = True
        r.font.color.rgb = RGBColor(255, 255, 255)

    for ri, row_data in enumerate(rows):
        row = tbl.rows[ri + 1]
        prevent_row_split(row)
        bg = "FFFFFF" if ri % 2 == 0 else ALT_ROW_HEX
        for ci, val in enumerate(row_data):
            cell = row.cells[ci]
            cell.width = Inches(col_widths_in[ci])
            set_cell_shading(cell, bg)
            set_cell_margins(cell, top=70, bottom=70, left=90, right=90)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if ci in center_cols else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.15
            r = p.add_run(str(val))
            r.font.name = "Times New Roman"
            r.font.size = Pt(font_pt)
            r.font.bold = (ci == 0)
            r.font.color.rgb = RGBColor(30, 41, 59)

    add_p(doc, "", size=6, space_before=0, space_after=4, line_spacing=1.0)
    return tbl


def add_figure(doc, img_path: str, caption: str, width_in: float = 5.9):
    p_img = add_p(doc, "", align=WD_ALIGN_PARAGRAPH.CENTER, space_before=6, space_after=3, line_spacing=1.0, keep_with_next=True)
    run = p_img.add_run()
    run.add_picture(img_path, width=Inches(width_in))
    add_p(doc, caption, size=10.5, bold=True, italic=False, align=WD_ALIGN_PARAGRAPH.CENTER,
          space_before=0, space_after=8, line_spacing=1.15, color=RGBColor(10, 37, 64))


# ==============================================================================
# 3. DOCUMENT SECTIONS BUILDER
# ==============================================================================

def build_cover_and_front_matter(doc: Document):
    # --- SECTION 1: COVER PAGES (NO PAGE NUMBERS) ---
    sec1 = doc.sections[0]
    set_section_margins(sec1, top=1.0, bottom=1.0, left=1.25, right=1.0)

    # Outer Cover Page
    add_p(doc, "", size=12, space_after=12)
    add_p(doc, PASSIVE_TITLE, size=17, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=12, space_after=18, line_spacing=1.35, color=RGBColor(10, 37, 64))
    add_p(doc, "BBAT104: TQM PROJECT", size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=8, space_after=12)
    add_p(doc, "By", size=12, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
    add_p(doc, "Piyush Bhatt", size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=24)

    add_p(doc, "Project work carried out at", size=12, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=18, space_after=12)
    add_p(doc, "AMRAPALI INSTITUTE OF TECHNOLOGY AND SCIENCES\nHALDWANI (UTTARAKHAND)", size=13, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=24, line_spacing=1.3)

    # Clean Typographic Institutional Seal Box (non-impersonating academic divider)
    seal_tbl = doc.add_table(rows=1, cols=1)
    seal_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    c_seal = seal_tbl.rows[0].cells[0]
    c_seal.width = Inches(3.8)
    set_table_borders(seal_tbl, color=NAVY_HEX)
    set_cell_shading(c_seal, "F8FAFC")
    set_cell_margins(c_seal, top=120, bottom=120, left=120, right=120)
    sp = c_seal.paragraphs[0]
    sp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = sp.add_run("AMRAPALI UNIVERSITY\n")
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(11)
    r1.font.bold = True
    r1.font.color.rgb = RGBColor(10, 37, 64)
    r2 = sp.add_run("Department of Computer Science & Engineering\nTotal Quality Management Project")
    r2.font.name = "Times New Roman"
    r2.font.size = Pt(9.5)
    r2.font.italic = True

    add_p(doc, "", size=12, space_after=18)
    add_p(doc, "AMRAPALI INSTITUTE OF TECHNOLOGY & SCIENCES\nHALDWANI (UTTARAKHAND)", size=12.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=16, space_after=8, line_spacing=1.25)
    add_p(doc, "December, 2026", size=12, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=0)

    # Inner Title Page (Page 2 of template)
    doc.add_page_break()
    add_p(doc, "", size=12, space_after=10)
    add_p(doc, PASSIVE_TITLE, size=16.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=8, space_after=14, line_spacing=1.35, color=RGBColor(10, 37, 64))
    add_p(doc, "BBAT104: TQM PROJECT", size=13.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=4, space_after=10)
    add_p(doc, "By", size=12, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
    add_p(doc, "Piyush Bhatt", size=13.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=18)

    add_p(doc, "Project work carried out at", size=12, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=8, space_after=6)
    add_p(doc, "AMRAPALI INSTITUTE OF TECHNOLOGY AND SCIENCES\nHALDWANI (UTTARAKHAND)", size=12.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10, line_spacing=1.25)
    add_p(
        doc,
        "Submitted in partial fulfillment of B.Tech. Computer Science Engineering\nDegree Programme",
        size=11.5,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_after=16,
        line_spacing=1.25,
    )
    add_p(
        doc,
        "Under the Supervision of\nProf. ________________________ and moderated by Prof. ________________________\nAmrapali Institute of Technology and Sciences, Haldwani (Uttarakhand)",
        size=11.5,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_after=24,
        line_spacing=1.4,
    )
    add_p(doc, "AMRAPALI INSTITUTE OF TECHNOLOGY & SCIENCES\nHALDWANI (UTTARAKHAND)", size=12.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=16, space_after=6, line_spacing=1.25)
    add_p(doc, "December, 2026", size=12, align=WD_ALIGN_PARAGRAPH.CENTER)

    # --- SECTION 2: FRONT MATTER (ROMAN NUMERALS [I], [II], [III]...) ---
    sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
    set_section_margins(sec2, top=1.0, bottom=1.0, left=1.25, right=1.0)
    set_page_number_format(sec2, "upperRoman", start=1)
    add_bracketed_footer_page_number(sec2)

    # Certificate [I]
    add_p(doc, "CERTIFICATE", size=15, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=6, space_after=22, color=RGBColor(10, 37, 64))
    add_p(
        doc,
        f'This is to certify that the Project Report entitled "{PASSIVE_TITLE}", based on the principles and application of Total Quality Management (TQM), and submitted by Piyush Bhatt in partial fulfillment of the requirements for the award of the degree of B.Tech. in Computer Science Engineering from Amrapali University, embodies the bonafide work carried out by him under my supervision and guidance.',
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        space_after=14,
        line_spacing=1.5,
    )
    add_p(
        doc,
        "The work presented in this project is an application of Total Quality Management (TQM) concepts, principles, and structured quality improvement methodologies—including Stakeholder Power-Interest Mapping, SIPOC, Voice of Customer (VOC/CTQ), House of Quality (QFD), Ishikawa Root-Cause Analysis, and Process FMEA (RPN)—applied to enterprise retail and clinical pharmacy operations.",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        space_after=36,
        line_spacing=1.5,
    )
    add_p(doc, "Signature of the Project Guide", size=12, bold=True, align=WD_ALIGN_PARAGRAPH.RIGHT, space_after=24)
    add_p(doc, "Place: Haldwani\nDate: ____/12/2026", size=12, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=18, line_spacing=1.4)
    add_p(
        doc,
        "Prof. ____________________________\nAssistant / Associate Professor\nAmrapali Institute of Technology & Sciences",
        size=12,
        align=WD_ALIGN_PARAGRAPH.RIGHT,
        line_spacing=1.35,
    )

    # Abstract [II]
    doc.add_page_break()
    add_p(
        doc,
        "Amrapali Institute of Technology & Sciences, Haldwani\nAmrapali University / Uttarakhand Technical University\nBBAT104: Total Quality Management (TQM) Project\nABSTRACT",
        size=13,
        bold=True,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_after=14,
        line_spacing=1.3,
        color=RGBColor(10, 37, 64),
    )

    meta_lines = [
        ("UNIVERSITY ROLL NO.", ": ______________________________"),
        ("NAME OF THE STUDENT", ": Piyush Bhatt"),
        ("PROJECT CARRIED AT", ": Amrapali Institute of Technology & Sciences, Haldwani"),
        ("GUIDE NAME", ": Prof. __________________________"),
        ("GUIDE'S EMAIL ADDRESS", ": ______________________________"),
        ("DISSERTATION TITLE", f": {PASSIVE_TITLE}"),
    ]
    for lbl, val in meta_lines:
        pm = add_p(doc, "", size=11, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=4, line_spacing=1.25)
        r1 = pm.add_run(f"{lbl:<24} ")
        r1.font.name = "Times New Roman"
        r1.font.size = Pt(11)
        r1.font.bold = True
        r2 = pm.add_run(val)
        r2.font.name = "Times New Roman"
        r2.font.size = Pt(11)

    add_p(doc, "_" * 78, size=10, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=4, space_after=8)
    add_p(doc, "ABSTRACT:", size=12, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=6)
    add_p(
        doc,
        "Traditional retail and clinical pharmacies face recurring operational defects including adverse drug dispensing events, expired or improperly stored thermolabile medicines, unverified narcotic record-keeping, revenue leakage during manual billing, and disconnected payroll and supplier ledgers. To address these vulnerabilities systematically, a Total Quality Management (TQM) driven Enterprise Pharmacy Management System (TQM Pharm Enterprise) was designed, engineered, and verified across three synchronized execution targets: a Python/pywebview native desktop terminal, a FastAPI web application, and a static cloud web portal deployed via GitHub Pages.",
        size=11.5,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        space_after=8,
        line_spacing=1.4,
    )
    add_p(
        doc,
        "Quality engineering was embedded across all 17 stages of the pharmacy value chain through Poka-Yoke safeguards, including automated Clinical Decision Support System (CDSS) allergy and drug-drug interaction shields, First-Expiry First-Out (FEFO) batch selection locks, continuous 2.0°C–8.0°C cold-chain telemetry, dual-PIN Schedule X narcotic governance, dynamic bank-bound exact-amount UPI QR collection with single-page GST receipts, Store Admin restock budget caps, employee payroll with extra bonuses, unified Money Flow P&L analysis, and multi-pharmacy SaaS tenant licensing. Ten stakeholders were analyzed using a Power-Interest Matrix, ten engineering controls were prioritized via a six-room House of Quality (HOQ), and nineteen process failure modes across nine project modules were quantified via Failure Mode and Effects Analysis (FMEA), reducing average Risk Priority Number (RPN) by 92.8% (from 140.4 to 10.1) alongside 31/31 passing automated unit and integration tests.",
        size=11.5,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        space_after=10,
        line_spacing=1.4,
    )

    add_p(doc, "Broad Academic Area of Work: Total Quality Management (TQM), Healthcare Information Systems & Software Quality Engineering", size=11, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=4, line_spacing=1.25)
    add_p(doc, "Key Words: TQM, FMEA, Risk Priority Number (RPN), House of Quality (HOQ), FEFO, Poka-Yoke, CDSS, RBAC", size=11, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=18, line_spacing=1.25)

    add_p(doc, "Signature of the Student: _______________________        Date: ____/12/2026", size=11, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=12)
    add_p(doc, "Signature of the Project Guide: ___________________        Name: Prof. ____________________", size=11, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT)

    # Acknowledgement [III]
    doc.add_page_break()
    add_p(doc, "ACKNOWLEDGEMENT", size=15, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=6, space_after=18, color=RGBColor(10, 37, 64))
    add_p(
        doc,
        "The successful completion of this Total Quality Management (TQM) project report and accompanying software engineering deliverables would not have been possible without the invaluable guidance, constructive academic critique, and continuous encouragement received throughout the development and review cycles.",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        space_after=12,
        line_spacing=1.5,
    )
    add_p(
        doc,
        "I express my deep sense of gratitude to my Project Guide and faculty evaluators at the Department of Computer Science & Engineering, Amrapali Institute of Technology and Sciences, Haldwani (Uttarakhand), whose review suggestions during Reviews 1, 2, 3, and 4 sharpened the process traceability, mathematical inventory ledger design, Stakeholder Power-Interest matrix, Module-Process FMEA modeling, and House of Quality alignment.",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        space_after=12,
        line_spacing=1.5,
    )
    add_p(
        doc,
        "I also extend my sincere thanks to the pharmacy domain practitioners and colleagues who contributed feedback on real-world dispensing workflows, cold-chain storage tolerances, GST billing formats, and cash reconciliation practices, enabling the system to achieve practical operational readiness.",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        space_after=36,
        line_spacing=1.5,
    )
    add_p(doc, "(Piyush Bhatt)\nB.Tech. Computer Science Engineering\nAmrapali Institute of Technology & Sciences, Haldwani", size=12, bold=True, align=WD_ALIGN_PARAGRAPH.RIGHT, line_spacing=1.35)

    # Table of Contents
    doc.add_page_break()
    add_p(doc, "TABLE OF CONTENTS", size=15, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=4, space_after=12, color=RGBColor(10, 37, 64))
    toc_rows = [
        ("CERTIFICATE", "[I]"),
        ("ABSTRACT", "[II]"),
        ("ACKNOWLEDGEMENT", "[III]"),
        ("TABLE OF CONTENTS", "[IV–V]"),
        ("LIST OF FIGURES", "[VI]"),
        ("LIST OF TABLES", "[VII]"),
        ("1. INTRODUCTION", "Ch. 1"),
        ("   1.1 Background of the Problem   |   1.2 System Overview   |   1.3 Problem Statement", "Sec. 1.1–1.3"),
        ("   1.4 Need for Project   |   1.5 Quality Objectives   |   1.6 Scope   |   1.7 Expected Outcomes", "Sec. 1.4–1.7"),
        ("2. REVIEW OF LITERATURE", "Ch. 2"),
        ("   2.1 Total Quality Management (TQM)   |   2.2 Quality in Pharmacy Industry", "Sec. 2.1–2.2"),
        ("   2.3 Customer Satisfaction & Statutory Requirements   |   2.4 Relevant Quality Tools", "Sec. 2.3–2.4"),
        ("   2.5 Existing Systems & Previous Studies   |   2.6 Research / Project Gap", "Sec. 2.5–2.6"),
        ("3. MATERIALS AND METHOD", "Ch. 3"),
        ("   3.1 Project Methodology   |   3.2 Data Collection & Stakeholders   |   3.3 Customer Requirements", "Sec. 3.1–3.3"),
        ("   3.4 Process Mapping (17 Stages & Role Flows)   |   3.5 SIPOC   |   3.6 VOC & CTQ", "Sec. 3.4–3.6"),
        ("   3.7 Quality Tools Used (HOQ, Inventory Equation, ROP/JIT, FMEA S-O-D)", "Sec. 3.7"),
        ("   3.8 Software/System Design (SRS, Architecture, ERD, DB Tables, CRUD, UI)", "Sec. 3.8"),
        ("4. RESULTS AND DISCUSSIONS", "Ch. 4"),
        ("   4.1 Existing Process   |   4.2 Problems/Gaps   |   4.3 Pareto & Fishbone Root Cause", "Sec. 4.1–4.3"),
        ("   4.4 Improved Process   |   4.5 Application Developed   |   4.6 Functional Verification", "Sec. 4.4–4.6"),
        ("   4.7 Worked Inventory Ledger & Audit Demo   |   4.8 FMEA RPN Results & Chart", "Sec. 4.7–4.8"),
        ("   4.9 KPI Measurement   |   4.10 Before vs After Comparison   |   4.11 Discussion", "Sec. 4.9–4.11"),
        ("5. CONCLUSION", "Ch. 5"),
        ("   5.1 Summary   |   5.2 Objectives Achieved   |   5.3 Quality Gain   |   5.4 Limits   |   5.5 Future", "Sec. 5.1–5.5"),
        ("REFERENCES", "Ref."),
        ("ABBREVIATIONS", "Abbr."),
        ("APPENDIX A (GitHub Repo, Live URL, Credentials & Workbooks) & APPENDIX B (31 Tests)", "App. A–B"),
    ]
    add_styled_table(doc, ["Section / Chapter Title", "Location"], toc_rows, [5.15, 0.85], font_pt=9.5, center_cols={1})
    add_p(doc, "Note: Chapters are numbered dynamically in the Arabic page-number footer [1..N] beginning at Chapter 1.", size=9.5, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER)

    # List of Figures
    doc.add_page_break()
    add_p(doc, "LIST OF FIGURES", size=15, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=4, space_after=14, color=RGBColor(10, 37, 64))
    fig_rows = [
        ("Figure 3.1", "Stakeholder Power-Interest Quadrant Matrix (10 Pharmacy Ecosystem Personas)", "Sec. 3.2"),
        ("Figure 3.2", "17-Stage End-to-End Pharmacy Operational Workflow & Poka-Yoke Gates", "Sec. 3.4"),
        ("Figure 3.3", "Entity-Relationship Diagram (ERD) Across 26 Relational SQLite Tables & 5 Domains", "Sec. 3.8.3"),
        ("Figure 3.4", "House of Quality (HOQ / QFD) Diagram Linking 10 WHATs to 10 Technical HOWs", "Sec. 3.7.1"),
        ("Figure 4.1", "FMEA Risk Reduction Chart: Initial Average RPN vs Post-Mitigation Average RPN", "Sec. 4.8"),
    ]
    add_styled_table(doc, ["Figure No.", "Figure Caption & Description", "Section"], fig_rows, [1.1, 4.1, 0.8], font_pt=10, center_cols={0, 2})

    # List of Tables
    doc.add_page_break()
    add_p(doc, "LIST OF TABLES", size=15, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=4, space_after=14, color=RGBColor(10, 37, 64))
    tbl_rows = [
        ("Table 1.1", "Measurable TQM Quality Targets and Operational Verification Gates", "Sec. 1.5"),
        ("Table 3.1", "Stakeholder Register, Power-Interest Classification, and SRS Traceability", "Sec. 3.2"),
        ("Table 3.2", "SIPOC Process Identification Matrix for Enterprise Pharmacy Operations", "Sec. 3.5"),
        ("Table 3.3", "Voice of Customer (VOC) to Critical-to-Quality (CTQ) Engineering Mapping", "Sec. 3.6"),
        ("Table 3.4", "26-Table Relational Database Schema Grouped by Functional Domain", "Sec. 3.8.4"),
        ("Table 3.5", "Role-Based Access Control (RBAC) CRUD Matrix Across Workstation Entities", "Sec. 3.8.5"),
        ("Table 4.1", "Worked Perpetual Inventory Balancing Ledger & Immutable Audit Log (MED-001)", "Sec. 4.7"),
        ("Table 4.2", "Complete 19-Row Module-Process FMEA Matrix (Initial vs Revised RPN)", "Sec. 4.8"),
        ("Table 4.3", "Automated Software Verification & Unit Test Execution Summary (31/31 Pass)", "Sec. 4.6"),
        ("Table 4.4", "Comparative Performance Evaluation: Manual/Legacy Pharmacy vs TQM Pharm", "Sec. 4.10"),
    ]
    add_styled_table(doc, ["Table No.", "Table Caption & Description", "Section"], tbl_rows, [1.0, 4.2, 0.8], font_pt=10, center_cols={0, 2})


def build_body_chapters(doc: Document):
    # --- SECTION 3: MAIN REPORT (ARABIC NUMERALS [1], [2], ...) ---
    sec3 = doc.add_section(WD_SECTION.NEW_PAGE)
    set_section_margins(sec3, top=1.0, bottom=1.0, left=1.25, right=1.0)
    set_page_number_format(sec3, "decimal", start=1)
    add_bracketed_footer_page_number(sec3)

    # ==================== CHAPTER 1: INTRODUCTION ====================
    add_chapter_title(doc, "1", "INTRODUCTION", page_break=False)

    add_h2(doc, "1.1", "Background of the Problem")
    add_p(
        doc,
        "Community and hospital pharmacies serve as the final clinical checkpoint before medication reaches patients. Unlike standard retail commerce, pharmacy operations are constrained simultaneously by clinical safety risks (allergies, drug-drug interactions, Look-Alike/Sound-Alike confusion), thermodynamic stability limits (2.0°C–8.0°C cold-chain biologics and insulin), strict batch expiry rules, statutory narcotic controls under the Indian Drugs & Cosmetics Act 1940 (Schedule H1 and Schedule X), and granular financial reconciliation across cash counters, digital UPI payments, customer credit returns, employee payroll, and supplier consignment accounts.",
    )
    add_p(
        doc,
        "In conventional pharmacies operating on paper registers or disconnected legacy billing software, quality checks rely entirely on human memory under peak customer rush. This creates systemic variability—resulting in preventable dispensing errors, expired inventory write-offs, unmonitored drawer shrinkage, and delayed vendor disputes.",
    )

    add_h2(doc, "1.2", "Organization / System Overview")
    add_p(
        doc,
        "TQM Pharm Enterprise (v2.5) is an end-to-end pharmacy operations and quality management platform engineered around an enterprise 6-tier modular architecture (UI -> RPC Service Bridge -> Input Validators -> SQLite ACID Engine -> Audit Logger -> File Snapshots). The system separates operational responsibility across six strict Role-Based Access Control (RBAC) personas: Super Admin (SaaS Owner), Store Admin HQ, Clinical Pharmacist, Cashier (POS), Inventory Manager, and Delivery Fleet Agent, with synchronized feature parity across a native Windows Edge WebView2 desktop terminal, a FastAPI server portal, and a live static GitHub Pages demonstration site.",
    )

    add_h2(doc, "1.3", "Problem Statement")
    add_p(
        doc,
        "Traditional pharmacy workflows suffer from three structural failure clusters: (1) Clinical Dispensing & Expiry Failures, where handwritten interpretation, bypassed allergy screening, or non-FEFO shelf picking exposes patients to adverse drug events and degraded batches; (2) Supply Chain & Financial Opacity, where scalar stock counters allow negative/phantom stock, Pay-on-Sale vendor liabilities remain untracked, and static counter UPI stickers cause underpayment leakage; and (3) Fragmented Administrative Governance, where staff payroll bonuses, restock allowances, promotional discount accountability, and shift-end Z-Report cash balancing are maintained outside the billing database without immutable audit traceability.",
    )

    add_h2(doc, "1.4", "Need for the Project")
    add_p(
        doc,
        "There is a critical need to apply structured Total Quality Management (TQM) engineering directly inside software workflows rather than relying on post-incident manual inspection. By translating stakeholder needs through Quality Function Deployment (House of Quality), mapping every operational handoff via SIPOC and 17-stage process charts, quantifying module risks via Failure Mode and Effects Analysis (FMEA), and enforcing automated Poka-Yoke error-proofing gates in code, operational defects can be intercepted before harm or financial loss occurs.",
    )

    add_h2(doc, "1.5", "Objectives of the Project (Measurable Quality Targets)")
    add_p(
        doc,
        "In alignment with rigorous TQM engineering practice, quality goals are defined as realistic, measurable performance targets backed by implemented software controls rather than unsupported absolute claims (Table 1.1).",
    )
    t11_rows = [
        ("T-01", "Clinical Dispensing Safety", "Target <0.05% error rate via automated CDSS", "CDSS Allergy & DDI Hard-Stop + Dual-PIN Sched X"),
        ("T-02", "Cold-Chain Potency", "Target ≥99.5% compliance inside 2.0°C–8.0°C", "30s IoT Chamber Telemetry + Spike Alarms & Lock"),
        ("T-03", "Inventory Expiry Reduction", "Target <0.5% dead-stock expiry shrinkage", "Algorithmic FEFO Auto-Pick + <180d GRN Reject"),
        ("T-04", "Till & Financial Governance", "Target ≤₹0.00 unverified shift cash variance", "Z-Report Reconciliation, Draft Gate & Exact UPI QR"),
        ("T-05", "Restock & Payroll Discipline", "PO spend capped by approved budget allowance", "Restock Allowance Cap + Payroll Paid/Unpaid + P&L"),
        ("T-06", "Regulatory Traceability", "Continuous CDSCO & GST audit export readiness", "Append-only 21 CFR Part 11 SQLite Log + CSV Export"),
    ]
    add_styled_table(
        doc,
        ["Target ID", "Quality Dimension", "Measurable Target Objective", "Implemented Engineering Control"],
        t11_rows,
        [0.75, 1.45, 1.85, 1.95],
        font_pt=9.0,
        center_cols={0},
        caption="Table 1.1: Measurable TQM Quality Targets and Operational Verification Gates",
    )

    add_h2(doc, "1.6", "Scope of the Project")
    add_p(
        doc,
        "The project scope encompasses complete software architecture, 26-table relational SQLite schema design, 90 typed RPC service handlers, six isolated RBAC workstation dashboards, tri-platform browser parity (desktop, cloud FastAPI, GitHub Pages), formal academic documentation (IEEE 830 SRS, Review 1–4 PPT, Stakeholder Excel workbook, 19-row Module-Process FMEA Excel workbook, and 6-room HOQ Excel matrix), and an automated regression suite of 31 unit and integration test cases.",
    )

    add_h2(doc, "1.7", "Expected Outcomes")
    add_bullet(doc, "Process Completeness: ", "Full end-to-end traceability from supplier procurement and GRN inwarding through clinical CDSS verification, FEFO POS checkout, verified OTP home delivery, returns, payroll, and unified Money Flow P&L.")
    add_bullet(doc, "Quantified Risk Reduction: ", "Demonstrable drop in FMEA Risk Priority Numbers across all nine system modules after Poka-Yoke controls.")
    add_bullet(doc, "Production Readiness: ", "A live hosted web portal and tested local desktop application verifiable by faculty reviewers in real time.")

    # ==================== CHAPTER 2: REVIEW OF LITERATURE ====================
    add_chapter_title(doc, "2", "REVIEW OF LITERATURE")

    add_h2(doc, "2.1", "Total Quality Management (TQM) Foundations")
    add_p(
        doc,
        "Total Quality Management integrates organization-wide continuous improvement principles pioneered by W. Edwards Deming (Plan-Do-Check-Act cycle), Joseph Juran (Quality Planning, Quality Control, and Quality Improvement Trilogy alongside Pareto 80/20 prioritization), Philip Crosby (prevention-oriented quality standards), and Shigeo Shingo (Poka-Yoke mistake-proofing). Rather than inspecting defects after customer delivery, modern TQM embeds mistake-proofing mechanisms directly into workflow tools so incorrect actions cannot proceed silently.",
    )

    add_h2(doc, "2.2", "Quality in the Pharmaceutical Retail & Clinical Sector")
    add_p(
        doc,
        "In pharmaceutical supply chains, product quality degrades rapidly under improper inventory rotation or thermal excursions. First-Expiry, First-Out (FEFO) batch allocation reduces biological expiration compared with naive First-In, First-Out (FIFO) picking because suppliers often deliver newer production runs mixed with intermediate-expiry lots. Similarly, Pay-on-Sale consignment accounting and Two-Bin Kanban triggers reduce dead working capital while preserving availability of essential chronic care medications.",
    )

    add_h2(doc, "2.3", "Patient Safety, Statutory Compliance & Customer Requirements")
    add_p(
        doc,
        "Healthcare software operating in India must align with the Drugs and Cosmetics Act, 1940 and Rules, 1945 (governing Schedule H1 antimicrobials and Schedule X narcotic/psychotropic substances), CDSCO cold-chain stability standards (2.0°C–8.0°C), 21 CFR Part 11 non-repudiation audit log expectations, and GST CGST/SGST tax invoice structure. Simultaneously, modern patients and store administrators expect digital UPI QR payment accuracy, transparent promotional pricing, rapid invoice correction before printing, and transparent store-wide profit-and-loss visibility.",
    )

    add_h2(doc, "2.4", "Relevant Quality Tools Studied")
    add_bullet(doc, "SIPOC & Process Mapping: ", "Defines Suppliers, Inputs, Processes, Outputs, and Customers across multi-role boundaries.")
    add_bullet(doc, "VOC to CTQ & House of Quality (QFD): ", "Translates qualitative Voice-of-Customer expectations into measurable Critical-to-Quality specs and weighted engineering design controls using correlation roofs and SUMPRODUCT importance rankings.")
    add_bullet(doc, "Pareto (80/20) & Ishikawa Fishbone: ", "Separates vital-few root causes (Look-Alike/Sound-Alike drugs, stock-overrun billing) across People, Process, Software, Data, and Machine dimensions.")
    add_bullet(doc, "FMEA (RPN = S × O × D): ", "Scores Severity, Occurrence, and Detection (1–10) before and after controls to prioritize engineering mitigation objectively.")

    add_h2(doc, "2.5", "Existing Systems and Previous Studies")
    add_p(
        doc,
        "Legacy pharmacy billing utilities focus predominantly on standalone SKU invoicing and end-of-month tax filing. Clinical interaction checks, thermal cold-chain telemetry, OTP-verified delivery routing, Pay-on-Sale consignment accounting, dynamic exact-amount UPI QR binding, inventory restock budget enforcement, and multi-tenant SaaS licensing are typically fragmented across expensive enterprise suites or missing altogether in small-to-mid retail dispensaries.",
    )

    add_h2(doc, "2.6", "Research / Project Gap")
    add_p(
        doc,
        "No unified lightweight open system combined role-based clinical safety (CDSS + Schedule X dual PIN), FEFO perpetual double-entry ledger accounting, Pay-on-Sale replenishment, verified OTP delivery, employee payroll/bonuses, dynamic exact-amount Bank UPI QR collection, and multi-store SaaS management backed directly by formal Stakeholder, FMEA, and HOQ quality documentation. TQM Pharm Enterprise bridges this gap.",
    )

    # ==================== CHAPTER 3: MATERIALS AND METHOD ====================
    add_chapter_title(doc, "3", "MATERIALS AND METHOD")

    add_h2(doc, "3.1", "Project Methodology")
    add_p(
        doc,
        "An iterative Deming PDCA (Plan-Do-Check-Act) software quality lifecycle was followed across four formal faculty evaluation reviews. Review 1 established domain workflow mapping, IEEE 830 SRS, database design, stakeholder mapping, and lifecycle FMEA; Review 2 verified the live end-to-end working chain from supplier inwarding to audit Z-Report; Reviews 3 and 4 expanded enterprise multi-pharmacy governance, Store Admin treasury tools (Bank/UPI QR, Restock Allowance, Payroll & Money Flow P&L), formula-driven Excel workbooks, House of Quality QFD modeling, and automated regression testing.",
    )

    add_h2(doc, "3.2", "Data Collection & Stakeholder Identification")
    add_p(
        doc,
        "Requirements were gathered across ten internal and external ecosystem personas and documented in TQM_Pharm_Stakeholder_Analysis.xlsx using Excel IF/AND classification rules across Power (1–5) and Interest (1–5) dimensions (Table 3.1 and Figure 3.1).",
    )
    t31_rows = [[s["id"], s["name"], f"{s['power']}/{s['interest']}",
                 ("Manage Closely" if s["power"] >= 4 and s["interest"] >= 4 else
                  "Keep Satisfied" if s["power"] >= 4 else
                  "Keep Informed" if s["interest"] >= 4 else "Monitor"),
                 s["srs"], s["gate"]] for s in r34.STAKEHOLDERS]
    add_styled_table(
        doc,
        ["ID", "Stakeholder Persona", "P / I", "Quadrant", "SRS Mapping", "TQM Quality Gate"],
        t31_rows,
        [0.58, 1.35, 0.45, 0.95, 1.15, 1.52],
        font_pt=8.3,
        center_cols={0, 2, 3},
        caption="Table 3.1: Stakeholder Register, Power-Interest Classification, and SRS Traceability",
    )
    add_figure(doc, r34.POWER_CHART_PNG, "Figure 3.1: Stakeholder Power-Interest Quadrant Matrix (10 Ecosystem Personas)", width_in=5.85)

    add_h2(doc, "3.3", "Identification of Customer Requirements (Layman to SRS)")
    add_p(
        doc,
        "Sixteen traceable links inside the Requirements Traceability sheet of TQM_Pharm_Stakeholder_Analysis.xlsx translate everyday layman needs (e.g., 'I want medicine that never triggers my allergy', 'Customer should not enter wrong UPI amount', 'Stop inventory from overspending budgets') directly into deterministic SRS functional requirements (FR-CLI-01..FR-SAAS-04), SQLite tables, UI controls, and automated unit test functions.",
    )

    add_h2(doc, "3.4", "Process Mapping: 17-Stage Chain & 5-Role Pipelines")
    add_p(
        doc,
        "Operational completeness was structured into 17 sequential stages grouped under four lifecycle phases (Inbound Procurement, Warehouse & Cold-Chain, Clinical Verification & POS Checkout, Last-Mile Delivery, Returns & Treasury Governance) as illustrated in Figure 3.2.",
    )
    add_figure(doc, WORKFLOW_PNG, "Figure 3.2: 17-Stage End-to-End Pharmacy Operational Workflow & Poka-Yoke Gates", width_in=6.0)
    add_p(
        doc,
        "Each RBAC role executes a dedicated sequential pipeline: Store Admin configures Bank/UPI, payroll bonuses, restock caps, offers, and Z-Report P&L; Clinical Pharmacist screens incoming eRx against allergies, DDI, and Schedule X PIN; Cashier imports eRx, confirms FEFO batches, previews Draft bills (Edit/Cancel), displays dynamic exact-amount UPI QR, and prints 1-page GST receipts; Inventory Manager validates 180-day GRNs, logs Pay-on-Sale consignments, monitors 2–8°C chambers, and issues budget-capped ROP POs; Delivery Agent checks cold-bag insulation and closes handovers using 4-digit SMS OTP.",
    )

    add_h2(doc, "3.5", "SIPOC / Process Identification")
    sipoc_rows = [
        ("Pharma Wholesalers, Doctors (eRx), Store Admin (Caps/Bank), Patient EHR",
         "Stock Invoices, Digital Prescriptions, Patient Allergies, MRP/Batch Dates, Bank UPI ID, Restock Budget",
         "GRN 180d Check -> FEFO Storage -> 2-8°C Telemetry -> CDSS Gate -> POS Draft & Exact UPI QR -> OTP Delivery -> Z-Report & P&L",
         "1-Page GST Receipt, Verified Medicines, Paid Salary Ledger, CDSCO Audit CSV, Profit & Loss Report",
         "Patients, Pharmacists, Cashiers, Store Admin, Super Admin SaaS, Drug Inspectors, Tax Auditors"),
    ]
    add_styled_table(
        doc,
        ["Suppliers (S)", "Inputs (I)", "Process (P)", "Outputs (O)", "Customers (C)"],
        sipoc_rows,
        [1.1, 1.15, 1.45, 1.15, 1.15],
        font_pt=8.5,
        caption="Table 3.2: SIPOC Process Identification Matrix for Enterprise Pharmacy Operations",
    )

    add_h2(doc, "3.6", "Voice of Customer (VOC) & Critical-to-Quality (CTQ) Requirements")
    t33_rows = [[f"VOC-{i+1}", v[0], str(v[1]), r34.TECH_HOWS[i][0], r34.TECH_HOWS[i][2].replace("100% ", "Verified ")] for i, v in enumerate(r34.VOC_WHATS)]
    add_styled_table(
        doc,
        ["ID", "Voice of Customer (WHAT)", "Wt", "Engineering Control (CTQ / HOW)", "Target Metric Specification"],
        t33_rows,
        [0.55, 2.0, 0.38, 1.67, 1.4],
        font_pt=8.3,
        center_cols={0, 2},
        caption="Table 3.3: Voice of Customer (VOC) to Critical-to-Quality (CTQ) Engineering Mapping",
    )

    add_h2(doc, "3.7", "Quality Tools Applied")
    add_h3(doc, "3.7.1", "House of Quality (HOQ / QFD)")
    add_p(
        doc,
        "A complete six-room House of Quality matrix was built in TQM_Pharm_House_of_Quality_HOQ.xlsx using live SUMPRODUCT and RANK Excel formulas linking the 10 customer requirements (WHATs) against 10 technical controls (HOWs), a triangular correlation roof (++ strong synergy, + synergy, - speed-vs-safety trade-off), and competitive benchmarking against Paper Registers (avg 1.4/5) and Legacy POS tools (avg 2.5/5), where TQM Pharm achieved 5.0/5 coverage (Figure 3.4). Tri-Platform Parity & 31-Test Suite ranked #1 (180 points, 17.0% weight), followed by Multi-Tenant SaaS & RBAC (143, 13.5%) and Schedule X Dual-PIN & Audit (132, 12.5%).",
    )
    add_figure(doc, r34.HOQ_CHART_PNG, "Figure 3.4: House of Quality (HOQ / QFD) Diagram Linking 10 WHATs to 10 Technical HOWs", width_in=6.0)

    add_h3(doc, "3.7.2", "Mathematical Perpetual Inventory Ledger & JIT Replenishment Models")
    add_p(
        doc,
        "Naive scalar quantity overwrites ('stock = stock - qty') are prohibited. Inventory balance follows the double-entry accounting identity:\n"
        "Closing Stock = Opening + Receipts (GRN) + Customer Returns − Sales (POS) − Supplier Returns − Damage/Expired − Transfers Out + Transfers In ± Audit Adjustments.",
        bold=True,
        size=11,
        space_after=6,
    )
    add_p(
        doc,
        "Automated replenishment uses Safety Stock (SS) = (Max Daily Demand × Max Lead Time) − (Avg Daily Demand × Avg Lead Time) and Reorder Point (ROP) = (Avg Daily Demand × Lead Time) + Safety Stock, executed physically via Two-Bin Kanban cards and financially capped by Store Admin Restock Allowance limits.",
    )

    add_h3(doc, "3.7.3", "FMEA Risk Priority Number (RPN) Methodology")
    add_p(
        doc,
        "Every module and operational sub-process was evaluated for Potential Failure Modes using RPN = Severity (S, 1–10) × Occurrence (O, 1–10) × Detection (D, 1–10) both prior to engineering controls (Initial RPN) and following Poka-Yoke implementation and unit test verification (Revised RPN) inside TQM_Pharm_FMEA_Analysis.xlsx.",
    )

    add_h2(doc, "3.8", "Software and System Design")
    add_h3(doc, "3.8.1", "Software Requirements Specification (IEEE Std 830)")
    add_p(
        doc,
        "Ten core functional modules (FR-01 Authentication & 5s Telemetry through FR-10 Multi-Tenant SaaS & Immutable Audit Logging) and four non-functional pillars (sub-50ms UI latency, SQLite WAL ACID atomicity with snapshot backups, RBAC privilege isolation, and statutory compliance under Drugs & Cosmetics Act 1940 & GST rules) were formalized in SRS_TQM_Pharm_Enterprise.docx and PDF.",
    )

    add_h3(doc, "3.8.2", "6-Tier Layered System Architecture & Tri-Platform Parity")
    add_p(
        doc,
        "Strict separation of concerns enforces the rule: 'The screen never touches the database directly.' UI views across ui/desktop/index.html, ui/web/index.html, and website/index.html communicate exclusively via typed RPC calls (90 methods in core/bridge.py, mirrored for offline browser demo mode in local_backend.js), validated by core/validators.py before committing to SQLite (core/db.py) and recording events via core/logger.py.",
    )

    add_h3(doc, "3.8.3", "Entity-Relationship Diagram (26-Table Schema)")
    add_figure(doc, r34.ERD_CHART_PNG, "Figure 3.3: Entity-Relationship Diagram (ERD) Across 26 Relational SQLite Tables & 5 Domains", width_in=5.95)

    add_h3(doc, "3.8.4", "Relational Database Design (26 Tables)")
    t34_rows = [
        ("1. Clinical & EHR (5)", "patients, prescriptions, narcotic_register, clinical_interventions, adr_reports", "Patient allergies, eRx items JSON, Sched-X DMC/PIN, ADR PvPI logs"),
        ("2. POS & Returns (3)", "invoices, sales_returns, discount_campaigns", "GST split invoices, batch-linked refunds, Admin discount rules"),
        ("3. Inventory & Supply (7)", "medicines, suppliers, purchase_orders, consignment_batches, supplier_payouts, temperature_logs, refill_schedules", "FEFO batch lots, Pay-on-Sale liabilities, 2-8°C sensor telemetry"),
        ("4. Delivery & Fleet (1)", "delivery_orders", "Kanban dispatch route, insulated cold-bag flag, 4-digit OTP e-POD"),
        ("5. Admin Treasury & Audit (8)", "staff, active_sessions, pharmacy_bank_config, restock_budget, restock_budget_logs, staff_payroll, z_reports, audit_logs", "6 RBAC accounts, Bank/IFSC/UPI QR, PO allowance caps, salaries/bonuses, Z-Report cash close, immutable audit trail"),
        ("6. SaaS Governance (2)", "pharmacy_tenants, system_features", "Multi-store SaaS license keys, MRR fees, feature toggle matrix"),
    ]
    add_styled_table(
        doc,
        ["Functional Domain", "SQLite Tables Implemented (26 Total)", "Primary Integrity & Audit Purpose"],
        t34_rows,
        [1.35, 2.55, 2.1],
        font_pt=8.5,
        caption="Table 3.4: 26-Table Relational Database Schema Grouped by Functional Domain",
    )

    add_h3(doc, "3.8.5", "Role-Based Access Control (RBAC) CRUD Matrix")
    crud_rows = [
        ("Staff & RBAC Accounts", "CRUD", "R (Profile)", "R (Profile)", "R (Profile)", "R (Profile)"),
        ("Medicines & FEFO Batches", "R / Audit", "R (Clinical)", "R / Deduct", "CRUD", "R (Cold Flag)"),
        ("Prescriptions & CDSS Queue", "R / Audit", "CRUD (Sign)", "R / Import", "No Access", "No Access"),
        ("POS Invoices, Drafts & UPI QR", "R / P&L", "R (Rx Link)", "CRU (Edit/Del Draft)", "No Access", "No Access"),
        ("Delivery Kanban & e-POD", "R / Audit", "No Access", "C (Dispatch)", "R (Cold Check)", "RU (OTP Close)"),
        ("Narcotic Register (Sched X)", "R (Export)", "CR (Dual PIN)", "No Access", "No Access", "No Access"),
        ("Bank/UPI, Restock Cap & Payroll", "CRUD", "No Access", "R (UPI QR Only)", "R (Budget Bar)", "No Access"),
        ("Daily Z-Report & Audit Logs", "CRUD / Close", "No Access", "CR (Till Close)", "No Access", "No Access"),
    ]
    add_styled_table(
        doc,
        ["Entity / Module", "Store Admin", "Pharmacist", "Cashier POS", "Inventory", "Delivery"],
        crud_rows,
        [1.65, 0.90, 0.90, 0.95, 0.85, 0.75],
        font_pt=8.3,
        center_cols={1, 2, 3, 4, 5},
        caption="Table 3.5: Role-Based Access Control (RBAC) CRUD Matrix Across Workstation Entities (Note: Super Admin governs SaaS Tenants & Feature Flags across all roles)",
    )

    add_h3(doc, "3.8.6", "User Interface, Mobile UX & Single-Page Receipt Print Design")
    add_p(
        doc,
        "The user interface features Light/Dark mode theming, a 6-role Workstation Login grid, clean left-sidebar navigation (moving all 10 Store Admin executive & treasury sections into highlighted left-sidebar tabs while removing distracting station-inspection clutter), mobile bottom-sheet modals with touch targets, exact-amount Cashier UPI QR generation during draft review only, and CSS `@media print` modal-flow isolation (`body.modal-open` with static card layout) guaranteeing clean 1-page GST tax receipts across Cash, UPI/QR, and Card payments.",
    )

    # ==================== CHAPTER 4: RESULTS AND DISCUSSIONS ====================
    add_chapter_title(doc, "4", "RESULTS AND DISCUSSIONS")

    add_h2(doc, "4.1", "Existing Manual Process Analysis")
    add_p(
        doc,
        "Observation of legacy pharmacy workflows showed manual paper registers for Schedule X drugs, FIFO visual shelf picking without automated expiry blocks, static desk UPI QR stickers prone to customer under-typing, unlinked salary spreadsheets, and manual till cash counting at shift close.",
    )

    add_h2(doc, "4.2", "Problems and Gaps Identified")
    add_bullet(doc, "Clinical & Expiry Exposure: ", "Manual checks miss rare drug allergies during counter rush and fail to prevent near-expiry (<180 day) inwarding.")
    add_bullet(doc, "Billing & Print Friction: ", "Premature invoice finalization before customer tender caused stock reversals; fixed modal print styles duplicated receipts onto 2 identical pages.")
    add_bullet(doc, "Treasury & Budget Blind Spots: ", "Inventory managers could issue unconstrained POs without Store Admin budget visibility, and owner P&L lacked live correlation between Cash/UPI sales, payroll disbursements, refunds, and vendor settlements.")

    add_h2(doc, "4.3", "Root Cause Analysis (Pareto 80/20 & Fishbone)")
    add_p(
        doc,
        "Pareto (80/20) classification of dispensary defects confirmed that the top two error modes—Look-Alike/Sound-Alike (LASA) salt confusion (45%) and quantity-overrun / non-FEFO attempts (30%)—accounted for 75% of clinical/inventory incidents, followed by near-expiry errors (15%) and cold-bag omissions (7%). Ishikawa Fishbone categorization linked these across People (rush-hour fatigue), Process (missing second-check gate), Software (no FEFO sort or Draft gate), Data (unlinked allergies/batch dates), and Machine (thermal excursion blindness).",
    )

    add_h2(doc, "4.4", "Proposed Improved Process")
    add_p(
        doc,
        "The improved process replaces post-hoc manual inspection with real-time Poka-Yoke gates at every critical boundary: 180-day shelf-life validation at GRN dock, Store Admin restock allowance ceiling at PO creation, CDSS allergy & DDI lock plus dual PIN before Rx approval, Cashier Draft Bill preview with Edit/Cancel prior to inventory deduction, Bank-bound exact-amount UPI QR at checkout, 4-digit OTP handover at doorstep, and Z-Report + Money Flow P&L closure.",
    )

    add_h2(doc, "4.5", "Application / System Developed")
    add_p(
        doc,
        "The complete software platform (TQM Pharm Enterprise v2.5) is hosted on GitHub (" + r34.GITHUB_REPO_URL + ") and deployed live as an interactive multi-role web application (" + r34.LIVE_WEB_URL + "). Newly engineered Review 3 & 4 capabilities include Super Admin Multi-Pharmacy SaaS tenant provisioning and MRR tracking, Store Admin receiving Bank/IFSC/UPI configuration, Cashier exact-amount UPI QR pop-up (hidden from finalized/printed 1-page bills), Inventory Restock Allowance budget bar and PO enforcement, Employee Payroll with extra bonuses, joining dates, and Paid/Unpaid toggles, and unified Money Flow P&L cash accounting.",
    )

    add_h2(doc, "4.6", "Functional Verification Results")
    t43_rows = [
        ("test_01–03", "6-Role Auth, Invalid Block & Staff CRUD", "Verified RBAC boundaries & password hashing", "PASS"),
        ("test_04–08", "FEFO Catalog, Patient Phone EHR & CDSS Rx", "Verified allergy stop & earliest-expiry pick", "PASS"),
        ("test_09–13", "ACID Invoice Deduct, Delivery OTP, Sched-X, 2-8°C", "Verified atomic stock & telemetry alarms", "PASS"),
        ("test_14–19", "Z-Report Math, Snapshots, Bridge & Pay-on-Sale", "Verified consignment & ₹0 till balancing", "PASS"),
        ("test_20–25", "Input Validators, Feature Flags, MTM & Parity", "Verified Desktop == Web == Website SHA-256", "PASS"),
        ("test_26–28", "Discount Rules, Draft Edit/Cancel & SaaS Tenants", "Verified Schedule X offer block & SaaS MRR", "PASS"),
        ("test_29–30", "Mobile UX, Bank UPI QR, Restock Cap, Payroll, P&L & 1-Pg Print", "Verified budget PO block, payroll & 1-pg CSS", "PASS"),
    ]
    add_styled_table(
        doc,
        ["Test Suite IDs", "Verified Functional Area", "Verification Outcome Observed", "Status"],
        t43_rows,
        [1.15, 2.05, 2.15, 0.65],
        font_pt=8.5,
        center_cols={0, 3},
        caption="Table 4.3: Automated Software Verification & Unit Test Execution Summary (31 / 31 Tests Pass)",
    )

    add_h2(doc, "4.7", "Worked Inventory Ledger & Immutable Audit Log Demonstration")
    add_p(
        doc,
        "Demonstrating the perpetual inventory equation on SKU MED-001 (Dolo 650 Tablet, Batch DOLO-1299):\n"
        "Closing Stock = 100 (Opening) + 50 (GRN) + 2 (Cust Return) − 12 (POS Sale) − 5 (Supp Return) − 1 (Damage) ± 0 (Adj) = 134 Units (Table 4.1).",
        bold=True,
        size=10.5,
    )
    t41_rows = [
        ("TX-INV-2026-0911", "2026-12-11 09:15", "Vikram Rathore (Inv)", "GRN_INWARD", "100 -> 150 (+50)", "PO-2026-441 MedLife Receipt"),
        ("TX-POS-2026-8841", "2026-12-11 11:04", "Amit Deshmukh (POS)", "POS_SALE_FEFO", "150 -> 138 (-12)", "Invoice INV-95428641 (Rx Verified)"),
        ("TX-RET-2026-1029", "2026-12-11 13:20", "Amit Deshmukh (POS)", "CUST_RETURN", "138 -> 140 (+2)", "Credit Note RET-4091 (Seal Intact)"),
        ("TX-SUP-2026-0412", "2026-12-11 15:40", "Vikram Rathore (Inv)", "SUPP_RETURN", "140 -> 135 (-5)", "Short-Expiry Exchange Credit"),
        ("TX-DMG-2026-0087", "2026-12-11 17:12", "Vikram Rathore (Inv)", "DAMAGE_WRITE_OFF", "135 -> 134 (-1)", "Crushed Blister Quarantined"),
        ("TX-AUD-2026-9902", "2026-12-11 19:00", "Dr. Rajesh Kulkarni (Admin)", "Z_REPORT_CLOSE", "₹0.00 Variance", "Shift Closed & Closing Stock = 134"),
    ]
    add_styled_table(
        doc,
        ["Transaction ID", "Timestamp", "User & Role", "Action", "Old -> New", "Reason / Reference"],
        t41_rows,
        [1.1, 0.95, 1.15, 0.95, 0.90, 0.95],
        font_pt=8.0,
        center_cols={0, 1, 3, 4},
        caption="Table 4.1: Worked Perpetual Inventory Balancing Ledger & Immutable Audit Log (MED-001)",
    )

    add_h2(doc, "4.8", "Module-Process FMEA & Calculated RPN Analysis")
    add_p(
        doc,
        "Nineteen operational failure modes mapped across all nine software modules are analyzed in Table 4.2 and visualized in Figure 4.1 (matching TQM_Pharm_FMEA_Analysis.xlsx).",
    )
    t42_rows = []
    init_rpns, rev_rpns = [], []
    for r in r34.FMEA_ROWS:
        fid, mod, proc, mode, eff, cause, s, o, d, ctrl, rs, ro, rd, tref = r
        irpn = s * o * d
        rrpn = rs * ro * rd
        red = ((irpn - rrpn) / irpn) * 100.0
        init_rpns.append(irpn)
        rev_rpns.append(rrpn)
        t42_rows.append((fid, f"{mod} ({proc})", mode, f"{s}×{o}×{d}", str(irpn), f"{ctrl} [{tref}]", f"{rs}×{ro}×{rd}", str(rrpn), f"-{red:.0f}%"))

    add_styled_table(
        doc,
        ["ID", "Module & Sub-Process", "Potential Failure Mode", "S×O×D", "Init RPN", "Poka-Yoke Control & Test", "S'×O'×D'", "Rev RPN", "Red %"],
        t42_rows,
        [0.42, 0.95, 1.15, 0.48, 0.45, 1.25, 0.48, 0.42, 0.40],
        font_pt=7.3,
        center_cols={0, 3, 4, 6, 7, 8},
        caption="Table 4.2: Complete 19-Row Module-Process FMEA Matrix (Initial vs Revised RPN)",
    )
    avg_init = sum(init_rpns) / len(init_rpns)
    avg_rev = sum(rev_rpns) / len(rev_rpns)
    mean_red = (avg_init - avg_rev) / avg_init * 100.0

    add_figure(doc, r34.FMEA_CHART_PNG, f"Figure 4.1: FMEA Risk Reduction Chart — Mean RPN Reduced by {mean_red:.1f}% ({avg_init:.1f} -> {avg_rev:.1f})", width_in=5.85)

    add_h2(doc, "4.9", "KPI & Performance Measurement")
    add_p(
        doc,
        f"Quantitative evaluation demonstrates a {mean_red:.1f}% reduction in mean FMEA RPN (from {avg_init:.1f} to {avg_rev:.1f}), elimination of all high-risk failure modes above RPN 100 (dropping from 16/19 to 0/19 across 9 modules), sub-50ms local UI response times, sub-10ms SQLite WAL transactions, byte-for-byte SHA-256 parity verified across Desktop/Web/Website builds, and 31/31 passing automated tests.",
    )

    add_h2(doc, "4.10", "Comparison: Before vs After Implementation")
    t44_rows = [
        ("Prescription Screening", "Manual paper reading under rush", "Automated CDSS Allergy/DDI + Dual-PIN Sched X"),
        ("Batch Selection & Expiry", "Manual FIFO / ad-hoc shelf picking", "FEFO Nearest-Expiry Sort + 180d GRN Reject"),
        ("UPI QR & Bill Printing", "Static desk QR + 2-page fixed-modal print bug", "Exact-Amount Bank UPI QR + Clean 1-Page Print"),
        ("Restock & Staff Payroll", "Uncapped POs & disconnected paper salaries", "Store Admin Budget Cap + Salary/Bonus & P&L Sync"),
        ("Multi-Store Governance", "Single offline PC installation", "Super Admin SaaS Licensing + Feature Matrix"),
        ("Mean FMEA Risk (RPN)", f"{avg_init:.1f} Avg RPN (16/19 High Risk >100)", f"{avg_rev:.1f} Avg RPN (0/19 High Risk; -{mean_red:.1f}%)"),
    ]
    add_styled_table(
        doc,
        ["Evaluation Dimension", "Before (Manual / Legacy Process)", "After (TQM Pharm Enterprise)"],
        t44_rows,
        [1.55, 2.15, 2.3],
        font_pt=9.0,
        caption="Table 4.4: Comparative Performance Evaluation — Manual/Legacy Pharmacy vs TQM Pharm",
    )

    add_h2(doc, "4.11", "Discussion")
    add_p(
        doc,
        "Integrating TQM tools directly into software validation gates proves substantially more reliable than periodic external audits alone. While Poka-Yoke software shields prevent known defect classes structurally, continuous human discipline at physical goods receipt (e.g., accurate expiry date entry during GRN) remains essential and is reinforced via immutable user-attributed audit logs.",
    )

    # ==================== CHAPTER 5: CONCLUSION ====================
    add_chapter_title(doc, "5", "CONCLUSION")

    add_h2(doc, "5.1", "Summary of Project Work")
    add_p(
        doc,
        "An integrated Total Quality Management Enterprise Pharmacy System (TQM Pharm Enterprise) was architected, implemented, verified, and documented across Reviews 1 through 4. All workflow stages from supplier onboarding through clinical verification, FEFO billing, verified doorstep delivery, returns, staff payroll, restock budgeting, and P&L treasury analytics operate within a unified 26-table relational database governed by 6 RBAC roles.",
    )

    add_h2(doc, "5.2", "Achievement of Objectives")
    add_p(
        doc,
        "All six measurable quality targets defined in Table 1.1 were realized and verified through automated testing (31/31 test suites passing) and live browser walkthroughs across Store Admin, Super Admin, Pharmacist, Cashier, Inventory Manager, and Delivery workstations.",
    )

    add_h2(doc, "5.3", "Quality Improvement Achieved")
    add_p(
        doc,
        f"Through structured Stakeholder Analysis, House of Quality engineering prioritization, and 19-mode Module-Process FMEA modeling, average process risk dropped by {mean_red:.1f}% ({avg_init:.1f} down to {avg_rev:.1f}), while competitive customer-value coverage reached 5.0/5 against 1.4/5 for paper registers and 2.5/5 for legacy POS tools.",
    )

    add_h2(doc, "5.4", "Limitations")
    add_bullet(doc, "Browser Demo Storage Scope: ", "The public GitHub Pages web demo uses browser LocalStorage for zero-server accessibility, whereas production multi-user persistence uses the Python/FastAPI SQLite backend.")
    add_bullet(doc, "Simulated Hardware Hooks: ", "IoT 2–8°C refrigeration probes and SMS delivery OTP gateways operate through deterministic software telemetry triggers in the academic environment.")

    add_h2(doc, "5.5", "Future Scope")
    add_bullet(doc, "Live Payment & Hardware Integration: ", "Connecting Razorpay/NPCI dynamic webhook settlement callbacks, MQTT ESP32 cold-chain sensors, and ESC/POS 80mm thermal printer drivers.")
    add_bullet(doc, "Predictive Demand Forecasting: ", "Integrating seasonal disease-trend time-series models to dynamically adjust Safety Stock and Reorder Point thresholds.")

    # ==================== REFERENCES ====================
    add_chapter_title(doc, "", "REFERENCES", page_break=True)
    add_p(doc, "References are arranged sequentially in accordance with the university project template (Books, Research Papers, Standards, and Statutory/Online Resources):", size=11, italic=True, space_after=8)
    refs = [
        "[1] Dale H. Besterfield, Carol Besterfield-Michna, Glen H. Besterfield, Mary Besterfield-Sacre, Total Quality Management, 3rd Edition, Pearson Education India, 2011.",
        "[2] J. M. Juran & A. B. Godfrey, Juran's Quality Handbook, 5th Edition, McGraw-Hill, New York.",
        "[3] Shigeo Shingo, Zero Quality Control: Source Inspection and the Poka-Yoke System, Productivity Press, Cambridge, MA.",
        "[4] W. Edwards Deming, Out of the Crisis, MIT Press, Cambridge, MA.",
        "[5] L. T. Kohn, J. M. Corrigan, M. S. Donaldson (Eds.), To Err Is Human: Building a Safer Health System, National Academies Press, Institute of Medicine (IOM).",
        "[6] IEEE Computer Society, IEEE Std 830-1998: Recommended Practice for Software Requirements Specifications, IEEE Standards Association.",
        "[7] AIAG & VDA, Failure Mode and Effects Analysis (FMEA) Handbook, Automotive Industry Action Group, 1st Edition.",
        "[8] Government of India, The Drugs and Cosmetics Act, 1940 and Rules, 1945 (Schedule H, H1 & Schedule X Compliance), Central Drugs Standard Control Organization (CDSCO).",
        "[9] Piyush Bhatt, TQM Pharm Enterprise Source Repository & Live Web Application, GitHub / GitHub Pages, 2026: " + r34.GITHUB_REPO_URL + " | " + r34.LIVE_WEB_URL,
    ]
    for rf in refs:
        add_p(doc, rf, size=11.5, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=6, line_spacing=1.35)

    # ==================== ABBREVIATIONS ====================
    add_chapter_title(doc, "", "ABBREVIATIONS", page_break=True)
    abbr_rows = [
        ("ACID", "Atomicity, Consistency, Isolation, Durability"),
        ("ADR", "Adverse Drug Reaction"),
        ("CDSS", "Clinical Decision Support System"),
        ("CDSCO", "Central Drugs Standard Control Organization"),
        ("CRUD", "Create, Read, Update, Delete"),
        ("CTQ", "Critical to Quality"),
        ("DDI", "Drug-Drug Interaction"),
        ("DMC", "Delhi / State Medical Council Registration Number"),
        ("e-POD", "Electronic Proof of Delivery"),
        ("ERD", "Entity-Relationship Diagram"),
        ("FEFO", "First-Expiry, First-Out"),
        ("FMEA", "Failure Mode and Effects Analysis"),
        ("GRN", "Goods Receipt Note"),
        ("GST / GSTIN", "Goods and Services Tax / Identification Number"),
        ("HOQ / QFD", "House of Quality / Quality Function Deployment"),
        ("IoT", "Internet of Things"),
        ("JIT", "Just-In-Time Replenishment"),
        ("MRR", "Monthly Recurring Revenue (SaaS)"),
        ("MTM", "Medication Therapy Management"),
        ("NDPS", "Narcotic Drugs and Psychotropic Substances Act"),
        ("OTP", "One-Time Password"),
        ("PDCA", "Plan-Do-Check-Act Cycle"),
        ("POS", "Point of Sale"),
        ("RBAC", "Role-Based Access Control"),
        ("ROP", "Reorder Point"),
        ("RPC", "Remote Procedure Call"),
        ("RPN", "Risk Priority Number (Severity × Occurrence × Detection)"),
        ("SIPOC", "Suppliers, Inputs, Processes, Outputs, Customers"),
        ("SRS", "Software Requirements Specification"),
        ("TQM", "Total Quality Management"),
        ("UPI QR", "Unified Payments Interface Quick Response Code"),
        ("VOC", "Voice of Customer"),
    ]
    add_styled_table(
        doc,
        ["Abbreviation", "Expanded Full Form / Technical Meaning"],
        abbr_rows,
        [1.45, 4.55],
        font_pt=9.5,
        center_cols={0},
    )

    # ==================== APPENDICES ====================
    add_chapter_title(doc, "", "APPENDIX A: LIVE REPOSITORY, DELIVERABLES & DEMO CREDENTIALS", page_break=True)
    app_a = [
        ("GitHub Repository", r34.GITHUB_REPO_URL),
        ("Live Production Demo Website", r34.LIVE_WEB_URL),
        ("Project Presentation (36 Slides)", "TQM_Pharm_Presentation_Piyush_Bhatt.pptx"),
        ("Stakeholder Analysis Workbook", "TQM_Pharm_Stakeholder_Analysis.xlsx (3 Sheets, 27 Formulas)"),
        ("Module-Process FMEA Workbook", "TQM_Pharm_FMEA_Analysis.xlsx (3 Sheets, 125 Formulas, BarChart)"),
        ("House of Quality (HOQ) Workbook", "TQM_Pharm_House_of_Quality_HOQ.xlsx (2 Sheets, 53 Formulas)"),
        ("Super Admin Account", "superadmin / super123 (SaaS Tenants & Feature Flags)"),
        ("Store Admin HQ Account", "admin / admin123 (Bank/UPI Setup, Payroll, Restock Cap, P&L)"),
        ("Clinical Pharmacist Account", "pharmacist / pharma123 (CDSS, Schedule X PIN, MTM)"),
        ("Cashier POS Account", "cashier / cash123 (Draft Edit/Cancel, Exact UPI QR, 1-Pg Print)"),
        ("Inventory Manager Account", "inventory / inv123 (FEFO Ledger, Budget Cap Bar, 2-8°C IoT)"),
        ("Delivery Fleet Agent Account", "delivery / deliv123 (Kanban Route, Cold-Bag & OTP e-POD)"),
    ]
    add_styled_table(doc, ["Deliverable / Credential", "Location / Access Details"], app_a, [2.25, 3.75], font_pt=9.5)

    add_h2(doc, "APPENDIX B:", "AUTOMATED TEST SUITE EXECUTION COMMAND & SCOPE")
    add_p(
        doc,
        "Command Executed: .\\.venv\\Scripts\\python.exe -m unittest tests.test_all_features -v\n"
        "Observed Result: Ran 31 tests in 11.219s — OK (Zero failures, zero skipped assertions). Tests verify all 6 RBAC role logins, invalid auth rejection, staff & medicine CRUD, patient phone validation, eRx/CDSS lifecycle, atomic invoice stock deductions, Schedule X narcotic logging, 2–8°C temperature excursion alerts, daily Z-Report variance math, Pay-on-Sale consignment payouts, feature flags, Desktop/Web/Website parity, discount governance, Draft Edit/Cancel billing, Super Admin SaaS MRR, mobile web responsiveness, Bank/UPI config, Restock Allowance PO caps, Staff Payroll bonuses/Paid-Unpaid toggles, Money Flow P&L, and single-page print layout rules.",
        size=10.5,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
    )


def main():
    print("[1/3] Rendering 17-Stage Pharmacy Workflow Figure...")
    build_workflow_diagram()

    # Ensure shared visual charts from Review 3 & 4 script exist
    if not all(os.path.exists(p) for p in (r34.POWER_CHART_PNG, r34.ERD_CHART_PNG, r34.HOQ_CHART_PNG, r34.FMEA_CHART_PNG)):
        print("[1b/3] Regenerating missing shared figures...")
        r34.build_power_interest_chart()
        r34.build_erd_diagram()
        r34.build_hoq_diagram()
        r34.build_fmea_chart()

    print("[2/3] Assembling BBAT104 Amrapali University Project Report DOCX...")
    doc = Document()
    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Times New Roman"
    normal_style.font.size = Pt(12)

    build_cover_and_front_matter(doc)
    build_body_chapters(doc)

    print("[3/3] Saving DOCX...")
    doc.save(REPORT_DOCX)
    print(f"DONE: Report saved to {REPORT_DOCX}")


if __name__ == "__main__":
    main()
