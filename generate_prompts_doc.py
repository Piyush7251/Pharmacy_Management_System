"""
Generate Complete Project Prompt Log Word Document
(TQM_Pharm_Project_Prompt_Log_Piyush_Bhatt.docx)

Extracts all chronological user prompts verbatim from the conversation
transcript log (transcript_full.jsonl), enriches them with IST timestamps,
project phase tags, attachment notes, and embedded image screenshots, and
produces a styled A4 Word archive.
"""

from __future__ import annotations

import io
import json
import os
import re
from datetime import datetime, timedelta, timezone
from PIL import Image
from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TRANSCRIPT_FULL_PATH = (
    r"C:\Users\piyus\.gemini\antigravity\brain"
    r"\dfa42c36-a2a1-45ec-bebc-5fd12d0bbc61"
    r"\.system_generated\logs\transcript_full.jsonl"
)
OUTPUT_DOCX = os.path.join(BASE_DIR, "TQM_Pharm_Project_Prompt_Log_Piyush_Bhatt.docx")
GITHUB_REPO_URL = "https://github.com/Piyush7251/Pharmacy_Management_System"

NAVY_HEX = "0A2540"
TEAL_HEX = "00A389"
TEAL_LIGHT_HEX = "E6F6F3"
SLATE_BG_HEX = "F8FAFC"
BORDER_HEX = "CBD5E1"
MUTED_HEX = "475569"

NAVY_RGB = RGBColor(0x0A, 0x25, 0x40)
TEAL_RGB = RGBColor(0x00, 0xA3, 0x89)
TEXT_RGB = RGBColor(0x1E, 0x29, 0x3B)
MUTED_RGB = RGBColor(0x47, 0x55, 0x69)
WHITE_RGB = RGBColor(0xFF, 0xFF, 0xFF)
AMBER_RGB = RGBColor(0xB4, 0x53, 0x09)

PHASES = [
    (
        1,
        1,
        6,
        "Phase 1: Project Setup, Launch Fix & Clinical Expansion",
        "27 Nov 2026",
        "Analyzed codebase, fixed Windows DATA_DIR permission error, added strict input validation, and expanded Clinical Pharmacist capabilities.",
    ),
    (
        2,
        7,
        14,
        "Phase 2: Web Portal Parity, GitHub Hosting & UI/UX Upgrade",
        "29 Nov 2026",
        "Created web portal mirror, initialized GitHub repo & auto-commit rules, updated README, hosted GitHub Pages live, and upgraded UI/UX.",
    ),
    (
        3,
        15,
        21,
        "Phase 3: Enterprise Features, Discounts, Draft Billing & Multi-Pharmacy Super Admin",
        "01–03 Dec 2026",
        "Installed Python env, added enterprise upgrades, RBAC-governed pharmacy discounts, Billing Draft Edit/Cancel, and Multi-Pharmacy Super Admin SaaS console.",
    ),
    (
        4,
        22,
        27,
        "Phase 4: Mobile-First Responsive Web Optimization",
        "06 Dec 2026",
        "Optimized unified responsive portal (bottom-sheet modals, swipeable navigation, cart scroll & mobile UI/UX fixes) and deployed to GitHub Pages.",
    ),
    (
        5,
        28,
        30,
        "Phase 5: Store Admin Treasury, Exact UPI QR & Single-Page Receipt Fix",
        "11 Dec 2026",
        "Streamlined Store Admin HQ sidebar, added bank details, exact-amount UPI QR generator, restock budget cap, staff payroll & money flow analytics, and single-page tax receipts.",
    ),
    (
        6,
        31,
        35,
        "Phase 6: TQM Review 1–4 PPT, Stakeholder/FMEA/HOQ Excel & Academic Report",
        "11–12 Dec 2026",
        "Upgraded PPT for Reviews 1–4, built Stakeholder, FMEA & HOQ Excel sheets, generated BBAT104 Word report, fixed empty page 20, and converted all prose to non-technical TQM process language.",
    ),
    (
        7,
        36,
        45,
        "Phase 7: Marg ERP Parity, Returns & Expiry Policy, 20×15 HOQ & Prompt Archive",
        "14–15 Dec 2026",
        "Benchmarked & implemented all Marg ERP features, added Return Medicine Hub & Expired Returnable Policy, expanded HOQ to 20 VOCs × 15 HOWs with competitors, and archived all prompts.",
    ),
]

ATTACHMENT_LABELS = {
    4: "Screenshot: Application Launch Error — PermissionError [WinError 5] on C:\\Users\\piyush (media_1795794057242_ae5af5a9.jpg)",
    28: "Screenshot: Store Admin HQ UI showing Supervisor Inspection sidebar & Exclusive Operations tabs (media_1796993261673_2522cc2d.jpg)",
    31: "Presentation File: TQM_Pharm_Presentation_Piyush_Bhatt.pptx (media_1796997406865_d88aa9c3.pptx)",
    33: "Word Template File: TQM_Project_Synopsis_or_Report_Template_(2026-27).docx (media_1797004610979_e3aab225.docx)",
    36: "Screenshot: Marg ERP Pharmacy Software 9 Feature Cards Grid (media_1797255845037_6380c758.jpg)",
}


def sanitize_xml_text(text: str) -> str:
    """Strip ASCII control characters invalid in XML 1.0 except tab/newline/CR."""
    return "".join(ch for ch in text if ch in ("\n", "\r", "\t") or ord(ch) >= 0x20)


def phase_for_index(idx: int) -> tuple[int, str]:
    for num, lo, hi, title, _, _ in PHASES:
        if lo <= idx <= hi:
            return num, title
    return PHASES[-1][0], PHASES[-1][3]


def parse_timestamp_ist(raw_content: str, created_at: str) -> tuple[str, str]:
    """Return (full_formatted_ist, short_date_ist) using metadata local time or created_at."""
    m = re.search(
        r"The current local time is:\s*(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2})",
        raw_content,
    )
    if m:
        dt = datetime.fromisoformat(m.group(1))
    else:
        dt_utc = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        dt = dt_utc.astimezone(timezone(timedelta(hours=5, minutes=30)))
    return dt.strftime("%d %b %Y • %I:%M %p IST"), dt.strftime("%d %b %Y")


def load_all_prompts() -> list[dict]:
    """Load all USER_INPUT records from transcript_full.jsonl in chronological order."""
    if not os.path.isfile(TRANSCRIPT_FULL_PATH):
        raise FileNotFoundError(f"Transcript not found: {TRANSCRIPT_FULL_PATH}")

    prompts: list[dict] = []
    with open(TRANSCRIPT_FULL_PATH, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            if obj.get("type") != "USER_INPUT":
                continue

            idx = len(prompts) + 1
            raw_content = str(obj.get("content", ""))
            m_req = re.search(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", raw_content, re.S)
            prompt_text = m_req.group(1) if m_req else raw_content
            prompt_text = sanitize_xml_text(prompt_text.strip("\r\n "))

            ts_full, ts_short = parse_timestamp_ist(raw_content, str(obj.get("created_at", "")))
            phase_num, phase_title = phase_for_index(idx)
            media = obj.get("media") or []

            prompts.append(
                {
                    "index": idx,
                    "text": prompt_text,
                    "ts_full": ts_full,
                    "ts_short": ts_short,
                    "phase_num": phase_num,
                    "phase_title": phase_title,
                    "media": media,
                    "attachment_label": ATTACHMENT_LABELS.get(idx, ""),
                }
            )
    return prompts


def set_cell_shading(cell, fill_hex: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tc_pr.append(shd)


def set_cell_margins(cell, top: int = 90, bottom: int = 90, left: int = 130, right: int = 130) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tc_mar.append(node)
    tc_pr.append(tc_mar)


def set_table_borders(table, color_hex: str = BORDER_HEX, sz: str = "6") -> None:
    tbl_pr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color_hex}"/>'
        f'<w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color_hex}"/>'
        f'<w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color_hex}"/>'
        f'<w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color_hex}"/>'
        f'<w:insideH w:val="single" w:sz="{sz}" w:space="0" w:color="{color_hex}"/>'
        f'<w:insideV w:val="single" w:sz="{sz}" w:space="0" w:color="{color_hex}"/>'
        f"</w:tblBorders>"
    )
    tbl_pr.append(borders)


def set_row_cant_split(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:cantSplit"))


def set_row_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:tblHeader"))


def add_page_number_field(paragraph, field_name: str, color_rgb: RGBColor = MUTED_RGB, size_pt: float = 8.5) -> None:
    run_begin = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    run_begin._r.append(fld_begin)

    run_instr = paragraph.add_run()
    run_instr.font.name = "Calibri"
    run_instr.font.size = Pt(size_pt)
    run_instr.font.color.rgb = color_rgb
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = f" {field_name} "
    run_instr._r.append(instr_text)

    run_sep = paragraph.add_run()
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    run_sep._r.append(fld_sep)

    run_val = paragraph.add_run("1")
    run_val.font.name = "Calibri"
    run_val.font.size = Pt(size_pt)
    run_val.font.color.rgb = color_rgb

    run_end = paragraph.add_run()
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run_end._r.append(fld_end)


def add_run(p, text: str, size: float = 10.0, bold: bool = False, italic: bool = False, color: RGBColor = TEXT_RGB, font_name: str = "Calibri"):
    r = p.add_run(text)
    r.font.name = font_name
    r.font.size = Pt(size)
    r.bold = bold
    r.italic = italic
    r.font.color.rgb = color
    return r


def add_section_heading(doc: Document, title: str, subtitle: str = "", page_break: bool = False) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.page_break_before = page_break
    p.paragraph_format.space_before = Pt(4 if page_break else 12)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    add_run(p, title, size=15.0, bold=True, color=NAVY_RGB)
    p_bdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="12" w:space="4" w:color="{TEAL_HEX}"/></w:pBdr>'
    )
    p._p.get_or_add_pPr().append(p_bdr)
    if subtitle:
        ps = doc.add_paragraph()
        ps.paragraph_format.space_before = Pt(2)
        ps.paragraph_format.space_after = Pt(8)
        ps.paragraph_format.keep_with_next = True
        add_run(ps, subtitle, size=9.5, italic=True, color=MUTED_RGB)


def configure_header_footer(doc: Document) -> None:
    sec = doc.sections[0]
    sec.different_first_page_header_footer = True

    hdr = sec.header
    hp = hdr.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    add_run(hp, "TQM Pharm Enterprise — Complete Project Prompt Log (Prompts #01–#45)", size=8.5, italic=True, color=MUTED_RGB)

    ftr = sec.footer
    fp = ftr.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_run(fp, "Piyush Bhatt  |  Pharmacy Management System  |  Page ", size=8.5, color=MUTED_RGB)
    add_page_number_field(fp, "PAGE")
    add_run(fp, " of ", size=8.5, color=MUTED_RGB)
    add_page_number_field(fp, "NUMPAGES")


def build_cover_and_overview(doc: Document, prompts: list[dict]) -> None:
    # Navy Title Banner Table
    banner = doc.add_table(rows=1, cols=1)
    banner.alignment = WD_TABLE_ALIGNMENT.CENTER
    banner.autofit = False
    c = banner.cell(0, 0)
    c.width = Inches(6.77)
    set_cell_shading(c, NAVY_HEX)
    set_cell_margins(c, top=220, bottom=220, left=220, right=220)
    set_row_cant_split(banner.rows[0])

    p0 = c.paragraphs[0]
    p0.paragraph_format.space_after = Pt(4)
    add_run(p0, "COMPLETE PROJECT PROMPT ARCHIVE", size=10.0, bold=True, color=RGBColor(0x5E, 0xEA, 0xD4))

    p1 = c.add_paragraph()
    p1.paragraph_format.space_after = Pt(6)
    add_run(p1, "Pharmacy Management System (TQM Pharm Enterprise)", size=20.0, bold=True, color=WHITE_RGB)

    p2 = c.add_paragraph()
    p2.paragraph_format.space_after = Pt(0)
    add_run(
        p2,
        "Chronological Verbatim Record of All 45 User Prompts, Screenshots & Academic Deliverables (27 Nov 2026 – 15 Dec 2026)",
        size=10.5,
        italic=True,
        color=RGBColor(0xE2, 0xE8, 0xF0),
    )

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(6)
    sp.paragraph_format.space_after = Pt(6)

    # Project Metadata Table
    meta_rows = [
        ("Project Name", "Pharmacy Management System — TQM Pharm Enterprise (Desktop + Web Portal + Academic Deliverables)"),
        ("Submitted By", "Piyush Bhatt"),
        ("Project Timeline", f"{prompts[0]['ts_short']} to {prompts[-1]['ts_short']} (India Standard Time)"),
        ("Total Prompts Recorded", f"{len(prompts)} Verbatim User Prompts (#01 to #{len(prompts):02d})"),
        ("Uploaded Attachments", "5 Media Attachments (3 Screenshots embedded in Section 2; 1 PPTX template & 1 DOCX template noted)"),
        ("GitHub Repository", GITHUB_REPO_URL),
    ]
    tbl_m = doc.add_table(rows=len(meta_rows), cols=2)
    tbl_m.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_m.autofit = False
    set_table_borders(tbl_m)
    col_w = [Inches(1.95), Inches(4.82)]
    for ri, (k, v) in enumerate(meta_rows):
        row = tbl_m.rows[ri]
        set_row_cant_split(row)
        c0, c1 = row.cells[0], row.cells[1]
        c0.width, c1.width = col_w[0], col_w[1]
        set_cell_shading(c0, TEAL_LIGHT_HEX)
        set_cell_shading(c1, "FFFFFF" if ri % 2 == 0 else SLATE_BG_HEX)
        set_cell_margins(c0, 75, 75, 110, 110)
        set_cell_margins(c1, 75, 75, 110, 110)
        p_k = c0.paragraphs[0]
        p_k.paragraph_format.space_after = Pt(0)
        add_run(p_k, k, size=9.5, bold=True, color=NAVY_RGB)
        p_v = c1.paragraphs[0]
        p_v.paragraph_format.space_after = Pt(0)
        add_run(p_v, v, size=9.5, color=TEXT_RGB)

    add_section_heading(
        doc,
        "Project Evolution Across 7 Development Phases",
        "High-level milestone map grouping all 45 prompts from initial setup through Final TQM Reviews 3 & 4.",
        page_break=False,
    )

    tbl_p = doc.add_table(rows=len(PHASES) + 1, cols=4)
    tbl_p.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_p.autofit = False
    set_table_borders(tbl_p)
    p_widths = [Inches(0.95), Inches(1.05), Inches(2.05), Inches(2.72)]
    hdr_labels = ["Prompts", "Date (IST)", "Development Phase", "Core Outcomes Delivered"]
    set_row_cant_split(tbl_p.rows[0])
    set_row_header(tbl_p.rows[0])
    for ci, lbl in enumerate(hdr_labels):
        cell = tbl_p.rows[0].cells[ci]
        cell.width = p_widths[ci]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_shading(cell, TEAL_HEX)
        set_cell_margins(cell, 80, 80, 90, 90)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if ci in (0, 1) else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_after = Pt(0)
        add_run(p, lbl, size=9.0, bold=True, color=WHITE_RGB)

    for idx_p, (_, lo, hi, ptitle, pdate, psummary) in enumerate(PHASES, start=1):
        row = tbl_p.rows[idx_p]
        set_row_cant_split(row)
        bg = "FFFFFF" if idx_p % 2 == 1 else SLATE_BG_HEX
        vals = [f"#{lo:02d}–#{hi:02d}", pdate, ptitle, psummary]
        for ci, val in enumerate(vals):
            cell = row.cells[ci]
            cell.width = p_widths[ci]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_shading(cell, bg)
            set_cell_margins(cell, 70, 70, 90, 90)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if ci in (0, 1) else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(0)
            add_run(p, val, size=8.6, bold=(ci in (0, 2)), color=NAVY_RGB if ci == 0 else TEXT_RGB)


def build_quick_index(doc: Document, prompts: list[dict]) -> None:
    add_section_heading(
        doc,
        "Section 1: Chronological Quick-Index of All 45 Prompts",
        "Complete numbered table listing every user prompt in exact execution sequence from #01 to #45.",
        page_break=True,
    )

    tbl = doc.add_table(rows=len(prompts) + 1, cols=5)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl)
    widths = [Inches(0.50), Inches(1.22), Inches(1.42), Inches(2.58), Inches(1.05)]
    headers = ["#", "Date & Time (IST)", "Project Phase", "Prompt Opening (Verbatim Preview)", "Attachment"]

    set_row_cant_split(tbl.rows[0])
    set_row_header(tbl.rows[0])
    for ci, h in enumerate(headers):
        cell = tbl.rows[0].cells[ci]
        cell.width = widths[ci]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_shading(cell, NAVY_HEX)
        set_cell_margins(cell, 75, 75, 75, 75)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if ci in (0, 4) else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_after = Pt(0)
        add_run(p, h, size=8.5, bold=True, color=WHITE_RGB)

    for ri, pr in enumerate(prompts, start=1):
        row = tbl.rows[ri]
        set_row_cant_split(row)
        bg = "FFFFFF" if ri % 2 == 1 else SLATE_BG_HEX
        flat_txt = re.sub(r"\s+", " ", pr["text"]).strip()
        if not flat_txt:
            preview = "[Image-only screenshot attached]"
        elif len(flat_txt) > 95:
            preview = flat_txt[:92] + "..."
        else:
            preview = flat_txt

        att_short = "None"
        if pr["media"]:
            mime = pr["media"][0].get("mime_type", "")
            if "image" in mime:
                att_short = "Screenshot"
            elif "presentation" in mime:
                att_short = "PPTX Deck"
            elif "wordprocessing" in mime:
                att_short = "DOCX Template"
            else:
                att_short = "File"

        short_phase = pr["phase_title"].split(": ", 1)[-1]
        if len(short_phase) > 36:
            short_phase = short_phase[:33] + "..."

        row_vals = [f"#{pr['index']:02d}", pr["ts_full"], f"P{pr['phase_num']}: {short_phase}", preview, att_short]
        for ci, val in enumerate(row_vals):
            cell = row.cells[ci]
            cell.width = widths[ci]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_shading(cell, bg)
            set_cell_margins(cell, 55, 55, 70, 70)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if ci in (0, 4) else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(0)
            add_run(
                p,
                val,
                size=8.0,
                bold=(ci == 0),
                color=NAVY_RGB if ci == 0 else (TEAL_RGB if ci == 4 and val != "None" else TEXT_RGB),
            )


def render_prompt_card(doc: Document, pr: dict) -> None:
    card = doc.add_table(rows=2, cols=1)
    card.alignment = WD_TABLE_ALIGNMENT.CENTER
    card.autofit = False
    set_table_borders(card, color_hex=BORDER_HEX, sz="6")

    # Row 0: Navy Header Bar
    hdr_row = card.rows[0]
    set_row_cant_split(hdr_row)
    c_hdr = hdr_row.cells[0]
    c_hdr.width = Inches(6.77)
    set_cell_shading(c_hdr, NAVY_HEX)
    set_cell_margins(c_hdr, 70, 70, 120, 120)
    p_hdr = c_hdr.paragraphs[0]
    p_hdr.paragraph_format.space_after = Pt(0)
    p_hdr.paragraph_format.keep_with_next = True
    add_run(p_hdr, f"PROMPT #{pr['index']:02d}", size=9.8, bold=True, color=RGBColor(0x5E, 0xEA, 0xD4))
    add_run(p_hdr, f"   |   {pr['ts_full']}   |   Phase {pr['phase_num']}", size=9.0, bold=True, color=WHITE_RGB)

    # Row 1: Body Cell
    body_row = card.rows[1]
    c_body = body_row.cells[0]
    c_body.width = Inches(6.77)
    set_cell_shading(c_body, SLATE_BG_HEX)
    set_cell_margins(c_body, 95, 95, 130, 130)

    first_para = c_body.paragraphs[0]
    first_para.paragraph_format.space_before = Pt(0)

    if pr["index"] in (20, 21):
        first_para.paragraph_format.space_after = Pt(4)
        add_run(
            first_para,
            "Note: Repeated submission of Prompt #19 sent while continuing Super Admin SaaS workflow implementation.",
            size=8.6,
            italic=True,
            color=AMBER_RGB,
        )
        p_target = c_body.add_paragraph()
    else:
        p_target = first_para

    if not pr["text"]:
        p_target.paragraph_format.space_after = Pt(4)
        add_run(
            p_target,
            "[Image-only prompt — no accompanying text typed; screenshot attached below]",
            size=9.5,
            italic=True,
            color=MUTED_RGB,
        )
    else:
        lines = pr["text"].splitlines() or [pr["text"]]
        for li, line in enumerate(lines):
            p_ln = p_target if li == 0 else c_body.add_paragraph()
            p_ln.paragraph_format.space_before = Pt(0)
            p_ln.paragraph_format.space_after = Pt(3 if li < len(lines) - 1 else 2)
            p_ln.paragraph_format.line_spacing = 1.15
            add_run(p_ln, line if line else " ", size=9.6, color=TEXT_RGB)

    if pr["attachment_label"]:
        p_att = c_body.add_paragraph()
        p_att.paragraph_format.space_before = Pt(4)
        p_att.paragraph_format.space_after = Pt(4)
        add_run(p_att, "Attachment: ", size=8.8, bold=True, color=TEAL_RGB)
        add_run(p_att, pr["attachment_label"], size=8.8, italic=True, color=MUTED_RGB)

    for m_item in pr["media"]:
        uri = m_item.get("uri", "")
        mime = m_item.get("mime_type", "")
        if "image" in mime and uri and os.path.isfile(uri):
            with Image.open(uri) as im:
                rgb_im = im.convert("RGB")
                w_px, h_px = rgb_im.size
                buf = io.BytesIO()
                rgb_im.save(buf, format="PNG")
                buf.seek(0)
            img_width = Inches(2.8) if h_px > w_px else Inches(5.6)
            p_img = c_body.add_paragraph()
            p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_img.paragraph_format.space_before = Pt(4)
            p_img.paragraph_format.space_after = Pt(2)
            p_img.add_run().add_picture(buf, width=img_width)

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(6)


def build_verbatim_archive(doc: Document, prompts: list[dict]) -> None:
    add_section_heading(
        doc,
        "Section 2: Complete Verbatim Prompt Archive (Prompts #01–#45)",
        "Every user prompt preserved word-for-word with original spelling, pasted logs, notices, links, and attached screenshots.",
        page_break=True,
    )

    by_idx = {pr["index"]: pr for pr in prompts}
    for pnum, lo, hi, ptitle, pdate, psummary in PHASES:
        sub = doc.add_paragraph()
        sub.paragraph_format.space_before = Pt(10 if pnum > 1 else 2)
        sub.paragraph_format.space_after = Pt(2)
        sub.paragraph_format.keep_with_next = True
        add_run(sub, f"2.{pnum}  {ptitle} ({pdate})", size=12.0, bold=True, color=TEAL_RGB)

        sub_desc = doc.add_paragraph()
        sub_desc.paragraph_format.space_before = Pt(0)
        sub_desc.paragraph_format.space_after = Pt(6)
        sub_desc.paragraph_format.keep_with_next = True
        add_run(sub_desc, psummary, size=9.2, italic=True, color=MUTED_RGB)

        for idx in range(lo, hi + 1):
            if idx in by_idx:
                render_prompt_card(doc, by_idx[idx])


def main() -> None:
    prompts = load_all_prompts()
    print(f"Loaded {len(prompts)} prompts verbatim from transcript_full.jsonl")

    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Inches(8.27)   # A4
    sec.page_height = Inches(11.69)
    sec.top_margin = Inches(0.75)
    sec.bottom_margin = Inches(0.75)
    sec.left_margin = Inches(0.75)
    sec.right_margin = Inches(0.75)

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(10.0)
    normal_style.font.color.rgb = TEXT_RGB

    configure_header_footer(doc)
    build_cover_and_overview(doc, prompts)
    build_quick_index(doc, prompts)
    build_verbatim_archive(doc, prompts)

    doc.save(OUTPUT_DOCX)
    print(f"Saved complete prompt log DOCX -> {OUTPUT_DOCX}")


if __name__ == "__main__":
    main()
