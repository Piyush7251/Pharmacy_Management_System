"""
TQM Pharm Enterprise — Review 1, 2, 3 & 4 Process-Oriented Deliverables Generator.
Author: Piyush Bhatt (Amrapali Institute of Technology & Sciences, Haldwani)

Generates & updates all required Total Quality Management (TQM) academic deliverables
using strictly process-oriented TQM terminology and full forms (free of software jargon):
1. TQM_Pharm_Stakeholder_Analysis.xlsx  (Stakeholder Register, Power-Interest Quadrants, Process Traceability, Executive Summary)
2. TQM_Pharm_FMEA_Analysis.xlsx         (Module & Process Failure Mode and Effects Analysis with Initial/Revised Risk Priority Number formulas + Summary)
3. TQM_Pharm_House_of_Quality_HOQ.xlsx  (Complete 6-Room House of Quality / Quality Function Deployment Matrix + Process Targets)
4. TQM_Pharm_Presentation_Piyush_Bhatt.pptx (36 process-oriented slides incorporating all Review 1–4 updates & full forms)
"""

import os
import subprocess
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.chart import BarChart, Reference

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCRATCH_DIR = r"C:\Users\piyus\.gemini\antigravity\brain\dfa42c36-a2a1-45ec-bebc-5fd12d0bbc61\scratch"
os.makedirs(SCRATCH_DIR, exist_ok=True)

PPTX_PATH = os.path.join(BASE_DIR, "TQM_Pharm_Presentation_Piyush_Bhatt.pptx")
STAKEHOLDER_XLSX = os.path.join(BASE_DIR, "TQM_Pharm_Stakeholder_Analysis.xlsx")
FMEA_XLSX = os.path.join(BASE_DIR, "TQM_Pharm_FMEA_Analysis.xlsx")
HOQ_XLSX = os.path.join(BASE_DIR, "TQM_Pharm_House_of_Quality_HOQ.xlsx")

POWER_CHART_PNG = os.path.join(SCRATCH_DIR, "power_interest_matrix.png")
FMEA_CHART_PNG = os.path.join(SCRATCH_DIR, "fmea_rpn_comparison.png")
HOQ_CHART_PNG = os.path.join(SCRATCH_DIR, "house_of_quality_diagram.png")
ERD_CHART_PNG = os.path.join(SCRATCH_DIR, "erd_architecture.png")

GITHUB_REPO_URL = "https://github.com/Piyush7251/Pharmacy_Management_System"
LIVE_WEB_URL = "https://piyush7251.github.io/Pharmacy_Management_System/"

# ==============================================================================
# CANONICAL PROCESS DATA MODELS (PURE TQM PROCESS LANGUAGE & FULL FORMS)
# ==============================================================================

STAKEHOLDERS = [
    {
        "id": "STK-01",
        "name": "Patient / Customer",
        "category": "External — End Consumer",
        "role_type": "Care Recipient",
        "power": 3,
        "interest": 5,
        "needs": "Allergy-safe genuine medicines, non-expired batches, transparent store discounts, clean single-page tax invoice, exact digital payment, safe doorstep delivery.",
        "req_ids": "PR-CLI-01, PR-INV-02, PR-POS-02, PR-DEL-01",
        "modules": "Clinical Verification Station, Counter Billing, Home Delivery",
        "gate": "Clinical Allergy Hard-Stop Shield, Expiry Batch Lock, 4-Digit Delivery One-Time Password (OTP)",
        "cadence": "Continuous at Dispensing, Counter Billing & Doorstep Handover",
    },
    {
        "id": "STK-02",
        "name": "Clinical Pharmacist",
        "category": "Internal — Clinical Operations",
        "role_type": "Safety Gatekeeper",
        "power": 5,
        "interest": 5,
        "needs": "Organized electronic prescription review queue, instant Penicillin and non-steroidal drug allergy alerts, Dual-Signoff Schedule X controlled drug register, and patient counseling log.",
        "req_ids": "PR-CLI-02, PR-CLI-03, PR-CLI-04, PR-ADR-01",
        "modules": "Clinical Verification Station, Adverse Drug Reaction & Counseling",
        "gate": "Dual-Signoff Mistake-Proofing (Poka-Yoke) Lock + 4-Digit Pharmacist Verification Code",
        "cadence": "Real-time prescription review alerts and shift-end clinical sign-off",
    },
    {
        "id": "STK-03",
        "name": "Store Administrator",
        "category": "Internal — Store Management",
        "role_type": "Store Decision Maker",
        "power": 5,
        "interest": 5,
        "needs": "Receiving Bank & Unified Payments Interface setup, promotional discount governance, employee salary & bonus payment tracking, restock spending budget limits, Daily Z-Report cash check, and Store Profit & Loss statement.",
        "req_ids": "PR-ADM-01..07, PR-FIN-01..04",
        "modules": "Store Administration Center, Bank Setup, Restock Budget, Staff Payroll, Money Flow Profit & Loss",
        "gate": "Role-Based Financial Authority Lock + Daily Cash Variance Check + Permanent Audit Trail",
        "cadence": "Daily End-of-Day Z-Report, Weekly Payroll Check & Monthly Profit & Loss Review",
    },
    {
        "id": "STK-04",
        "name": "Central Pharmacy Network Head",
        "category": "Internal — Multi-Branch Owner",
        "role_type": "Multi-Store Governance Lead",
        "power": 5,
        "interest": 4,
        "needs": "Onboard and license partner pharmacy branches, monitor branch activity status, standardize active operational modules across branches, and oversee network revenue.",
        "req_ids": "PR-NET-01..04, PR-GOV-01",
        "modules": "Central Multi-Branch Management & Operational Policy Matrix",
        "gate": "Flagship Branch Protection Lock + Central Authority Verification",
        "cadence": "Continuous branch licensing compliance and monthly network review",
    },
    {
        "id": "STK-05",
        "name": "Counter Billing Clerk (Cashier)",
        "category": "Internal — Front Desk",
        "role_type": "Billing Operator",
        "power": 3,
        "interest": 4,
        "needs": "One-click verified prescription import, automatic earliest-expiry batch selection, exact-amount Unified Payments Interface Quick Response code pop-up, ability to edit or cancel unpaid draft bills, and clean one-page tax receipt printing.",
        "req_ids": "PR-POS-01..06",
        "modules": "Point of Sale Billing Counter, Draft Review & Split Payment",
        "gate": "Pre-Billing Stock Availability Check + Draft Review Gate before Stock Deduction",
        "cadence": "Every customer bill and shift-end cash till reconciliation",
    },
    {
        "id": "STK-06",
        "name": "Inventory Manager",
        "category": "Internal — Supply Chain",
        "role_type": "Warehouse Controller",
        "power": 4,
        "interest": 4,
        "needs": "Expiry warning indicators, approved Store Administrator Restock Budget limits, automated Reorder Point draft Purchase Orders, Pay-on-Sale Goods Receipt Note inwarding, and 2–8°C refrigerator temperature alerts.",
        "req_ids": "PR-INV-01..06, PR-BUDG-01",
        "modules": "Inventory & Expiry Vault, Cold-Chain Monitoring, Replenishment Purchasing",
        "gate": "180-Day Shelf-Life Rejection + Restock Budget Cap + Damaged Batch Quarantine Lock",
        "cadence": "Daily morning low-stock review and inwarding dock verification",
    },
    {
        "id": "STK-07",
        "name": "Delivery Fleet Agent",
        "category": "Internal — Last-Mile Logistics",
        "role_type": "Delivery Rider",
        "power": 2,
        "interest": 4,
        "needs": "Clear dispatch Kanban queue, insulated cold-bag pre-dispatch checklist, verified address and phone contact, and 4-digit customer One-Time Password Electronic Proof of Delivery.",
        "req_ids": "PR-DEL-01..04",
        "modules": "Delivery Dispatch Board & Electronic Proof of Delivery",
        "gate": "Cold-Bag Insulation Checklist + 4-Digit Customer Verification Password",
        "cadence": "Per dispatched order and daily route closure",
    },
    {
        "id": "STK-08",
        "name": "Pharmaceutical Wholesaler",
        "category": "External — Supplier",
        "role_type": "Consignment Partner",
        "power": 3,
        "interest": 2,
        "needs": "Timely Purchase Orders, transparent Pay-on-Sale unit sales tracking, and accurate periodic payment settlement vouchers without return disputes.",
        "req_ids": "PR-SUP-01..03",
        "modules": "Supplier Consignment Register & Settlement Vouchers",
        "gate": "Verified Sales-Linked Liability Deduction & Settlement Reference Number",
        "cadence": "Weekly consignment settlement and Purchase Order replenishment cycle",
    },
    {
        "id": "STK-09",
        "name": "State Drug Inspector (Regulatory)",
        "category": "External — Regulator",
        "role_type": "Statutory Authority",
        "power": 5,
        "interest": 2,
        "needs": "Schedule H1 & Schedule X narcotic dual-signoff register with Doctor Registration Number, 2–8°C cold-chain temperature history, and tamper-evident audit spreadsheet export.",
        "req_ids": "PR-CLI-03, PR-INV-05, PR-AUD-01",
        "modules": "Narcotic Control Register, Cold-Chain Temperature Log, Permanent Audit Trail",
        "gate": "Append-Only Non-Editable Activity History + Instant Regulatory Export",
        "cadence": "Surprise regulatory inspection and quarterly statutory audit",
    },
    {
        "id": "STK-10",
        "name": "Goods and Services Tax & Financial Auditor",
        "category": "External — Financial Compliance",
        "role_type": "Tax & Accounts Reviewer",
        "power": 4,
        "interest": 2,
        "needs": "Accurate Central and State Goods and Services Tax invoice breakdown, Daily Z-Report cash/digital totals, employee salary/bonus records, and unified cash-flow ledger.",
        "req_ids": "PR-POS-05, PR-ADM-01, PR-FIN-01",
        "modules": "Tax Invoice Archive, Daily Z-Report Register, Money Flow Profit & Loss Ledger",
        "gate": "Locked Shift Z-Report Variance Check + Unified Inflow and Outflow Reconciliation",
        "cadence": "Monthly tax filing and annual financial statement review",
    },
]

TRACEABILITY_ROWS = [
    ("TR-01", "Patient / Customer", "Prevent allergic medicine dispensing", "PR-CLI-01", "Clinical Verification & Decision Support", "Patient Health & Prescription Registers", "Hard-stop allergy cross-check before billing approval", "Verified patient allergy lockout pass"),
    ("TR-02", "Clinical Pharmacist", "Catch harmful drug-drug interactions immediately", "PR-CLI-02", "Clinical Decision Support System", "Prescription & Clinical Counseling Registers", "Automated interaction warning prompt & counseling record", "Verified drug interaction interception pass"),
    ("TR-03", "State Drug Inspector", "Maintain strict Schedule X controlled drug accountability", "PR-CLI-03", "Controlled Narcotic Register", "Narcotic Control Register", "Doctor Registration Number + Pharmacist 4-Digit Verification", "Verified narcotic register recording pass"),
    ("TR-04", "Patient / Cashier", "Ensure expired batches can never be sold", "PR-INV-02", "Inventory Expiry & Counter Billing", "Medicine & Batch Stock Ledger", "First-Expiry, First-Out automatic sort + expired batch block", "Verified expiry lockout & batch order pass"),
    ("TR-05", "Inventory Manager", "Keep vaccines and insulin strictly within 2.0°C–8.0°C", "PR-INV-05", "Cold-Chain Temperature Control", "Refrigerator Temperature Log", "Continuous threshold monitoring with audible & visual alarms", "Verified thermal excursion alert pass"),
    ("TR-06", "Inventory Manager", "Prevent unapproved bulk restocking overspend", "PR-BUDG-01", "Restock Allowance Governance", "Restock Budget & Spend History Registers", "Purchase Order blocked if cost exceeds approved remaining budget", "Verified budget ceiling enforcement pass"),
    ("TR-07", "Cashier / Patient", "Edit or cancel unpaid bills cleanly before printing", "PR-POS-03", "Counter Billing Draft Preview", "Draft Invoice Holding Stage", "Edit Bill & Cancel Bill options prior to final stock deduction", "Verified draft edit and cancel workflow pass"),
    ("TR-08", "Store Admin / Cashier", "Collect exact bill payment via Store Bank digital QR", "PR-POS-02", "Bank Setup & Exact Payment QR", "Store Receiving Bank Configuration", "Exact-amount payment QR generated during checkout (omitted on print)", "Verified exact-amount QR display pass"),
    ("TR-09", "Cashier / Patient", "Print clean one-page tax receipt without duplicate pages", "PR-POS-05", "Invoice Printing & Customer Receipt", "Sales Invoice Archive", "Single-page print formatting separating receipt from counter screen", "Verified one-page receipt print formatting"),
    ("TR-10", "Store Admin / Cashier", "Apply transparent, authorized store discounts only", "PR-DISC-01", "Promotional Discount Governance", "Discount Policy & Authorization Register", "Administrator-only discount setup + Schedule X exclusion rule", "Verified role-bound discount authorization"),
    ("TR-11", "Delivery Fleet / Patient", "Guarantee temperature-safe, verified doorstep delivery", "PR-DEL-04", "Home Delivery & Proof of Delivery", "Delivery Dispatch & Handover Register", "Cold-bag checklist + 4-digit customer One-Time Password", "Verified delivery dispatch and password pass"),
    ("TR-12", "Pharmaceutical Wholesaler", "Settle Pay-on-Sale consignment stock accurately", "PR-SUP-02", "Supplier Consignment Settlements", "Consignment Batch & Vendor Payout Registers", "Sales-linked vendor liability tracking and payout voucher", "Verified Pay-on-Sale settlement accuracy"),
    ("TR-13", "Store Administrator", "Track employee salary, extra bonuses & Paid/Unpaid status", "PR-TRES-02", "Employee Payroll & Bonus Management", "Staff Payroll & Joining Date Register", "Salary/bonus adjustments with Paid/Unpaid toggle & payment mode", "Verified payroll, bonus & status tracking"),
    ("TR-14", "Store Admin / Tax Auditor", "Compare total sales inflows against payroll & restock outflows", "PR-TRES-04", "Money Flow Profit & Loss Analysis", "Invoices, Refunds, Payroll & Payout Ledgers", "Unified inflow vs outflow summary & chronological cash ledger", "Verified net cash flow reconciliation"),
    ("TR-15", "Central Network Head", "License and oversee multiple client pharmacy branches", "PR-NET-01", "Multi-Branch Governance Console", "Client Branch Directory & Policy Matrix", "Central onboarding, monthly licensing fee & suspend/activate switch", "Verified multi-branch governance pass"),
    ("TR-16", "Store Admin / Auditor", "Ensure balanced daily till & tamper-evident history", "PR-ADM-01", "Daily Z-Report & Permanent Audit", "Z-Report Closure & Audit History Registers", "Mathematical shift cash check + append-only activity log", "Verified daily Z-Report cash balance"),
    ("TR-17", "Cashier / Pharmacist", "Process partial customer medicine returns & find generic salt substitutes", "PR-RET-01", "Return Medicine Hub & Salt Substitute Finder", "Sales Returns, Credit Notes & Medicine Catalog", "Invoice-linked partial-quantity return hub, seal/damage check & salt substitute matcher", "Verified partial return & substitute match pass"),
    ("TR-18", "Inventory Manager / Store Admin", "Separate returnable vs non-returnable expired batches, bulk vendor imports & pre-filing tax audit", "PR-INV-06", "Expiry Returnability Center, Fast/Slow/Non-Moving Control & Internal Tax Audit", "Batch Returnability Policy, Supplier Debit Notes & Tax Audit Log", "Non-returnable supplier block, 1-click/bulk returnable dispatch, 180-day vendor import gate & pre-filing tax check", "Verified returnability policy, bulk return & tax audit"),
]

# 19 Module-Process Failure Modes (Process-Oriented, Full Forms, Exact RPN Calculations)
# Columns: ID, Module, SubProcess, FailureMode, Effect, Cause, S, O, D, PokaYokeControl, RevS, RevO, RevD, ProofLabel
FMEA_ROWS = [
    ("FM-01", "Clinical Verification & Decision Support", "Allergy Cross-Checking",
     "Dispensing contraindicated medicine (such as Penicillin) to an allergic patient",
     "Severe allergic reaction, patient harm, and clinical liability",
     "Pharmacist overlooks written patient allergy notes during peak rush hours",
     10, 5, 5, "Clinical Decision Support Hard-Stop Allergy Shield blocks prescription approval", 10, 1, 1, "Allergy Block Verified"),
    ("FM-02", "Clinical Verification & Decision Support", "Drug-Drug Interaction Screening",
     "Co-dispensing interacting medicines (such as blood thinners with painkillers)",
     "Internal bleeding risk or therapeutic toxicity",
     "Reliance on memory without automated salt-interaction matrix review",
     9, 5, 4, "Automated Drug-Drug Interaction alert prompt & clinical counseling log", 9, 1, 2, "Interaction Gate Verified"),
    ("FM-03", "Clinical Verification & Decision Support", "Schedule X Controlled Drug Release",
     "Unverified or duplicate sedative release without valid doctor registration",
     "Regulatory prosecution and pharmacy license suspension",
     "Manual paper register entry skipped or unverified prescription slip",
     9, 4, 5, "Mandatory Doctor Registration Number + Pharmacist 4-Digit Verification Code", 9, 1, 1, "Dual Sign-Off Verified"),

    ("FM-04", "Counter Billing & Payment", "Medicine Batch Selection & Checkout",
     "Dispensing expired medicine batch or picking newer stock before older stock",
     "Ineffective treatment, patient harm, and regulatory penalty",
     "Manual shelf picking without checking earliest batch expiry date",
     10, 4, 4, "Automatic First-Expiry, First-Out (FEFO) batch selection + expired batch lockout", 10, 1, 1, "Expiry Lock Verified"),
    ("FM-05", "Counter Billing & Payment", "Bill Editing & Confirmation",
     "Premature stock deduction from an unpaid bill when customer modifies cart",
     "Inaccurate shelf inventory and false daily sales totals",
     "Legacy counters deduct stock immediately before payment confirmation",
     6, 6, 4, "Draft Bill Review screen offering Edit Bill & Cancel Bill prior to final save", 6, 1, 2, "Draft Gate Verified"),
    ("FM-06", "Counter Billing & Payment", "Digital Quick Response Payment Collection",
     "Customer types incorrect amount or pays an outdated store account via static sticker",
     "Silent revenue shortage and reconciliation mismatch",
     "Static desk payment stickers require manual customer amount entry",
     7, 6, 4, "Dynamic exact-amount payment Quick Response code linked to Store Bank settings", 7, 1, 1, "Exact Payment QR Verified"),
    ("FM-07", "Counter Billing & Payment", "Customer Tax Invoice Printing",
     "Receipt prints across two identical pages or prints payment QR onto final tax bill",
     "Paper waste, counter delay, and customer confusion",
     "Fixed screen dialogs repeating across page boundaries during printing",
     4, 7, 3, "QR shown strictly during unpaid payment step + clean single-page print layout", 4, 1, 1, "One-Page Print Verified"),

    ("FM-08", "Inventory & Expiry Management", "Goods Receipt Note (GRN) Inwarding",
     "Accepting short-expiry (<180 days) or physically damaged wholesaler shipment",
     "Unsellable expiry write-offs and working capital loss",
     "Quick visual box count at dock without digital expiry threshold screening",
     8, 5, 4, "180-day minimum shelf-life rejection rule + Damaged Batch Quarantine workflow", 8, 1, 2, "Dock Shelf-Life Check"),
    ("FM-09", "Inventory & Expiry Management", "Purchase Order & Restock Spending",
     "Exceeding approved working-capital budget through uncontrolled bulk purchasing",
     "Cash-flow shortage and delayed vendor settlement",
     "Purchase Orders issued without an enforced Store Administrator budget ceiling",
     7, 5, 4, "Store Administrator Restock Allowance cap blocks Purchase Orders above balance", 7, 1, 1, "Budget Cap Verified"),
    ("FM-10", "Inventory & Expiry Management", "Perpetual Inventory Ledger Control",
     "Selling quantity greater than physical batch stock leading to phantom negative stock",
     "Shelf mismatch against accounting records during Z-Report closure",
     "Simultaneous billing counters adjusting stock without pre-save validation",
     7, 5, 3, "Atomic balance validation before sale commit + perpetual double-entry ledger", 7, 1, 1, "Stock Ceiling Verified"),

    ("FM-11", "Cold-Chain Temperature Control", "Refrigerated Storage (2.0°C–8.0°C)",
     "Temperature rising above 8.0°C or freezing below 2.0°C without immediate notice",
     "Potency degradation of insulin, vaccines, and high-value biologics",
     "Compressor malfunction or refrigerator door left slightly open",
     9, 4, 4, "Continuous 2–8°C chamber temperature log with visual/audible spike alerts", 9, 1, 2, "Thermal Alert Verified"),

    ("FM-12", "Home Delivery & Handover", "Insulated Cold-Bag Dispatch Packing",
     "Refrigerated medicine dispatched without insulated ice-pack preparation",
     "Biological spoilage during warm-weather transit",
     "Delivery staff skip cold-pack confirmation while rushing multiple routes",
     8, 4, 4, "Mandatory Cold-Bag Pre-Dispatch Checklist before route dispatch advance", 8, 1, 2, "Cold Checklist Verified"),
    ("FM-13", "Home Delivery & Handover", "Doorstep Customer Handover",
     "Order delivered to wrong recipient or disputed by customer after drop-off",
     "Financial loss, controlled medicine diversion risk, and complaints",
     "Verbal handover without verifiable customer confirmation code",
     7, 5, 4, "Mandatory 4-Digit Customer One-Time Password Electronic Proof of Delivery", 7, 1, 1, "Delivery Password Verified"),

    ("FM-14", "Store Management, Payroll & Cash Control", "Staff Salary, Bonus & Paid Tracking",
     "Duplicate salary payment, forgotten bonus credit, or unclear Paid/Unpaid record",
     "Employee dissatisfaction, payroll overspend, and distorted expense figures",
     "Maintaining salaries on disconnected personal notebooks outside store ledgers",
     6, 5, 4, "Central Payroll & Bonuses register with joining dates, Paid/Unpaid toggle & log", 6, 1, 1, "Payroll Control Verified"),
    ("FM-15", "Store Management, Payroll & Cash Control", "Daily Till Closure & Profit and Loss",
     "Unexplained cash drawer variance or omitted refund/payroll cash outflows",
     "Till shrinkage and inaccurate store profitability visibility",
     "Manual drawer estimation without matching invoices, refunds & payroll expenses",
     7, 5, 4, "Mathematical Daily Z-Report balancing + Unified Money Flow Profit & Loss Ledger", 7, 1, 1, "Till & Profit Sync Verified"),
    ("FM-16", "Store Management, Payroll & Cash Control", "Promotional Discount Authorization",
     "Unauthorized counter discounts or improper discounting on Schedule X medicines",
     "Profit margin erosion and statutory drug compliance breach",
     "Uncapped discretionary cashier discounts without management attribution",
     6, 5, 4, "Administrator-only discount setup, owner attribution tag & Schedule X lockout", 6, 1, 1, "Discount Governance Verified"),

    ("FM-17", "Multi-Branch Policy Governance", "Client Branch Licensing & Module Control",
     "Accidental removal of primary store or mismatched branch subscription status",
     "Disruption of live dispensary operations and licensing disputes",
     "Missing branch status lifecycle states and weak role isolation",
     8, 3, 4, "Central Authority-only branch controls + Flagship store protection + Hold switch", 8, 1, 1, "Branch Control Verified"),

    ("FM-18", "Record Integrity & Access Control", "User Access & Operational Data Backup",
     "Unauthorized user modifying treasury settings or data loss during power outage",
     "Financial tampering or loss of prescription and sales history",
     "Unprotected role access and absence of periodic backup archives",
     9, 3, 4, "Encrypted staff credentials, strict 6-role boundaries & scheduled backup archives", 9, 1, 1, "Access & Backup Verified"),

    ("FM-19", "Customer Returns & Refunds", "Return Acceptance & Credit Settlement",
     "Unverified customer return or restocking opened/tampered medicine strips",
     "Fraudulent cash refund payout and unsafe stock re-entering active shelves",
     "Accepting returns without matching original invoice number and batch seal check",
     7, 5, 4, "Searchable Return Medicine Hub, partial-quantity restock/damage seal check & Credit Note audit log", 7, 1, 1, "Return Control Verified"),
    ("FM-20", "Inventory & Expiry Management", "Expired Returnable vs Non-Returnable Disposition",
     "Returning non-returnable expired batch to supplier or failing to claim credit on returnable expired stock",
     "Supplier return rejection, lost debit-note recovery, or expired biologicals left on shelves",
     "Absence of batch-level returnability policy record separating returnable from non-returnable stock",
     7, 5, 4, "Batch Returnable/Non-Returnable policy tag, non-returnable supplier block, 1-click/bulk returnable dispatch & quarantine write-off", 7, 1, 1, "Expiry Return Policy Verified"),
]

# House of Quality (QFD) Canonical Process Data (20 Industry-Standard VOCs x 15 TQM Process HOWs)
# Columns: (Voice of Customer WHAT, Weight 1-5, TQM Pharm (Us), Marg ERP Pharmacy, eVitalRx Pharmacy, RetailGraph, Paper Register)
VOC_WHATS = [
    ("Safe Dispensing with Allergy & Drug Interaction Screening", 5, 5, 2, 3, 2, 2),
    ("Expiry-Free Stock & Reliable 2–8°C Cold-Chain Safety", 5, 5, 4, 4, 4, 2),
    ("Fast Queue-Free Billing, Draft Edit/Cancel & Exact Digital QR", 5, 5, 5, 4, 4, 1),
    ("Easy Partial Medicine Returns, Credit Notes & Fair Discounts", 4, 5, 4, 4, 4, 2),
    ("Salt-Based Generic Substitute Options When Brand Is Out", 4, 5, 5, 5, 4, 1),
    ("Unavailable Medicine Promise Orders & WhatsApp Alerts", 4, 5, 5, 4, 3, 2),
    ("Chronic Prescription Refill Reminders & Adherence Care", 4, 4, 4, 5, 3, 1),
    ("Verified Cold-Bag Home Delivery with 4-Digit Password", 4, 5, 2, 3, 2, 1),
    ("Consumer Online Ordering & Native Mobile App Ecosystem", 4, 3, 4, 5, 3, 1),
    ("Controlled Inventory Restock Budget & Pay-on-Sale Terms", 4, 5, 3, 3, 3, 1),
    ("Transparent Staff Payroll, Extra Bonuses & Cash Profit/Loss", 4, 5, 3, 3, 3, 1),
    ("Live Connected Banking & Automated Bank Reconciliation", 4, 4, 5, 4, 3, 1),
    ("Expired Returnable vs Non-Returnable Policy & Bulk Recovery", 5, 5, 4, 3, 3, 1),
    ("Fast/Slow/Non-Moving Dead Stock Control & Vendor Bill Import", 4, 5, 5, 4, 4, 1),
    ("Multi-Branch Licensing, Policy Control & Remote Owner App", 4, 4, 4, 5, 4, 1),
    ("Barcode-Free Billing & Pre-Loaded National Medicine Catalog", 4, 3, 5, 5, 4, 2),
    ("Clean Single-Page Tax Receipt & Easy Counter Usability", 4, 5, 4, 4, 4, 2),
    ("Offline Desktop Reliability & Multi-Year Accounting History", 4, 4, 5, 3, 5, 3),
    ("Schedule H1 / Schedule X Narcotic Dual Sign-Off & Audit Trail", 5, 5, 4, 3, 4, 2),
    ("Direct Tax Portal Filing, E-Way Bill & Pre-Filing Tax Audit", 5, 4, 5, 4, 5, 1),
]

TECH_HOWS = [
    ("Clinical Allergy & Interaction Gate", "↑ Maximize", "<0.05% error target; hard-stop"),
    ("First-Expiry First-Out & 180-Day Gate", "↑ Maximize", "Oldest valid batch picked first"),
    ("Expired Returnable Policy & Bulk Return", "↑ Maximize", "Blocks non-returnable loss claims"),
    ("2–8°C Cold-Chain & 4-Digit Delivery", "◎ Target", "Hold 2.0°C–8.0°C & doorstep code"),
    ("Draft Bill Gate & One-Page Receipt", "↑ Maximize", "Unpaid edit/cancel; 1-page bill"),
    ("Return Medicine Hub & Discount Rules", "↑ Maximize", "Partial-qty refund & role offers"),
    ("Salt Substitute & Promise Order Hub", "↑ Maximize", "Exact salt match & backorder queue"),
    ("WhatsApp Alerts & Refill Reminders", "↑ Maximize", "Invoice, arrival & adherence care"),
    ("Supplier Bill Import & Stock Velocity", "↑ Maximize", "Fast, Slow & Non-Moving tiers"),
    ("Exact Payment QR & Bank Reconciliation", "↑ Maximize", "Exact Quick Response & bank match"),
    ("Restock Budget Cap & Pay-on-Sale", "◎ Target", "Spend capped inside allowance"),
    ("Payroll, Bonuses & Cash Profit/Loss", "↑ Maximize", "Paid/unpaid wages & money flow"),
    ("Schedule X/H1 & Tax Audit Ledger", "↑ Maximize", "Goods & Services Tax + dual sign-off"),
    ("6-Role Access & Multi-Branch Policy", "↑ Maximize", "Strict role separation & flags"),
    ("35 Quality & Offline Store Checks", "↑ Maximize", "All 35 workflow checks pass"),
]

HOQ_REL = [
    [9, 1, 0, 0, 0, 0, 3, 0, 0, 0, 0, 0, 3, 3, 3],
    [3, 9, 3, 9, 0, 0, 0, 0, 3, 0, 3, 0, 3, 0, 3],
    [1, 3, 0, 0, 9, 1, 1, 3, 0, 9, 0, 0, 1, 1, 3],
    [0, 1, 0, 0, 3, 9, 0, 3, 0, 3, 0, 1, 3, 3, 3],
    [3, 3, 0, 0, 3, 1, 9, 0, 1, 0, 0, 0, 0, 0, 3],
    [0, 3, 0, 0, 3, 0, 9, 9, 1, 0, 3, 0, 0, 1, 3],
    [1, 1, 0, 0, 0, 1, 3, 9, 0, 0, 0, 0, 1, 1, 3],
    [0, 1, 0, 9, 1, 0, 0, 3, 0, 1, 0, 0, 3, 1, 3],
    [0, 0, 0, 1, 1, 0, 1, 3, 0, 3, 0, 0, 0, 3, 3],
    [0, 3, 3, 0, 0, 0, 0, 0, 3, 0, 9, 9, 1, 3, 3],
    [0, 0, 0, 0, 0, 3, 0, 0, 0, 3, 3, 9, 3, 3, 3],
    [0, 0, 0, 0, 3, 0, 0, 0, 0, 9, 1, 9, 3, 1, 3],
    [0, 9, 9, 1, 0, 3, 0, 0, 3, 0, 9, 3, 3, 1, 3],
    [0, 9, 3, 0, 0, 0, 3, 0, 9, 0, 9, 3, 1, 1, 3],
    [0, 0, 0, 0, 0, 1, 0, 1, 1, 1, 3, 3, 3, 9, 9],
    [0, 3, 0, 0, 9, 0, 3, 0, 3, 0, 0, 0, 0, 1, 3],
    [0, 0, 0, 0, 9, 3, 0, 3, 0, 3, 0, 0, 3, 1, 3],
    [0, 1, 0, 0, 3, 1, 0, 0, 3, 1, 1, 3, 3, 3, 9],
    [3, 1, 1, 3, 0, 0, 0, 0, 0, 0, 0, 1, 9, 9, 3],
    [0, 0, 3, 0, 3, 3, 0, 0, 3, 9, 0, 3, 9, 3, 3],
]

HOQ_ROOF = {
    (0, 1): "+",
    (0, 4): "-",
    (0, 6): "+",
    (0, 12): "++",
    (1, 2): "++",
    (1, 3): "+",
    (1, 8): "++",
    (1, 10): "++",
    (2, 8): "++",
    (2, 10): "++",
    (2, 12): "+",
    (3, 14): "+",
    (4, 5): "+",
    (4, 9): "++",
    (4, 14): "+",
    (5, 7): "+",
    (5, 11): "-",
    (6, 7): "++",
    (6, 8): "+",
    (8, 10): "++",
    (9, 11): "++",
    (9, 12): "+",
    (10, 11): "++",
    (12, 13): "++",
    (13, 14): "++",
}


# ==============================================================================
# EXCEL WORKBOOK HELPERS & BUILDERS
# ==============================================================================

NAVY_HEX = "0A2540"
TEAL_HEX = "00A389"
TEAL_LIGHT_HEX = "E6F6F3"
ALT_ROW_HEX = "F8FAFC"
BORDER_HEX = "CBD5E1"
RED_BG = "FEE2E2"
RED_FG = "991B1B"
AMBER_BG = "FEF3C7"
AMBER_FG = "92400E"
GREEN_BG = "DCFCE7"
GREEN_FG = "166534"
BLUE_BG = "DBEAFE"
BLUE_FG = "1E40AF"

THIN_SIDE = Side(style="thin", color=BORDER_HEX)
CELL_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)


def style_title_banner(ws, row_end_col: int, title: str, subtitle: str):
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=row_end_col)
    c1 = ws.cell(row=1, column=1, value=title)
    c1.font = Font(name="Segoe UI", size=13, bold=True, color="FFFFFF")
    c1.fill = PatternFill("solid", fgColor=NAVY_HEX)
    c1.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 30

    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=row_end_col)
    c2 = ws.cell(row=2, column=1, value=subtitle)
    c2.font = Font(name="Segoe UI", size=9.5, italic=True, color="0F172A")
    c2.fill = PatternFill("solid", fgColor=TEAL_LIGHT_HEX)
    c2.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[2].height = 20


def style_header_row(ws, row_idx: int, headers: list, fill_hex: str = NAVY_HEX):
    ws.row_dimensions[row_idx].height = 30
    for col_idx, h in enumerate(headers, start=1):
        cell = ws.cell(row=row_idx, column=col_idx, value=h)
        cell.font = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor=fill_hex)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = CELL_BORDER


def build_stakeholder_workbook():
    wb = openpyxl.Workbook()

    ws = wb.active
    ws.title = "Stakeholder Register"
    ws.views.sheetView[0].showGridLines = True
    style_title_banner(
        ws,
        12,
        "TQM PHARM ENTERPRISE — STAKEHOLDER REGISTER & POWER-INTEREST MATRIX",
        f"Amrapali Institute of Technology & Sciences • Total Quality Management (TQM) Project | Piyush Bhatt | {GITHUB_REPO_URL}",
    )

    headers = [
        "ID", "Stakeholder Persona", "Category", "Operational Role",
        "Power (1-5)", "Interest (1-5)", "Engagement Quadrant", "Priority Tier",
        "Real-World Needs & Pain Points", "Process Requirement IDs", "Operational Modules", "TQM Quality Gate & Review Cadence",
    ]
    style_header_row(ws, 4, headers, fill_hex=NAVY_HEX)

    for idx, s in enumerate(STAKEHOLDERS, start=5):
        row_fill = PatternFill("solid", fgColor="FFFFFF" if idx % 2 == 1 else ALT_ROW_HEX)
        quad_formula = (
            f'=IF(AND(E{idx}>=4,F{idx}>=4),"Manage Closely",'
            f'IF(AND(E{idx}>=4,F{idx}<4),"Keep Satisfied",'
            f'IF(AND(E{idx}<4,F{idx}>=4),"Keep Informed","Monitor")))'
        )
        prio_formula = f'=IF((E{idx}*F{idx})>=20,"P0 Critical",IF((E{idx}*F{idx})>=12,"P1 High","P2 Standard"))'

        vals = [
            s["id"], s["name"], s["category"], s["role_type"],
            s["power"], s["interest"], quad_formula, prio_formula,
            s["needs"], s["req_ids"], s["modules"], f"{s['gate']} ({s['cadence']})",
        ]
        ws.row_dimensions[idx].height = 44
        for c_i, val in enumerate(vals, start=1):
            cell = ws.cell(row=idx, column=c_i, value=val)
            cell.font = Font(name="Segoe UI", size=9.5, bold=(c_i in (1, 2, 7)))
            cell.fill = row_fill
            cell.border = CELL_BORDER
            cell.alignment = Alignment(horizontal="center" if c_i in (1, 5, 6, 7, 8) else "left", vertical="center", wrap_text=True)

        q_cell = ws.cell(row=idx, column=7)
        if s["power"] >= 4 and s["interest"] >= 4:
            q_cell.fill = PatternFill("solid", fgColor=GREEN_BG)
            q_cell.font = Font(name="Segoe UI", size=9.5, bold=True, color=GREEN_FG)
        elif s["power"] >= 4 and s["interest"] < 4:
            q_cell.fill = PatternFill("solid", fgColor=AMBER_BG)
            q_cell.font = Font(name="Segoe UI", size=9.5, bold=True, color=AMBER_FG)
        elif s["power"] < 4 and s["interest"] >= 4:
            q_cell.fill = PatternFill("solid", fgColor=BLUE_BG)
            q_cell.font = Font(name="Segoe UI", size=9.5, bold=True, color=BLUE_FG)

    for ci, w in enumerate([9, 26, 22, 22, 12, 12, 19, 14, 44, 24, 30, 40], start=1):
        ws.column_dimensions[get_column_letter(ci)].width = w
    ws.freeze_panes = "A5"

    ws2 = wb.create_sheet("Process Traceability")
    style_title_banner(
        ws2,
        8,
        "END-TO-END STAKEHOLDER REQUIREMENT TO TQM QUALITY GATE TRACEABILITY",
        "Connects each Stakeholder Layman Need -> Requirement ID -> Pharmacy Process Module -> Connected Register -> Mistake-Proofing (Poka-Yoke) Control -> Verification",
    )
    t_headers = [
        "Trace ID", "Stakeholder", "Layman Need", "Req. ID",
        "Operational Process Module", "Connected Pharmacy Registers", "Mistake-Proofing (Poka-Yoke) Control", "Process Verification Outcome",
    ]
    style_header_row(ws2, 4, t_headers, fill_hex=TEAL_HEX)
    for idx, row in enumerate(TRACEABILITY_ROWS, start=5):
        ws2.row_dimensions[idx].height = 32
        r_fill = PatternFill("solid", fgColor="FFFFFF" if idx % 2 == 1 else ALT_ROW_HEX)
        for c_i, val in enumerate(row, start=1):
            c = ws2.cell(row=idx, column=c_i, value=val)
            c.font = Font(name="Segoe UI", size=9.5, bold=(c_i in (1, 4)))
            c.fill = r_fill
            c.border = CELL_BORDER
            c.alignment = Alignment(horizontal="center" if c_i in (1, 4) else "left", vertical="center", wrap_text=True)

    for ci, w in enumerate([10, 22, 34, 12, 28, 30, 34, 30], start=1):
        ws2.column_dimensions[get_column_letter(ci)].width = w
    ws2.freeze_panes = "A5"

    ws3 = wb.create_sheet("Executive Summary")
    style_title_banner(
        ws3,
        4,
        "STAKEHOLDER GOVERNANCE SUMMARY METRICS (LIVE FORMULAS)",
        "Formula-calculated distribution across Power-Interest Quadrants and Governance Strategies.",
    )
    style_header_row(ws3, 4, ["Metric Category", "Quadrant / Segment", "Stakeholder Count", "TQM Governance Approach"], fill_hex=NAVY_HEX)

    last_r = 4 + len(STAKEHOLDERS)
    summary_rows = [
        ("Total Ecosystem Scope", "All Mapped Stakeholders", f"=COUNTA('Stakeholder Register'!A5:A{last_r})", "Covers Patients, Clinical Staff, Store Owners, Suppliers & Regulators"),
        ("High Power, High Interest", "Manage Closely", f"=COUNTIF('Stakeholder Register'!G5:G{last_r},\"Manage Closely\")", "Continuous process alerts, daily Z-Report reviews & role checks"),
        ("High Power, Lower Interest", "Keep Satisfied", f"=COUNTIF('Stakeholder Register'!G5:G{last_r},\"Keep Satisfied\")", "Inspection-ready regulatory registers (Schedule X, Cold-Chain, Tax)"),
        ("Lower Power, High Interest", "Keep Informed", f"=COUNTIF('Stakeholder Register'!G5:G{last_r},\"Keep Informed\")", "Guided workflows, exact payment QR, customer password & 1-page bill"),
        ("Lower Power, Lower Interest", "Monitor", f"=COUNTIF('Stakeholder Register'!G5:G{last_r},\"Monitor\")", "Automated weekly Pay-on-Sale wholesaler settlement vouchers"),
        ("Average Institutional Score", "Mean Power Score (1-5)", f"=AVERAGE('Stakeholder Register'!E5:E{last_r})", "Strong institutional governance across Clinical, Store & Regulatory leads"),
        ("Average Operational Score", "Mean Interest Score (1-5)", f"=AVERAGE('Stakeholder Register'!F5:F{last_r})", "High day-to-day operational reliance on pharmacy quality gates"),
    ]
    for idx, sr in enumerate(summary_rows, start=5):
        ws3.row_dimensions[idx].height = 26
        for ci, val in enumerate(sr, start=1):
            c = ws3.cell(row=idx, column=ci, value=val)
            c.font = Font(name="Segoe UI", size=10, bold=(ci in (2, 3)))
            c.border = CELL_BORDER
            c.fill = PatternFill("solid", fgColor="FFFFFF" if idx % 2 == 1 else ALT_ROW_HEX)
            c.alignment = Alignment(horizontal="center" if ci == 3 else "left", vertical="center", wrap_text=True)
            if ci == 3 and "AVERAGE" in str(val):
                c.number_format = "0.0"

    for ci, w in enumerate([26, 26, 20, 56], start=1):
        ws3.column_dimensions[get_column_letter(ci)].width = w

    wb.save(STAKEHOLDER_XLSX)


def build_fmea_workbook():
    wb = openpyxl.Workbook()

    ws = wb.active
    ws.title = "Module-Process FMEA"
    style_title_banner(
        ws,
        17,
        "TQM PHARM ENTERPRISE — MODULE & PROCESS FAILURE MODE AND EFFECTS ANALYSIS (FMEA)",
        "Risk Priority Number (RPN) = Severity (S) × Occurrence (O) × Detection (D). Formula-driven mapping of 19 process risks across all 9 pharmacy operational modules.",
    )

    headers = [
        "FMEA ID", "Operational Module", "Sub-Process / Stage", "Potential Failure Mode",
        "Potential Clinical / Operational Effect", "Root Cause",
        "Initial Severity (S)", "Initial Occurrence (O)", "Initial Detection (D)", "Initial RPN (S×O×D)", "Initial Risk Tier",
        "Revised Severity (S')", "Revised Occurrence (O')", "Revised Detection (D')", "Revised RPN (S'×O'×D')", "% Risk Reduction",
        "Implemented TQM Mistake-Proofing (Poka-Yoke) Control & Verification",
    ]
    style_header_row(ws, 4, headers, fill_hex=NAVY_HEX)

    for idx, r in enumerate(FMEA_ROWS, start=5):
        fid, mod, proc, mode, eff, cause, s, o, d, ctrl, rs, ro, rd, proof = r
        init_rpn_val = s * o * d
        r_fill = PatternFill("solid", fgColor="FFFFFF" if idx % 2 == 1 else ALT_ROW_HEX)

        vals = [
            fid, mod, proc, mode, eff, cause,
            s, o, d,
            f"=G{idx}*H{idx}*I{idx}",
            f'=IF(J{idx}>=150,"Critical",IF(J{idx}>=100,"High",IF(J{idx}>=50,"Medium","Low")))',
            rs, ro, rd,
            f"=L{idx}*M{idx}*N{idx}",
            f"=IF(J{idx}>0,(J{idx}-O{idx})/J{idx},0)",
            f"{ctrl} [{proof}]",
        ]
        ws.row_dimensions[idx].height = 44
        for ci, val in enumerate(vals, start=1):
            c = ws.cell(row=idx, column=ci, value=val)
            c.font = Font(name="Segoe UI", size=9.5, bold=(ci in (1, 10, 11, 15, 16)))
            c.fill = r_fill
            c.border = CELL_BORDER
            c.alignment = Alignment(horizontal="center" if ci in (1, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16) else "left", vertical="center", wrap_text=True)

        ws.cell(row=idx, column=16).number_format = "0.0%"

        j_cell = ws.cell(row=idx, column=10)
        k_cell = ws.cell(row=idx, column=11)
        if init_rpn_val >= 150:
            j_cell.fill = k_cell.fill = PatternFill("solid", fgColor=RED_BG)
            j_cell.font = k_cell.font = Font(name="Segoe UI", size=9.5, bold=True, color=RED_FG)
        elif init_rpn_val >= 100:
            j_cell.fill = k_cell.fill = PatternFill("solid", fgColor=AMBER_BG)
            j_cell.font = k_cell.font = Font(name="Segoe UI", size=9.5, bold=True, color=AMBER_FG)

        o_cell = ws.cell(row=idx, column=15)
        p_cell = ws.cell(row=idx, column=16)
        o_cell.fill = PatternFill("solid", fgColor=GREEN_BG)
        o_cell.font = Font(name="Segoe UI", size=9.5, bold=True, color=GREEN_FG)
        p_cell.fill = PatternFill("solid", fgColor=TEAL_LIGHT_HEX)
        p_cell.font = Font(name="Segoe UI", size=9.5, bold=True, color="0F766E")

    tot_r = 5 + len(FMEA_ROWS)
    last_data = tot_r - 1
    ws.row_dimensions[tot_r].height = 28
    ws.cell(row=tot_r, column=1, value="TOTAL / AVG").font = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")
    for ci in range(1, 18):
        cell = ws.cell(row=tot_r, column=ci)
        cell.fill = PatternFill("solid", fgColor=NAVY_HEX)
        cell.border = CELL_BORDER
        cell.font = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")
        cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.cell(row=tot_r, column=2, value=f'=COUNTA(A5:A{last_data})&" Failure Modes"').alignment = Alignment(horizontal="left", vertical="center")
    ws.cell(row=tot_r, column=10, value=f"=AVERAGE(J5:J{last_data})").number_format = "0.0"
    ws.cell(row=tot_r, column=11, value=f"=MAX(J5:J{last_data})")
    ws.cell(row=tot_r, column=15, value=f"=AVERAGE(O5:O{last_data})").number_format = "0.0"
    ws.cell(row=tot_r, column=16, value=f"=(AVERAGE(J5:J{last_data})-AVERAGE(O5:O{last_data}))/AVERAGE(J5:J{last_data})").number_format = "0.0%"

    for ci, w in enumerate([10, 28, 24, 32, 28, 30, 12, 12, 12, 14, 14, 12, 12, 12, 14, 14, 44], start=1):
        ws.column_dimensions[get_column_letter(ci)].width = w
    ws.freeze_panes = "E5"

    ws2 = wb.create_sheet("Module Risk Summary")
    style_title_banner(
        ws2,
        7,
        "MODULE-WISE RISK PRIORITY NUMBER SUMMARY (BEFORE vs AFTER TQM POKA-YOKE)",
        "Formula-driven module risk comparison across all 9 Pharmacy Operational Modules.",
    )
    m_headers = [
        "Operational Module", "Failure Modes Count", "Initial Average RPN",
        "Initial Total RPN", "Revised Average RPN", "Revised Total RPN", "Net Risk Reduction %",
    ]
    style_header_row(ws2, 4, m_headers, fill_hex=TEAL_HEX)

    seen_mods = []
    for row in FMEA_ROWS:
        if row[1] not in seen_mods:
            seen_mods.append(row[1])

    for idx, mod in enumerate(seen_mods, start=5):
        ws2.row_dimensions[idx].height = 24
        rf = PatternFill("solid", fgColor="FFFFFF" if idx % 2 == 1 else ALT_ROW_HEX)
        row_formulas = [
            mod,
            f"=COUNTIF('Module-Process FMEA'!$B$5:$B${last_data},A{idx})",
            f"=AVERAGEIF('Module-Process FMEA'!$B$5:$B${last_data},A{idx},'Module-Process FMEA'!$J$5:$J${last_data})",
            f"=SUMIF('Module-Process FMEA'!$B$5:$B${last_data},A{idx},'Module-Process FMEA'!$J$5:$J${last_data})",
            f"=AVERAGEIF('Module-Process FMEA'!$B$5:$B${last_data},A{idx},'Module-Process FMEA'!$O$5:$O${last_data})",
            f"=SUMIF('Module-Process FMEA'!$B$5:$B${last_data},A{idx},'Module-Process FMEA'!$O$5:$O${last_data})",
            f"=IF(C{idx}>0,(C{idx}-E{idx})/C{idx},0)",
        ]
        for ci, val in enumerate(row_formulas, start=1):
            c = ws2.cell(row=idx, column=ci, value=val)
            c.font = Font(name="Segoe UI", size=10, bold=(ci in (1, 7)))
            c.fill = rf
            c.border = CELL_BORDER
            c.alignment = Alignment(horizontal="left" if ci == 1 else "center", vertical="center")
            if ci in (3, 5):
                c.number_format = "0.0"
            elif ci == 7:
                c.number_format = "0.0%"

    for ci, w in enumerate([36, 18, 18, 16, 18, 16, 20], start=1):
        ws2.column_dimensions[get_column_letter(ci)].width = w

    chart = BarChart()
    chart.type = "col"
    chart.grouping = "clustered"
    chart.title = "Average Risk Priority Number Before vs After TQM Controls"
    chart.y_axis.title = "Risk Priority Number (RPN)"
    chart.x_axis.title = "Operational Module"
    data_ref1 = Reference(ws2, min_col=3, min_row=4, max_row=4 + len(seen_mods))
    data_ref2 = Reference(ws2, min_col=5, min_row=4, max_row=4 + len(seen_mods))
    cats = Reference(ws2, min_col=1, min_row=5, max_row=4 + len(seen_mods))
    chart.add_data(data_ref1, titles_from_data=True)
    chart.add_data(data_ref2, titles_from_data=True)
    chart.set_categories(cats)
    chart.width = 22
    chart.height = 11
    ws2.add_chart(chart, "A16")

    ws3 = wb.create_sheet("S-O-D Rating Scales")
    style_title_banner(
        ws3,
        4,
        "SEVERITY, OCCURRENCE & DETECTION EVALUATION RUBRIC (1-10 SCALE)",
        "Reference scoring rubric applied consistently across Initial and Post-Mitigation Risk Priority Number calculations.",
    )
    style_header_row(ws3, 4, ["Score", "Severity (S) Impact", "Occurrence (O) Frequency", "Detection (D) Control Capability"], fill_hex=NAVY_HEX)
    scales = [
        ("9–10", "Critical / Fatal patient risk or pharmacy license suspension (Allergy shock, Expired drug, Schedule X breach)", "Very High (Frequent occurrence without automated stop)", "Almost Impossible (Manual paper review misses error silently)"),
        ("7–8", "High clinical or financial disruption (Drug interaction toxicity, Cold-chain excursion, Uncapped budget)", "High (Weekly counter rush occurrence)", "Low (Discovered only during end-of-month stock or cash audit)"),
        ("4–6", "Moderate operational rework (Wrong payment amount, Unpaid draft bill edit, Daily till variance)", "Moderate (Occasional peak-hour slip)", "Moderate (Caught manually only if operator re-verifies screen)"),
        ("1–3", "Minor operational inconvenience (Two-page receipt layout)", "Remote / Mistake-Proofed (<1 in 10,000 events)", "Certain Detection (Automated real-time process gate blocks error)"),
    ]
    for idx, sc in enumerate(scales, start=5):
        ws3.row_dimensions[idx].height = 38
        for ci, v in enumerate(sc, start=1):
            c = ws3.cell(row=idx, column=ci, value=v)
            c.font = Font(name="Segoe UI", size=10, bold=(ci == 1))
            c.border = CELL_BORDER
            c.alignment = Alignment(horizontal="center" if ci == 1 else "left", vertical="center", wrap_text=True)
    for ci, w in enumerate([10, 44, 36, 40], start=1):
        ws3.column_dimensions[get_column_letter(ci)].width = w

    wb.save(FMEA_XLSX)


def build_hoq_workbook():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "House of Quality (HOQ)"
    n_how = len(TECH_HOWS)
    n_voc = len(VOC_WHATS)
    total_cols = 3 + n_how + 7
    last_how_col = 3 + n_how
    last_how_let = get_column_letter(last_how_col)
    comp_start_col = last_how_col + 1
    tqm_col = comp_start_col
    target_col = comp_start_col + 5
    ir_col = comp_start_col + 6
    tqm_let = get_column_letter(tqm_col)
    target_let = get_column_letter(target_col)

    style_title_banner(
        ws,
        total_cols,
        "TQM PHARM ENTERPRISE — HOUSE OF QUALITY (QUALITY FUNCTION DEPLOYMENT MATRIX)",
        f"Translates {n_voc} Industry-Standard Voice of Customer Requirements (WHATs) into {n_how} TQM Process Controls (HOWs), Roof Synergies, Multi-Competitor Benchmarks & Improvement Ratios.",
    )

    ws.cell(row=4, column=1, value="ROOM 4: ROOF CORRELATION MATRIX (Between Process Controls)").font = Font(name="Segoe UI", size=10, bold=True, color=NAVY_HEX)
    ws.cell(row=4, column=1).fill = PatternFill("solid", fgColor=TEAL_LIGHT_HEX)
    ws.merge_cells("A4:C4")

    for j, (_, hdir, _) in enumerate(TECH_HOWS):
        col = 4 + j
        c_dir = ws.cell(row=5, column=col, value=hdir)
        c_dir.font = Font(name="Segoe UI", size=8.5, bold=True, color="0F766E")
        c_dir.alignment = Alignment(horizontal="center", vertical="center")
        c_dir.fill = PatternFill("solid", fgColor=TEAL_LIGHT_HEX)
        c_dir.border = CELL_BORDER

    for i in range(n_how):
        r = 6 + i
        ws.row_dimensions[r].height = 17
        lbl = ws.cell(row=r, column=3, value=f"HOW-{i+1}: {TECH_HOWS[i][0][:24]}")
        lbl.font = Font(name="Segoe UI", size=8, color="475569")
        lbl.alignment = Alignment(horizontal="right", vertical="center")
        for j in range(n_how):
            col = 4 + j
            cell = ws.cell(row=r, column=col)
            cell.border = CELL_BORDER
            cell.alignment = Alignment(horizontal="center", vertical="center")
            if i == j:
                cell.value = "■"
                cell.fill = PatternFill("solid", fgColor="E2E8F0")
                cell.font = Font(name="Segoe UI", size=8, color="64748B")
            elif i < j:
                corr = HOQ_ROOF.get((i, j), "")
                cell.value = corr
                if corr == "++":
                    cell.fill = PatternFill("solid", fgColor=GREEN_BG)
                    cell.font = Font(name="Segoe UI", size=8.5, bold=True, color=GREEN_FG)
                elif corr == "+":
                    cell.fill = PatternFill("solid", fgColor=BLUE_BG)
                    cell.font = Font(name="Segoe UI", size=8.5, bold=True, color=BLUE_FG)
                elif corr == "-":
                    cell.fill = PatternFill("solid", fgColor=RED_BG)
                    cell.font = Font(name="Segoe UI", size=8.5, bold=True, color=RED_FG)
            else:
                cell.fill = PatternFill("solid", fgColor="F8FAFC")

    ws.cell(row=5, column=1, value="Legend: ++ Strong Synergy | + Synergy | - Trade-off").font = Font(name="Segoe UI", size=8.5, italic=True, color="475569")
    ws.merge_cells("A5:B5")

    hdr_row = 6 + n_how + 1
    ws.row_dimensions[hdr_row].height = 48
    for ci, lh in enumerate(["Req #", "Voice of Customer (WHATs)", "Wt (1-5)"], start=1):
        c = ws.cell(row=hdr_row, column=ci, value=lh)
        c.font = Font(name="Segoe UI", size=9.5, bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=NAVY_HEX)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = CELL_BORDER

    for j, (hname, _, _) in enumerate(TECH_HOWS):
        c = ws.cell(row=hdr_row, column=4 + j, value=f"HOW-{j+1}\n{hname}")
        c.font = Font(name="Segoe UI", size=8.5, bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=TEAL_HEX)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = CELL_BORDER

    comp_hdrs = [
        ("TQM Pharm (Us)", TEAL_HEX),
        ("Marg ERP Pharmacy", "1E40AF"),
        ("eVitalRx Pharmacy", "6D28D9"),
        ("RetailGraph (SWIL)", "B45309"),
        ("Paper Register", "475569"),
        ("Planned Target (1-5)", NAVY_HEX),
        ("Improve Ratio", "0F766E"),
    ]
    for ci, (bh, bcol) in enumerate(comp_hdrs, start=comp_start_col):
        c = ws.cell(row=hdr_row, column=ci, value=bh)
        c.font = Font(name="Segoe UI", size=8.6, bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=bcol)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = CELL_BORDER

    start_what = hdr_row + 1
    for i, (voc_text, w, tqm_sc, marg_sc, ev_sc, rg_sc, pap_sc) in enumerate(VOC_WHATS):
        r = start_what + i
        ws.row_dimensions[r].height = 25
        rf = PatternFill("solid", fgColor="FFFFFF" if i % 2 == 0 else ALT_ROW_HEX)
        for ci, val in enumerate([f"VOC-{i+1}", voc_text, w], start=1):
            c = ws.cell(row=r, column=ci, value=val)
            c.font = Font(name="Segoe UI", size=9.2, bold=(ci in (1, 3)))
            c.fill = rf
            c.border = CELL_BORDER
            c.alignment = Alignment(horizontal="center" if ci in (1, 3) else "left", vertical="center", wrap_text=True)

        for j in range(n_how):
            score = HOQ_REL[i][j]
            c = ws.cell(row=r, column=4 + j, value=score if score > 0 else "")
            c.border = CELL_BORDER
            c.alignment = Alignment(horizontal="center", vertical="center")
            if score == 9:
                c.fill = PatternFill("solid", fgColor=TEAL_LIGHT_HEX)
                c.font = Font(name="Segoe UI", size=9.5, bold=True, color="0F766E")
            elif score == 3:
                c.fill = PatternFill("solid", fgColor=BLUE_BG)
                c.font = Font(name="Segoe UI", size=9.5, bold=True, color=BLUE_FG)
            elif score == 1:
                c.fill = PatternFill("solid", fgColor=AMBER_BG)
                c.font = Font(name="Segoe UI", size=9, color=AMBER_FG)
            else:
                c.fill = rf

        comp_styles = [
            (tqm_sc, GREEN_BG, GREEN_FG, True),
            (marg_sc, BLUE_BG, BLUE_FG, True),
            (ev_sc, "F3E8FF", "6D28D9", True),
            (rg_sc, AMBER_BG, AMBER_FG, True),
            (pap_sc, rf.start_color.rgb, "334155", False),
        ]
        for ci, (bval, bbg, bfg, bbold) in enumerate(comp_styles, start=comp_start_col):
            bc = ws.cell(row=r, column=ci, value=bval)
            bc.font = Font(name="Segoe UI", size=9.5, bold=bbold, color=bfg)
            bc.fill = PatternFill("solid", fgColor=bbg)
            bc.border = CELL_BORDER
            bc.alignment = Alignment(horizontal="center", vertical="center")

        c_tgt_p = ws.cell(row=r, column=target_col, value=5)
        c_tgt_p.font = Font(name="Segoe UI", size=9.5, bold=True, color=NAVY_HEX)
        c_tgt_p.fill = rf
        c_tgt_p.border = CELL_BORDER
        c_tgt_p.alignment = Alignment(horizontal="center", vertical="center")

        c_ir = ws.cell(row=r, column=ir_col, value=f"={target_let}{r}/{tqm_let}{r}")
        c_ir.number_format = '0.00"x"'
        c_ir.font = Font(name="Segoe UI", size=9.5, bold=True, color=(AMBER_FG if tqm_sc < 5 else GREEN_FG))
        c_ir.fill = PatternFill("solid", fgColor=(AMBER_BG if tqm_sc < 5 else GREEN_BG))
        c_ir.border = CELL_BORDER
        c_ir.alignment = Alignment(horizontal="center", vertical="center")

    end_what = start_what + len(VOC_WHATS) - 1
    imp_row, pct_row, rnk_row, tgt_row = end_what + 1, end_what + 2, end_what + 3, end_what + 4

    for rr, rtxt in [
        (imp_row, "Process Importance Score (Weighted Sum)"),
        (pct_row, "Relative Priority Share (%)"),
        (rnk_row, "Process Control Priority Rank"),
        (tgt_row, "Measurable Quality Target Specification"),
    ]:
        ws.row_dimensions[rr].height = 24 if rr != tgt_row else 36
        ws.merge_cells(start_row=rr, start_column=1, end_row=rr, end_column=3)
        c = ws.cell(row=rr, column=1, value=rtxt)
        c.font = Font(name="Segoe UI", size=9.5, bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=NAVY_HEX)
        c.alignment = Alignment(horizontal="right", vertical="center")
        for col_m in range(1, 4):
            ws.cell(row=rr, column=col_m).border = CELL_BORDER

    for j, (_, _, target_spec) in enumerate(TECH_HOWS):
        col = 4 + j
        cl = get_column_letter(col)
        c_imp = ws.cell(row=imp_row, column=col, value=f"=SUMPRODUCT($C${start_what}:$C${end_what},{cl}${start_what}:{cl}${end_what})")
        c_imp.font = Font(name="Segoe UI", size=10, bold=True, color=NAVY_HEX)
        c_imp.fill = PatternFill("solid", fgColor="E2E8F0")
        c_imp.alignment = Alignment(horizontal="center", vertical="center")
        c_imp.border = CELL_BORDER

        c_pct = ws.cell(row=pct_row, column=col, value=f"={cl}{imp_row}/SUM($D${imp_row}:${last_how_let}${imp_row})")
        c_pct.font = Font(name="Segoe UI", size=9.5, bold=True, color="0F766E")
        c_pct.fill = PatternFill("solid", fgColor=TEAL_LIGHT_HEX)
        c_pct.number_format = "0.0%"
        c_pct.alignment = Alignment(horizontal="center", vertical="center")
        c_pct.border = CELL_BORDER

        c_rnk = ws.cell(row=rnk_row, column=col, value=f"=RANK({cl}{imp_row},$D${imp_row}:${last_how_let}${imp_row},0)")
        c_rnk.font = Font(name="Segoe UI", size=9.5, bold=True, color=BLUE_FG)
        c_rnk.fill = PatternFill("solid", fgColor=BLUE_BG)
        c_rnk.alignment = Alignment(horizontal="center", vertical="center")
        c_rnk.border = CELL_BORDER

        c_tgt = ws.cell(row=tgt_row, column=col, value=target_spec)
        c_tgt.font = Font(name="Segoe UI", size=8.5, color="1E293B")
        c_tgt.fill = PatternFill("solid", fgColor="FFFFFF")
        c_tgt.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c_tgt.border = CELL_BORDER

    for ci in range(comp_start_col, total_cols + 1):
        cl = get_column_letter(ci)
        c = ws.cell(row=imp_row, column=ci, value=f"=AVERAGE({cl}{start_what}:{cl}{end_what})")
        c.font = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF" if ci in (tqm_col, target_col) else "1E293B")
        c.fill = PatternFill("solid", fgColor=TEAL_HEX if ci == tqm_col else (NAVY_HEX if ci == target_col else "E2E8F0"))
        c.number_format = '0.00"x"' if ci == ir_col else "0.0"
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = CELL_BORDER

    for ci, w in enumerate([9, 44, 9] + [13.5] * n_how + [12.5, 12.5, 12.5, 12.5, 12.5, 12.5, 12.5], start=1):
        ws.column_dimensions[get_column_letter(ci)].width = w

    ws2 = wb.create_sheet("Process Targets Summary")
    style_title_banner(
        ws2,
        6,
        "HOUSE OF QUALITY PROCESS CONTROLS & MEASURABLE TARGETS",
        "Relationship Legend: 9 = Strong (●), 3 = Moderate (○), 1 = Weak (△). All controls verified across daily pharmacy workflows.",
    )
    style_header_row(ws2, 4, ["Control ID", "TQM Process Control (HOW)", "Optimization Direction", "Measurable Target Benchmark", "Weighted Score", "Rank"], fill_hex=TEAL_HEX)
    for j, (hname, hdir, tgt) in enumerate(TECH_HOWS):
        r = 5 + j
        cl = get_column_letter(4 + j)
        ws2.row_dimensions[r].height = 24
        rf = PatternFill("solid", fgColor="FFFFFF" if j % 2 == 0 else ALT_ROW_HEX)
        row_v = [f"HOW-{j+1}", hname, hdir, tgt, f"='House of Quality (HOQ)'!{cl}{imp_row}", f"='House of Quality (HOQ)'!{cl}{rnk_row}"]
        for ci, val in enumerate(row_v, start=1):
            c = ws2.cell(row=r, column=ci, value=val)
            c.font = Font(name="Segoe UI", size=9.5, bold=(ci in (1, 5, 6)))
            c.fill = rf
            c.border = CELL_BORDER
            c.alignment = Alignment(horizontal="center" if ci in (1, 3, 5, 6) else "left", vertical="center", wrap_text=True)
    for ci, w in enumerate([11, 36, 18, 34, 16, 10], start=1):
        ws2.column_dimensions[get_column_letter(ci)].width = w

    ws3 = wb.create_sheet("TQM Pharm vs Competitors")
    style_title_banner(
        ws3,
        9,
        "COMPETITIVE HOUSE OF QUALITY BENCHMARK — TQM PHARM VS MARG ERP, EVITALRX & RETAILGRAPH",
        "20-Capability Process Comparison benchmarking TQM Pharm Enterprise against Marg ERP Pharmacy, eVitalRx Pharmacy, RetailGraph (SWIL), and Paper Registers.",
    )
    style_header_row(
        ws3,
        4,
        [
            "Bench ID",
            "Pharmacy Process Capability",
            "TQM Quality Dimension",
            "TQM Pharm (1-5)",
            "Marg ERP (1-5)",
            "eVitalRx (1-5)",
            "RetailGraph (1-5)",
            "Paper Register (1-5)",
            "Benchmark Advantage & Evidence",
        ],
        fill_hex=TEAL_HEX,
    )
    bench_rows = [
        ("BM-01", "Goods and Services Tax (GST) GSTR-1 Export", "Statutory Tax Compliance", 5, 5, 4, 5, 1, "Matched: Direct spreadsheet and GSTN (Goods and Services Tax Network) return export in Store Money Flow"),
        ("BM-02", "Easy & Fast Counter Billing with Draft Edit/Cancel", "Counter Cycle Time Reduction", 5, 5, 4, 4, 1, "Matched + Safer: Unpaid Draft Edit/Cancel gate prevents accidental stock deductions"),
        ("BM-03", "Near-Expiry Shelf Return to Supplier (Debit Note)", "Waste & Expiry Elimination", 5, 5, 4, 4, 1, "Matched: <=90-day shelf filter creates supplier debit notes & deducts batch stock"),
        ("BM-04", "Connected Banking & Live Direct Bank Feed Reconciliation", "Treasury Accuracy", 4, 5, 4, 3, 1, "Improvement Goal: Marg leads via direct ICICI live feed; TQM supports exact QR & matching"),
        ("BM-05", "WhatsApp Invoice Share & Promise Arrival Alerts", "Customer Communication", 5, 5, 5, 4, 1, "Matched: One-click WhatsApp invoice summary on settled tax bills & arrival alerts"),
        ("BM-06", "Promise Orders (Unavailable Medicine Backorders)", "Service Availability", 5, 5, 4, 3, 2, "Matched: Counter logging -> Inventory arrival tracking -> WhatsApp customer pickup alert"),
        ("BM-07", "Advanced Inventory, FEFO Picking & Reorder Point", "Inventory Control", 5, 5, 4, 4, 2, "Matched + TQM Ledger: Auto First-Expiry First-Out lot sorting & reorder points"),
        ("BM-08", "Chronic Prescription Refill Reminders on WhatsApp", "Patient Adherence Care", 4, 4, 5, 3, 1, "Improvement Goal: eVitalRx offers automated drip reminders; TQM provides manual click reminders"),
        ("BM-09", "Barcode-Free Quick Billing & 500K+ Pre-Loaded Drug Master", "Catalog & Speed", 3, 5, 5, 4, 2, "Competitor Lead: Established systems ship larger pre-loaded national drug catalogs"),
        ("BM-10", "Clinical Allergy & Drug Interaction Hard-Stop Gate", "Patient Safety (Poka-Yoke)", 5, 2, 3, 2, 1, "TQM Lead (+2/+3): Mandatory pharmacist allergy screening blocks unsafe dispensing"),
        ("BM-11", "Schedule X Narcotic Dual Sign-Off Register", "Regulatory Traceability", 5, 3, 3, 3, 2, "TQM Lead (+2): Two-person verification code and inspector-ready narcotics ledger"),
        ("BM-12", "2–8°C Cold-Chain Refrigerator Monitoring & Alerts", "Biological Potency Safety", 5, 2, 3, 2, 1, "TQM Lead (+2/+3): Live thermal logging, spike alerts & pre-dispatch cold-bag check"),
        ("BM-13", "4-Digit Customer One-Time Password Delivery Proof", "Last-Mile Accountability", 5, 1, 3, 1, 1, "TQM Lead (+2/+4): Verifiable customer handover password prevents wrong-doorstep disputes"),
        ("BM-14", "Store Admin Restock Budget Cap & Staff Payroll Paid Tracking", "Owner Financial Governance", 5, 3, 3, 3, 1, "TQM Lead (+2): Hard purchase allowance cap + Paid/Unpaid salary & bonus register"),
        ("BM-15", "Central Multi-Branch Licensing & Remote Owner Mobile App", "Multi-Store Governance", 4, 4, 5, 4, 1, "Improvement Goal: Native eOwner mobile app gives competitors slight edge; TQM leads policy flags"),
        ("BM-16", "Searchable Return Medicine Hub & Partial-Quantity Restock", "Customer Refund Control", 5, 4, 4, 4, 1, "TQM Lead (+1): Partial qty auto-recalc, sealed/damaged check & WhatsApp Credit Note"),
        ("BM-17", "Salt & Therapeutic Substitute Medicine Finder", "Continuity of Care", 5, 5, 5, 4, 1, "Matched: Exact generic salt & class matcher with unit savings calculation"),
        ("BM-18", "Vendor Spreadsheet Purchase Bill Import with 180-Day Shelf-Life Gate", "Receiving Poka-Yoke", 5, 4, 4, 4, 1, "Matched + Safer: Bulk purchase import rejects <180-day batches automatically"),
        ("BM-19", "Fast, Slow & Non-Moving Stock Velocity & Schedule H1 Sale Register", "Capital & Statutory Control", 5, 5, 4, 5, 1, "Matched: Fast/Slow/Non-Moving capital analytics & exportable Schedule H1 register"),
        ("BM-20", "Expired Returnable vs Non-Returnable Policy Record, Bulk Return & Internal Tax Audit", "Loss Prevention & Tax Accuracy", 5, 4, 3, 3, 1, "TQM Lead (+1/+2): Enforces Non-Returnable supplier block, 1-click/bulk return & pre-filing tax audit"),
    ]
    for bi, (bid, cap, dim, s_tqm, s_marg, s_ev, s_rg, s_pap, note) in enumerate(bench_rows):
        rr = 5 + bi
        ws3.row_dimensions[rr].height = 28
        rf = PatternFill("solid", fgColor="FFFFFF" if bi % 2 == 0 else ALT_ROW_HEX)
        for ci, val in enumerate([bid, cap, dim, s_tqm, s_marg, s_ev, s_rg, s_pap, note], start=1):
            c = ws3.cell(row=rr, column=ci, value=val)
            c.border = CELL_BORDER
            c.alignment = Alignment(horizontal="center" if ci in (1, 4, 5, 6, 7, 8) else "left", vertical="center", wrap_text=True)
            if ci == 4:
                c.fill = PatternFill("solid", fgColor=GREEN_BG)
                c.font = Font(name="Segoe UI", size=9.5, bold=True, color=GREEN_FG)
            elif ci == 5:
                c.fill = PatternFill("solid", fgColor=BLUE_BG)
                c.font = Font(name="Segoe UI", size=9.5, bold=True, color=BLUE_FG)
            elif ci == 6:
                c.fill = PatternFill("solid", fgColor="F3E8FF")
                c.font = Font(name="Segoe UI", size=9.5, bold=True, color="6D28D9")
            elif ci == 7:
                c.fill = PatternFill("solid", fgColor=AMBER_BG)
                c.font = Font(name="Segoe UI", size=9.5, bold=True, color=AMBER_FG)
            else:
                c.fill = rf
                c.font = Font(name="Segoe UI", size=9.2, bold=(ci == 1))

    sum_r = 5 + len(bench_rows)
    ws3.row_dimensions[sum_r].height = 26
    ws3.merge_cells(start_row=sum_r, start_column=1, end_row=sum_r, end_column=3)
    c_lbl = ws3.cell(row=sum_r, column=1, value="Overall 20-Capability Benchmark Mean Score (1–5 Scale)")
    c_lbl.font = Font(name="Segoe UI", size=9.5, bold=True, color="FFFFFF")
    c_lbl.fill = PatternFill("solid", fgColor=NAVY_HEX)
    c_lbl.alignment = Alignment(horizontal="right", vertical="center")
    for col_m in range(1, 4):
        ws3.cell(row=sum_r, column=col_m).border = CELL_BORDER

    avg_cols = [
        (4, "D", "FFFFFF", TEAL_HEX),
        (5, "E", BLUE_FG, BLUE_BG),
        (6, "F", "6D28D9", "F3E8FF"),
        (7, "G", AMBER_FG, AMBER_BG),
        (8, "H", "334155", "E2E8F0"),
    ]
    for ci, col_let, fg_c, bg_c in avg_cols:
        c_avg = ws3.cell(row=sum_r, column=ci, value=f"=AVERAGE({col_let}5:{col_let}{sum_r - 1})")
        c_avg.font = Font(name="Segoe UI", size=10, bold=True, color=fg_c)
        c_avg.fill = PatternFill("solid", fgColor=bg_c)
        c_avg.number_format = "0.00"
        c_avg.alignment = Alignment(horizontal="center", vertical="center")
        c_avg.border = CELL_BORDER
    c_gap = ws3.cell(row=sum_r, column=9, value=f'=COUNTIF(D5:D{sum_r - 1},5)&"/20 (TQM) | "&COUNTIF(E5:E{sum_r - 1},5)&"/20 (Marg) | "&COUNTIF(F5:F{sum_r - 1},5)&"/20 (eVital) | "&COUNTIF(G5:G{sum_r - 1},5)&"/20 (RetailGraph)"')
    c_gap.font = Font(name="Segoe UI", size=9.0, bold=True, color=NAVY_HEX)
    c_gap.fill = PatternFill("solid", fgColor=TEAL_LIGHT_HEX)
    c_gap.alignment = Alignment(horizontal="left", vertical="center")
    c_gap.border = CELL_BORDER

    for ci, w in enumerate([10, 38, 22, 15, 15, 15, 16, 15, 48], start=1):
        ws3.column_dimensions[get_column_letter(ci)].width = w

    wb.save(HOQ_XLSX)


# ==============================================================================
# VISUAL CHARTS (PURE TQM PROCESS LABELS, NO OVERLAPS)
# ==============================================================================

def build_power_interest_chart():
    fig, ax = plt.subplots(figsize=(10.6, 5.2), dpi=220)
    fig.patch.set_facecolor("#F8FAFC")
    ax.set_facecolor("#FFFFFF")

    ax.add_patch(patches.Rectangle((0.8, 0.8), 2.7, 2.7, facecolor="#F1F5F9", alpha=0.8, zorder=0))
    ax.add_patch(patches.Rectangle((3.5, 0.8), 1.9, 2.7, facecolor="#EFF6FF", alpha=0.9, zorder=0))
    ax.add_patch(patches.Rectangle((0.8, 3.5), 2.7, 1.85, facecolor="#FEF3C7", alpha=0.55, zorder=0))
    ax.add_patch(patches.Rectangle((3.5, 3.5), 1.9, 1.85, facecolor="#DCFCE7", alpha=0.65, zorder=0))

    ax.axvline(3.5, color="#0A2540", linestyle="--", linewidth=1.5, alpha=0.7, zorder=1)
    ax.axhline(3.5, color="#0A2540", linestyle="--", linewidth=1.5, alpha=0.7, zorder=1)

    ax.text(1.0, 5.18, "KEEP SATISFIED (High Power, Lower Interest)", fontsize=9.2, fontweight="bold", color="#92400E")
    ax.text(3.6, 5.18, "MANAGE CLOSELY (High Power, High Interest)", fontsize=9.2, fontweight="bold", color="#166534")
    ax.text(1.0, 1.0, "MONITOR (Low Power, Low Interest)", fontsize=9.2, fontweight="bold", color="#475569")
    ax.text(3.6, 1.0, "KEEP INFORMED (Lower Power, High Interest)", fontsize=9.2, fontweight="bold", color="#1E40AF")

    plot_pts = [
        ("Clinical Pharmacist (5,5)", 4.92, 4.92, "#00A389", (-132, -4)),
        ("Store Administrator (5,5)", 4.82, 4.42, "#0A2540", (-128, -16)),
        ("Central Pharmacy Head (4,5)", 3.92, 4.90, "#7C3AED", (-26, -24)),
        ("Inventory Manager (4,4)", 4.02, 3.98, "#0284C7", (-24, -24)),
        ("State Drug Inspector (2,5)", 2.02, 4.88, "#E11D48", (14, -6)),
        ("GST & Tax Auditor (2,4)", 2.05, 4.00, "#D97706", (14, -6)),
        ("Patient / Customer (5,3)", 4.92, 3.00, "#059669", (-128, 12)),
        ("Counter Cashier (4,3)", 3.98, 2.85, "#2563EB", (-25, -24)),
        ("Delivery Fleet Agent (4,2)", 3.98, 1.95, "#4F46E5", (-25, -24)),
        ("Pharma Wholesaler (2,3)", 2.05, 2.95, "#64748B", (14, -6)),
    ]

    for label, x, y, col, offset in plot_pts:
        ax.scatter([x], [y], s=140, color=col, edgecolors="white", linewidth=1.8, zorder=4)
        ax.annotate(
            label, xy=(x, y), xytext=offset, textcoords="offset points",
            fontsize=8.3, fontweight="bold", color="#0F172A",
            bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor=col, alpha=0.95, lw=1.1),
            zorder=5,
        )

    ax.set_xlim(0.8, 5.4)
    ax.set_ylim(0.8, 5.35)
    ax.set_xlabel("Stakeholder Interest in Daily Operations (1 = Low  →  5 = Critical)", fontsize=10, fontweight="bold", color="#0A2540")
    ax.set_ylabel("Institutional Power / Authority (1 = Low  →  5 = High)", fontsize=10, fontweight="bold", color="#0A2540")
    ax.set_xticks([1, 2, 3, 4, 5])
    ax.set_yticks([1, 2, 3, 4, 5])
    ax.grid(True, linestyle=":", alpha=0.45, color="#CBD5E1")
    plt.tight_layout()
    fig.savefig(POWER_CHART_PNG, dpi=220)
    plt.close(fig)


def build_fmea_chart():
    mod_stats, mod_order = {}, []
    for r in FMEA_ROWS:
        mod = r[1]
        if mod not in mod_stats:
            mod_stats[mod] = {"init": [], "rev": []}
            mod_order.append(mod)
        mod_stats[mod]["init"].append(r[6] * r[7] * r[8])
        mod_stats[mod]["rev"].append(r[10] * r[11] * r[12])

    labels = [m.replace(" & ", "\n& ") for m in mod_order][::-1]
    init_avg = [sum(mod_stats[m]["init"]) / len(mod_stats[m]["init"]) for m in mod_order][::-1]
    rev_avg = [sum(mod_stats[m]["rev"]) / len(mod_stats[m]["rev"]) for m in mod_order][::-1]

    y = np.arange(len(labels))
    h = 0.36

    fig, ax = plt.subplots(figsize=(10.5, 5.0), dpi=220)
    fig.patch.set_facecolor("#F8FAFC")
    ax.set_facecolor("#FFFFFF")

    ax.barh(y + h / 2, init_avg, height=h, label="Initial Avg RPN (Before TQM Controls)", color="#E11D48", alpha=0.88)
    ax.barh(y - h / 2, rev_avg, height=h, label="Post-Mitigation Avg RPN (After Mistake-Proofing)", color="#00A389", alpha=0.95)

    for i, (iv, rv) in enumerate(zip(init_avg, rev_avg)):
        pct = ((iv - rv) / iv * 100.0) if iv > 0 else 0.0
        ax.text(iv + 3.0, i + h / 2, f"{iv:.1f}", va="center", fontsize=8.5, fontweight="bold", color="#991B1B")
        ax.text(rv + 3.0, i - h / 2, f"{rv:.1f}  (-{pct:.0f}%)", va="center", fontsize=8.5, fontweight="bold", color="#0F766E")

    ax.axvline(100, color="#D97706", linestyle="--", linewidth=1.3, label="High-Risk Threshold (RPN = 100)")
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=8.6, fontweight="bold", color="#0A2540")
    ax.set_xlim(0, max(init_avg) * 1.24)
    ax.set_xlabel("Average Risk Priority Number (RPN = Severity × Occurrence × Detection)", fontsize=9.8, fontweight="bold", color="#0A2540")
    ax.legend(loc="lower center", bbox_to_anchor=(0.48, 1.01), ncol=3, frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=8.0)
    ax.grid(axis="x", linestyle=":", alpha=0.5, color="#CBD5E1")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    fig.savefig(FMEA_CHART_PNG, dpi=220)
    plt.close(fig)


def build_hoq_diagram():
    n_voc = len(VOC_WHATS)
    n_how = len(TECH_HOWS)
    weights = [v[1] for v in VOC_WHATS]
    tech_imp = [sum(weights[i] * HOQ_REL[i][j] for i in range(n_voc)) for j in range(n_how)]
    tot_imp = sum(tech_imp)
    tech_pct = [(ti / tot_imp) * 100.0 for ti in tech_imp]

    fig, ax = plt.subplots(figsize=(16.5, 9.4), dpi=220)
    fig.patch.set_facecolor("#F8FAFC")
    ax.set_facecolor("#FFFFFF")
    ax.axis("off")

    x0_grid, cell_w = 7.4, 0.86
    bench_x, bench_w = x0_grid + n_how * cell_w + 0.24, 0.84
    roof_base_y, roof_h = 10.6, 3.0
    apex_x, apex_y = x0_grid + (n_how / 2.0) * cell_w, roof_base_y + roof_h

    ax.plot([x0_grid, apex_x, x0_grid + n_how * cell_w], [roof_base_y, apex_y, roof_base_y], color="#0A2540", lw=1.6)
    for k in range(1, n_how):
        px = x0_grid + k * cell_w
        ax.plot([px, x0_grid + (n_how / 2.0 + k / 2.0) * cell_w], [roof_base_y, roof_base_y + (n_how - k) / float(n_how) * roof_h], color="#CBD5E1", lw=0.7)
        ax.plot([px, x0_grid + (k / 2.0) * cell_w], [roof_base_y, roof_base_y + k / float(n_how) * roof_h], color="#CBD5E1", lw=0.7)

    for (i, j), corr in HOQ_ROOF.items():
        cx = x0_grid + ((i + j + 1) / 2.0) * cell_w
        cy = roof_base_y + ((j - i) / float(n_how)) * roof_h
        col = "#166534" if "++" in corr else ("#1D4ED8" if corr == "+" else "#DC2626")
        ax.text(cx, cy, corr, ha="center", va="center", fontsize=7.0, fontweight="bold", color=col)

    ax.text(0.45, 12.65, f"HOUSE OF QUALITY (QFD — {n_voc} VOCs × {n_how} HOWs)", fontsize=12.5, fontweight="bold", color="#0A2540")
    ax.text(0.45, 11.90, "● = 9 (Strong)   ○ = 3 (Moderate)   △ = 1 (Weak)", fontsize=8.4, color="#334155")
    ax.text(0.45, 11.20, "Roof: ++ Strong Synergy   + Synergy   - Trade-off", fontsize=8.4, color="#0F766E")

    hdr_bot, hdr_h = 8.6, 2.0
    ax.add_patch(patches.Rectangle((0.2, hdr_bot), 6.2, hdr_h, facecolor="#0A2540", edgecolor="#0A2540"))
    ax.text(3.3, hdr_bot + hdr_h / 2, f"Voice of Customer ({n_voc} Industry-Standard\nWHATs — Customer, Store & Regulatory Needs)", ha="center", va="center", color="white", fontsize=9.2, fontweight="bold")
    ax.add_patch(patches.Rectangle((6.4, hdr_bot), 1.0, hdr_h, facecolor="#123456", edgecolor="white"))
    ax.text(6.9, hdr_bot + hdr_h / 2, "Wt\n(1-5)", ha="center", va="center", color="white", fontsize=8.5, fontweight="bold")

    short_hows = [
        "Clinical\nAllergy &\nInteract",
        "First-Exp\n& 180-Day\nGate",
        "Expired\nReturnable\nPolicy",
        "2–8°C Cold\n& 4-Digit\nDelivery",
        "Draft Bill\n& 1-Page\nReceipt",
        "Partial\nReturn &\nDiscounts",
        "Salt Sub &\nPromise\nOrder Hub",
        "WhatsApp\nAlerts &\nRefill",
        "Vendor\nImport &\nVelocity",
        "Exact QR\n& Bank\nMatch",
        "Restock\nBudget Cap\n& Pay-Sale",
        "Payroll,\nBonuses &\nCash P/L",
        "Sched X/H1\n& Tax\nAudit",
        "6-Role &\nBranch\nPolicy",
        "35 Quality\n& Offline\nChecks",
    ]
    for j in range(n_how):
        hx = x0_grid + j * cell_w
        ax.add_patch(patches.Rectangle((hx, hdr_bot), cell_w, hdr_h, facecolor="#00A389", edgecolor="white", lw=0.8))
        ax.text(hx + cell_w / 2, hdr_bot + hdr_h - 0.25, TECH_HOWS[j][1].split()[0], ha="center", va="center", color="#FEF08A", fontsize=8.2, fontweight="bold")
        ax.text(hx + cell_w / 2, hdr_bot + 0.86, short_hows[j], ha="center", va="center", color="white", fontsize=5.8, fontweight="bold")

    for b_idx, (b_lbl, b_col) in enumerate([
        ("TQM\n(Us)", "#0F766E"),
        ("Marg\nERP", "#2563EB"),
        ("eVitalRx\nPharm", "#7C3AED"),
        ("Retail\nGraph", "#D97706"),
        ("Paper\nReg.", "#64748B"),
    ]):
        bx = bench_x + b_idx * bench_w
        ax.add_patch(patches.Rectangle((bx, hdr_bot), bench_w, hdr_h, facecolor=b_col, edgecolor="white", lw=0.8))
        ax.text(bx + bench_w / 2, hdr_bot + hdr_h / 2, b_lbl, ha="center", va="center", color="white", fontsize=6.8, fontweight="bold")

    row_h = 0.39
    top_row_y = hdr_bot - row_h
    sym_map = {9: ("●", "#0F766E", "#DCFCE7"), 3: ("○", "#1D4ED8", "#EFF6FF"), 1: ("△", "#B45309", "#FEF3C7")}
    for i, (voc_text, w, tqm_sc, marg_sc, ev_sc, rg_sc, pap_sc) in enumerate(VOC_WHATS):
        ry = top_row_y - i * row_h
        bg = "#FFFFFF" if i % 2 == 0 else "#F8FAFC"
        ax.add_patch(patches.Rectangle((0.2, ry), 6.2, row_h, facecolor=bg, edgecolor="#CBD5E1", lw=0.6))
        ax.text(0.32, ry + row_h / 2, f"{i+1}. {voc_text}", ha="left", va="center", fontsize=6.7, color="#0F172A", fontweight="bold")
        ax.add_patch(patches.Rectangle((6.4, ry), 1.0, row_h, facecolor=bg, edgecolor="#CBD5E1", lw=0.6))
        ax.text(6.9, ry + row_h / 2, str(w), ha="center", va="center", fontsize=7.8, fontweight="bold", color="#0A2540")
        for j in range(n_how):
            cx = x0_grid + j * cell_w
            sym, s_col, c_bg = sym_map.get(HOQ_REL[i][j], ("", "#94A3B8", bg))
            ax.add_patch(patches.Rectangle((cx, ry), cell_w, row_h, facecolor=c_bg, edgecolor="#CBD5E1", lw=0.6))
            if sym:
                ax.text(cx + cell_w / 2, ry + row_h / 2, sym, ha="center", va="center", fontsize=9.0, fontweight="bold", color=s_col)
        for b_idx, (b_val, b_bg, b_fg) in enumerate([
            (tqm_sc, "#DCFCE7", "#166534"),
            (marg_sc, "#EFF6FF", "#1E40AF"),
            (ev_sc, "#F3E8FF", "#6D28D9"),
            (rg_sc, "#FEF3C7", "#B45309"),
            (pap_sc, "#F1F5F9", "#475569"),
        ]):
            bx = bench_x + b_idx * bench_w
            ax.add_patch(patches.Rectangle((bx, ry), bench_w, row_h, facecolor=b_bg, edgecolor="#CBD5E1", lw=0.6))
            ax.text(bx + bench_w / 2, ry + row_h / 2, str(b_val), ha="center", va="center", fontsize=7.7, fontweight="bold", color=b_fg)

    bot_y = top_row_y - (n_voc - 1) * row_h - 0.56
    ax.add_patch(patches.Rectangle((0.2, bot_y), 7.2, 0.56, facecolor="#0A2540", edgecolor="#0A2540"))
    ax.text(3.8, bot_y + 0.28, "Process Importance Score (Weighted Sum)", ha="center", va="center", color="white", fontsize=8.4, fontweight="bold")
    ax.add_patch(patches.Rectangle((0.2, bot_y - 0.50), 7.2, 0.50, facecolor="#123456", edgecolor="#0A2540"))
    ax.text(3.8, bot_y - 0.25, "Relative Process Priority Weight (%)", ha="center", va="center", color="#DCF5F0", fontsize=8.4, fontweight="bold")

    for j in range(n_how):
        cx = x0_grid + j * cell_w
        ax.add_patch(patches.Rectangle((cx, bot_y), cell_w, 0.56, facecolor="#E2E8F0", edgecolor="#94A3B8", lw=0.7))
        ax.text(cx + cell_w / 2, bot_y + 0.28, str(tech_imp[j]), ha="center", va="center", fontsize=8.0, fontweight="bold", color="#0A2540")
        ax.add_patch(patches.Rectangle((cx, bot_y - 0.50), cell_w, 0.50, facecolor="#DCF5F0", edgecolor="#94A3B8", lw=0.7))
        ax.text(cx + cell_w / 2, bot_y - 0.25, f"{tech_pct[j]:.1f}%", ha="center", va="center", fontsize=7.2, fontweight="bold", color="#0F766E")

    for b_idx, (avg_v, bg_c) in enumerate([
        (sum(v[2] for v in VOC_WHATS) / float(n_voc), "#00A389"),
        (sum(v[3] for v in VOC_WHATS) / float(n_voc), "#2563EB"),
        (sum(v[4] for v in VOC_WHATS) / float(n_voc), "#7C3AED"),
        (sum(v[5] for v in VOC_WHATS) / float(n_voc), "#D97706"),
        (sum(v[6] for v in VOC_WHATS) / float(n_voc), "#64748B"),
    ]):
        bx = bench_x + b_idx * bench_w
        ax.add_patch(patches.Rectangle((bx, bot_y), bench_w, 0.56, facecolor=bg_c, edgecolor="white"))
        ax.text(bx + bench_w / 2, bot_y + 0.28, f"{avg_v:.1f}/5", ha="center", va="center", fontsize=7.4, fontweight="bold", color="white")

    ax.set_xlim(0.0, bench_x + 5 * bench_w + 0.2)
    ax.set_ylim(bot_y - 0.65, apex_y + 0.25)
    plt.tight_layout()
    fig.savefig(HOQ_CHART_PNG, dpi=220)
    plt.close(fig)


def build_erd_diagram():
    """Connected Pharmacy Operational Register Map across 5 Domains & 26 Registers (pure process language)."""
    fig, ax = plt.subplots(figsize=(11.8, 5.4), dpi=220)
    fig.patch.set_facecolor("#F8FAFC")
    ax.set_facecolor("#FFFFFF")
    ax.axis("off")

    domains = [
        ("1. CLINICAL & PATIENT CARE (5 Registers)", 0.2, 3.35, 3.45, 2.25, "#00A389", [
            "Patient Health & Allergy Profiles",
            "Electronic Prescriptions (Linked to Patient)",
            "Schedule X Narcotic Dual-Signoff Register",
            "Medication Counseling & Therapy Reviews",
            "Adverse Drug Reaction Safety Logs",
        ]),
        ("2. COUNTER BILLING & RETURNS (3 Registers)", 4.3, 3.35, 3.45, 2.25, "#0284C7", [
            "Official Tax Invoices (Cash / UPI QR / Card)",
            "Customer Sales Returns & Credit Notes",
            "Store Discount Campaigns & Author Log",
        ]),
        ("3. INVENTORY, FEFO & DELIVERY (7 Registers)", 8.4, 3.35, 3.5, 2.25, "#D97706", [
            "Approved Wholesalers & Vendor Directory",
            "Purchase Orders & Goods Receipt Notes (GRN)",
            "Medicines & Batch Stock (Expiry & Rack Lot)",
            "Pay-on-Sale Consignments & Vendor Payouts",
            "2–8°C Cold-Chain Temp & Chronic Refill Logs",
            "Delivery Orders (Cold-Bag & 4-Digit Password)",
        ]),
        ("4. STORE TREASURY, PAYROLL & AUDIT (8 Registers)", 0.2, 0.35, 5.7, 2.25, "#0A2540", [
            "Authorized Staff Accounts (6 Roles, Active Shift Status & Credentials)",
            "Employee Payroll (Joining Date, Base Salary, Extra Bonus, Paid/Unpaid)",
            "Store Receiving Bank Account & Payment Quick Response Details",
            "Approved Inventory Restock Budget & Spend History Logs",
            "Daily Z-Report Cash Closures & Append-Only Activity Audit Log",
        ]),
        ("5. MULTI-BRANCH GOVERNANCE & POLICIES (3 Registers)", 6.25, 0.35, 5.65, 2.25, "#7C3AED", [
            "Client Pharmacy Branch Directory (License, Plan & Active Status)",
            "Standardized Quality Policy & Module Enablement Controls",
            "Consistent Workflow Enforcement Across Counter, Office & Mobile",
        ]),
    ]

    for title, x, y, w, h, hdr_col, lines in domains:
        ax.add_patch(patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.1",
                                            facecolor="#FFFFFF", edgecolor=hdr_col, linewidth=1.6, zorder=2))
        ax.add_patch(patches.FancyBboxPatch((x, y + h - 0.42), w, 0.42, boxstyle="round,pad=0.04,rounding_size=0.08",
                                            facecolor=hdr_col, edgecolor=hdr_col, zorder=3))
        ax.text(x + 0.14, y + h - 0.21, title, va="center", ha="left", fontsize=8.3, fontweight="bold", color="white", zorder=4)
        step_y = (h - 0.56) / max(len(lines), 1)
        for li, line in enumerate(lines):
            ly = y + h - 0.62 - li * step_y
            ax.text(x + 0.14, ly, f"• {line}", va="center", ha="left", fontsize=7.5, color="#1E293B", zorder=4)

    ax.annotate("", xy=(4.24, 4.45), xytext=(3.70, 4.45), arrowprops=dict(arrowstyle="-|>", lw=1.6, color="#0F766E", mutation_scale=12, zorder=5))
    ax.text(3.97, 4.62, "Verified\nScript", ha="center", va="bottom", fontsize=6.8, fontweight="bold", color="#0F766E")

    ax.annotate("", xy=(7.81, 4.45), xytext=(8.34, 4.45), arrowprops=dict(arrowstyle="<|-|>", lw=1.6, color="#D97706", mutation_scale=12, zorder=5))
    ax.text(8.08, 4.62, "Batch &\nDelivery", ha="center", va="bottom", fontsize=6.8, fontweight="bold", color="#B45309")

    ax.annotate("", xy=(5.1, 2.66), xytext=(5.1, 3.29), arrowprops=dict(arrowstyle="-|>", lw=1.6, color="#0A2540", mutation_scale=12, zorder=5))
    ax.text(5.22, 2.98, "Bank QR, Z-Report\n& Audit Trail", ha="left", va="center", fontsize=7.0, fontweight="bold", color="#0A2540")

    ax.annotate("", xy=(9.6, 2.66), xytext=(9.6, 3.29), arrowprops=dict(arrowstyle="-|>", lw=1.6, color="#D97706", mutation_scale=12, zorder=5))
    ax.text(9.72, 2.98, "Restock Budget\nLimit Check", ha="left", va="center", fontsize=7.0, fontweight="bold", color="#B45309")

    ax.set_xlim(0.0, 12.1)
    ax.set_ylim(0.1, 5.8)
    plt.tight_layout()
    fig.savefig(ERD_CHART_PNG, dpi=220)
    plt.close(fig)


# ==============================================================================
# POWERPOINT PRESENTATION STYLING & COMPLETE PROCESS-ORIENTED UPDATES
# ==============================================================================

NAVY_DARK = RGBColor(10, 37, 64)
TEAL_ACCENT = RGBColor(0, 163, 137)
TEAL_LIGHT = RGBColor(220, 245, 240)
BG_LIGHT = RGBColor(248, 250, 252)
CARD_BG = RGBColor(255, 255, 255)
BORDER_COLOR = RGBColor(226, 232, 240)
TEXT_MAIN = RGBColor(30, 41, 59)
TEXT_WHITE = RGBColor(255, 255, 255)
CORAL_DANGER = RGBColor(225, 29, 72)
AMBER_WARN = RGBColor(217, 119, 6)
BLUE_INFO = RGBColor(2, 132, 199)
PURPLE_ACCENT = RGBColor(124, 58, 237)
GREEN_OK = RGBColor(22, 101, 52)


def rewrite_textbox(shape, paragraphs_spec):
    tf = shape.text_frame
    tf.clear()
    tf.word_wrap = True
    for i, (txt, size_pt, is_bold, color_rgb) in enumerate(paragraphs_spec):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = txt
        p.space_after = Pt(2)
        for run in p.runs:
            run.font.name = "Segoe UI"
            run.font.size = Pt(size_pt)
            run.font.bold = is_bold
            run.font.color.rgb = color_rgb


def set_table_row_text(tbl, row_idx, values, size_pt=9.5):
    for ci, val in enumerate(values):
        cell = tbl.rows[row_idx].cells[ci]
        tf = cell.text_frame
        tf.clear()
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = str(val)
        for r in p.runs:
            r.font.name = "Segoe UI"
            r.font.size = Pt(size_pt)
            r.font.bold = (row_idx == 0 or ci == 0)
            r.font.color.rgb = TEXT_WHITE if row_idx == 0 else (NAVY_DARK if ci == 0 else TEXT_MAIN)


def apply_review1_2_fixes(prs: Presentation):
    # Slide 2: Full forms (Cold-Chain Temperature Sensors, Narcotic Drugs and Psychotropic Substances Act)
    s2 = prs.slides[1]
    rewrite_textbox(s2.shapes[7], [
        ("Supply Chain Baseline:", 12, True, NAVY_DARK),
        ("• Vaccines, insulin, and biologics lose potency outside mandatory 2.0°C–8.0°C limits.", 11, False, TEXT_MAIN),
        ("• Standard retail First-In, First-Out (FIFO) shelf picking allows older stock to expire unsold.", 11, False, TEXT_MAIN),
        ("• Substantial working capital lost annually in expired inventory write-offs.", 11, False, TEXT_MAIN),
        ("• Control: Automatic First-Expiry, First-Out (FEFO) picking & continuous temperature monitoring.", 11, True, TEAL_ACCENT),
    ])
    rewrite_textbox(s2.shapes[11], [
        ("Operational Baseline:", 12, True, NAVY_DARK),
        ("• Inadequate tracking of Schedule X / Narcotic Drugs and Psychotropic Substances (NDPS) risks license suspension.", 10.5, False, TEXT_MAIN),
        ("• Cash till variances, unmonitored payouts, and unverified payment slips create shrinkage.", 10.5, False, TEXT_MAIN),
        ("• Manual paper registers slow down drug inspector audits.", 10.5, False, TEXT_MAIN),
        ("• Control: Dual-Signoff Narcotic Register & Daily Z-Report Cash Reconciliation.", 10.5, True, TEAL_ACCENT),
    ])

    # Slide 3: Measurable Quality Targets & Full Forms
    s3 = prs.slides[2]
    rewrite_textbox(s3.shapes[0], [("Measurable Quality Targets Aligned with Total Quality Management (TQM)", 22, True, NAVY_DARK)])
    for sh_idx, head, body in [
        (3, "Target 1: Minimize Medication Dispensing Defects (<0.05% Target Error Rate)",
            "Mistake-Proofing (Poka-Yoke): Automated Clinical Decision Support System (CDSS) blocks Penicillin allergy risks and harmful Drug-Drug Interactions (DDI) prior to billing."),
        (6, "Target 2: ≥99.5% Cold-Chain Storage Compliance (2.0°C–8.0°C)",
            "Biological Integrity: Continuously monitor refrigerated insulin and vaccines via automated temperature sensors with immediate visual and audible excursion alerts."),
        (9, "Target 3: <0.5% Expiry Dead-Stock Shrinkage (First-Expiry, First-Out)",
            "Waste Elimination: Prioritize earliest-expiring valid batches automatically and lock expired Stock Keeping Units (SKUs) at the billing counter."),
        (12, "Target 4: Minimize Cash Till Discrepancy (≤₹0.00 Target Variance)",
            "Fact-Based Management: Balance opening float, cash/digital receipts, refunds, and payroll payouts mathematically through Daily Z-Report reconciliation."),
        (15, "Target 5: Continuous Regulatory Inspection Readiness",
            "Complete Traceability: Maintain a non-editable activity audit trail, Dual-Signoff Schedule X Narcotic Register, and one-click spreadsheet export for Drug Inspectors."),
    ]:
        rewrite_textbox(s3.shapes[sh_idx], [(head, 12, True, NAVY_DARK), (body, 10.2, False, TEXT_MAIN)])

    # Slide 4: Stakeholder Mapping Full Forms
    s4_tbl = prs.slides[3].shapes[1].table
    s4_rows = [
        ["Stakeholder Persona", "Real-World Layman Requirement", "Process Requirement Specification", "TQM Quality Control Gate"],
        ["Patient / Customer", "\"I want safe medicine that matches my allergy profile, isn't expired, and reaches home safely.\"", "Allergy Screening, First-Expiry First-Out (FEFO) Lock, Verified Doorstep Handover", "Allergy Hard-Stop Shield & 4-Digit Delivery One-Time Password (OTP)"],
        ["Clinical Pharmacist", "\"I need instant drug interaction warnings, doctor verification, and compliant narcotic logs.\"", "Drug-Drug Interaction (DDI) Matrix, Schedule X Dual-Signoff, Digital Queue Review", "Dual-Signoff Mistake-Proofing (Poka-Yoke) Verification Gate"],
        ["Counter Cashier", "\"I need fast scanning, split payments, automatic change math, and easy draft corrections.\"", "Fast Batch Billing, Exact Unified Payments Interface QR, Draft Edit & Cancel", "Pre-Save Stock Availability Check & Draft Review Before Deducting Stock"],
        ["Inventory Manager", "\"I need reorder alerts, Pay-on-Sale receipts, budget guardrails, and fridge tracking.\"", "Reorder Point Engine, Goods Receipt Note (GRN), 2–8°C Fridge Monitoring", "180-Day Shelf-Life Rejection, Restock Budget Cap & Consignment Ledger"],
        ["Delivery Fleet Agent", "\"I need clear routes, insulated cold bags, and delivery confirmation so parcels aren't disputed.\"", "Dispatch Route Board, Cold-Bag Checklist, 4-Digit Password Handover", "Electronic Proof of Delivery (e-POD) Stamp & Insulation Verification"],
        ["Pharma Wholesaler", "\"When the pharmacy sells my consignment stock, I want accurate, dispute-free settlement.\"", "Supplier Consignment Register, Pay-on-Sale Settlement Voucher, Return Notes", "Sales-Linked Liability Deduction & Settlement Reference Trail"],
        ["Store Administrator", "\"I want full control of daily sales, payroll, restock budgets, cash till balance & logs.\"", "Daily Z-Report Balancing, Payroll & Bonuses, Bank QR Setup, Audit Trail", "Role-Based Access Control (RBAC) & Immutable Activity Ledger"],
    ]
    for ri, rvals in enumerate(s4_rows):
        set_table_row_text(s4_tbl, ri, rvals, size_pt=9.2)

    # Slide 5: Scope & 6 User Roles (Process Focused)
    s5 = prs.slides[4]
    inv_hdr = s5.shapes[12]
    inv_hdr.left = Inches(7.86)
    inv_hdr.width = Inches(2.58)
    for p in inv_hdr.text_frame.paragraphs:
        for run in p.runs:
            run.font.size = Pt(13)
    rewrite_textbox(s5.shapes[4], [
        ("Console: Store Admin (+ Central Branch Head)", 10, True, NAVY_DARK),
        ("• Manage staff roles, salaries & bonuses", 9.8, False, TEXT_MAIN),
        ("• Configure receiving Bank & payment QR", 9.8, False, TEXT_MAIN),
        ("• Set Inventory Restock Budget limits", 9.8, False, TEXT_MAIN),
        ("• Review Daily Z-Report, Cash Profit/Loss & logs", 9.8, False, TEXT_MAIN),
    ])
    rewrite_textbox(s5.shapes[7], [
        ("Console: Clinical Verification Desk", 10, True, NAVY_DARK),
        ("• Review incoming Electronic Prescriptions", 9.8, False, TEXT_MAIN),
        ("• Cross-check patient allergy health history", 9.8, False, TEXT_MAIN),
        ("• Screen harmful Drug-Drug Interactions (DDI)", 9.8, False, TEXT_MAIN),
        ("• Sign off Schedule X Narcotics & counseling", 9.8, False, TEXT_MAIN),
    ])
    rewrite_textbox(s5.shapes[10], [
        ("Console: Express Billing Counter", 10, True, NAVY_DARK),
        ("• One-click approved prescription import", 9.8, False, TEXT_MAIN),
        ("• Automatic First-Expiry, First-Out (FEFO) pick", 9.8, False, TEXT_MAIN),
        ("• Exact payment Quick Response code pop-up", 9.8, False, TEXT_MAIN),
        ("• Edit/Cancel Draft & 1-Page Tax Invoice print", 9.8, False, TEXT_MAIN),
    ])
    rewrite_textbox(s5.shapes[13], [
        ("Console: Warehouse Supply Hub", 10, True, NAVY_DARK),
        ("• Multi-batch First-Expiry, First-Out ledger", 9.8, False, TEXT_MAIN),
        ("• Record Goods Receipt Notes (GRN) checks", 9.8, False, TEXT_MAIN),
        ("• Monitor 2.0°C–8.0°C refrigerator sensors", 9.8, False, TEXT_MAIN),
        ("• Create Purchase Orders inside Admin Budget", 9.8, False, TEXT_MAIN),
    ])

    # Slide 6: Layered Process Governance & Decision Hierarchy (Replaces Folder Code Slide)
    s6 = prs.slides[5]
    rewrite_textbox(s6.shapes[0], [("Layered Process Governance & Quality Verification Blueprint", 22, True, NAVY_DARK)])
    rewrite_textbox(s6.shapes[2], [
        ("📋 6-TIER QUALITY GOVERNANCE ARCHITECTURE", 11.5, True, TEAL_ACCENT),
        ("1. Frontline Workstation Layer (6 Isolated Roles)", 10.5, True, NAVY_DARK),
        ("   Guided screens for Store Admin, Central Head, Pharmacist, Cashier, Inventory & Delivery.", 9.8, False, TEXT_MAIN),
        ("2. Operational Rule & Authority Verification Layer", 10.5, True, NAVY_DARK),
        ("   Enforces Role-Based Access Control (90 authorized operational actions).", 9.8, False, TEXT_MAIN),
        ("3. Mistake-Proofing (Poka-Yoke) Validation Layer", 10.5, True, NAVY_DARK),
        ("   Blocks allergy matches, <180d expiry lots, negative stock & budget overruns.", 9.8, False, TEXT_MAIN),
        ("4. Connected Operational Registers (26 Registers)", 10.5, True, NAVY_DARK),
        ("   Stores Patient, Prescription, Batch, Invoice, Payroll, Budget & Branch records cleanly.", 9.8, False, TEXT_MAIN),
        ("5. Permanent Audit & Archive Backup Layer", 10.5, True, NAVY_DARK),
        ("   Records every user action with timestamp + scheduled archive snapshots (31 Checks Pass).", 9.8, False, TEXT_MAIN),
    ])
    rewrite_textbox(s6.shapes[4], [
        ("⭐ CORE GOVERNANCE PRINCIPLE", 12, True, TEAL_ACCENT),
        ("\"No counter workstation can alter permanent financial or stock records directly.\"", 11.5, True, NAVY_DARK),
        ("Counter Screen  →  Role Check  →  Quality Validation  →  Permanent Ledger", 10.5, True, BLUE_INFO),
        ("• Every billing, return, payroll, and stock entry passes mandatory validation.", 10, False, TEXT_MAIN),
        ("• Mistake-Proofing gates stop invalid transactions before records change.", 10, False, TEXT_MAIN),
        ("• Consistent quality rules apply identically across desktop, office & mobile stations.", 10, False, TEXT_MAIN),
        ("• All 31 end-to-end operational process checks verified prior to review.", 10, False, TEXT_MAIN),
    ])

    # Slide 7: Process & Service Requirements Specification (Full Forms, Zero Code Jargon)
    s7 = prs.slides[6]
    rewrite_textbox(s7.shapes[0], [("Process & Service Requirements Specification (IEEE Standard 830)", 21, True, NAVY_DARK)])
    s7.shapes[2].top = Inches(1.90)
    s7.shapes[2].height = Inches(4.88)
    rewrite_textbox(s7.shapes[2], [
        ("📋 CORE PROCESS REQUIREMENTS (PR-01 TO PR-10)", 11, True, TEAL_ACCENT),
        ("• PR-01 (Role Access & Presence): Protected 6-role login & active terminal monitoring.", 9.6, False, TEXT_MAIN),
        ("• PR-02 (Clinical Decision Support): Allergy cross-check & Drug-Drug Interaction alerts.", 9.6, False, TEXT_MAIN),
        ("• PR-03 (Schedule X Controlled Drugs): Doctor Registration No. + Pharmacist 4-Digit Code.", 9.6, False, TEXT_MAIN),
        ("• PR-04 (FEFO Batch Selection): Earliest-expiry auto-sort & expired lot lockout.", 9.6, False, TEXT_MAIN),
        ("• PR-05 (Express Counter Billing): Draft Edit/Cancel, exact payment QR & 1-page tax bill.", 9.6, False, TEXT_MAIN),
        ("• PR-06 (Receiving & Budget Cap): Pay-on-Sale receipt & Store Admin restock spending cap.", 9.6, False, TEXT_MAIN),
        ("• PR-07 (Cold-Chain Temperature Control): Monitor 2–8°C chambers with excursion alarms.", 9.6, False, TEXT_MAIN),
        ("• PR-08 (Delivery Fleet Handover): Cold-bag checklist & 4-digit customer password proof.", 9.6, False, TEXT_MAIN),
        ("• PR-09 (Payroll, P&L & Z-Report): Salary/bonus tracking, Money Flow & daily cash check.", 9.6, False, TEXT_MAIN),
        ("• PR-10 (Multi-Branch & Audit): Branch licensing control & append-only activity log.", 9.6, False, TEXT_MAIN),
    ])
    rewrite_textbox(s7.shapes[4], [
        ("⚡ SERVICE QUALITY STANDARDS & COMPLIANCE", 11, True, BLUE_INFO),
        ("• Responsiveness Standard: Instant counter lookup (<50 milliseconds) so peak-hour patient queues move smoothly.", 10, False, TEXT_MAIN),
        ("• Record Reliability: Complete all-or-nothing invoice & stock updates with scheduled backup copies for disaster recovery.", 10, False, TEXT_MAIN),
        ("• Role Accountability: Strict permission boundaries preventing unauthorized treasury, discount, or narcotic overrides.", 10, False, TEXT_MAIN),
        ("• Statutory Alignment: Indian Drugs & Cosmetics Act 1940 (Schedule H1/X) and Goods & Services Tax (GST) invoice format.", 10, False, TEXT_MAIN),
        ("• Formal Documentation: Full Project Report (Amrapali Format), Stakeholder Excel, FMEA Excel & House of Quality Excel.", 10, False, NAVY_DARK),
    ])

    # Slide 8: Modules Overview (Pure Process & Full Forms)
    s8 = prs.slides[7]
    for sh_idx, head, body in [
        (3, "🩺 Clinical Verification & Decision Support", "Electronic Prescription intake queue, patient allergy cross-matching, Drug-Drug Interaction alerts, and Schedule X Dual-Signoff Register."),
        (6, "💳 Express Billing Counter (Point of Sale)", "One-click verified prescription import, First-Expiry First-Out selection, Draft Edit/Cancel, exact payment Quick Response code & 1-page bill."),
        (9, "📦 Supply Chain & Inventory Management Hub", "Multi-batch expiry ledger, low-stock alerts (≤20 units), Goods Receipt Note (GRN) inwarding, Restock Budget bar & supplier directory."),
        (12, "❄️ Cold-Chain Temperature Monitoring (2–8°C)", "Live refrigerator temperature gauges for Chambers A & B, continuous monitoring stream, and instant temperature spike alarms."),
        (15, "🛵 Delivery Fleet & Verified Handover", "Active Kanban delivery board, insulated cold-bag verification checklist, route tracking & 4-digit One-Time Password handover."),
        (18, "👑 Store Administration & Financial HQ", "Staff account management, Payroll & Bonuses, Receiving Bank Setup, Restock Allowance, Daily Z-Report till close & Money Flow Profit & Loss."),
    ]:
        rewrite_textbox(s8.shapes[sh_idx], [(head, 12, True, NAVY_DARK), (body, 10, False, TEXT_MAIN)])

    # Slide 9: 6 Prioritized Core Modules
    s9 = prs.slides[8]
    rewrite_textbox(s9.shapes[2], [("Process Architecture: The 6 Prioritized Operational Modules", 21, True, NAVY_DARK)])
    rewrite_textbox(s9.shapes[10], [
        ("• Approved supplier registry & credit terms.", 9.8, False, TEXT_MAIN),
        ("• Automated Purchase Orders (PO) via Reorder Point.", 9.8, False, TEXT_MAIN),
        ("• Inward Goods Receipt Note (GRN) verification.", 9.8, False, TEXT_MAIN),
        ("• Pay-on-Sale consignment stock inwarding.", 9.8, False, TEXT_MAIN),
        ("• Store Admin Restock Allowance budget check.", 9.8, False, TEXT_MAIN),
        ("• Short-expiry (<180d) & damage quarantine log.", 9.8, False, TEXT_MAIN),
    ])
    rewrite_textbox(s9.shapes[14], [
        ("• Multi-batch lot & shelf location tracking.", 9.8, False, TEXT_MAIN),
        ("• Automated First-Expiry, First-Out (FEFO) pick.", 9.8, False, TEXT_MAIN),
        ("• Visual expiry warning badges (<30d, <90d).", 9.8, False, TEXT_MAIN),
        ("• Perpetual double-entry stock balance ledger.", 9.8, False, TEXT_MAIN),
        ("• Storage bin, chamber & rack allocation.", 9.8, False, TEXT_MAIN),
        ("• Continuous 2.0°C–8.0°C cold-chain temperature log.", 9.8, False, TEXT_MAIN),
    ])
    rewrite_textbox(s9.shapes[18], [
        ("• Digital prescription intake & patient profile link.", 9.8, False, TEXT_MAIN),
        ("• Clinical Decision Support allergy cross-check.", 9.8, False, TEXT_MAIN),
        ("• Toxic Drug-Drug Interaction (DDI) warning gate.", 9.8, False, TEXT_MAIN),
        ("• Mistake-Proofing (Poka-Yoke) checkout lockout.", 9.8, False, TEXT_MAIN),
        ("• Schedule X Dual-Signoff Narcotic Register.", 9.8, False, TEXT_MAIN),
        ("• Doctor Medical Council Registration verification.", 9.8, False, TEXT_MAIN),
    ])
    rewrite_textbox(s9.shapes[22], [
        ("• Fast medicine search by brand or generic salt.", 9.8, False, TEXT_MAIN),
        ("• One-click approved prescription import to cart.", 9.8, False, TEXT_MAIN),
        ("• Split payment (Cash, Exact UPI QR, Card).", 9.8, False, TEXT_MAIN),
        ("• Draft Bill Edit & Cancel before finalization.", 9.8, False, TEXT_MAIN),
        ("• Clean single-page Goods & Services Tax invoice.", 9.8, False, TEXT_MAIN),
        ("• Invoice-linked customer returns & refunds.", 9.8, False, TEXT_MAIN),
    ])

    # Slide 10: Core Features Aligned with Quality Goals (Targets + Full Forms)
    s10_tbl = prs.slides[9].shapes[1].table
    s10_tbl.rows[3].cells[0].text_frame.paragraphs[0].text = "24/7 Automated Cold-Chain Temp Monitoring (2–8°C)"
    for r in s10_tbl.rows[3].cells[0].text_frame.paragraphs[0].runs:
        r.font.name, r.font.size, r.font.color.rgb = "Segoe UI", Pt(11.2), NAVY_DARK
    for ri, goal_txt in {
        1: "Target: Minimize Dispensing Defects (<0.05%) / Mistake-Proofing (Poka-Yoke)",
        2: "Target: Minimize Expiry Dead-Stock (<0.5%) / Process Waste Reduction",
        3: "Target: Prevent Thermal Degradation (≥99.5% inside 2.0°C–8.0°C Cold-Chain)",
        4: "Target: Minimize Till Variance (≤₹0.00 Target) / Fact-Based Reconciliation",
        5: "Target: Prevent Narcotic Diversion / Drugs & Cosmetics Act 1940 Compliance",
        6: "Complete Traceability, Accountability & Non-Editable Activity History",
        7: "Root-Cause Prioritization (Pareto 80/20) & Failure Mode and Effects Analysis (FMEA)",
        8: "Customer & Patient Health Profile Focus (Allergy & Counseling Protection)",
    }.items():
        cell = s10_tbl.rows[ri].cells[1]
        p = cell.text_frame.paragraphs[0]
        p.text = goal_txt
        for r in p.runs:
            r.font.name = "Segoe UI"
            r.font.size = Pt(11.2)
            r.font.color.rgb = TEXT_MAIN

    # Slide 11: Operational Registers Data Dictionary (26 Connected Registers, Zero Tech Jargon)
    s11 = prs.slides[10]
    rewrite_textbox(s11.shapes[1], [("Connected Pharmacy Operational Registers (26 Process Ledgers)", 20, True, NAVY_DARK)])
    s11.shapes[3].top, s11.shapes[3].height = Inches(4.40), Inches(2.90)
    s11.shapes[5].top, s11.shapes[5].height = Inches(4.40), Inches(2.90)
    rewrite_textbox(s11.shapes[3], [
        ("CLINICAL, BILLING & INVENTORY REGISTERS (1–13)", 10.8, True, TEAL_ACCENT),
        ("• Staff & Shift Attendance: 6 Role-Based accounts, shift assignments & active status.", 9.0, False, TEXT_MAIN),
        ("• Medicines & Consignment Batches: Brand, salt, expiry date, rack, stock & dealer terms.", 9.0, False, TEXT_MAIN),
        ("• Patients, Prescriptions & Refills: Allergy health history, doctor scripts & refill alerts.", 9.0, False, TEXT_MAIN),
        ("• Sales Invoices, Returns & Offers: Tax bills, credit-note refunds & Admin discount rules.", 9.0, False, TEXT_MAIN),
        ("• Suppliers, Purchase Orders & Payouts: Vendor registry, auto-reorders & Pay-on-Sale.", 9.0, False, TEXT_MAIN),
        ("• Store Receiving Bank Config: Pharmacy Bank Account, IFSC & UPI payment identity.", 9.0, False, TEXT_MAIN),
    ])
    rewrite_textbox(s11.shapes[5], [
        ("GOVERNANCE, TREASURY & QUALITY REGISTERS (14–26)", 10.8, True, BLUE_INFO),
        ("• Narcotic Control & Cold-Chain Temp: Dual-PIN Schedule X & 2.0°C–8.0°C logs.", 9.0, False, TEXT_MAIN),
        ("• Clinical Counseling & Safety Reports: Medication counseling & adverse reaction logs.", 9.0, False, TEXT_MAIN),
        ("• Delivery Fleet Dispatch: Route queue, insulated cold-bag verification & 4-digit OTP.", 9.0, False, TEXT_MAIN),
        ("• Restock Budget & Spend History: Approved Inventory allowance caps & order deductions.", 9.0, False, TEXT_MAIN),
        ("• Employee Payroll, Z-Reports & Audit Log: Salaries/bonuses, Paid status & till closure.", 9.0, False, TEXT_MAIN),
        ("• Multi-Branch Directory & Policy Matrix: Client store licenses, active plans & controls.", 9.0, False, TEXT_MAIN),
    ])

    # Slide 12: Process Record Integrity & Continuity (Replaces SQLite WAL/ALTER TABLE Jargon)
    s12 = prs.slides[11]
    rewrite_textbox(s12.shapes[16], [("Process Record Integrity, Consistency & Backup Continuity", 20, True, NAVY_DARK)])
    rewrite_textbox(s12.shapes[3], [
        ("1. All-or-Nothing Transaction Integrity", 12, True, NAVY_DARK),
        ("Saving an invoice, deducting the batch quantity, updating Pay-on-Sale vendor liability, and logging the audit entry succeed together or roll back completely—preventing partial records.", 10.2, False, TEXT_MAIN),
    ])
    rewrite_textbox(s12.shapes[6], [
        ("2. Simultaneous Multi-Counter Operation", 12, True, NAVY_DARK),
        ("Clinical Pharmacist, Billing Cashiers, and Inventory Clerks work concurrently across terminals without blocking each other or delaying customer checkout.", 10.2, False, TEXT_MAIN),
    ])
    rewrite_textbox(s12.shapes[9], [
        ("3. Cross-Register Validation & Negative Stock Prevention", 12, True, NAVY_DARK),
        ("Every invoice references a verified medicine batch and patient profile, while pre-save checks make negative shelf inventory mathematically impossible.", 10.2, False, TEXT_MAIN),
    ])
    rewrite_textbox(s12.shapes[12], [
        ("4. Non-Disruptive Policy & Form Enhancements", 12, True, NAVY_DARK),
        ("New quality controls (such as Restock Budget caps, Payroll bonuses, and Bank QR setup) integrate seamlessly alongside historical invoices and prescriptions without losing past records.", 10.2, False, TEXT_MAIN),
    ])
    rewrite_textbox(s12.shapes[15], [
        ("5. Scheduled Archive Snapshots & Recovery", 12, True, NAVY_DARK),
        ("Store Administrators generate dated operational archive backups on demand and upon shift closure for disaster recovery and external audit retention.", 10.2, False, TEXT_MAIN),
    ])

    # Slide 13: Role-Wise Operational Authority Matrix (Replaces CRUD Jargon)
    s13 = prs.slides[12]
    rewrite_textbox(s13.shapes[0], [("Role-Wise Operational Authority & Access Matrix (6 Roles)", 22, True, NAVY_DARK)])
    tbl = s13.shapes[1].table
    clean_matrix = [
        ["Operational Area / Register", "👑 Store Admin", "🩺 Pharmacist", "💳 Cashier", "📦 Inventory", "🛵 Delivery"],
        ["Staff Accounts, Payroll & Bonuses", "Full Control & Pay", "View Own", "View Own", "View Own", "View Own"],
        ["Medicines & FEFO Batch Stock", "View & Audit", "View Clinical", "View & Deduct", "Full Control", "View Cold Flag"],
        ["Prescriptions & Allergy Queue", "View & Audit", "Verify / Sign Off", "Import Verified", "Restricted", "Restricted"],
        ["Billing Drafts, UPI QR & Invoices", "View & P&L", "View Linked Rx", "Create / Edit / Print", "Restricted", "Restricted"],
        ["Home Delivery & OTP Handover", "View & Audit", "Restricted", "Create Dispatch", "Cold Check", "Update OTP Close"],
        ["Schedule X Controlled Narcotics", "Export Only", "Dual-PIN Entry", "Restricted", "Restricted", "Restricted"],
        ["Bank Setup, Restock Cap & Z-Report", "Full Control & Close", "Restricted", "QR View / Till Close", "Budget View", "Restricted"],
    ]
    for ri, row_vals in enumerate(clean_matrix):
        set_table_row_text(tbl, ri, row_vals, size_pt=9.8 if ri == 0 else 9.5)

    # Slide 14: Ergonomic Workstation Design (Zero WebView2/FastAPI Jargon)
    s14 = prs.slides[13]
    rewrite_textbox(s14.shapes[0], [("Ergonomic Dispensary & Office Workstation Design", 22, True, NAVY_DARK)])
    rewrite_textbox(s14.shapes[3], [
        ("1. Dual Day / Night Visual Ergonomics", 13, True, NAVY_DARK),
        ("Engineered for brightly lit dispensary counters and evening shifts with high-contrast typography, clean borders, and a one-click Dark Mode toggle.", 10.8, False, TEXT_MAIN),
    ])
    rewrite_textbox(s14.shapes[6], [
        ("2. Guided 6-Role Workstation Portal", 13, True, NAVY_DARK),
        ("Clear role cards for Central Branch Head, Store Admin, Clinical Pharmacist, Cashier, Inventory Manager, and Delivery Agent prevent login confusion.", 10.8, False, TEXT_MAIN),
    ])
    rewrite_textbox(s14.shapes[9], [
        ("3. Responsive Peak-Hour Counter Flow", 13, True, NAVY_DARK),
        ("Instant barcode/name filtering, visible expiry warning badges, and automatic change calculation keep counter queues moving smoothly.", 10.8, False, TEXT_MAIN),
    ])
    rewrite_textbox(s14.shapes[12], [
        ("4. Consistent Workflow Across Counter, Office & Mobile", 13, True, NAVY_DARK),
        ("Store terminal, management web portal, and mobile screen share standardized quality rules, Draft Bill safety, and clean one-page tax receipt printing.", 10.8, False, TEXT_MAIN),
    ])

    # Slide 15: End-to-End Operational Flow
    s15 = prs.slides[14]
    rewrite_textbox(s15.shapes[3], [
        ("Stage 1: Prescription Intake", 11, True, NAVY_DARK),
        ("• Doctor script received", 9.8, False, TEXT_MAIN),
        ("• Patient allergy profile checked", 9.8, False, TEXT_MAIN),
        ("• Enters pharmacist review queue", 9.8, False, TEXT_MAIN),
    ])
    rewrite_textbox(s15.shapes[7], [
        ("Stage 2: Clinical Quality Gate", 11, True, NAVY_DARK),
        ("• Pharmacist runs decision check", 9.8, False, TEXT_MAIN),
        ("• Allergy & interaction screening", 9.8, False, TEXT_MAIN),
        ("• Schedule X verification code", 9.8, False, TEXT_MAIN),
        ("• Approved for counter release", 9.8, False, TEXT_MAIN),
    ])
    rewrite_textbox(s15.shapes[11], [
        ("Stage 3: Express Billing", 11, True, NAVY_DARK),
        ("• One-click prescription import", 9.8, False, TEXT_MAIN),
        ("• Automatic FEFO earliest batch", 9.8, False, TEXT_MAIN),
        ("• Draft Edit/Cancel & exact UPI QR", 9.8, False, TEXT_MAIN),
        ("• Clean 1-page tax bill printed", 9.8, False, TEXT_MAIN),
    ])
    rewrite_textbox(s15.shapes[15], [
        ("Stage 4: Verified Delivery", 11, True, NAVY_DARK),
        ("• Insulated cold-bag checklist", 9.8, False, TEXT_MAIN),
        ("• Assigned on dispatch board", 9.8, False, TEXT_MAIN),
        ("• Customer gives 4-digit password", 9.8, False, TEXT_MAIN),
        ("• Electronic Proof of Delivery", 9.8, False, TEXT_MAIN),
    ])
    rewrite_textbox(s15.shapes[19], [
        ("Stage 5: Z-Report & P&L", 11, True, NAVY_DARK),
        ("• Physical cash drawer counted", 9.8, False, TEXT_MAIN),
        ("• Shift variance reconciled (₹0.00)", 9.8, False, TEXT_MAIN),
        ("• Store Profit & Loss updated", 9.8, False, TEXT_MAIN),
        ("• Audit report exported cleanly", 9.8, False, TEXT_MAIN),
    ])
    rewrite_textbox(s15.shapes[21], [
        ("🔄 PROCESS QUALITY PIPELINE: HOW EVERY TRANSACTION PASSES MISTAKE-PROOFING", 11, True, TEAL_ACCENT),
        ("1. Staff action on screen → 2. Role permission verified → 3. Clinical allergy & interaction screening → 4. Expiry, stock ceiling & restock budget check → 5. All-or-nothing invoice & inventory update → 6. Permanent audit log entry recorded → 7. Store KPI & Profit/Loss summary refreshed.", 10.2, False, TEXT_MAIN),
    ])

    # Slide 16: 17-Stage Chain (Full Forms)
    s16 = prs.slides[15]
    rewrite_textbox(s16.shapes[5], [
        ("Phase I: Inbound Procurement & Quality Receiving (Stages 1 to 5)", 11.5, True, TEAL_ACCENT),
        ("1. Approved Supplier Master → 2. Purchase Planning (Demand & Lead Time) → 3. Purchase Order (PO) Budget Cap Check → 4. Goods Receipt Note (GRN) Inwarding → 5. Physical Inspection & Shelf-Life Screening (<180 days rejected). Stock enters Pay-on-Sale consignment ledger at ₹0 upfront capital.", 9.8, False, TEXT_MAIN),
    ])
    rewrite_textbox(s16.shapes[8], [
        ("Phase II: Warehouse Storage & Lean Replenishment (Stages 6 to 8)", 11.5, True, BLUE_INFO),
        ("6. Rack & Chamber Putaway → 7. Replenishment Execution (Reorder Point + Safety Stock & Two-Bin Kanban) → 8. Automated Cold-Chain Temperature Monitoring (2.0°C–8.0°C continuous sensor checks with excursion alarms).", 9.8, False, TEXT_MAIN),
    ])
    rewrite_textbox(s16.shapes[11], [
        ("Phase III: Clinical Verification & Express Counter Billing (Stages 9 to 13)", 11.5, True, AMBER_WARN),
        ("9. Electronic Prescription Intake → 10. Pharmacist Review → 11. Clinical Decision Support System (CDSS) Allergy & Drug Interaction Hard-Stop → 12. First-Expiry, First-Out (FEFO) Batch Pick → 13. Draft Bill Review, Exact Payment QR & Single-Page Tax Receipt.", 9.8, False, TEXT_MAIN),
    ])
    rewrite_textbox(s16.shapes[14], [
        ("Phase IV: Last-Mile Delivery, Returns & Financial Governance (Stages 14 to 17)", 11.5, True, PURPLE_ACCENT),
        ("14. Insulated Home Delivery Dispatch & 4-Digit Password Handover → 15. Invoice-Linked Customer Returns & Vendor Settlement → 16. Perpetual Inventory Balance Update → 17. Daily Z-Report Cash Balancing, Payroll Tracking, Money Flow Profit & Loss & Audit Log.", 9.8, False, TEXT_MAIN),
    ])

    # Slide 17: Inventory Ledger (No UUID/ISO jargon)
    s17 = prs.slides[16]
    rewrite_textbox(s17.shapes[8], [
        ("Every stock movement records a permanent audit entry containing:", 10.5, True, NAVY_DARK),
        ("• Transaction Serial ID: Unique reference number (e.g., TX-INV-2026-09812).", 9.8, False, TEXT_MAIN),
        ("• Date & Time Stamp: Standardized exact date and clock time of action.", 9.8, False, TEXT_MAIN),
        ("• Staff Identity & Role: Authorized operator performing action (e.g., Cashier / Inventory).", 9.8, False, TEXT_MAIN),
        ("• Medicine & Batch Number: Physical lot identifier (e.g., DOLO-1299).", 9.8, False, TEXT_MAIN),
        ("• Action Type: Goods Receipt, Counter Sale, Customer Return, or Damage Write-Off.", 9.8, False, TEXT_MAIN),
        ("• Old Stock → Change → New Stock: Exact numerical balance difference.", 9.8, False, TEXT_MAIN),
        ("• Reason & Document Link: Linked Purchase Order, Invoice ID, or Inspection Note.", 9.8, False, TEXT_MAIN),
    ])

    # Slide 19: Fishbone & Pareto Full Forms
    s19 = prs.slides[18]
    rewrite_textbox(s19.shapes[5], [
        ("🐟 FISHBONE (ISHIKAWA) ROOT-CAUSE BREAKDOWN", 12, True, BLUE_INFO),
        ("People (Staff): Rushed billing clerks during peak hours; new dispensers misreading handwritten prescriptions.", 10, False, TEXT_MAIN),
        ("Process (Workflow): Absence of a mandatory clinical second-check and draft bill review before checkout.", 10, False, TEXT_MAIN),
        ("System (Rules): Legacy tools permitting expired batch billing, uncapped restocking, and missing allergy locks.", 10, False, TEXT_MAIN),
        ("Data (Records): Missing batch numbers, inaccurate physical expiry dates, and unrecorded patient allergies.", 10, False, TEXT_MAIN),
        ("Equipment (Counter): Unmonitored refrigerator drift and slow counter lookup during peak patient rush.", 10, False, TEXT_MAIN),
    ])

    # Slide 20: Deming PDCA (No error_logs/tqm_report code identifiers)
    s20 = prs.slides[19]
    rewrite_textbox(s20.shapes[3], [
        ("⚠️ INITIAL PROCESS RISKS BEFORE CONTROLS (RPN = S × O × D)", 11, True, CORAL_DANGER),
        ("Dispense Expired Medicine: Severity=10, Occurrence=4, Detection=3 → RPN 120", 10, True, NAVY_DARK),
        ("Control: Automatic expiry block prevents counter billing.", 9.8, False, TEXT_MAIN),
        ("Release Allergic Drug: Severity=10, Occurrence=3, Detection=4 → RPN 120", 10, True, NAVY_DARK),
        ("Control: Clinical Decision Support allergy warning & hard-stop.", 9.8, False, TEXT_MAIN),
        ("Oversell Above Stock: Severity=8, Occurrence=5, Detection=3 → RPN 120", 10, True, NAVY_DARK),
        ("Control: Pre-confirmation batch balance verification gate.", 9.8, False, TEXT_MAIN),
        ("Duplicate Item Entry: Severity=6, Occurrence=2, Detection=2 → RPN 24", 10, True, NAVY_DARK),
        ("Control: Unique Medicine & Batch identification rule.", 9.8, False, TEXT_MAIN),
    ])
    rewrite_textbox(s20.shapes[5], [
        ("🔁 DEMING PLAN-DO-CHECK-ACT (PDCA) CONTINUOUS IMPROVEMENT CYCLE", 11, True, TEAL_ACCENT),
        ("PLAN: Identify high-risk oversell, allergy, and near-expiry slips during peak counter hours.", 10, False, TEXT_MAIN),
        ("DO: Embed First-Expiry, First-Out (FEFO) sorting, Clinical Decision Support, and stock locks across counters.", 10, False, TEXT_MAIN),
        ("CHECK: Review blocked-error counts and Daily Z-Report variances in the permanent audit log.", 10, False, TEXT_MAIN),
        ("ACT: Standardize mistake-proofing rules store-wide and re-score FMEA Occurrence monthly.", 10, False, TEXT_MAIN),
        ("Feedback Loop: Intercepted errors update permanent logs → Monthly review adjusts FMEA RPN.", 10, True, BLUE_INFO),
    ])

    # Slide 21: Baseline FMEA Table Full Forms
    s21_tbl = prs.slides[20].shapes[4].table
    set_table_row_text(s21_tbl, 3, ["3. Inventory Storage", "Cold-chain insulin potency loss", "Refrigerator cooling drift or power cut", "9", "3", "3", "81", "Continuous 2–8°C temperature sensor monitoring with audible alarms and sale lock."], size_pt=9.0)
    set_table_row_text(s21_tbl, 4, ["4. Prescription Intake", "Handwritten prescription misreading", "Unclear manual script abbreviations", "8", "6", "5", "240", "Digital Electronic Prescription intake and mandatory Patient Health Profile match."], size_pt=9.0)
    set_table_row_text(s21_tbl, 6, ["6. Dispensing & Pack", "Look-Alike, Sound-Alike (LASA) swap", "Dispensary clutter & hurried picking", "8", "4", "4", "128", "Mandatory batch & barcode confirmation prior to counter packing."], size_pt=9.0)
    set_table_row_text(s21_tbl, 7, ["7. Billing & Payment", "Cash drawer deficit / underpayment", "Mental math error & manual UPI amount", "4", "6", "3", "72", "Automatic change return calculator + Exact-Amount Bank Payment QR code."], size_pt=9.0)

    # Slide 22: Live Demonstration Setup, 6 Workstation Roles & Hosted Repository Links
    s22 = prs.slides[21]
    rewrite_textbox(s22.shapes[5], [("Live Process Demonstration, Role Access & Verification Links", 20, True, NAVY_DARK)])
    s22.shapes[3].width, s22.shapes[4].width = Inches(6.95), Inches(6.75)
    rewrite_textbox(s22.shapes[4], [
        ("🔑 6 AUTHORIZED WORKSTATION ROLES & DEMO ACCESS", 11.5, True, NAVY_DARK),
        ("• Central Pharmacy Head: superadmin / super123  (Multi-Branch Licensing & Policy Matrix)", 9.4, False, TEXT_MAIN),
        ("• Store Administrator: admin / admin123  (Bank/UPI Setup, Payroll, Restock Budget, Cash P&L)", 9.4, False, TEXT_MAIN),
        ("• Clinical Pharmacist: pharmacist / pharma123  (Allergy Gate, Schedule X PIN, Counseling)", 9.4, False, TEXT_MAIN),
        ("• Counter Cashier: cashier / cash123  (Draft Edit/Cancel, Exact Payment QR, 1-Page Tax Bill)", 9.4, False, TEXT_MAIN),
        ("• Inventory Manager: inventory / inv123  (FEFO Ledger, Budget Bar, 2–8°C Cold-Chain)", 9.4, False, TEXT_MAIN),
        ("• Delivery Fleet Agent: delivery / deliv123  (Dispatch Route, Cold-Bag & 4-Digit Password)", 9.4, False, TEXT_MAIN),
    ])
    s22.shapes[1].width, s22.shapes[2].width, s22.shapes[2].top = Inches(6.95), Inches(6.75), Inches(4.76)
    rewrite_textbox(s22.shapes[2], [
        ("🚀 QUALITY VERIFICATION & WORKING PROJECT REPOSITORY", 11.5, True, TEAL_ACCENT),
        ("• Automated Quality Check Suite: 31 / 31 End-to-End Workflow & Role Tests Verified Passing", 9.5, True, GREEN_OK),
        ("• Live Access Modes: Counter Terminal App & Cloud Web Portal with synchronized workflows", 9.5, False, TEXT_MAIN),
        (f"• Working GitHub Project Repository: {GITHUB_REPO_URL}", 9.5, False, BLUE_INFO),
        (f"• Live Hosted Pharmacy Portal: {LIVE_WEB_URL}", 9.5, False, BLUE_INFO),
    ])

    # Slide 23: Demonstration Phases (Pure Process & Full Forms)
    s23 = prs.slides[22]
    for sh_idx, head, body in [
        (3, "Phase 1: Clinical Pharmacist & Decision Support Gate", "Review incoming Electronic Prescription queue. Trigger Penicillin allergy interception (checkout blocked). Execute Schedule X Narcotic Dual-Signoff with Doctor Registration No. & Pharmacist Verification Code."),
        (6, "Phase 2: Express Counter Billing & Exact Payment QR", "One-click import approved prescription. Verify automatic First-Expiry, First-Out (FEFO) batch pick. Review Draft Bill (Edit/Cancel), show exact-amount Unified Payments Interface QR, and print clean 1-page tax bill."),
        (9, "Phase 3: Inventory Expiry, Restock Budget & Cold-Chain", "Inspect batch countdown badges (<30d Red, <90d Yellow) & Restock Allowance banner. Trigger simulated refrigerator spike (9.4°C) on Chamber A to observe immediate alarm & log entry."),
        (12, "Phase 4: Home Delivery Fleet & Password Handover", "Advance order on Kanban dispatch board. Complete insulated cold-bag verification checklist. Confirm delivery using customer 4-digit One-Time Password (Electronic Proof of Delivery)."),
        (15, "Phase 5: Store Admin Treasury, Payroll & Daily Z-Report", "Inspect Employee Payroll & Bonuses (Paid/Unpaid toggle), review Money Flow Profit & Loss, count cash drawer in Daily Z-Report (₹0.00 variance), and lock shift."),
    ]:
        rewrite_textbox(s23.shapes[sh_idx], [(head, 11.5, True, NAVY_DARK), (body, 9.8, False, TEXT_MAIN)])

    # Slide 24: Review 1 & 2 Milestones Summary (No Code Jargon)
    s24 = prs.slides[23]
    rewrite_textbox(s24.shapes[1], [("QUALITY EVALUATION: COMPLETED REVIEW 1 & 2 FOUNDATIONS", 10.5, True, TEAL_ACCENT)])
    rewrite_textbox(s24.shapes[2], [("Review 1 & Review 2: Incorporated Corrections & Verified Working Chain", 20, True, NAVY_DARK)])
    rewrite_textbox(s24.shapes[5], [("Review 1 Process Foundations & Corrections", 12, True, TEXT_WHITE)])
    rewrite_textbox(s24.shapes[6], [
        ("Completed & Refined for Review 3 & 4 Readiness:", 10.5, True, NAVY_DARK),
        ("• Complete 17-Stage Pharmacy Value Chain & 6 Prioritized Operational Modules.", 9.8, False, TEXT_MAIN),
        ("• Stakeholder Identification + Standalone Stakeholder Analysis Excel Workbook.", 9.8, False, TEXT_MAIN),
        ("• Role-Wise Process Pipelines, Connected Register Map & Worked Ledger Demo.", 9.8, False, TEXT_MAIN),
        ("• Reframed absolute claims into measurable quality targets + Returns FMEA.", 9.8, False, TEXT_MAIN),
        ("• Fixed role alignment, card spacing & expanded all 31 verified quality checks.", 9.8, False, TEXT_MAIN),
    ])
    rewrite_textbox(s24.shapes[9], [("Review 2 End-to-End Working Chain (Verified)", 12, True, TEXT_WHITE)])
    rewrite_textbox(s24.shapes[10], [
        ("10-Step End-to-End Operational Flow Demonstrated:", 10.5, True, NAVY_DARK),
        ("1. Pay-on-Sale Goods Receipt Note inwarding with 180-day shelf-life check.", 9.6, False, TEXT_MAIN),
        ("2. Perpetual Inventory Ledger balance & Reorder Point draft Purchase Order.", 9.6, False, TEXT_MAIN),
        ("3. Clinical Allergy hard-stop + Schedule X Narcotic Dual-Signoff gate.", 9.6, False, TEXT_MAIN),
        ("4. Counter 1-click prescription import, FEFO pick & Draft Edit/Cancel gate.", 9.6, False, TEXT_MAIN),
        ("5. Exact UPI QR checkout, Customer Password handover & Daily Z-Report.", 9.6, False, TEXT_MAIN),
    ])


def add_header_and_bg(prs, slide, title_text, category_text):
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid()
    bg.fill.fore_color.rgb = BG_LIGHT
    bg.line.fill.background()

    bar_colors = [RGBColor(71, 107, 118), RGBColor(217, 119, 6), RGBColor(148, 163, 184)]
    w_seg = Inches(4.11)
    for bi, bcol in enumerate(bar_colors):
        b = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.45) + bi * (w_seg + Inches(0.05)), Inches(0.18), w_seg, Inches(0.08))
        b.fill.solid()
        b.fill.fore_color.rgb = bcol
        b.line.fill.background()

    cat_box = slide.shapes.add_textbox(Inches(0.65), Inches(0.36), Inches(12.0), Inches(0.3))
    tf_c = cat_box.text_frame
    tf_c.word_wrap = True
    p_c = tf_c.paragraphs[0]
    p_c.text = category_text.upper()
    p_c.font.name = "Segoe UI"
    p_c.font.size = Pt(10)
    p_c.font.bold = True
    p_c.font.color.rgb = TEAL_ACCENT

    t_box = slide.shapes.add_textbox(Inches(0.65), Inches(0.64), Inches(12.0), Inches(0.58))
    tf_t = t_box.text_frame
    tf_t.word_wrap = True
    p_t = tf_t.paragraphs[0]
    p_t.text = title_text
    p_t.font.name = "Segoe UI"
    p_t.font.size = Pt(20)
    p_t.font.bold = True
    p_t.font.color.rgb = NAVY_DARK


def add_rounded_card(slide, left, top, width, height, bg=CARD_BG, border=BORDER_COLOR, radius=0.04):
    c = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    c.fill.solid()
    c.fill.fore_color.rgb = bg
    c.line.color.rgb = border
    c.line.width = Pt(1.2)
    try:
        c.adjustments[0] = radius
    except Exception:
        pass
    return c


def add_fmea_table_slide(prs, slide, title, category, rows_slice, footer_note):
    add_header_and_bg(prs, slide, title, category)
    add_rounded_card(slide, Inches(0.55), Inches(1.32), Inches(12.23), Inches(5.78), bg=CARD_BG, border=BORDER_COLOR, radius=0.02)

    tbl = slide.shapes.add_table(len(rows_slice) + 1, 10, Inches(0.68), Inches(1.44), Inches(11.97), Inches(5.18)).table
    for ci, w in enumerate([0.65, 1.80, 2.30, 0.48, 0.48, 0.48, 0.65, 2.98, 0.65, 1.50]):
        tbl.columns[ci].width = Inches(w)

    hdrs = ["ID", "Module & Sub-Process", "Potential Failure Mode", "S", "O", "D", "Init RPN", "TQM Mistake-Proofing (Poka-Yoke) Control", "Rev RPN", "Gain & Check"]
    for ci, h in enumerate(hdrs):
        cell = tbl.rows[0].cells[ci]
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY_DARK
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.text = h
        p.alignment = PP_ALIGN.CENTER
        for r in p.runs:
            r.font.name = "Segoe UI"
            r.font.size = Pt(8.3)
            r.font.bold = True
            r.font.color.rgb = TEXT_WHITE

    for ri, row in enumerate(rows_slice, start=1):
        fid, mod, proc, mode, eff, cause, s, o, d, ctrl, rs, ro, rd, proof = row
        init_rpn = s * o * d
        rev_rpn = rs * ro * rd
        red_pct = ((init_rpn - rev_rpn) / init_rpn) * 100.0
        vals = [fid, f"{mod}\n({proc})", mode, str(s), str(o), str(d), str(init_rpn), ctrl, str(rev_rpn), f"-{red_pct:.0f}% ({proof})"]
        bg_row = RGBColor(255, 255, 255) if ri % 2 == 1 else RGBColor(248, 250, 252)

        for ci, val in enumerate(vals):
            cell = tbl.rows[ri].cells[ci]
            cell.fill.solid()
            if ci == 6 and init_rpn >= 150:
                cell.fill.fore_color.rgb = RGBColor(254, 226, 226)
            elif ci == 6 and init_rpn >= 100:
                cell.fill.fore_color.rgb = RGBColor(254, 243, 199)
            elif ci == 8:
                cell.fill.fore_color.rgb = RGBColor(220, 252, 231)
            else:
                cell.fill.fore_color.rgb = bg_row
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.alignment = PP_ALIGN.CENTER if ci in (0, 3, 4, 5, 6, 8, 9) else PP_ALIGN.LEFT
            for r in p.runs:
                r.font.name = "Segoe UI"
                r.font.size = Pt(7.6 if ci in (1, 2, 7, 9) else 8.0)
                r.font.bold = (ci in (0, 6, 8, 9))
                if ci == 6:
                    r.font.color.rgb = RGBColor(153, 27, 27) if init_rpn >= 150 else RGBColor(146, 64, 14)
                elif ci in (8, 9):
                    r.font.color.rgb = GREEN_OK
                else:
                    r.font.color.rgb = TEXT_MAIN

    fbox = slide.shapes.add_textbox(Inches(0.68), Inches(6.72), Inches(11.97), Inches(0.32))
    fp = fbox.text_frame.paragraphs[0]
    fp.text = footer_note
    for r in fp.runs:
        r.font.name = "Segoe UI"
        r.font.size = Pt(9)
        r.font.bold = True
        r.font.color.rgb = TEAL_ACCENT


def add_review3_4_slides(prs: Presentation):
    blank = prs.slide_layouts[6]

    # 1. Review 3 & 4 Enterprise & Treasury Expansion (Pure Process Focus)
    sl = prs.slides.add_slide(blank)
    add_header_and_bg(prs, sl, "Review 3 & 4 Milestones — Quality, Treasury & Multi-Branch Process Expansion", "REVIEW 3 & 4: NEWLY IMPLEMENTED OPERATIONAL PROCESSES")
    cards = [
        ("Multi-Branch Governance & Licensing", "Central Pharmacy Head onboards external branches, assigns monthly licensing fees, controls active modules, and holds/activates stores centrally.", PURPLE_ACCENT),
        ("Store Admin Left-Sidebar Navigation", "Removed supervisor station clutter; placed Staff, Payroll, Money Flow Profit & Loss, Discounts, Z-Report, Bank Setup & Restock Budget cleanly in left menu.", TEAL_ACCENT),
        ("Bank Account Setup & Exact Payment QR", "Store Admin configures receiving Bank & payment identity; Cashier checkout generates exact-amount Unified Payments Interface QR omitted from printed bills.", BLUE_INFO),
        ("Inventory Restock Budget Allowance Gate", "Store Admin sets/tops-up restock spending ceilings; Purchase Orders exceeding remaining allowance are blocked with live progress visibility for Inventory.", AMBER_WARN),
        ("Employee Payroll, Bonuses & Money Flow P&L", "Track staff joining dates, base salaries, extra bonuses & Paid/Unpaid status alongside unified Pharmacy Cash/UPI/Card inflows vs outflows.", CORAL_DANGER),
        ("Draft Edit/Cancel, Discounts & 1-Page Print", "Review unpaid bills before stock cut, enforce Store Admin discount attribution & Schedule X exclusion, and print clean one-page tax invoices.", GREEN_OK),
    ]
    cw, ch = Inches(5.92), Inches(1.75)
    for i, (htxt, btxt, col) in enumerate(cards):
        x = Inches(0.65) + (i % 2) * Inches(6.14)
        y = Inches(1.42) + (i // 2) * Inches(1.90)
        add_rounded_card(sl, x, y, cw, ch)
        strip = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, Inches(0.11), ch)
        strip.fill.solid()
        strip.fill.fore_color.rgb = col
        strip.line.fill.background()
        tb = sl.shapes.add_textbox(x + Inches(0.24), y + Inches(0.14), cw - Inches(0.36), ch - Inches(0.22))
        rewrite_textbox(tb, [(htxt, 12.2, True, NAVY_DARK), (btxt, 9.8, False, TEXT_MAIN)])

    # 2. Working GitHub Repository & Quality Verification Proof
    sl = prs.slides.add_slide(blank)
    add_header_and_bg(prs, sl, "Working Project Repository, Live Website & Quality Verification", "REVIEW 3 & 4 DELIVERABLE 1: UPDATED PROJECT REPOSITORY & VERIFIED WORKFLOWS")
    add_rounded_card(sl, Inches(0.65), Inches(1.42), Inches(6.35), Inches(5.6), bg=CARD_BG, border=BORDER_COLOR)
    tb1 = sl.shapes.add_textbox(Inches(0.90), Inches(1.62), Inches(5.85), Inches(5.2))
    rewrite_textbox(tb1, [
        ("🔗 WORKING PROJECT REPOSITORY & LIVE PORTAL", 11.8, True, TEAL_ACCENT),
        (f"• GitHub Repository: {GITHUB_REPO_URL}", 10.0, True, BLUE_INFO),
        (f"• Live Hosted Portal: {LIVE_WEB_URL}", 10.0, True, BLUE_INFO),
        ("• Synchronized Experience: Identical workflows across Counter Desktop, Office Web & Mobile", 9.8, False, TEXT_MAIN),
        ("• Recent Process Enhancements Committed on main:", 10.2, True, NAVY_DARK),
        ("  - Clean single-page customer receipt printing across Cash, Card & UPI QR", 9.5, False, TEXT_MAIN),
        ("  - Payment Quick Response code hidden from finalized & printed tax receipts", 9.5, False, TEXT_MAIN),
        ("  - Bank Setup, Dynamic Payment QR, Payroll & Bonuses, Restock Budget & P&L", 9.5, False, TEXT_MAIN),
        ("  - Multi-Branch Management, Promotional Discount Rules & Mobile Ergonomics", 9.5, False, TEXT_MAIN),
    ])

    add_rounded_card(sl, Inches(7.25), Inches(1.42), Inches(5.43), Inches(5.6), bg=NAVY_DARK, border=TEAL_ACCENT)
    tb2 = sl.shapes.add_textbox(Inches(7.52), Inches(1.62), Inches(4.90), Inches(5.2))
    rewrite_textbox(tb2, [
        ("✅ TOTAL QUALITY VERIFICATION PROOF", 11.8, True, RGBColor(94, 234, 212)),
        ("31 / 31 Automated Operational Workflow Checks Passing", 12.5, True, TEXT_WHITE),
        ("• Register Scope: 26 Connected Pharmacy Operational Registers", 9.8, False, TEAL_LIGHT),
        ("• Process Rules: 90 Role-Authorized Actions with Mistake-Proofing", 9.8, False, TEXT_WHITE),
        ("• Role Separation: Verified permission boundaries across all 6 Roles", 9.8, False, TEXT_WHITE),
        ("• Multi-Platform Consistency: Verified identical behavior across all terminals", 9.8, False, TEXT_WHITE),
        ("• Review 3 & 4 Academic Deliverables Included:", 10.0, True, RGBColor(253, 224, 71)),
        ("  1. Stakeholder Analysis Excel Sheet (Power-Interest Matrix)", 9.6, False, TEXT_WHITE),
        ("  2. Module-Process FMEA Excel Sheet (20 Risks, Initial vs Revised RPN)", 9.6, False, TEXT_WHITE),
        ("  3. House of Quality (HOQ / QFD) Excel Matrix & Diagrams", 9.6, False, TEXT_WHITE),
    ])

    # 3. Stakeholder Analysis & Power-Interest Matrix
    sl = prs.slides.add_slide(blank)
    add_header_and_bg(prs, sl, "Stakeholder Analysis & Power-Interest Quadrant Matrix", "REVIEW 3 & 4 DELIVERABLE 2: STAKEHOLDER EXCEL WORKBOOK (10 PERSONAS)")
    add_rounded_card(sl, Inches(0.55), Inches(1.32), Inches(8.65), Inches(5.78))
    sl.shapes.add_picture(POWER_CHART_PNG, Inches(0.65), Inches(1.42), width=Inches(8.45))

    add_rounded_card(sl, Inches(9.35), Inches(1.32), Inches(3.43), Inches(5.78), bg=CARD_BG, border=BORDER_COLOR)
    tb_st = sl.shapes.add_textbox(Inches(9.52), Inches(1.48), Inches(3.10), Inches(5.45))
    rewrite_textbox(tb_st, [
        ("📊 STAKEHOLDER WORKBOOK SUMMARY", 10.8, True, TEAL_ACCENT),
        ("File: TQM_Pharm_Stakeholder_Analysis.xlsx", 9.0, True, NAVY_DARK),
        ("• Manage Closely (4 Roles): Clinical Pharmacist, Store Administrator, Central Network Head, Inventory Manager.", 9.0, False, TEXT_MAIN),
        ("• Keep Satisfied (2 Authorities): State Drug Inspector, Goods & Services Tax Auditor.", 9.0, False, TEXT_MAIN),
        ("• Keep Informed (3 Frontline): Patient / Customer, Counter Cashier, Delivery Agent.", 9.0, False, TEXT_MAIN),
        ("• Monitor (1 Partner): Pharmaceutical Wholesaler (Pay-on-Sale weekly settlement).", 9.0, False, TEXT_MAIN),
        ("• Excel Features: Automatic Quadrant formula classification, Priority Scoring (Power × Interest) & 18-row Process Traceability.", 8.8, True, BLUE_INFO),
    ])

    # 4 & 5. Module-Process FMEA Tables (Part 1 & Part 2)
    sl = prs.slides.add_slide(blank)
    add_fmea_table_slide(
        prs, sl,
        "Module-Process Failure Mode & Effects Analysis (Part 1: Clinical, Counter & Inventory)",
        "REVIEW 3 & 4 DELIVERABLE 3: TQM_PHARM_FMEA_ANALYSIS.XLSX (RPN = SEVERITY × OCCURRENCE × DETECTION)",
        FMEA_ROWS[:10],
        "Excel Workbook (TQM_Pharm_FMEA_Analysis.xlsx) maps all 20 process failure modes across 9 modules using live RPN & % Reduction formulas.",
    )

    sl = prs.slides.add_slide(blank)
    add_fmea_table_slide(
        prs, sl,
        "Module-Process Failure Mode & Effects Analysis (Part 2: Cold-Chain, Delivery, Returns & Admin)",
        "REVIEW 3 & 4 DELIVERABLE 3: TQM_PHARM_FMEA_ANALYSIS.XLSX (RPN = SEVERITY × OCCURRENCE × DETECTION)",
        FMEA_ROWS[10:],
        "Covers Purchase, Receiving, Inventory, Clinical Check, Dispensing, Billing, Delivery, Store Treasury, Branch Governance & Returns (FM-19–20).",
    )

    # 6. FMEA Risk Reduction Analytics Chart
    sl = prs.slides.add_slide(blank)
    add_header_and_bg(prs, sl, "FMEA Risk Reduction Results: Initial vs Post-Mitigation RPN", "QUANTITATIVE IMPACT OF MISTAKE-PROOFING (POKA-YOKE) CONTROLS")
    add_rounded_card(sl, Inches(0.55), Inches(1.32), Inches(8.85), Inches(5.75))
    sl.shapes.add_picture(FMEA_CHART_PNG, Inches(0.68), Inches(1.48), width=Inches(8.58))

    init_rpns = [r[6] * r[7] * r[8] for r in FMEA_ROWS]
    rev_rpns = [r[10] * r[11] * r[12] for r in FMEA_ROWS]
    avg_init, avg_rev = sum(init_rpns) / len(init_rpns), sum(rev_rpns) / len(rev_rpns)
    overall_red = (avg_init - avg_rev) / avg_init * 100.0
    high_init_cnt = sum(1 for x in init_rpns if x > 100)
    total_fm = len(FMEA_ROWS)

    add_rounded_card(sl, Inches(9.55), Inches(1.32), Inches(3.23), Inches(5.75), bg=NAVY_DARK, border=TEAL_ACCENT)
    tb_fm = sl.shapes.add_textbox(Inches(9.75), Inches(1.52), Inches(2.85), Inches(5.35))
    rewrite_textbox(tb_fm, [
        ("📉 KEY FMEA RISK METRICS", 11.2, True, RGBColor(94, 234, 212)),
        (f"• Initial Mean RPN: {avg_init:.1f}", 11.8, True, RGBColor(253, 164, 175)),
        (f"• Revised Mean RPN: {avg_rev:.1f}", 11.8, True, RGBColor(134, 239, 172)),
        (f"• Mean Risk Reduction: {overall_red:.1f}%", 11.8, True, TEXT_WHITE),
        ("• Peak Initial RPN: 250 (Penicillin allergy release — FM-01) reduced to 10 (-96%).", 9.3, False, TEAL_LIGHT),
        (f"• High-Risk Items (>100): Reduced from {high_init_cnt}/{total_fm} down to 0/{total_fm} across all 9 modules.", 9.3, False, TEXT_WHITE),
        ("• Full Excel Sheets: Failure Modes Matrix, Module Risk Summary Chart & 1–10 Rating Scales.", 9.3, False, RGBColor(253, 224, 71)),
    ])

    # 7. House of Quality (HOQ)
    sl = prs.slides.add_slide(blank)
    add_header_and_bg(prs, sl, "House of Quality (HOQ) — Quality Function Deployment Matrix", "REVIEW 3 & 4 DELIVERABLE 4: TQM_PHARM_HOUSE_OF_QUALITY_HOQ.XLSX")
    add_rounded_card(sl, Inches(0.45), Inches(1.28), Inches(12.43), Inches(5.88))
    sl.shapes.add_picture(HOQ_CHART_PNG, Inches(1.62), Inches(1.36), height=Inches(5.72))

    # 8. Final Review 1-4 Evaluation Checklist
    sl = prs.slides.add_slide(blank)
    add_header_and_bg(prs, sl, "Complete Review 1–4 Readiness & Deliverable Checklist", "FINAL QUALITY EVALUATION ALIGNMENT (AMRAPALI INSTITUTE OF TECHNOLOGY & SCIENCES)")
    n_voc = len(VOC_WHATS)
    n_how = len(TECH_HOWS)
    avg_tqm = sum(v[2] for v in VOC_WHATS) / float(n_voc)
    avg_marg = sum(v[3] for v in VOC_WHATS) / float(n_voc)
    avg_ev = sum(v[4] for v in VOC_WHATS) / float(n_voc)
    avg_rg = sum(v[5] for v in VOC_WHATS) / float(n_voc)
    avg_pap = sum(v[6] for v in VOC_WHATS) / float(n_voc)
    rows_chk = [
        ("Review 1 & 2 Corrections", "Measurable targets, Process Data Map, Role Flows, Ledger/Audit Demo, Returns FMEA & Full Forms", "✅ Verified & Complete", "TQM_Pharm_Presentation_Piyush_Bhatt.pptx"),
        ("Working GitHub Repository", "Clean project repository, live web portal, connected registers & 35 passing workflow checks", "✅ Live & Verified", GITHUB_REPO_URL),
        ("Stakeholder Excel Sheet", "10 stakeholders, automatic Power-Interest matrix, 18-row traceability & live formula counts", "✅ Ready for Review", "TQM_Pharm_Stakeholder_Analysis.xlsx"),
        ("Module-Process FMEA Excel", f"{total_fm} failure modes across 9 modules (including Returns & Returnability), initial vs revised RPN formulas & chart", f"✅ {overall_red:.1f}% Mean Drop", "TQM_Pharm_FMEA_Analysis.xlsx"),
        ("House of Quality (HOQ)", f"6-room Quality Function Deployment ({n_voc} VOCs × {n_how} HOWs), Improvement Ratios & competitor benchmark", f"✅ {avg_tqm:.1f} vs {avg_ev:.1f}/{avg_marg:.1f}/{avg_rg:.1f}/{avg_pap:.1f}", "TQM_Pharm_House_of_Quality_HOQ.xlsx"),
        ("Academic TQM Project Report", "Amrapali BBAT104 format (Cover, Roman Front Matter, Chapters 1–5, References & Appendices)", "✅ Ready to Print", "TQM_Pharm_Project_Report_Piyush_Bhatt.docx"),
    ]
    t_chk = sl.shapes.add_table(len(rows_chk) + 1, 4, Inches(0.65), Inches(1.42), Inches(12.03), Inches(5.55)).table
    for ci, w in enumerate([2.45, 5.25, 1.80, 2.53]):
        t_chk.columns[ci].width = Inches(w)
    for ci, h in enumerate(["Evaluation Criterion", "Process Scope & Academic Evidence", "Verification Status", "Deliverable / Link"]):
        c = t_chk.rows[0].cells[ci]
        c.fill.solid()
        c.fill.fore_color.rgb = NAVY_DARK
        c.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = c.text_frame.paragraphs[0]
        p.text = h
        p.alignment = PP_ALIGN.CENTER
        for r in p.runs:
            r.font.name = "Segoe UI"
            r.font.size = Pt(10)
            r.font.bold = True
            r.font.color.rgb = TEXT_WHITE
    for ri, row in enumerate(rows_chk, start=1):
        bg = RGBColor(255, 255, 255) if ri % 2 == 1 else RGBColor(248, 250, 252)
        for ci, val in enumerate(row):
            c = t_chk.rows[ri].cells[ci]
            c.fill.solid()
            c.fill.fore_color.rgb = RGBColor(220, 252, 231) if ci == 2 else bg
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = c.text_frame.paragraphs[0]
            p.text = val
            p.alignment = PP_ALIGN.CENTER if ci == 2 else PP_ALIGN.LEFT
            for r in p.runs:
                r.font.name = "Segoe UI"
                r.font.size = Pt(9.0 if ci in (1, 3) else 9.6)
                r.font.bold = (ci in (0, 2))
                r.font.color.rgb = GREEN_OK if ci == 2 else (BLUE_INFO if ci == 3 else TEXT_MAIN)

    # 9. Role-Wise Operational Process Flows (Inserted after Slide 5)
    sld_roles = prs.slides.add_slide(blank)
    add_header_and_bg(prs, sld_roles, "Role-Wise Step-by-Step Operational Process Flows (5 Core Roles)", "REVIEW 1 PROCESS COMPLETENESS: ROLE EXECUTION PIPELINES")
    role_pipes = [
        ("👑 Store Admin", NAVY_DARK, ["Login & Bank/UPI Setup", "→", "Set Payroll & Extra Bonuses", "→", "Allocate Restock Budget", "→", "Approve Offers & Z-Report"]),
        ("🩺 Pharmacist", TEAL_ACCENT, ["Review Prescription Queue", "→", "Allergy & Interaction Gate", "→", "Schedule X Dual Sign-off", "→", "Approve & Log Counseling"]),
        ("💳 Cashier", BLUE_INFO, ["Import Approved Script", "→", "First-Expiry First-Out Pick", "→", "Draft Check & Exact UPI QR", "→", "Print 1-Page Tax Invoice"]),
        ("📦 Inventory Mgr", AMBER_WARN, ["Goods Receipt & 180d Check", "→", "Pay-on-Sale Batch Ledger", "→", "Monitor 2–8°C Cold-Chain", "→", "Reorder Within Budget Cap"]),
        ("🛵 Delivery Agent", PURPLE_ACCENT, ["Accept Dispatch Route", "→", "Cold-Bag Ice Checklist", "→", "Doorstep Order Delivery", "→", "4-Digit Password Handover"]),
    ]
    for ri, (rname, rcol, steps) in enumerate(role_pipes):
        y = Inches(1.42) + ri * Inches(1.13)
        add_rounded_card(sld_roles, Inches(0.55), y, Inches(12.23), Inches(0.98), bg=CARD_BG, border=BORDER_COLOR, radius=0.03)
        pill = sld_roles.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.68), y + Inches(0.14), Inches(1.95), Inches(0.70))
        pill.fill.solid()
        pill.fill.fore_color.rgb = rcol
        pill.line.fill.background()
        rewrite_textbox(pill, [(rname, 11.5, True, TEXT_WHITE)])
        pill.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER

        box_x = Inches(2.80)
        for st in steps:
            if st == "→":
                arr = sld_roles.shapes.add_textbox(box_x, y + Inches(0.24), Inches(0.28), Inches(0.45))
                rewrite_textbox(arr, [("→", 15, True, rcol)])
                arr.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
                box_x += Inches(0.28)
            else:
                sb = add_rounded_card(sld_roles, box_x, y + Inches(0.15), Inches(2.22), Inches(0.68), bg=RGBColor(248, 250, 252), border=rcol, radius=0.05)
                rewrite_textbox(sb, [(st, 9.0, True, NAVY_DARK)])
                sb.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
                box_x += Inches(2.26)

    # 10. Connected Operational Register Map (Inserted after Slide 11)
    sld_erd = prs.slides.add_slide(blank)
    add_header_and_bg(prs, sld_erd, "Connected Pharmacy Process Data Map (26 Operational Registers)", "REVIEW 1 PROCESS DESIGN: 5 FUNCTIONAL DOMAINS & END-TO-END TRACEABILITY")
    add_rounded_card(sld_erd, Inches(0.50), Inches(1.30), Inches(12.33), Inches(5.85))
    sld_erd.shapes.add_picture(ERD_CHART_PNG, Inches(0.62), Inches(1.38), width=Inches(12.08))

    # 11. Worked Inventory Ledger & Permanent Audit Log Demo (Inserted after Slide 17)
    sld_ledger = prs.slides.add_slide(blank)
    add_header_and_bg(prs, sld_ledger, "Worked Inventory Ledger & Permanent Audit Log Demonstration", "REVIEW 1 & 2 TRACEABILITY PROOF: DOLO 650 TABLET (BATCH DOLO-1299)")
    add_rounded_card(sld_ledger, Inches(0.55), Inches(1.34), Inches(12.23), Inches(0.86), bg=NAVY_DARK, border=TEAL_ACCENT, radius=0.03)
    tb_eq = sld_ledger.shapes.add_textbox(Inches(0.75), Inches(1.42), Inches(11.83), Inches(0.70))
    rewrite_textbox(tb_eq, [
        ("LIVE WORKED BALANCING PROOF (Dolo 650 Tablet • Batch DOLO-1299):", 10, True, RGBColor(94, 234, 212)),
        ("Opening (100) + Goods Receipt (+50) + Customer Return (+2) − Counter Sale (−12) − Supplier Return (−5) − Damage (−1) ± Audit Adj (0)  =  Closing Stock (134 Units)", 11.2, True, TEXT_WHITE),
    ])

    audit_demo = [
        ("TX-INV-2026-0911", "2026-12-11 09:15:10", "Vikram Rathore (Inventory)", "Goods Receipt (GRN)", "100 → 150 (+50)", "Purchase Order PO-2026-441 MedLife Consignment"),
        ("TX-POS-2026-8841", "2026-12-11 11:04:32", "Amit Deshmukh (Cashier)", "Counter Sale (FEFO)", "150 → 138 (-12)", "Invoice INV-95428641 (Verified Script FEFO Pick)"),
        ("TX-RET-2026-1029", "2026-12-11 13:20:05", "Amit Deshmukh (Cashier)", "Customer Return", "138 → 140 (+2)", "Credit Note RET-4091 (Unopened Sealed Strip)"),
        ("TX-SUP-2026-0412", "2026-12-11 15:40:18", "Vikram Rathore (Inventory)", "Supplier Return", "140 → 135 (-5)", "Short-Expiry Exchange Credit to Distributor"),
        ("TX-DMG-2026-0087", "2026-12-11 17:12:44", "Vikram Rathore (Inventory)", "Damage Write-Off", "135 → 134 (-1)", "Crushed Blister Quarantined During Rack Check"),
        ("TX-AUD-2026-9902", "2026-12-11 19:00:00", "Dr. Rajesh Kulkarni (Admin)", "Z-Report Closure", "₹0.00 Variance", "Daily Z-Report & Closing Balance Verified (134)"),
    ]
    tbl_l = sld_ledger.shapes.add_table(len(audit_demo) + 1, 6, Inches(0.55), Inches(2.34), Inches(12.23), Inches(4.52)).table
    for ci, w in enumerate([1.72, 1.78, 2.15, 1.65, 1.55, 3.38]):
        tbl_l.columns[ci].width = Inches(w)
    for ci, h in enumerate(["Transaction ID", "Date & Time", "Authorized User & Role", "Process Action", "Old → New Stock", "Reason / Document Reference"]):
        c = tbl_l.rows[0].cells[ci]
        c.fill.solid()
        c.fill.fore_color.rgb = TEAL_ACCENT
        c.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = c.text_frame.paragraphs[0]
        p.text = h
        p.alignment = PP_ALIGN.CENTER
        for r in p.runs:
            r.font.name = "Segoe UI"
            r.font.size = Pt(9.3)
            r.font.bold = True
            r.font.color.rgb = TEXT_WHITE
    for ri, row in enumerate(audit_demo, start=1):
        bg = RGBColor(255, 255, 255) if ri % 2 == 1 else RGBColor(248, 250, 252)
        for ci, val in enumerate(row):
            c = tbl_l.rows[ri].cells[ci]
            c.fill.solid()
            c.fill.fore_color.rgb = bg
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = c.text_frame.paragraphs[0]
            p.text = val
            p.alignment = PP_ALIGN.CENTER if ci in (0, 1, 3, 4) else PP_ALIGN.LEFT
            for r in p.runs:
                r.font.name = "Segoe UI"
                r.font.size = Pt(8.8)
                r.font.bold = (ci in (0, 3, 4))
                r.font.color.rgb = NAVY_DARK if ci in (0, 3) else (TEAL_ACCENT if ci == 4 else TEXT_MAIN)

    sldIdLst = prs.slides._sldIdLst
    all_els = [el for el in sldIdLst]
    ordered = (
        all_els[0:5]        # 1..5
        + [all_els[33]]     # 6: Role-Wise Operational Process Flows
        + all_els[5:11]     # 7..12
        + [all_els[34]]     # 13: Connected Pharmacy Process Data Map (26 Registers)
        + all_els[11:17]    # 14..19
        + [all_els[35]]     # 20: Worked Inventory Ledger & Audit Log Demo
        + all_els[17:24]    # 21..27
        + all_els[25:33]    # 28..35 (Review 3 & 4 Deliverables, Charts, HOQ, Checklist)
        + [all_els[24]]     # 36: Thank You
    )
    for el in all_els:
        sldIdLst.remove(el)
    for el in ordered:
        sldIdLst.append(el)


def main():
    print("[1/5] Generating Process-Oriented Stakeholder Excel Sheet...")
    build_stakeholder_workbook()

    print("[2/5] Generating Process-Oriented Module-Process FMEA Excel Sheet...")
    build_fmea_workbook()

    print("[3/5] Generating Process-Oriented House of Quality (HOQ) Excel Sheet...")
    build_hoq_workbook()

    print("[4/5] Rendering clean TQM process visual charts...")
    build_power_interest_chart()
    build_fmea_chart()
    build_hoq_diagram()
    build_erd_diagram()

    print("[5/5] Building clean 36-slide TQM presentation...")
    raw_bytes = subprocess.check_output(
        [r"C:\Program Files\Git\cmd\git.exe", "show", "dbb5296:TQM_Pharm_Presentation_Piyush_Bhatt.pptx"],
        cwd=BASE_DIR,
    )
    with open(PPTX_PATH, "wb") as f:
        f.write(raw_bytes)
    prs = Presentation(PPTX_PATH)
    apply_review1_2_fixes(prs)
    add_review3_4_slides(prs)
    prs.save(PPTX_PATH)
    print(f"DONE: {len(prs.slides)} clean TQM process-oriented slides saved to {PPTX_PATH}")


if __name__ == "__main__":
    main()
