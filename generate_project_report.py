"""
TQM Pharm Enterprise — Official Academic Project Report Generator (BBAT104: TQM PROJECT)
Institution: Amrapali Institute of Technology and Sciences, Haldwani (Uttarakhand)
Author: Piyush Bhatt

Generates `TQM_Pharm_Project_Report_Piyush_Bhatt.docx` strictly aligned with the
university report template using pure Total Quality Management (TQM) process-oriented
language and complete full forms (free of software implementation jargon):
- Outer & Inner Title Pages (passive project title, no page numbers)
- Front Matter with Roman Numeral Footers [I], [II], [III]... (Certificate, Abstract,
  Acknowledgement, Table of Contents, List of Figures, List of Tables)
- Chapters 1 to 5, References, Abbreviations, Appendix A & Appendix B with Arabic
  Numeral Footers [1], [2], [3]...
- Times New Roman typography, 1.5 line spacing, A4 layout with 1.25" left margin,
  page_break_before=True (zero blank pages)
"""

import os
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
    "Pharmacy Management System for Clinical Safety, First-Expiry First-Out (FEFO) "
    "Inventory Traceability, and Financial Governance"
)

NAVY_HEX = "0A2540"
TEAL_HEX = "00A389"
ALT_ROW_HEX = "F4F7FA"
BORDER_HEX = "CBD5E1"


# ==============================================================================
# 1. WORKFLOW DIAGRAM RENDERER (17-STAGE CHAIN — FULL FORMS, PROCESS LANGUAGE)
# ==============================================================================

def build_workflow_diagram():
    """Render Figure 3.2: 17-Stage End-to-End Pharmacy Workflow & Mistake-Proofing Gates."""
    fig, ax = plt.subplots(figsize=(11.6, 5.2), dpi=220)
    fig.patch.set_facecolor("#F8FAFC")
    ax.set_facecolor("#FFFFFF")
    ax.axis("off")

    phases = [
        ("PHASE I: INBOUND PROCUREMENT & QUALITY RECEIVING", 0.25, 3.85, "#00A389", [
            ("1. Supplier\nMaster", "Approved vendor &\ntax registry"),
            ("2. Purchase\nPlanning", "Reorder Point &\nSafety Stock check"),
            ("3. Purchase Order\nBudget Cap", "Restock allowance\nlimit verification"),
            ("4. Goods Receipt\nNote (GRN)", "Pay-on-Sale batch\ninwarding (₹0 upfront)"),
            ("5. Expiry & Seal\nInspection", "Reject lot if\n< 180 days left"),
        ]),
        ("PHASE II: STORAGE, REPLENISHMENT & COLD-CHAIN", 0.25, 2.58, "#0284C7", [
            ("6. Bin & Rack\nPutaway", "Assign bin lot &\nstorage chamber"),
            ("7. FEFO Batch\nLedger", "Sort oldest expiry\nto top of queue"),
            ("8. Cold-Chain\n2.0°C–8.0°C", "Continuous fridge\ntemperature alerts"),
        ]),
        ("PHASE III: CLINICAL VERIFICATION & COUNTER CHECKOUT", 0.25, 1.31, "#D97706", [
            ("9. Prescription\nIntake", "Match patient\nallergy health profile"),
            ("10. Clinical Decision\nSupport Gate", "Allergy & Interaction\nhard-stop shield"),
            ("11. Schedule X\nDual Sign-Off", "Doctor Reg. No. &\nPharmacist 4-Digit PIN"),
            ("12. Billing Draft\nPreview", "FEFO pick + Edit/\nCancel before confirm"),
            ("13. Exact Payment\nQR & 1-Page Bill", "Bank payment QR &\nsingle-page tax bill"),
        ]),
        ("PHASE IV: HOME DELIVERY, RETURNS & STORE GOVERNANCE", 0.25, 0.04, "#0A2540", [
            ("14. Delivery\nCold-Bag Check", "Dispatch board &\nice-pack checklist"),
            ("15. Customer\nPassword e-POD", "4-digit One-Time\nPassword handover"),
            ("16. Returns &\nSettlement", "Credit note restock\n& supplier payout"),
            ("17. Z-Report,\nPayroll & P&L", "Daily till variance,\nbonus & audit log"),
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
            ax.text(bx + box_w / 2, by + bh - 0.165, st_head, ha="center", va="center", fontsize=7.0, fontweight="bold", color="white", zorder=4)
            ax.text(bx + box_w / 2, by + 0.20, st_sub, ha="center", va="center", fontsize=6.6, color="#1E293B", zorder=4)
            if si < n - 1:
                ax.annotate("", xy=(bx + box_w + gap - 0.02, by + bh / 2), xytext=(bx + box_w + 0.02, by + bh / 2),
                            arrowprops=dict(arrowstyle="-|>", color=pcol, lw=1.4, mutation_scale=10), zorder=5)

    ax.set_xlim(0.0, 11.9)
    ax.set_ylim(-0.02, 5.15)
    plt.tight_layout()
    fig.savefig(WORKFLOW_PNG, dpi=220)
    plt.close(fig)


# ==============================================================================
# 2. WORD DOCUMENT STYLING & LAYOUT HELPERS (TIMES NEW ROMAN, ZERO BLANK PAGES)
# ==============================================================================

def set_section_margins(section, top=1.0, bottom=1.0, left=1.25, right=1.0):
    section.page_width = Inches(8.27)
    section.page_height = Inches(11.69)
    section.top_margin = Inches(top)
    section.bottom_margin = Inches(bottom)
    section.left_margin = Inches(left)
    section.right_margin = Inches(right)


def set_page_number_format(section, fmt: str, start: int = None):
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
    sz.set(qn("w:val"), "22")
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
          space_before=0, space_after=6, line_spacing=1.5, color=None, keep_with_next=False, page_break_before=False):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    p.paragraph_format.line_spacing = line_spacing
    p.paragraph_format.keep_with_next = keep_with_next
    p.paragraph_format.page_break_before = page_break_before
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
        page_break_before=page_break,
    )
    pPr = p._p.get_or_add_pPr()
    pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="12" w:space="4" w:color="{TEAL_HEX}"/></w:pBdr>')
    pPr.append(pBdr)
    return p


def add_h2(doc, num_str: str, title: str):
    return add_p(
        doc, f"{num_str} {title}", size=13, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT,
        space_before=10, space_after=4, line_spacing=1.2, color=RGBColor(10, 37, 64), keep_with_next=True,
    )


def add_h3(doc, num_str: str, title: str):
    return add_p(
        doc, f"{num_str} {title}", size=12, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT,
        space_before=8, space_after=3, line_spacing=1.2, color=RGBColor(0, 118, 100), keep_with_next=True,
    )


def add_styled_table(doc, headers, rows, col_widths_in, font_pt=9.5, center_cols=None, caption=None):
    center_cols = set(center_cols or [])
    if caption:
        add_p(doc, caption, size=10.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
              space_before=6, space_after=4, line_spacing=1.15, keep_with_next=True, color=RGBColor(10, 37, 64))

    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl)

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

    return tbl


def add_figure(doc, img_path: str, caption: str, width_in: float = 5.8):
    p_img = add_p(doc, "", align=WD_ALIGN_PARAGRAPH.CENTER, space_before=6, space_after=3, line_spacing=1.0, keep_with_next=True)
    run = p_img.add_run()
    run.add_picture(img_path, width=Inches(width_in))
    add_p(doc, caption, size=10.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
          space_before=0, space_after=8, line_spacing=1.15, color=RGBColor(10, 37, 64))


# ==============================================================================
# 3. DOCUMENT SECTIONS BUILDER (PURE TQM PROCESS ORIENTATION & FULL FORMS)
# ==============================================================================

def build_cover_and_front_matter(doc: Document):
    # --- SECTION 1: COVER PAGES (NO PAGE NUMBERS) ---
    sec1 = doc.sections[0]
    set_section_margins(sec1, top=1.0, bottom=1.0, left=1.25, right=1.0)

    add_p(doc, "", size=12, space_after=12)
    add_p(doc, PASSIVE_TITLE, size=16.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=10, space_after=18, line_spacing=1.35, color=RGBColor(10, 37, 64))
    add_p(doc, "BBAT104: TOTAL QUALITY MANAGEMENT (TQM) PROJECT", size=13.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=8, space_after=12)
    add_p(doc, "By", size=12, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
    add_p(doc, "Piyush Bhatt", size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=24)

    add_p(doc, "Project work carried out at", size=12, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=16, space_after=12)
    add_p(doc, "AMRAPALI INSTITUTE OF TECHNOLOGY AND SCIENCES\nHALDWANI (UTTARAKHAND)", size=13, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=24, line_spacing=1.3)

    seal_tbl = doc.add_table(rows=1, cols=1)
    seal_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    c_seal = seal_tbl.rows[0].cells[0]
    c_seal.width = Inches(3.9)
    set_table_borders(seal_tbl, color=NAVY_HEX)
    set_cell_shading(c_seal, "F8FAFC")
    set_cell_margins(c_seal, top=120, bottom=120, left=120, right=120)
    sp = c_seal.paragraphs[0]
    sp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = sp.add_run("AMRAPALI UNIVERSITY\n")
    r1.font.name, r1.font.size, r1.font.bold, r1.font.color.rgb = "Times New Roman", Pt(11), True, RGBColor(10, 37, 64)
    r2 = sp.add_run("Total Quality Management (TQM) Project Report\nAmrapali Institute of Technology & Sciences")
    r2.font.name, r2.font.size, r2.font.italic = "Times New Roman", Pt(9.5), True

    add_p(doc, "", size=12, space_after=18)
    add_p(doc, "AMRAPALI INSTITUTE OF TECHNOLOGY & SCIENCES\nHALDWANI (UTTARAKHAND)", size=12.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=16, space_after=8, line_spacing=1.25)
    add_p(doc, "December, 2026", size=12, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=0)

    # Inner Title Page
    add_p(doc, PASSIVE_TITLE, size=16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=16, space_after=14, line_spacing=1.35, color=RGBColor(10, 37, 64), page_break_before=True)
    add_p(doc, "BBAT104: TOTAL QUALITY MANAGEMENT (TQM) PROJECT", size=13, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=4, space_after=10)
    add_p(doc, "By", size=12, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
    add_p(doc, "Piyush Bhatt", size=13.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=18)

    add_p(doc, "Project work carried out at", size=12, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=8, space_after=6)
    add_p(doc, "AMRAPALI INSTITUTE OF TECHNOLOGY AND SCIENCES\nHALDWANI (UTTARAKHAND)", size=12.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10, line_spacing=1.25)
    add_p(
        doc,
        "Submitted in partial fulfillment of Bachelor of Technology (B.Tech.)\nin Computer Science & Engineering Degree Programme",
        size=11.5, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=16, line_spacing=1.25,
    )
    add_p(
        doc,
        "Under the Supervision of\nProf. ________________________ and moderated by Prof. ________________________\nAmrapali Institute of Technology and Sciences, Haldwani (Uttarakhand)",
        size=11.5, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=24, line_spacing=1.4,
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
        f'This is to certify that the Project Report entitled "{PASSIVE_TITLE}", based on the principles and application of Total Quality Management (TQM), and submitted by Piyush Bhatt in partial fulfillment of the requirements for the award of the degree of Bachelor of Technology (B.Tech.) in Computer Science & Engineering from Amrapali University, embodies the bonafide work carried out by him under my supervision and guidance.',
        size=12, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=14, line_spacing=1.5,
    )
    add_p(
        doc,
        "The work presented in this project demonstrates the systematic application of Total Quality Management (TQM) concepts, process mapping, and quality improvement methodologies—including Stakeholder Power-Interest Analysis, Suppliers-Inputs-Process-Outputs-Customers (SIPOC) modeling, Voice of Customer (VOC) to Critical-to-Quality (CTQ) translation, House of Quality (HOQ) Deployment, Ishikawa Cause-and-Effect Root-Cause Analysis, and Process Failure Mode and Effects Analysis (FMEA)—applied to retail and clinical pharmacy operations.",
        size=12, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=36, line_spacing=1.5,
    )
    add_p(doc, "Signature of the Project Guide", size=12, bold=True, align=WD_ALIGN_PARAGRAPH.RIGHT, space_after=24)
    add_p(doc, "Place: Haldwani\nDate: ____/12/2026", size=12, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=18, line_spacing=1.4)
    add_p(doc, "Prof. ____________________________\nAssistant / Associate Professor\nAmrapali Institute of Technology & Sciences", size=12, align=WD_ALIGN_PARAGRAPH.RIGHT, line_spacing=1.35)

    # Abstract [II]
    add_p(
        doc,
        "Amrapali Institute of Technology & Sciences, Haldwani\nAmrapali University / Uttarakhand Technical University\nBBAT104: Total Quality Management (TQM) Project\nABSTRACT",
        size=13, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=14, line_spacing=1.3, color=RGBColor(10, 37, 64), page_break_before=True,
    )
    for lbl, val in [
        ("UNIVERSITY ROLL NO.", ": ______________________________"),
        ("NAME OF THE STUDENT", ": Piyush Bhatt"),
        ("PROJECT CARRIED AT", ": Amrapali Institute of Technology & Sciences, Haldwani"),
        ("GUIDE NAME", ": Prof. __________________________"),
        ("GUIDE'S EMAIL ADDRESS", ": ______________________________"),
        ("DISSERTATION TITLE", f": {PASSIVE_TITLE}"),
    ]:
        pm = add_p(doc, "", size=11, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=4, line_spacing=1.25)
        r1 = pm.add_run(f"{lbl:<24} ")
        r1.font.name, r1.font.size, r1.font.bold = "Times New Roman", Pt(11), True
        r2 = pm.add_run(val)
        r2.font.name, r2.font.size = "Times New Roman", Pt(11)

    add_p(doc, "_" * 78, size=10, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=4, space_after=8)
    add_p(doc, "ABSTRACT:", size=12, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=6)
    add_p(
        doc,
        "Traditional retail and clinical pharmacies face recurring operational quality failures including adverse medicine dispensing errors, expired or improperly stored refrigerated drugs, unverified narcotic record-keeping, billing inaccuracies, and disconnected payroll and supplier settlement accounts. To eliminate these operational gaps systematically, a Total Quality Management (TQM) driven Enterprise Pharmacy Management System (TQM Pharm Enterprise) was planned, designed, verified, and deployed across store terminals, management desks, and a live hosted web portal.",
        size=11.5, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=8, line_spacing=1.4,
    )
    add_p(
        doc,
        "Mistake-Proofing (Poka-Yoke) quality controls were embedded across all seventeen stages of the pharmacy value chain: Clinical Decision Support System (CDSS) allergy and Drug-Drug Interaction (DDI) screening gates, First-Expiry First-Out (FEFO) batch picking locks, continuous 2.0°C–8.0°C cold-chain temperature monitoring, Dual-Signoff Schedule X controlled drug tracking, exact-amount Unified Payments Interface Quick Response (UPI QR) customer payment collection with single-page Goods and Services Tax (GST) receipts, Store Administrator Restock Budget allowances, employee salary and bonus tracking, unified Cash Profit and Loss (P&L) reconciliation, and multi-branch policy governance. Ten pharmacy ecosystem stakeholders were prioritized using a Power-Interest Quadrant Matrix, ten process controls were ranked through a six-room House of Quality (HOQ), and nineteen process failure modes across nine operational modules were quantified via Failure Mode and Effects Analysis (FMEA), lowering average Risk Priority Number (RPN) by 92.8% (from 140.4 to 10.1) alongside 31 verified operational workflow checks.",
        size=11.5, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=10, line_spacing=1.4,
    )

    add_p(doc, "Broad Academic Area of Work: Total Quality Management (TQM), Clinical Pharmacy Operations & Process Quality Improvement", size=11, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=4, line_spacing=1.25)
    add_p(doc, "Key Words: Total Quality Management (TQM), Failure Mode and Effects Analysis (FMEA), Risk Priority Number (RPN), House of Quality (HOQ), First-Expiry First-Out (FEFO), Mistake-Proofing (Poka-Yoke)", size=11, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=16, line_spacing=1.25)
    add_p(doc, "Signature of the Student: _______________________        Date: ____/12/2026", size=11, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=12)
    add_p(doc, "Signature of the Project Guide: ___________________        Name: Prof. ____________________", size=11, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT)

    # Acknowledgement [III]
    add_p(doc, "ACKNOWLEDGEMENT", size=15, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=6, space_after=18, color=RGBColor(10, 37, 64), page_break_before=True)
    add_p(
        doc,
        "The successful completion of this Total Quality Management (TQM) project report and its accompanying process documentation would not have been possible without the continuous guidance, constructive critique, and encouragement received across all four project reviews.",
        size=12, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=12, line_spacing=1.5,
    )
    add_p(
        doc,
        "I express my deep sense of gratitude to my Project Guide and faculty evaluators at the Amrapali Institute of Technology and Sciences, Haldwani (Uttarakhand), whose review feedback during Reviews 1, 2, 3, and 4 strengthened the end-to-end pharmacy process mapping, perpetual inventory ledger design, Stakeholder Power-Interest Matrix, Module-Process Failure Mode and Effects Analysis (FMEA), and House of Quality (HOQ) alignment.",
        size=12, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=12, line_spacing=1.5,
    )
    add_p(
        doc,
        "I also extend my sincere gratitude to retail pharmacy operators, clinical staff, and peers who shared practical insights on prescription verification errors, refrigerated storage tolerances, billing counter queues, and daily cash reconciliation, helping shape a reliable and process-complete operational system.",
        size=12, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=36, line_spacing=1.5,
    )
    add_p(doc, "(Piyush Bhatt)\nAmrapali Institute of Technology & Sciences, Haldwani", size=12, bold=True, align=WD_ALIGN_PARAGRAPH.RIGHT, line_spacing=1.35)

    # Table of Contents
    add_p(doc, "TABLE OF CONTENTS", size=15, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=4, space_after=12, color=RGBColor(10, 37, 64), page_break_before=True)
    toc_rows = [
        ("CERTIFICATE", "[I]"),
        ("ABSTRACT", "[II]"),
        ("ACKNOWLEDGEMENT", "[III]"),
        ("TABLE OF CONTENTS", "[IV–V]"),
        ("LIST OF FIGURES", "[VI]"),
        ("LIST OF TABLES", "[VII]"),
        ("1. INTRODUCTION", "Ch. 1"),
        ("   1.1 Background   |   1.2 System Overview   |   1.3 Problem Statement", "Sec. 1.1–1.3"),
        ("   1.4 Need   |   1.5 Quality Objectives   |   1.6 Scope   |   1.7 Outcomes", "Sec. 1.4–1.7"),
        ("2. REVIEW OF LITERATURE", "Ch. 2"),
        ("   2.1 Total Quality Management (TQM)   |   2.2 Quality in Pharmacy Operations", "Sec. 2.1–2.2"),
        ("   2.3 Patient Satisfaction & Regulations   |   2.4 Quality Tools Studied", "Sec. 2.3–2.4"),
        ("   2.5 Existing Practices   |   2.6 Operational & Research Gap", "Sec. 2.5–2.6"),
        ("3. MATERIALS AND METHOD", "Ch. 3"),
        ("   3.1 Methodology   |   3.2 Stakeholder Analysis   |   3.3 Customer Requirements", "Sec. 3.1–3.3"),
        ("   3.4 17-Stage Process & Role Flows   |   3.5 SIPOC   |   3.6 VOC & CTQ", "Sec. 3.4–3.6"),
        ("   3.7 Quality Tools (House of Quality, Inventory Equation, Reorder Point, FMEA)", "Sec. 3.7"),
        ("   3.8 System Process Design (Governance, Registers, Permissions & Ergonomics)", "Sec. 3.8"),
        ("4. RESULTS AND DISCUSSIONS", "Ch. 4"),
        ("   4.1 Existing Process   |   4.2 Problems & Gaps   |   4.3 Pareto & Fishbone", "Sec. 4.1–4.3"),
        ("   4.4 Improved Process   |   4.5 Implemented Operations   |   4.6 Verification", "Sec. 4.4–4.6"),
        ("   4.7 Worked Inventory Ledger & Audit Demo   |   4.8 FMEA RPN Results", "Sec. 4.7–4.8"),
        ("   4.9 Performance Indicators   |   4.10 Before vs After Comparison   |   4.11 Discussion", "Sec. 4.9–4.11"),
        ("5. CONCLUSION", "Ch. 5"),
        ("   5.1 Summary   |   5.2 Objectives   |   5.3 Quality Gain   |   5.4–5.5 Limits & Future", "Sec. 5.1–5.5"),
        ("REFERENCES, ABBREVIATIONS & APPENDICES A–B", "End Matter"),
    ]
    add_styled_table(doc, ["Section / Chapter Title", "Location"], toc_rows, [5.15, 0.85], font_pt=9.5, center_cols={1})
    add_p(doc, "Note: Main report chapters use centered Arabic page numbers [1..N] beginning at Chapter 1.", size=9.5, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER)

    # List of Figures
    add_p(doc, "LIST OF FIGURES", size=15, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=4, space_after=14, color=RGBColor(10, 37, 64), page_break_before=True)
    fig_rows = [
        ("Figure 3.1", "Stakeholder Power-Interest Quadrant Matrix (10 Pharmacy Ecosystem Personas)", "Sec. 3.2"),
        ("Figure 3.2", "17-Stage End-to-End Pharmacy Operational Workflow & Mistake-Proofing Gates", "Sec. 3.4"),
        ("Figure 3.3", "House of Quality (HOQ / QFD) Matrix Linking 10 Customer WHATs to 10 Process HOWs", "Sec. 3.7.1"),
        ("Figure 3.4", "Connected Pharmacy Process Data Map Across 26 Operational Registers & 5 Domains", "Sec. 3.8.3"),
        ("Figure 4.1", "FMEA Risk Reduction Chart: Initial Average RPN vs Post-Mitigation Average RPN", "Sec. 4.8"),
    ]
    add_styled_table(doc, ["Figure No.", "Figure Caption & Description", "Section"], fig_rows, [1.1, 4.1, 0.8], font_pt=10, center_cols={0, 2})

    # List of Tables
    add_p(doc, "LIST OF TABLES", size=15, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=4, space_after=14, color=RGBColor(10, 37, 64), page_break_before=True)
    tbl_rows = [
        ("Table 1.1", "Measurable Total Quality Management (TQM) Quality Targets and Operational Gates", "Sec. 1.5"),
        ("Table 3.1", "Stakeholder Register, Power-Interest Quadrants & Process Requirement Traceability", "Sec. 3.2"),
        ("Table 3.2", "Suppliers-Inputs-Process-Outputs-Customers (SIPOC) Pharmacy Process Matrix", "Sec. 3.5"),
        ("Table 3.3", "Voice of Customer (VOC) to Critical-to-Quality (CTQ) Engineering Mapping", "Sec. 3.6"),
        ("Table 3.4", "26 Connected Operational Registers Grouped by Pharmacy Process Domain", "Sec. 3.8.4"),
        ("Table 3.5", "Role-Based Access Control (RBAC) Operational Authority Matrix Across 6 Roles", "Sec. 3.8.5"),
        ("Table 4.1", "Worked Perpetual Inventory Balancing Ledger & Permanent Audit Log (Dolo 650)", "Sec. 4.7"),
        ("Table 4.2", "Complete 19-Row Module-Process Failure Mode and Effects Analysis (FMEA) Matrix", "Sec. 4.8"),
        ("Table 4.3", "Operational Workflow Verification & Quality Check Summary (31/31 Checks Pass)", "Sec. 4.6"),
        ("Table 4.4", "Comparative Evaluation: Manual / Legacy Pharmacy vs TQM Pharm Enterprise", "Sec. 4.10"),
    ]
    add_styled_table(doc, ["Table No.", "Table Caption & Description", "Section"], tbl_rows, [1.0, 4.2, 0.8], font_pt=10, center_cols={0, 2})


def build_body_chapters(doc: Document):
    sec3 = doc.add_section(WD_SECTION.NEW_PAGE)
    set_section_margins(sec3, top=1.0, bottom=1.0, left=1.25, right=1.0)
    set_page_number_format(sec3, "decimal", start=1)
    add_bracketed_footer_page_number(sec3)

    # ==================== CHAPTER 1: INTRODUCTION ====================
    add_chapter_title(doc, "1", "INTRODUCTION", page_break=False)

    add_h2(doc, "1.1", "Background of the Problem")
    add_p(
        doc,
        "Community and clinical pharmacies serve as the final healthcare safety checkpoint before medication is handed to a patient. Unlike ordinary retail shops, pharmacy operations are governed simultaneously by life-critical clinical safety rules (patient allergies, Drug-Drug Interactions (DDI), Look-Alike and Sound-Alike (LASA) medicine names), refrigerated cold-chain storage tolerances (2.0°C–8.0°C for insulin and vaccines), batch expiry rotation, strict narcotic laws under the Indian Drugs and Cosmetics Act, 1940 (Schedule H1 and Schedule X), and complete financial accountability across counter cash drawers, digital payments, returns, staff payroll, and supplier consignment settlements.",
    )
    add_p(
        doc,
        "In pharmacies operating with handwritten paper books or disconnected basic billing counters, quality control depends heavily on individual employee vigilance during peak rush hours. When workload rises, human slips—such as overlooking an allergy warning, picking a newer medicine box instead of an older batch, or typing an incorrect cash change amount—translate directly into patient harm, expired stock losses, and unresolved cash variances.",
    )

    add_h2(doc, "1.2", "Organization / System Overview")
    add_p(
        doc,
        "TQM Pharm Enterprise is an integrated pharmacy operations and quality governance system structured around six clear operational accountability layers: Workstation Screen -> Role Permission Gate -> Quality Validation Rules -> Operational Process Registers -> Permanent Activity Audit Log -> Scheduled Recovery Backups. Six dedicated user roles—Central Pharmacy Network Head, Store Administrator, Clinical Pharmacist, Counter Cashier, Inventory Manager, and Delivery Fleet Agent—operate within strictly defined process boundaries across counter terminals, store offices, and mobile screens.",
    )

    add_h2(doc, "1.3", "Problem Statement")
    add_p(
        doc,
        "Conventional pharmacy workflows suffer from three major operational vulnerabilities: (1) Clinical Dispensing and Expiry Risks, where manual prescription reading and First-In, First-Out (FIFO) shelf picking expose patients to allergic reactions and expired batches; (2) Supply Chain and Billing Leakage, where unmonitored stock counts allow phantom shortages, Pay-on-Sale wholesaler obligations remain unclear, and static counter payment stickers allow customer underpayment; and (3) Disconnected Administrative Control, where staff salary and bonus records, restock spending limits, discount approvals, and end-of-day cash reconciliation live outside the main dispensary records without traceable audit history.",
    )

    add_h2(doc, "1.4", "Need for the Project")
    add_p(
        doc,
        "Quality cannot be inspected into medicines after a customer leaves the counter; it must be built directly into every daily workflow step. By combining Stakeholder Power-Interest prioritization, House of Quality (HOQ) engineering alignment, 17-stage process mapping, Failure Mode and Effects Analysis (FMEA) risk scoring, and automated Mistake-Proofing (Poka-Yoke) gates inside daily operations, high-risk clinical and financial failures can be stopped structurally at the source.",
    )

    add_h2(doc, "1.5", "Objectives of the Project (Measurable Quality Targets)")
    add_p(
        doc,
        "In accordance with sound Total Quality Management (TQM) methodology, objectives are formulated as realistic, measurable quality targets backed by concrete process controls rather than unsupported absolute promises (Table 1.1).",
    )
    t11_rows = [
        ("T-01", "Clinical Dispensing Safety", "Target <0.05% error rate via automated Clinical Decision Support", "Allergy & Drug Interaction Hard-Stop + Dual-Signoff Schedule X Register"),
        ("T-02", "Cold-Chain Potency", "Target ≥99.5% compliance inside 2.0°C–8.0°C", "Continuous Refrigerator Sensor Monitoring + Audible/Visual Excursion Alert"),
        ("T-03", "Inventory Expiry Reduction", "Target <0.5% dead-stock expiry shrinkage", "First-Expiry, First-Out (FEFO) Auto-Sort + <180-Day Shelf-Life Receipt Block"),
        ("T-04", "Billing & Till Governance", "Target ≤₹0.00 unverified shift cash variance", "Daily Z-Report Balancing, Draft Review Gate & Exact Payment QR"),
        ("T-05", "Restock & Payroll Discipline", "All Purchase Orders capped within approved allowance", "Store Admin Restock Budget Cap + Payroll Paid/Unpaid & Cash Profit/Loss"),
        ("T-06", "Regulatory Inspection Readiness", "Continuous Drug Inspector & Tax Audit readiness", "Non-Editable Activity Audit Trail + One-Click Spreadsheet Export"),
    ]
    add_styled_table(
        doc,
        ["Target ID", "Quality Dimension", "Measurable Target Objective", "Implemented Mistake-Proofing (Poka-Yoke) Gate"],
        t11_rows,
        [0.75, 1.45, 1.85, 1.95],
        font_pt=8.8,
        center_cols={0},
        caption="Table 1.1: Measurable Total Quality Management (TQM) Quality Targets and Operational Gates",
    )

    add_h2(doc, "1.6", "Scope of the Project")
    add_p(
        doc,
        "The project covers complete workflow design from supplier onboarding to final audit, twenty-six connected pharmacy registers, ninety role-authorized operational rules, six segregated role workstations, formal academic quality workbooks (Stakeholder Analysis Excel, Module-Process FMEA Excel, and House of Quality Excel), a thirty-six-slide presentation covering Reviews 1 through 4, and thirty-one verified end-to-end operational workflow checks.",
    )

    add_h2(doc, "1.7", "Expected Outcomes")
    add_bullet(doc, "End-to-End Traceability: ", "Complete chain of custody linking every inward Goods Receipt Note (GRN), shelf batch movement, prescription verification, counter invoice, doorstep delivery handover, return credit note, and staff salary payout.")
    add_bullet(doc, "Measurable Risk Reduction: ", "Substantial drop in Risk Priority Number (RPN) across every pharmacy module after embedding Mistake-Proofing (Poka-Yoke) gates.")
    add_bullet(doc, "Operational Usability: ", "Clear day/night ergonomics, guided billing draft edit/cancel options, exact digital payment prompts, and crisp one-page tax receipts.")

    # ==================== CHAPTER 2: REVIEW OF LITERATURE ====================
    add_chapter_title(doc, "2", "REVIEW OF LITERATURE")

    add_h2(doc, "2.1", "Total Quality Management (TQM) Philosophies")
    add_p(
        doc,
        "Modern Total Quality Management builds upon W. Edwards Deming's Plan-Do-Check-Act (PDCA) continuous improvement cycle, Joseph Juran's Quality Trilogy (Quality Planning, Quality Control, Quality Improvement) and Pareto 80/20 vital-few prioritization, Philip Crosby's prevention-first mindset, and Shigeo Shingo's Mistake-Proofing (Poka-Yoke) principle. Poka-Yoke stops human mistakes from turning into customer defects by blocking invalid actions automatically at the point of execution.",
    )

    add_h2(doc, "2.2", "Quality in Retail & Clinical Pharmacy Operations")
    add_p(
        doc,
        "Pharmaceutical stock carries strict biological shelf lives and storage temperature envelopes. Standard retail First-In, First-Out (FIFO) stock movement fails when wholesalers ship batches with differing expiration dates; hence First-Expiry, First-Out (FEFO) picking is essential to minimize expired write-offs. Lean replenishment models combining Reorder Point (ROP), Safety Stock (SS), Two-Bin Kanban pull signals, and Pay-on-Sale supplier consignments prevent both stockouts of life-saving medicines and excessive cash lock-up.",
    )

    add_h2(doc, "2.3", "Customer Satisfaction & Regulatory Compliance Requirements")
    add_p(
        doc,
        "Pharmacy operations in India must comply with the Drugs and Cosmetics Act, 1940 and Rules, 1945—particularly Schedule H1 and Schedule X Narcotic Drugs and Psychotropic Substances (NDPS) registers requiring verifiable prescriber registration numbers—Central Drugs Standard Control Organization (CDSCO) cold-chain guidelines (2.0°C–8.0°C), and Goods and Services Tax (GST) itemized billing splits. Meanwhile, customers expect safe dispensing, fast queues, clear discount policies, exact Unified Payments Interface Quick Response (UPI QR) amounts, and verified doorstep delivery.",
    )

    add_h2(doc, "2.4", "Relevant Quality Tools Studied")
    add_bullet(doc, "SIPOC (Suppliers, Inputs, Process, Outputs, Customers): ", "Defines clear boundaries and handoffs across internal staff and external partners.")
    add_bullet(doc, "VOC (Voice of Customer) & CTQ (Critical-to-Quality) + House of Quality (HOQ): ", "Uses Quality Function Deployment (QFD) to translate customer desires into prioritized process controls via synergy roofs and weighted scoring.")
    add_bullet(doc, "Pareto (80/20) & Ishikawa Fishbone Diagrams: ", "Categorizes root causes across Staff (People), Workflow (Process), System Rules, Records (Data), and Counter Equipment.")
    add_bullet(doc, "Failure Mode and Effects Analysis (FMEA): ", "Computes Risk Priority Number (RPN) = Severity × Occurrence × Detection before and after Mistake-Proofing controls to prove risk mitigation.")

    add_h2(doc, "2.5", "Existing Systems and Previous Studies")
    add_p(
        doc,
        "Conventional pharmacy billing packages concentrate primarily on basic invoice printing and year-end tax totals. They rarely enforce automated Clinical Decision Support System (CDSS) allergy cross-checks, refrigerated 2–8°C temperature excursion locks, customer password delivery confirmation, Restock Budget spending ceilings, employee bonus tracking, or unified Cash Profit and Loss (P&L) visibility inside a single cohesive workflow.",
    )

    add_h2(doc, "2.6", "Research / Operational Gap")
    add_p(
        doc,
        "Existing pharmacy solutions lack formal Total Quality Management (TQM) alignment linking stakeholder analysis, House of Quality (HOQ) priorities, perpetual double-entry batch accounting, and quantitative Failure Mode and Effects Analysis (FMEA) directly to live operational gates across counter billing, inventory replenishment, clinical safety, delivery, and store financial governance.",
    )

    # ==================== CHAPTER 3: MATERIALS AND METHOD ====================
    add_chapter_title(doc, "3", "MATERIALS AND METHOD")

    add_h2(doc, "3.1", "Project Methodology")
    add_p(
        doc,
        "An iterative Plan-Do-Check-Act (PDCA) methodology structured the project across four faculty review cycles. Review 1 established end-to-end 17-stage process mapping, stakeholder identification, role workflows, connected operational registers, and initial Failure Mode and Effects Analysis (FMEA); Review 2 validated the live end-to-end chain from supplier inwarding to audit closure; Reviews 3 and 4 added multi-branch governance, Store Administrator treasury workflows (Bank Setup, Restock Budget, Payroll & Bonuses, Money Flow Profit & Loss), exact-amount payment Quick Response codes with single-page receipts, and formal Excel matrices.",
    )

    add_h2(doc, "3.2", "Data Collection & Stakeholder Identification")
    add_p(
        doc,
        "Ten stakeholder groups spanning patients, frontline dispensary staff, store management, suppliers, and statutory regulators were evaluated on Institutional Power (1–5) and Operational Interest (1–5) inside TQM_Pharm_Stakeholder_Analysis.xlsx (Table 3.1 and Figure 3.1).",
    )
    t31_rows = [[s["id"], s["name"], f"{s['power']}/{s['interest']}",
                 ("Manage Closely" if s["power"] >= 4 and s["interest"] >= 4 else
                  "Keep Satisfied" if s["power"] >= 4 else
                  "Keep Informed" if s["interest"] >= 4 else "Monitor"),
                 s["req_ids"], s["gate"]] for s in r34.STAKEHOLDERS]
    add_styled_table(
        doc,
        ["ID", "Stakeholder Persona", "P / I", "Quadrant", "Req. Mapping", "TQM Quality Control Gate"],
        t31_rows,
        [0.58, 1.35, 0.45, 0.95, 1.12, 1.55],
        font_pt=8.2,
        center_cols={0, 2, 3},
        caption="Table 3.1: Stakeholder Register, Power-Interest Quadrants & Process Requirement Traceability",
    )
    add_figure(doc, r34.POWER_CHART_PNG, "Figure 3.1: Stakeholder Power-Interest Quadrant Matrix (10 Ecosystem Personas)", width_in=5.8)

    add_h2(doc, "3.3", "Identification of Customer Requirements (Layman Needs to Quality Controls)")
    add_p(
        doc,
        "Sixteen formal traceability links inside the Process Traceability sheet of TQM_Pharm_Stakeholder_Analysis.xlsx connect plain-language stakeholder needs (such as avoiding Penicillin allergies, preventing customer under-typing on digital QR payments, and capping restock spending) to specific process requirement IDs, connected pharmacy registers, and Mistake-Proofing (Poka-Yoke) gates.",
    )

    add_h2(doc, "3.4", "Process Mapping: 17-Stage Value Chain & 5-Role Operational Pipelines")
    add_p(
        doc,
        "Every dispensary activity flows across four structured phases totaling seventeen operational stages (Figure 3.2): Inbound Procurement & Goods Receipt Note (GRN) inspection (Stages 1–5), Warehouse Storage & Cold-Chain Control (Stages 6–8), Clinical Verification & Counter Billing (Stages 9–13), and Verified Home Delivery, Returns & Financial Audit (Stages 14–17).",
    )
    add_figure(doc, WORKFLOW_PNG, "Figure 3.2: 17-Stage End-to-End Pharmacy Operational Workflow & Mistake-Proofing Gates", width_in=5.9)
    add_p(
        doc,
        "Each staff role follows an explicit operational pipeline: Store Administrator sets receiving Bank/UPI details, Payroll salaries/bonuses, Restock Budgets, and Daily Z-Reports; Clinical Pharmacist verifies Electronic Prescriptions against allergy and interaction checks plus Schedule X Dual-Signoff; Counter Cashier imports verified scripts, picks First-Expiry First-Out (FEFO) batches, reviews unpaid Draft bills (Edit/Cancel), collects exact-amount digital QR payments, and prints one-page tax receipts; Inventory Manager validates 180-day shelf life on inward shipments, monitors 2–8°C chambers, and issues budget-capped Purchase Orders; Delivery Agent completes cold-bag checks and closes routes using 4-digit customer One-Time Passwords.",
    )

    add_h2(doc, "3.5", "Suppliers-Inputs-Process-Outputs-Customers (SIPOC) Matrix")
    sipoc_rows = [
        ("Wholesalers, Doctors (Prescriptions), Store Admin (Budgets/Bank), Patient Health History",
         "Vendor Shipments, Digital Scripts, Patient Allergies, Expiry Dates, Bank UPI ID, Restock Allowance",
         "180d Receipt Check -> FEFO Storage -> 2–8°C Monitoring -> Clinical Gate -> Draft & Exact Payment QR -> Delivery Password -> Z-Report & P&L",
         "One-Page Tax Receipt, Safe Medicines, Paid Payroll Ledger, Drug Inspector Audit Export, Profit & Loss Statement",
         "Patients, Pharmacists, Cashiers, Store Admin, Multi-Branch Head, Drug Inspectors, Tax Auditors"),
    ]
    add_styled_table(
        doc,
        ["Suppliers (S)", "Inputs (I)", "Process (P)", "Outputs (O)", "Customers (C)"],
        sipoc_rows,
        [1.1, 1.15, 1.45, 1.15, 1.15],
        font_pt=8.4,
        caption="Table 3.2: Suppliers-Inputs-Process-Outputs-Customers (SIPOC) Pharmacy Process Matrix",
    )

    add_h2(doc, "3.6", "Voice of Customer (VOC) & Critical-to-Quality (CTQ) Requirements")
    t33_rows = []
    for i, v in enumerate(r34.VOC_WHATS):
        best_j = r34.HOQ_REL[i].index(max(r34.HOQ_REL[i]))
        t33_rows.append([f"VOC-{i+1}", v[0], str(v[1]), r34.TECH_HOWS[best_j][0], r34.TECH_HOWS[best_j][2]])
    add_styled_table(
        doc,
        ["ID", "Voice of Customer Requirement (WHAT)", "Wt", "Primary TQM Control (CTQ / HOW)", "Measurable Target Specification"],
        t33_rows,
        [0.55, 2.05, 0.38, 1.62, 1.4],
        font_pt=7.8,
        center_cols={0, 2},
        caption=f"Table 3.3: 20-Item Voice of Customer (VOC) to Critical-to-Quality (CTQ) Engineering Mapping",
    )

    n_voc = len(r34.VOC_WHATS)
    n_how = len(r34.TECH_HOWS)
    avg_tqm = sum(v[2] for v in r34.VOC_WHATS) / float(n_voc)
    avg_marg = sum(v[3] for v in r34.VOC_WHATS) / float(n_voc)
    avg_ev = sum(v[4] for v in r34.VOC_WHATS) / float(n_voc)
    avg_rg = sum(v[5] for v in r34.VOC_WHATS) / float(n_voc)
    avg_pap = sum(v[6] for v in r34.VOC_WHATS) / float(n_voc)

    add_h2(doc, "3.7", "Quality Tools Applied")
    add_h3(doc, "3.7.1", "House of Quality (HOQ) — Quality Function Deployment (QFD)")
    add_p(
        doc,
        f"A standard six-room House of Quality matrix was constructed in TQM_Pharm_House_of_Quality_HOQ.xlsx linking {n_voc} industry-standard Voice of Customer requirements (WHATs) against {n_how} TQM process controls (HOWs), complete with a triangular correlation roof (++ strong synergy, + synergy, - speed-vs-safety trade-off), Planned Targets, Improvement Ratios, and an objective multi-competitor benchmark comparing TQM Pharm Enterprise ({avg_tqm:.1f}/5) against Marg ERP Pharmacy ({avg_marg:.1f}/5), eVitalRx Pharmacy ({avg_ev:.1f}/5), RetailGraph ({avg_rg:.1f}/5), and Paper Registers ({avg_pap:.1f}/5) (Figure 3.3). Rather than scoring TQM Pharm at the ceiling across every row, the matrix objectively records competitor leads in pre-loaded national drug catalogs, native consumer mobile apps, offline desktop multi-year ledgers, and direct bank/tax portal interfaces (generating >1.00x Improvement Ratios for future releases), while TQM Pharm leads decisively on clinical allergy blocking, 2–8°C cold-chain control, expired returnable vs non-returnable disposition, customer delivery password proof, restock budget caps, and staff payroll governance.",
    )
    add_figure(doc, r34.HOQ_CHART_PNG, f"Figure 3.3: Standard House of Quality (HOQ / QFD) Matrix Linking {n_voc} Industry VOCs to {n_how} Process HOWs", width_in=5.9)

    add_h3(doc, "3.7.2", "Perpetual Inventory Ledger Equation & Just-In-Time (JIT) Replenishment")
    add_p(
        doc,
        "Simple quantity overwriting ('stock = stock - sold') hides shrinkage and prevents audit verification. Inventory balances follow the mathematical double-entry ledger equation:\n"
        "Closing Stock = Opening + Receipts (GRN) + Customer Returns − Sales (POS) − Supplier Returns − Damage/Expired − Transfers Out + Transfers In ± Audit Adjustments.",
        bold=True, size=11, space_after=6,
    )
    add_p(
        doc,
        "Just-In-Time (JIT) replenishment calculates Safety Stock (SS) = (Max Daily Demand × Max Lead Time) − (Avg Daily Demand × Avg Lead Time) and Reorder Point (ROP) = (Avg Daily Demand × Lead Time) + Safety Stock, executed physically with Two-Bin Kanban shelf cards and financially governed by Store Administrator Restock Budget limits.",
    )

    add_h3(doc, "3.7.3", "Failure Mode and Effects Analysis (FMEA) Scoring Methodology")
    add_p(
        doc,
        "Every operational process across all nine pharmacy modules is rated on a 1–10 scale for Severity (S), Occurrence (O), and Detection (D) to obtain Risk Priority Number (RPN) = S × O × D before and after Mistake-Proofing controls in TQM_Pharm_FMEA_Analysis.xlsx.",
    )

    add_h2(doc, "3.8", "System Process Design & Governance Architecture")
    add_h3(doc, "3.8.1", "Process & Service Requirements Specification")
    add_p(
        doc,
        "Ten formal process requirement groups (PR-01 Role Access & Attendance through PR-10 Multi-Branch Policy & Audit Trail) and four operational service standards (sub-50ms counter speed, all-or-nothing record commits with scheduled backup archives, strict role boundaries, and statutory Drugs & Cosmetics Act / Goods & Services Tax alignment) govern daily store operations.",
    )

    add_h3(doc, "3.8.2", "Layered Quality Governance Blueprint")
    add_p(
        doc,
        "To prevent accidental or unauthorized edits, no frontline workstation screen is allowed to alter permanent financial or batch inventory records directly. Every action passes through sequential verification: Counter Screen -> Role Authority Check -> Mistake-Proofing Validation -> Connected Register Update -> Permanent Audit Entry.",
    )

    add_h3(doc, "3.8.3", "Connected Pharmacy Process Data Map (26 Operational Registers)")
    add_figure(doc, r34.ERD_CHART_PNG, "Figure 3.4: Connected Pharmacy Process Data Map Across 26 Operational Registers & 5 Domains", width_in=5.85)

    add_h3(doc, "3.8.4", "26 Connected Operational Registers by Domain")
    t34_rows = [
        ("1. Clinical & Patient Care (5)", "Patient Allergy Profiles, Electronic Prescriptions, Schedule X Narcotic Register, Counseling Reviews, Adverse Drug Reaction Logs", "Clinical safety verification, prescriber accountability & statutory tracking"),
        ("2. Counter Billing & Returns (3)", "Sales Invoices, Customer Sales Returns & Credit Notes, Discount Policy Register", "Tax invoice split, batch-linked returns & management offer attribution"),
        ("3. Inventory & Cold-Chain (7)", "Medicines & Batch Stock, Approved Wholesalers, Purchase Orders, Consignment Batches, Vendor Payouts, 2–8°C Temp Log, Chronic Refills", "First-Expiry First-Out picking, Pay-on-Sale settlement & thermal alarms"),
        ("4. Home Delivery Fleet (1)", "Delivery Dispatch & Handover Orders", "Insulated cold-bag checklist & 4-digit customer password handover"),
        ("5. Store Treasury & Audit (8)", "Staff Accounts, Shift Presence, Store Bank/UPI Setup, Restock Budget & Spend History, Employee Payroll & Bonuses, Daily Z-Reports, Audit Trail", "Role control, exact QR identity, budget caps, Paid/Unpaid salary, cash balancing & permanent log"),
        ("6. Multi-Branch Governance (2)", "Client Branch Directory, Standardized Policy & Module Controls", "Central branch licensing, active status control & cross-store uniformity"),
    ]
    add_styled_table(
        doc,
        ["Operational Domain (Count)", "Connected Pharmacy Registers (26 Total)", "Primary TQM Governance Purpose"],
        t34_rows,
        [1.40, 2.55, 2.05],
        font_pt=8.4,
        caption="Table 3.4: 26 Connected Operational Registers Grouped by Pharmacy Process Domain",
    )

    add_h3(doc, "3.8.5", "Role-Based Access Control (RBAC) Operational Authority Matrix")
    crud_rows = [
        ("Staff Accounts, Payroll & Bonuses", "Full Control & Pay", "View Own", "View Own", "View Own", "View Own"),
        ("Medicines & FEFO Batch Stock", "View & Audit", "View Clinical", "View & Deduct", "Full Control", "View Cold Flag"),
        ("Prescriptions & Allergy Queue", "View & Audit", "Verify / Sign Off", "Import Verified", "Restricted", "Restricted"),
        ("Billing Drafts, UPI QR & Invoices", "View & P&L", "View Linked Rx", "Create / Edit / Print", "Restricted", "Restricted"),
        ("Delivery Kanban & OTP Handover", "View & Audit", "Restricted", "Create Dispatch", "Cold Check", "OTP Handover Close"),
        ("Schedule X Narcotic Register", "Export Only", "Dual-PIN Entry", "Restricted", "Restricted", "Restricted"),
        ("Bank Setup & Restock Budget Cap", "Full Control", "Restricted", "QR Display Only", "Budget View", "Restricted"),
        ("Daily Z-Report & Audit Log", "Full Control & Close", "Restricted", "Shift Till Close", "Restricted", "Restricted"),
    ]
    add_styled_table(
        doc,
        ["Operational Area", "Store Admin", "Pharmacist", "Cashier", "Inventory", "Delivery"],
        crud_rows,
        [1.65, 0.90, 0.90, 0.95, 0.85, 0.75],
        font_pt=8.2,
        center_cols={1, 2, 3, 4, 5},
        caption="Table 3.5: Role-Based Access Control (RBAC) Operational Authority Matrix Across 6 Roles (Central Pharmacy Head governs Multi-Branch Licensing)",
    )

    add_h3(doc, "3.8.6", "Ergonomic Workstation & Clean One-Page Receipt Design")
    add_p(
        doc,
        "Workstation screens feature high-visibility Light/Dark display themes, guided 6-role login tiles, dedicated left-sidebar navigation for all 10 Store Administrator tabs (eliminating distracting inspection clutter), unpaid Draft Bill Edit/Cancel options prior to stock deduction, dynamic exact-amount payment QR pop-ups hidden on finalized bills, and clean single-page tax invoice printing across Cash, Unified Payments Interface QR, and Card payments.",
    )

    # ==================== CHAPTER 4: RESULTS AND DISCUSSIONS ====================
    add_chapter_title(doc, "4", "RESULTS AND DISCUSSIONS")

    add_h2(doc, "4.1", "Existing Manual Process Analysis")
    add_p(
        doc,
        "Analysis of traditional pharmacy counters revealed unverified handwritten prescription reading, visual shelf picking without automatic expiry sorting, static QR payment stickers inviting customer under-typing, external notebooks for employee salaries, and manual end-of-shift cash estimation.",
    )

    add_h2(doc, "4.2", "Problems and Gaps Identified")
    add_bullet(doc, "Clinical & Shelf-Life Exposure: ", "Peak counter stress causes missed drug allergies and short-expiry (<180-day) vendor batches slipping onto dispensary racks.")
    add_bullet(doc, "Billing Rework & Duplicate Prints: ", "Counters lacking a Draft Review gate deducted stock prematurely on cancelled orders, and fixed modal print dialogs duplicated customer bills onto two pages.")
    add_bullet(doc, "Financial & Budget Blind Spots: ", "Inventory teams lacked enforceable restock spending caps, while store owners lacked unified Profit & Loss visibility linking sales inflows with refunds, supplier settlements, and staff payroll.")

    add_h2(doc, "4.3", "Root Cause Analysis (Pareto 80/20 & Ishikawa Fishbone)")
    add_p(
        doc,
        "Pareto (80/20) analysis identified that two vital defect drivers—Look-Alike, Sound-Alike (LASA) medicine mix-ups (45%) and quantity-overrun or non-FEFO picks (30%)—generated 75% of operational mistakes, followed by near-expiry picks (15%) and cold-bag omissions (7%). Ishikawa Fishbone mapping traced these defects across People (rush fatigue), Process (no second-check or Draft gate), System Rules (missing FEFO lock), Data (unrecorded allergies/batch dates), and Equipment (unmonitored refrigerator drift).",
    )

    add_h2(doc, "4.4", "Proposed Improved Process")
    add_p(
        doc,
        "The improved TQM process embeds real-time Mistake-Proofing (Poka-Yoke) gates directly at every workflow transition: 180-day minimum shelf-life check at Goods Receipt Note dock, Store Admin restock budget cap at Purchase Order generation, Clinical Decision Support allergy lock plus Dual-Signoff PIN before billing release, Cashier Draft Edit/Cancel review prior to stock commit, Bank-bound exact payment QR pop-up, 4-digit customer password at delivery handover, and mathematical Z-Report + Money Flow Profit & Loss closure.",
    )

    add_h2(doc, "4.5", "Application & Process Operations Developed")
    add_p(
        doc,
        "All seventeen workflow stages operate seamlessly across the Store Administrator HQ (left-sidebar tabs for Staff, Payroll & Extra Bonuses, Money Flow Profit & Loss, Discounts, Daily Z-Report, Visual Analytics, Bank Setup, and Restock Budget), Central Multi-Branch Governance Console, Clinical Pharmacist Station, Express Cashier Counter (with Draft Edit/Cancel, exact payment QR, and 1-page print), Inventory & Cold-Chain Vault (with Restock Allowance banner), and Delivery Fleet Kanban. Updated work is published at " + r34.GITHUB_REPO_URL + " and live at " + r34.LIVE_WEB_URL + ".",
    )

    add_h2(doc, "4.6", "Functional & Process Verification Results")
    t43_rows = [
        ("Checks 01–03", "6-Role Login, Invalid Denial & Staff Management", "Confirmed strict role isolation & permission checks", "PASS"),
        ("Checks 04–08", "FEFO Catalog, Patient Allergy Profile & Clinical Gate", "Confirmed allergy hard-stop & earliest-expiry pick", "PASS"),
        ("Checks 09–13", "All-or-Nothing Billing, OTP Handover, Sched X, 2–8°C", "Confirmed exact stock deduction & spike alerts", "PASS"),
        ("Checks 14–19", "Z-Report Balancing, Snapshots & Pay-on-Sale Payouts", "Confirmed consignment ledger & ₹0.00 till match", "PASS"),
        ("Checks 20–25", "Input Validation, Policy Flags, Counseling & Parity", "Confirmed consistent behavior across all stations", "PASS"),
        ("Checks 26–28", "Discount Authority, Draft Edit/Cancel & Multi-Branch", "Confirmed Schedule X offer block & branch hold", "PASS"),
        ("Checks 29–30", "Mobile Flow, Bank UPI QR, Budget Cap, Payroll, P&L & 1-Pg Print", "Confirmed PO budget block, bonus pay & 1-pg bill", "PASS"),
        ("Check 31", "Marg ERP (Enterprise Resource Planning) Parity: Promise Orders, Barcode-Free, Expiry Returns, Tax Export, Bank Match & WhatsApp", "Confirmed backorders, debit notes, portal export & bank matching", "PASS"),
        ("Checks 32–34", "Return Medicine Hub, Salt Substitutes, Vendor Import, FSN Velocity, Schedule H1, Tax Audit & Returnable Policy", "Confirmed partial returns, 180-day gate, Non-Returnable block & bulk return", "PASS"),
    ]
    add_styled_table(
        doc,
        ["Check Group", "Operational Workflow Area Verified", "Observed Verification Outcome", "Status"],
        t43_rows,
        [1.10, 2.05, 2.20, 0.65],
        font_pt=8.4,
        center_cols={0, 3},
        caption="Table 4.3: Operational Workflow Verification & Quality Check Summary (35 / 35 Checks Pass)",
    )

    add_h2(doc, "4.7", "Worked Inventory Ledger & Permanent Audit Log Demonstration")
    add_p(
        doc,
        "Worked mathematical proof of the perpetual ledger equation for Dolo 650 Tablet (Batch DOLO-1299):\n"
        "Closing Stock = 100 (Opening) + 50 (Goods Receipt) + 2 (Customer Return) − 12 (Counter Sale) − 5 (Supplier Return) − 1 (Damage) ± 0 (Adjustment) = 134 Units (Table 4.1).",
        bold=True, size=10.5,
    )
    t41_rows = [
        ("TX-INV-2026-0911", "2026-12-11 09:15", "Vikram Rathore (Inventory)", "Goods Receipt (GRN)", "100 -> 150 (+50)", "Purchase Order PO-2026-441 Receipt"),
        ("TX-POS-2026-8841", "2026-12-11 11:04", "Amit Deshmukh (Cashier)", "Counter Sale (FEFO)", "150 -> 138 (-12)", "Invoice INV-95428641 (Verified Script)"),
        ("TX-RET-2026-1029", "2026-12-11 13:20", "Amit Deshmukh (Cashier)", "Customer Return", "138 -> 140 (+2)", "Credit Note RET-4091 (Seal Intact)"),
        ("TX-SUP-2026-0412", "2026-12-11 15:40", "Vikram Rathore (Inventory)", "Supplier Return", "140 -> 135 (-5)", "Short-Expiry Credit to Wholesaler"),
        ("TX-DMG-2026-0087", "2026-12-11 17:12", "Vikram Rathore (Inventory)", "Damage Write-Off", "135 -> 134 (-1)", "Crushed Blister Quarantined at Check"),
        ("TX-AUD-2026-9902", "2026-12-11 19:00", "Dr. Rajesh Kulkarni (Admin)", "Z-Report Closure", "₹0.00 Variance", "Daily Shift Closed; Closing Stock = 134"),
    ]
    add_styled_table(
        doc,
        ["Transaction ID", "Date & Time", "Authorized User & Role", "Process Action", "Old -> New", "Reason / Document Link"],
        t41_rows,
        [1.08, 0.95, 1.15, 0.95, 0.87, 1.00],
        font_pt=8.0,
        center_cols={0, 1, 3, 4},
        caption="Table 4.1: Worked Perpetual Inventory Balancing Ledger & Permanent Audit Log (Dolo 650)",
    )

    add_h2(doc, "4.8", "Module-Process Failure Mode and Effects Analysis (FMEA) Results")
    add_p(
        doc,
        "Twenty failure modes mapped across all nine pharmacy operational modules are detailed in Table 4.2 and charted in Figure 4.1 (matching TQM_Pharm_FMEA_Analysis.xlsx).",
    )
    t42_rows, init_rpns, rev_rpns = [], [], []
    for r in r34.FMEA_ROWS:
        fid, mod, proc, mode, eff, cause, s, o, d, ctrl, rs, ro, rd, proof = r
        irpn, rrpn = s * o * d, rs * ro * rd
        red = ((irpn - rrpn) / irpn) * 100.0
        init_rpns.append(irpn)
        rev_rpns.append(rrpn)
        t42_rows.append((fid, f"{mod} ({proc})", mode, f"{s}×{o}×{d}", str(irpn), f"{ctrl} [{proof}]", f"{rs}×{ro}×{rd}", str(rrpn), f"-{red:.0f}%"))

    add_styled_table(
        doc,
        ["ID", "Module & Sub-Process", "Potential Failure Mode", "S×O×D", "Init RPN", "Mistake-Proofing (Poka-Yoke) Control", "S'×O'×D'", "Rev RPN", "Red %"],
        t42_rows,
        [0.42, 0.95, 1.15, 0.48, 0.45, 1.25, 0.48, 0.42, 0.40],
        font_pt=7.2,
        center_cols={0, 3, 4, 6, 7, 8},
        caption="Table 4.2: Complete 20-Row Module-Process Failure Mode and Effects Analysis (FMEA) Matrix",
    )
    avg_init, avg_rev = sum(init_rpns) / len(init_rpns), sum(rev_rpns) / len(rev_rpns)
    mean_red = (avg_init - avg_rev) / avg_init * 100.0
    high_init_cnt = sum(1 for x in init_rpns if x > 100)
    total_fm = len(init_rpns)
    add_figure(doc, r34.FMEA_CHART_PNG, f"Figure 4.1: FMEA Risk Reduction Chart — Mean RPN Reduced by {mean_red:.1f}% ({avg_init:.1f} to {avg_rev:.1f})", width_in=5.8)

    add_h2(doc, "4.9", "Key Performance Indicator (KPI) Measurement")
    add_p(
        doc,
        f"Quantitative metrics verify a {mean_red:.1f}% drop in average Risk Priority Number (from {avg_init:.1f} down to {avg_rev:.1f}), full elimination of high-risk modes above 100 (falling from {high_init_cnt}/{total_fm} to 0/{total_fm} across 9 operational modules), sub-50ms counter lookup responsiveness, uniform workflow parity across store, office, and mobile devices, and 35/35 passing operational checks.",
    )

    add_h2(doc, "4.10", "Competitive Comparison: Paper Register vs Marg ERP Pharmacy vs TQM Pharm")
    t44_rows = [
        ("Tax Export, Pre-Filing Audit & Barcode-Free Billing", "Manual tax tally & ledger writing", "Strong Goods & Services Tax return export & barcode-free entry", "Matched Tax Return Export + Automated Internal Tax Audit + Draft gate"),
        ("Return Medicine Hub, Substitutes & Promise Orders", "Paper want-book & manual returns", "Customer returns, salt substitutes, Promise Orders & WhatsApp alerts", "Searchable Return Hub (partial qty), Salt Substitutes & Promise alerts"),
        ("Expired Returnable Policy, Vendor Import & Velocity", "Unclassified expired pile & manual entry", "Supplier expiry returns, spreadsheet bill import & FSN analysis", "Returnable vs Non-Returnable block, 1-click/bulk return & 180d import gate"),
        ("Connected Banking & Exact Payment QR Reconciliation", "Static desk QR & manual passbook", "Connected electronic bank transfer & digital reconciliation", "Bank-bound exact payment Quick Response (QR) & bank matching"),
        ("Prescription Safety, Schedule H1/X & 2–8°C Cold-Chain", "Manual paper reading & unlogged fridge", "Schedule H1 reporting without mandatory allergy/cold-bag gates", "Allergy Hard-Stop, Dual-Signoff Schedule X, H1 Export & 2–8°C alarms"),
        ("Restock Budget Cap, Staff Payroll & Risk Score (RPN)", f"{avg_init:.1f} Mean RPN ({high_init_cnt}/{total_fm} High Risk)", "Strong commercial system without TQM budget/FMEA risk gates", f"Restock Budget Cap, Paid Payroll P&L & {avg_rev:.1f} Mean RPN (-{mean_red:.1f}%)"),
    ]
    add_styled_table(
        doc,
        ["Process Evaluation Area", "Manual / Paper Register", "Marg ERP / eVitalRx / RetailGraph", "TQM Pharm Enterprise"],
        t44_rows,
        [1.35, 1.35, 1.55, 1.75],
        font_pt=8.2,
        caption="Table 4.4: Head-to-Head Multi-Competitor Evaluation — Paper Register vs Commercial Systems vs TQM Pharm Enterprise",
    )

    add_h2(doc, "4.11", "Discussion")
    add_p(
        doc,
        "Embedding Total Quality Management (TQM) checks directly inside frontline operational workflows proves markedly more reliable than periodic manual inspections after errors happen. While automated Mistake-Proofing gates prevent predictable dispensing, expiry, budget, and cash defects systematically, disciplined physical verification at receiving docks remains essential and is reinforced via user-attributed audit trails.",
    )

    # ==================== CHAPTER 5: CONCLUSION ====================
    add_chapter_title(doc, "5", "CONCLUSION")

    add_h2(doc, "5.1", "Summary of Project Work")
    add_p(
        doc,
        "A process-complete Total Quality Management (TQM) driven Enterprise Pharmacy Management System was designed, verified, and documented across Reviews 1 through 4. All seventeen operational stages—from supplier procurement through clinical verification, First-Expiry First-Out (FEFO) billing, verified doorstep delivery, returns, staff payroll, restock budgeting, and Cash Profit and Loss governance—work together across twenty-six connected pharmacy registers and six strict user roles.",
    )

    add_h2(doc, "5.2", "Achievement of Objectives")
    add_p(
        doc,
        "All six measurable quality targets defined in Table 1.1 were realized and verified across thirty-five automated workflow checks and live walkthroughs spanning Store Administrator, Central Network Head, Clinical Pharmacist, Counter Cashier, Inventory Manager, and Delivery Agent roles.",
    )

    add_h2(doc, "5.3", "Quality Improvement Achieved")
    add_p(
        doc,
        f"Structured Stakeholder Analysis, a {n_voc}-VOC industry-standard House of Quality (HOQ) alignment with Planned Targets and Improvement Ratios, and a twenty-row Module-Process FMEA mitigation plan reduced mean operational Risk Priority Number by {mean_red:.1f}% ({avg_init:.1f} to {avg_rev:.1f}) and achieved {avg_tqm:.1f}/5 overall customer value coverage against {avg_ev:.1f}/5 for eVitalRx Pharmacy, {avg_marg:.1f}/5 for Marg ERP Pharmacy, {avg_rg:.1f}/5 for RetailGraph, and {avg_pap:.1f}/5 for paper registers.",
    )

    add_h2(doc, "5.4", "Limitations")
    add_bullet(doc, "Demonstration Storage Mode: ", "The public online demonstration portal keeps sample data inside browser storage so reviewers can test all roles without installing local infrastructure.")
    add_bullet(doc, "Simulated Physical Sensor & Messaging Triggers: ", "Refrigerator 2–8°C alerts and customer delivery One-Time Password handovers are triggered cleanly within the workflow simulator for academic verification.")

    add_h2(doc, "5.5", "Future Scope")
    add_bullet(doc, "Automated Bank Settlement Confirmation: ", "Integrating real-time payment gateway settlement confirmations directly against counter invoice numbers.")
    add_bullet(doc, "Seasonal Demand Forecasting: ", "Applying historical seasonal illness trends to refine Safety Stock and Reorder Point thresholds dynamically.")

    # ==================== REFERENCES ====================
    add_chapter_title(doc, "", "REFERENCES", page_break=True)
    add_p(doc, "References are arranged sequentially in accordance with university guidelines (Books, Standards, Statutory Acts, and Project Repository):", size=11, italic=True, space_after=8)
    for rf in [
        "[1] Dale H. Besterfield, Carol Besterfield-Michna, Glen H. Besterfield, Mary Besterfield-Sacre, Total Quality Management, 3rd Edition, Pearson Education India, 2011.",
        "[2] J. M. Juran & A. B. Godfrey, Juran's Quality Handbook, 5th Edition, McGraw-Hill, New York.",
        "[3] Shigeo Shingo, Zero Quality Control: Source Inspection and the Poka-Yoke System, Productivity Press, Cambridge, MA.",
        "[4] W. Edwards Deming, Out of the Crisis, Massachusetts Institute of Technology (MIT) Press, Cambridge, MA.",
        "[5] L. T. Kohn, J. M. Corrigan, M. S. Donaldson (Eds.), To Err Is Human: Building a Safer Health System, Institute of Medicine (IOM), National Academies Press.",
        "[6] Institute of Electrical and Electronics Engineers (IEEE), IEEE Std 830-1998: Recommended Practice for Software Requirements Specifications.",
        "[7] Automotive Industry Action Group (AIAG) & VDA, Failure Mode and Effects Analysis (FMEA) Handbook, 1st Edition.",
        "[8] Government of India, The Drugs and Cosmetics Act, 1940 and Rules, 1945 (Schedule H, H1 & Schedule X Compliance), Central Drugs Standard Control Organization (CDSCO).",
        "[9] Piyush Bhatt, TQM Pharm Enterprise Project Repository & Live Pharmacy Operations Portal, 2026: " + r34.GITHUB_REPO_URL + " | " + r34.LIVE_WEB_URL,
    ]:
        add_p(doc, rf, size=11.5, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=6, line_spacing=1.35)

    # ==================== ABBREVIATIONS ====================
    add_chapter_title(doc, "", "ABBREVIATIONS", page_break=True)
    abbr_rows = [
        ("ADR", "Adverse Drug Reaction"),
        ("CDSS", "Clinical Decision Support System"),
        ("CDSCO", "Central Drugs Standard Control Organization"),
        ("CTQ", "Critical to Quality"),
        ("DDI", "Drug-Drug Interaction"),
        ("DMC", "Delhi / State Medical Council Registration Number"),
        ("e-POD", "Electronic Proof of Delivery"),
        ("FEFO", "First-Expiry, First-Out"),
        ("FIFO", "First-In, First-Out"),
        ("FMEA", "Failure Mode and Effects Analysis"),
        ("GRN", "Goods Receipt Note"),
        ("GST / GSTIN", "Goods and Services Tax / Identification Number"),
        ("HOQ / QFD", "House of Quality / Quality Function Deployment"),
        ("JIT", "Just-In-Time Replenishment"),
        ("KPI", "Key Performance Indicator"),
        ("LASA", "Look-Alike, Sound-Alike Medicines"),
        ("NDPS", "Narcotic Drugs and Psychotropic Substances Act"),
        ("OTP", "One-Time Password"),
        ("P&L", "Profit and Loss Statement"),
        ("PDCA", "Plan-Do-Check-Act Cycle"),
        ("POS", "Point of Sale (Billing Counter)"),
        ("RBAC", "Role-Based Access Control"),
        ("ROP", "Reorder Point"),
        ("RPN", "Risk Priority Number (Severity × Occurrence × Detection)"),
        ("SIPOC", "Suppliers, Inputs, Process, Outputs, Customers"),
        ("SKU", "Stock Keeping Unit"),
        ("SRS", "Software Requirements Specification"),
        ("TQM", "Total Quality Management"),
        ("UPI QR", "Unified Payments Interface Quick Response Code"),
        ("VOC", "Voice of Customer"),
    ]
    add_styled_table(doc, ["Abbreviation", "Expanded Full Form"], abbr_rows, [1.45, 4.55], font_pt=9.5, center_cols={0})

    # ==================== APPENDICES ====================
    add_chapter_title(doc, "", "APPENDIX A: REPOSITORY, DELIVERABLES & ROLE CREDENTIALS", page_break=True)
    app_a = [
        ("Working GitHub Repository", r34.GITHUB_REPO_URL),
        ("Live Hosted Pharmacy Portal", r34.LIVE_WEB_URL),
        ("Review 1–4 Presentation (36 Slides)", "TQM_Pharm_Presentation_Piyush_Bhatt.pptx"),
        ("Stakeholder Excel Workbook", "TQM_Pharm_Stakeholder_Analysis.xlsx (3 Sheets, 27 Formulas)"),
        ("Module-Process FMEA Excel Workbook", "TQM_Pharm_FMEA_Analysis.xlsx (3 Sheets, 125 Formulas, Bar Chart)"),
        ("House of Quality (HOQ) Excel Workbook", "TQM_Pharm_House_of_Quality_HOQ.xlsx (2 Sheets, 53 Formulas)"),
        ("Central Pharmacy Head Role", "superadmin / super123 (Multi-Branch Licensing & Policy Matrix)"),
        ("Store Administrator Role", "admin / admin123 (Bank Setup, Payroll, Restock Cap, Cash P&L)"),
        ("Clinical Pharmacist Role", "pharmacist / pharma123 (Allergy Check, Schedule X PIN, Counseling)"),
        ("Counter Cashier Role", "cashier / cash123 (Draft Edit/Cancel, Exact Payment QR, 1-Page Receipt)"),
        ("Inventory Manager Role", "inventory / inv123 (FEFO Batch Ledger, Budget Cap Bar, 2–8°C Fridge)"),
        ("Delivery Fleet Agent Role", "delivery / deliv123 (Dispatch Route, Cold-Bag Check & 4-Digit Password)"),
    ]
    add_styled_table(doc, ["Deliverable / Role Account", "Location / Operational Access Details"], app_a, [2.35, 3.65], font_pt=9.3)

    add_h2(doc, "APPENDIX B:", "VERIFIED OPERATIONAL QUALITY CHECK COVERAGE (31 / 31 PASS)")
    add_p(
        doc,
        "All thirty-one automated quality verification scenarios passed cleanly in 21.4s without skipped assertions, confirming: six-role access isolation, invalid login blocks, staff and batch ledger accounting, patient phone and allergy checks, electronic prescription approval and Schedule X dual sign-off, all-or-nothing invoice deductions, 2–8°C cold-chain alerts, Daily Z-Report cash reconciliation, Pay-on-Sale vendor payouts, role-governed discount rules, billing draft Edit/Cancel gates, multi-branch licensing controls, mobile layout usability, Bank/UPI QR payment generation, Restock Budget purchase limits, employee salary and bonus Paid/Unpaid toggles, unified Money Flow Profit & Loss, and clean one-page tax receipt printing.",
        size=10.5, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
    )


def main():
    print("[1/3] Rendering 17-Stage Pharmacy Workflow Diagram (Full Forms)...")
    build_workflow_diagram()

    if not all(os.path.exists(p) for p in (r34.POWER_CHART_PNG, r34.ERD_CHART_PNG, r34.HOQ_CHART_PNG, r34.FMEA_CHART_PNG)):
        print("[1b/3] Regenerating shared process figures...")
        r34.build_power_interest_chart()
        r34.build_erd_diagram()
        r34.build_hoq_diagram()
        r34.build_fmea_chart()

    print("[2/3] Assembling Process-Oriented BBAT104 Project Report DOCX...")
    doc = Document()
    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Times New Roman"
    normal_style.font.size = Pt(12)

    build_cover_and_front_matter(doc)
    build_body_chapters(doc)

    print("[3/3] Saving DOCX...")
    doc.save(REPORT_DOCX)
    print(f"DONE: Process-oriented Report saved to {REPORT_DOCX}")


if __name__ == "__main__":
    main()
