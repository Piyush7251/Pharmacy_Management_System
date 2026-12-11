"""
TQM Pharm Enterprise — Review 3 & Review 4 Complete Deliverables Generator.
Author: Piyush Bhatt (Amrapali University)

Generates & updates all required artifacts in one reproducible build:
1. TQM_Pharm_Stakeholder_Analysis.xlsx  (Stakeholder Register, Power-Interest Quadrants, Traceability, Summary)
2. TQM_Pharm_FMEA_Analysis.xlsx         (Module-Process FMEA with Initial/Revised RPN formulas + Module Summary)
3. TQM_Pharm_House_of_Quality_HOQ.xlsx  (Complete 6-Room QFD House of Quality Matrix + Technical Targets)
4. TQM_Pharm_Presentation_Piyush_Bhatt.pptx (Incorporates Review 1 & 2 fixes + 8 new Review 3 & 4 slides)
"""

import os
import sys
import copy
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
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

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
# SHARED CANONICAL DATA MODELS (SINGLE SOURCE OF TRUTH FOR EXCEL, CHARTS & PPT)
# ==============================================================================

STAKEHOLDERS = [
    {
        "id": "STK-01",
        "name": "Patient / Customer",
        "short": "Patient /\nCustomer",
        "category": "External — End Consumer",
        "role_type": "Care Recipient",
        "power": 3,
        "interest": 5,
        "pos": (2.5, 4.7),
        "needs": "Allergy-safe genuine medicines, zero expired batches, transparent discounts, single-page GST invoice, instant UPI QR checkout, doorstep OTP safety.",
        "srs": "FR-CLI-01, FR-INV-02, FR-POS-02, FR-DEL-01",
        "modules": "Clinical Station (CDSS), Cashier POS, Delivery Fleet",
        "gate": "CDSS Hard-Stop Shield, FEFO Expiry Lock, 4-Digit Delivery OTP",
        "cadence": "Continuous at Dispensing, POS Checkout & Delivery Handover",
    },
    {
        "id": "STK-02",
        "name": "Clinical Pharmacist",
        "short": "Clinical\nPharmacist",
        "category": "Internal — Clinical Ops",
        "role_type": "Safety Gatekeeper",
        "power": 5,
        "interest": 5,
        "pos": (4.65, 4.75),
        "needs": "Fast eRx queue review, instant Penicillin/NSAID allergy & DDI alerts, dual-PIN Schedule X narcotic register, ADR Pharmacovigilance & MTM log.",
        "srs": "FR-CLI-02, FR-CLI-03, FR-CLI-04, FR-ADR-01",
        "modules": "Clinical Station & CDSS, ADR & MTM Counseling",
        "gate": "Dual-Signoff Poka-Yoke Lock + 4-Digit Pharmacist PIN",
        "cadence": "Real-time clinical terminal alerts & shift sign-off",
    },
    {
        "id": "STK-03",
        "name": "Store Admin (HQ)",
        "short": "Store Admin\n(HQ)",
        "category": "Internal — Store Mgmt",
        "role_type": "Executive Decision Maker",
        "power": 5,
        "interest": 5,
        "pos": (4.65, 4.25),
        "needs": "Bank/UPI QR setup, discount governance, staff salary & extra bonus payroll (Paid/Unpaid), restock budget caps, Daily Z-Report, Money Flow P&L.",
        "srs": "FR-ADM-01..07, FR-TRES-01..04",
        "modules": "Store Admin HQ, Bank/UPI Setup, Restock Budget, Payroll, Money Flow P&L",
        "gate": "RBAC Treasury Lock + Blind Cash Z-Report Variance Check + Audit Log",
        "cadence": "Daily EOD Z-Report, Weekly Payroll Review & Monthly P&L",
    },
    {
        "id": "STK-04",
        "name": "Super Admin (SaaS Owner)",
        "short": "Super Admin\n(SaaS)",
        "category": "Internal — Platform Owner",
        "role_type": "Multi-Tenant Vendor",
        "power": 5,
        "interest": 4,
        "pos": (4.7, 3.6),
        "needs": "Sell & onboard external pharmacies, issue license keys, remote activate/suspend tenants, monitor network MRR & feature-flag matrix.",
        "srs": "FR-SAAS-01..04, FR-GOV-01",
        "modules": "Super Admin Multi-Pharmacy SaaS Command & Feature Matrix",
        "gate": "Master Flagship PHM-001 Protection + Super-Admin Only RBAC",
        "cadence": "Real-time SaaS MRR & client provisioning monitoring",
    },
    {
        "id": "STK-05",
        "name": "Cashier (POS Clerk)",
        "short": "Cashier\n(POS)",
        "category": "Internal — Front Desk",
        "role_type": "Billing Operator",
        "power": 3,
        "interest": 4,
        "pos": (2.55, 3.95),
        "needs": "1-Click Rx cart import, auto FEFO batch pick, dynamic exact-amount UPI QR, Draft Bill Edit/Cancel before Done, clean 1-page thermal print.",
        "srs": "FR-POS-01..06",
        "modules": "Cashier POS Terminal, Draft Review & Split Tender Checkout",
        "gate": "Pre-commit Stock Ceiling Check + Draft Gate before Stock Deduction",
        "cadence": "Every transaction + Shift-end Z-Report till balancing",
    },
    {
        "id": "STK-06",
        "name": "Inventory Manager",
        "short": "Inventory\nManager",
        "category": "Internal — Supply Chain",
        "role_type": "Warehouse Controller",
        "power": 4,
        "interest": 4,
        "pos": (3.85, 3.95),
        "needs": "FEFO expiry color badges, Store Admin Restock Allowance guardrails, auto-ROP draft POs, Pay-on-Sale GRN inwarding, 2-8°C IoT alerts.",
        "srs": "FR-INV-01..06, FR-BUDG-01",
        "modules": "Inventory & FEFO Vault, Cold-Chain IoT, Auto-PO Replenishment",
        "gate": "180-Day Shelf-Life Rejection + Restock Budget Cap + Quarantine Lock",
        "cadence": "Daily morning low-stock scan & GRN dock verification",
    },
    {
        "id": "STK-07",
        "name": "Delivery Fleet Agent",
        "short": "Delivery\nAgent",
        "category": "Internal — Last-Mile",
        "role_type": "Logistics Rider",
        "power": 2,
        "interest": 4,
        "pos": (1.55, 3.7),
        "needs": "Clear Kanban delivery board, insulated cold-bag pre-dispatch checklist, phone/address navigation, 4-digit OTP electronic Proof-of-Delivery.",
        "srs": "FR-DEL-01..04",
        "modules": "Delivery Fleet Kanban & e-POD Portal",
        "gate": "Cold-Bag Checklist + 4-Digit SMS OTP Lock",
        "cadence": "Per dispatched order & route closure",
    },
    {
        "id": "STK-08",
        "name": "Pharma Wholesaler / Supplier",
        "short": "Pharma\nWholesaler",
        "category": "External — Vendor",
        "role_type": "Consignment Partner",
        "power": 3,
        "interest": 2,
        "pos": (3.25, 2.2),
        "needs": "Accurate PO dispatch, transparent Pay-on-Sale unit tracking, timely settlement vouchers without return disputes.",
        "srs": "FR-SUP-01..03",
        "modules": "Supplier Consignment Ledger & Settlement Engine",
        "gate": "Automated Sales-Linked Liability Deduction & Payout Ref ID",
        "cadence": "Weekly consignment settlement & PO cycle",
    },
    {
        "id": "STK-09",
        "name": "State Drug Inspector (CDSCO)",
        "short": "Drug Inspector\n(CDSCO)",
        "category": "External — Regulator",
        "role_type": "Statutory Authority",
        "power": 5,
        "interest": 2,
        "pos": (4.65, 2.0),
        "needs": "Schedule H1/X narcotic dual-PIN register with Doctor DMC Reg No, cold-chain 2-8°C audit history, 21 CFR Part 11 CSV audit export.",
        "srs": "FR-CLI-03, FR-INV-05, FR-AUD-01, NFR-04",
        "modules": "Narcotic Register, Cold-Chain Telemetry, Audit Log & CSV Export",
        "gate": "Append-Only Immutable Audit Stream + 1-Click Inspector CSV",
        "cadence": "Unannounced statutory inspection / Quarterly compliance audit",
    },
    {
        "id": "STK-10",
        "name": "GST & Chartered Tax Auditor",
        "short": "GST / Tax\nAuditor",
        "category": "External — Compliance",
        "role_type": "Financial Reviewer",
        "power": 4,
        "interest": 2,
        "pos": (4.1, 2.55),
        "needs": "Accurate CGST 6% / SGST 6% invoice split, Daily Z-Report cash/UPI/card totals, employee payroll & P&L cash-flow ledger.",
        "srs": "FR-POS-05, FR-ADM-01, FR-FIN-01",
        "modules": "GST Tax Invoice, Z-Report Archive, Money Flow & P&L Ledger",
        "gate": "Closed Shift Z-Report Lock + Unified Inflow/Outflow Reconciliation",
        "cadence": "Monthly GST filing & Financial Year-End Audit",
    },
]

TRACEABILITY_ROWS = [
    ("TR-01", "Patient / Customer", "Prevent allergic drug dispensing", "FR-CLI-01", "Clinical Station & CDSS", "patients, prescriptions", "checkAllergiesAndDDI() Hard-Stop", "test_08_prescription_lifecycle"),
    ("TR-02", "Clinical Pharmacist", "Catch toxic drug-drug interactions", "FR-CLI-02", "CDSS Safety Shield", "prescriptions, clinical_interventions", "DDI severity alert & MTM log", "test_23_clinical_pharmacist_expanded_capabilities"),
    ("TR-03", "State Drug Inspector", "Enforce Schedule X narcotic accountability", "FR-CLI-03", "Narcotic Register", "narcotic_register", "Doctor DMC + Pharmacist 4-digit PIN", "test_11_narcotic_record"),
    ("TR-04", "Patient / Cashier", "Never dispense expired medicine batches", "FR-INV-02", "Inventory FEFO & POS", "medicines", "FEFO nearest-expiry sort + expired lock", "test_04_medicines_catalog_and_stock"),
    ("TR-05", "Inventory Manager", "Maintain 2-8°C cold-chain potency", "FR-INV-05", "Cold-Chain IoT Telemetry", "temperature_logs", "2-8°C threshold excursion alarm", "test_12_cold_chain_telemetry"),
    ("TR-06", "Inventory Manager", "Control restock spending within budget", "FR-BUDG-01", "Restock Allowance Gate", "restock_budget, restock_budget_logs", "generate_auto_reorder_po() budget cap", "test_30_admin_treasury_payroll_budget_and_upi_qr"),
    ("TR-07", "Cashier / Patient", "Edit or cancel unpaid bills cleanly", "FR-POS-03", "Cashier Draft Preview", "invoices (staged pre-commit)", "editPendingBill() / cancelPendingBill()", "test_27_billing_draft_edit_cancel_controls"),
    ("TR-08", "Store Admin / Cashier", "Collect exact bill via custom Bank UPI QR", "FR-POS-02", "Bank/UPI Setup & Draft QR", "pharmacy_bank_config", "Dynamic upi://pay?am=... QR (no print)", "test_30_admin_treasury_payroll_budget_and_upi_qr"),
    ("TR-09", "Cashier / Patient", "Print crisp 1-page GST tax receipt", "FR-POS-05", "Receipt Modal & Print CSS", "invoices", "@media print body.modal-open static flow", "test_30_admin_treasury_payroll_budget_and_upi_qr"),
    ("TR-10", "Store Admin / Cashier", "Apply role-governed store discounts", "FR-DISC-01", "Discounts & Offers Engine", "discount_campaigns", "Admin-only create/delete + Schedule X block", "test_26_pharmacy_discount_governance"),
    ("TR-11", "Delivery Fleet / Patient", "Guarantee verified doorstep delivery", "FR-DEL-04", "Delivery Kanban & e-POD", "delivery_orders", "Cold-bag checklist + 4-digit OTP lock", "test_10_delivery_dispatch_and_otp"),
    ("TR-12", "Pharma Wholesaler", "Settle Pay-on-Sale stock accurately", "FR-SUP-02", "Consignment Settlements", "consignment_batches, supplier_payouts", "Sales-linked liability & payout ledger", "test_19_consignment_pay_on_sale_and_supplier_settlement"),
    ("TR-13", "Store Admin", "Track employee salaries, bonuses & Paid status", "FR-TRES-02", "Payroll & Bonuses HQ", "staff_payroll", "update_staff_payroll + Paid/Unpaid toggle", "test_30_admin_treasury_payroll_budget_and_upi_qr"),
    ("TR-14", "Store Admin / Tax Auditor", "Analyze cash/UPI inflows vs payroll/restock outflows", "FR-TRES-04", "Money Flow & P&L Analysis", "invoices, sales_returns, staff_payroll, supplier_payouts", "get_money_flow_analysis() unified ledger", "test_30_admin_treasury_payroll_budget_and_upi_qr"),
    ("TR-15", "Super Admin (SaaS)", "License & manage multiple external pharmacies", "FR-SAAS-01", "Super Admin SaaS Console", "pharmacy_tenants, system_features", "Tenant onboarding, MRR & suspend switch", "test_28_super_admin_multi_pharmacy_saas"),
    ("TR-16", "Store Admin / Auditor", "Zero cash variance & immutable event log", "FR-ADM-01", "Z-Report & Audit Trail", "z_reports, audit_logs, active_sessions", "Z-Report math check + append-only CSV", "test_17_daily_z_report_and_cash_reconciliation"),
]

# 18 comprehensive FMEA rows mapped to all 8 core modules & processes
# Columns: ID, Module, ProcessStep, FailureMode, Effect, Cause, S, O, D, ExistingControl, RevisedS, RevisedO, RevisedD, TestRef
FMEA_ROWS = [
    ("FM-01", "Clinical Station & CDSS", "e-Prescription Allergy Check",
     "Dispensing contraindicated drug (e.g. Penicillin) to allergic patient",
     "Fatal anaphylactic reaction / clinical liability",
     "Pharmacist overlooks patient allergy card during rush hours",
     10, 5, 5, "CDSS Hard-Stop Allergy Shield + Patient EHR cross-check locks checkout", 10, 1, 1, "test_08"),
    ("FM-02", "Clinical Station & CDSS", "Drug-Drug Interaction Screening",
     "Co-dispensing high-risk interacting molecules (e.g. Warfarin + Aspirin)",
     "Severe internal bleeding or therapeutic toxicity",
     "Manual memory reliance without automated salt matrix lookup",
     9, 5, 4, "Automated CDSS DDI Warning Modal & Clinical MTM Intervention Log", 9, 1, 2, "test_23"),
    ("FM-03", "Clinical Station & CDSS", "Schedule X NDPS Dispensing",
     "Unverified / duplicate sedative dispensation without doctor registration",
     "CDSCO regulatory penalty & pharmacy license suspension",
     "Paper register skipped or forged prescription slip",
     9, 4, 5, "Mandatory Doctor DMC Reg No + Pharmacist 4-Digit Dual PIN Gate", 9, 1, 1, "test_11"),

    ("FM-04", "Cashier POS & Express Billing", "Medicine Batch Checkout & Picking",
     "Selling expired stock or wrong-expiry lot over counter",
     "Patient poisoning, ineffective therapy & Drugs Act prosecution",
     "Manual shelf grab without verifying expiry timestamps",
     10, 4, 4, "Algorithmic FEFO Auto-Batch Picker + Hard Checkout Lock on Expired SKUs", 10, 1, 1, "test_04"),
    ("FM-05", "Cashier POS & Express Billing", "Invoice Modification & Cart Billing",
     "Unwanted stock deduction from premature click before customer pays",
     "Inventory distortion & false revenue in daily till",
     "Legacy POS commits invoice immediately upon payment button press",
     6, 6, 4, "Draft Bill Preview Modal with Edit Bill & Cancel Bill before Print/Done", 6, 1, 2, "test_27"),
    ("FM-06", "Cashier POS & Express Billing", "Dynamic UPI / QR Payment Collection",
     "Customer types wrong UPI amount (e.g. ₹10 instead of ₹100) or wrong payee",
     "Silent revenue leakage & payment settlement mismatch",
     "Static printed desk QR sticker requires manual customer amount entry",
     7, 6, 4, "Dynamic Exact-Amount UPI QR (upi://pay?am=exact) bound to Admin Bank/UPI", 7, 1, 1, "test_30"),
    ("FM-07", "Cashier POS & Express Billing", "GST Invoice Printing & Customer Copy",
     "Duplicate 2-page print layout / UPI QR printed onto finalized customer bill",
     "Paper wastage, slow counter throughput & customer confusion",
     "Fixed modal CSS repeats across background overflow pages during @media print",
     4, 7, 3, "isDraft-only QR gate + @media print body.modal-open single-page layout", 4, 1, 1, "test_30"),

    ("FM-08", "Inventory & FEFO Supply Hub", "Goods Receipt Note (GRN) Inwarding",
     "Accepting short-expiry (<180 days) or damaged supplier shipment",
     "Unsellable dead-stock write-off & capital erosion",
     "Superficial dock count without digital expiry validation",
     8, 5, 4, "GRN Validator rejects <180d expiry + Batch Quarantine workflow", 8, 1, 2, "test_25"),
    ("FM-09", "Inventory & FEFO Supply Hub", "Auto-Reorder PO & Restock Spend",
     "Overspending working capital on unapproved bulk purchase orders",
     "Cash-flow crunch & vendor payment default risk",
     "Inventory clerk creates POs with no Store Admin budget ceiling",
     7, 5, 4, "Store Admin Restock Allowance cap blocks POs exceeding remaining balance", 7, 1, 1, "test_30"),
    ("FM-10", "Inventory & FEFO Supply Hub", "Perpetual Ledger Stock Accuracy",
     "Qty > Available Stock sale / negative inventory drift",
     "Phantom stock mismatch between physical rack and ERP ledger",
     "Concurrent terminal checkouts without atomic pre-commit check",
     7, 5, 3, "SQLite ACID Transaction + Pre-Commit Stock Balance Assert + Audit Log", 7, 1, 1, "test_09"),

    ("FM-11", "Cold-Chain IoT Telemetry", "2-8°C Vaccine & Insulin Refrigeration",
     "Thermal excursion (>8.0°C or <2.0°C) denatures biologics unnoticed",
     "Loss of insulin/vaccine potency & high-value batch spoilage",
     "Overnight power fluctuation or refrigerator door ajar",
     9, 4, 4, "24/7 IoT Chamber Telemetry Log + Visual/Audible Spike Alarm & Lockout", 9, 1, 2, "test_12"),

    ("FM-12", "Delivery Fleet & e-POD", "Last-Mile Cold-Bag Dispatch",
     "Thermolabile medicines sent without insulated ice-pack checklist",
     "Drug degradation in summer transit temperatures",
     "Rider skips cold-bag verification to rush multi-stop route",
     8, 4, 4, "Mandatory Cold-Bag Pre-Dispatch Checklist before Kanban Transit Advance", 8, 1, 2, "test_10"),
    ("FM-13", "Delivery Fleet & e-POD", "Customer Doorstep Handover Proof",
     "Customer disputes delivery or rider hands order to wrong recipient",
     "Financial loss, narcotics misdelivery & customer complaint",
     "Paper signature without real-time OTP confirmation",
     7, 5, 4, "Mandatory 4-Digit SMS OTP e-POD Verification locking 'Delivered' state", 7, 1, 1, "test_10"),

    ("FM-14", "Store Admin HQ & Treasury", "Employee Salary, Bonus & Paid Tracking",
     "Duplicate salary payout or missed festival/performance bonus credit",
     "Payroll overspend, employee disputes & inaccurate P&L statements",
     "Ad-hoc Excel/notebook salary tracking separate from store cash ledger",
     6, 5, 4, "Store Admin Payroll & Bonuses HQ with Paid/Unpaid lock + Audit Trail", 6, 1, 1, "test_30"),
    ("FM-15", "Store Admin HQ & Treasury", "Daily Z-Report & Money Flow P&L",
     "Unaccounted cash till shrinkage or missed refund/payout outflow",
     "Financial discrepancy during tax audit & owner profit blindness",
     "Blind end-of-day drawer estimation without refund/payroll deductions",
     7, 5, 4, "Z-Report Mathematical Reconciliation + Unified Money Flow P&L Ledger", 7, 1, 1, "test_17"),
    ("FM-16", "Store Admin HQ & Treasury", "Promotional Discount Governance",
     "Unauthorized cashier discounts or illegal discounting on Schedule X drugs",
     "Margin erosion & statutory compliance breach",
     "Untracked flat counter overrides by front-desk cashiers",
     6, 5, 4, "Admin-Only Discount Governance + Mandatory Author Attribution + Sched-X Block", 6, 1, 1, "test_26"),

    ("FM-17", "Super Admin SaaS Governance", "Multi-Tenant Client Pharmacy Licensing",
     "Unauthorized deletion of flagship store or tenant billing mismatch",
     "SaaS revenue corruption & accidental service outage",
     "Lack of tenant lifecycle states & RBAC isolation between stores",
     8, 3, 4, "Super-Admin Only RBAC + Flagship PHM-001 Lock + Remote Suspend Switch", 8, 1, 1, "test_28"),

    ("FM-18", "Database & Security Core", "Authentication, RBAC & Data Recovery",
     "Privilege escalation or unrecoverable DB corruption after crash",
     "Unauthorized treasury edits or permanent billing/Rx data loss",
     "Plaintext passwords, unvalidated inputs & missing SQLite snapshots",
     9, 3, 4, "SHA-256 Passwords, Typed RPC Validators, Role Guards & Automated DB Backups", 9, 1, 1, "test_16"),

    ("FM-19", "Returns, Refunds & Credit Notes", "Customer Return & Credit Settlement",
     "Unverified / duplicate customer return or restocking tampered seal batch",
     "Fraudulent cash refund outflow & contaminated return stock resale",
     "Manual return slips not linked to original POS invoice ID & batch seal",
     7, 5, 4, "Invoice-Linked Credit Note Return + Mandatory Restock/Damage Flag + Audit Log", 7, 1, 1, "test_25"),
]

# House of Quality (QFD) Canonical Data
VOC_WHATS = [
    ("Zero Allergy & Drug Interaction Defects", 5, 5, 2, 3),
    ("Expiry-Free FEFO Inventory & Cold-Chain Safety", 5, 5, 2, 3),
    ("Fast Checkout, Edit/Cancel Draft & Exact UPI QR", 5, 5, 1, 3),
    ("Clean 1-Page GST Receipt & Clear Discount Rules", 4, 5, 2, 3),
    ("Restock Budget Control & Pay-on-Sale Accounting", 4, 5, 1, 2),
    ("Staff Payroll, Bonus & Unified Money Flow P&L", 4, 5, 1, 2),
    ("Verified Cold-Bag Home Delivery with 4-Digit OTP", 4, 5, 1, 2),
    ("Strict CDSCO Schedule X & Immutable Audit Trail", 5, 5, 2, 3),
    ("Multi-Pharmacy SaaS Licensing & Feature Flags", 4, 5, 1, 1),
    ("Responsive Desktop, Web & Mobile UX Parity", 4, 5, 1, 3),
]  # (Requirement, Weight 1-5, TQM Score 1-5, Paper Score, Legacy POS Score)

TECH_HOWS = [
    ("CDSS Allergy & DDI Hard-Stop Engine", "↑ Maximize", "0 false releases; <50ms scan"),
    ("FEFO Batch Sort & 180d GRN Lock", "↑ Maximize", "100% earliest-expiry auto-pick"),
    ("2-8°C IoT Telemetry & Spike Alarms", "◎ Target", "Maintain 2.0°C–8.0°C ±0.5°C"),
    ("Draft Bill Gate + 1-Page Print CSS", "↑ Maximize", "0 premature cuts; 1-page print"),
    ("Dynamic Bank-Bound UPI QR Engine", "↑ Maximize", "100% exact-amount deep-links"),
    ("Restock Budget Cap & Consign Ledger", "◎ Target", "Remaining budget >= ₹0 at PO"),
    ("Payroll, Bonuses & P&L Cash Engine", "↑ Maximize", "100% Paid/Unpaid + P&L sync"),
    ("Schedule X Dual-PIN & 21CFR11 Audit", "↑ Maximize", "100% append-only traceability"),
    ("Multi-Tenant SaaS & RBAC Matrix", "↑ Maximize", "6 isolated roles; 0 escalation"),
    ("3-Platform Sync & 31-Test Suite", "↑ Maximize", "100% SHA parity; 31/31 tests pass"),
]

# 10x10 Relationship matrix: 9=Strong(●), 3=Moderate(○), 1=Weak(△), 0=None
HOQ_REL = [
    [9, 1, 0, 0, 0, 0, 0, 3, 1, 3],  # Zero Allergy & DDI
    [3, 9, 9, 0, 0, 3, 0, 3, 0, 3],  # FEFO & Cold-Chain
    [1, 3, 0, 9, 9, 0, 0, 1, 1, 3],  # Fast Checkout, Draft, UPI QR
    [0, 1, 0, 9, 3, 0, 1, 3, 3, 3],  # 1-Page Receipt & Discounts
    [0, 3, 0, 0, 0, 9, 9, 1, 3, 3],  # Restock Budget & Consignment
    [0, 0, 0, 0, 3, 3, 9, 3, 3, 3],  # Payroll, Bonuses & P&L
    [0, 1, 9, 1, 0, 0, 0, 3, 1, 3],  # Cold-Bag Delivery & OTP
    [3, 1, 3, 0, 0, 0, 1, 9, 9, 3],  # Schedule X & Audit
    [0, 0, 0, 0, 1, 1, 1, 3, 9, 9],  # Multi-Pharmacy SaaS
    [0, 0, 0, 3, 3, 0, 1, 0, 3, 9],  # Desktop/Web/Mobile Parity
]

# Roof correlation matrix (upper triangle pairs (i, j): "++" strong pos, "+" pos, "-" tradeoff)
HOQ_ROOF = {
    (0, 1): "+",
    (0, 7): "++",
    (1, 2): "+",
    (1, 5): "++",
    (3, 4): "++",
    (3, 9): "+",
    (4, 6): "++",
    (5, 6): "++",
    (7, 8): "++",
    (8, 9): "++",
    (2, 9): "+",
    (0, 3): "-",  # Speed vs additional safety prompts
}


# ==============================================================================
# EXCEL STYLING HELPERS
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
    c1.font = Font(name="Segoe UI", size=14, bold=True, color="FFFFFF")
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
    ws.row_dimensions[row_idx].height = 28
    for col_idx, h in enumerate(headers, start=1):
        cell = ws.cell(row=row_idx, column=col_idx, value=h)
        cell.font = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor=fill_hex)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = CELL_BORDER


# ==============================================================================
# 1. GENERATE STAKEHOLDER EXCEL SHEET
# ==============================================================================

def build_stakeholder_workbook():
    wb = openpyxl.Workbook()

    # --- Sheet 1: Stakeholder Register ---
    ws = wb.active
    ws.title = "Stakeholder Register"
    ws.views.sheetView[0].showGridLines = True

    style_title_banner(
        ws,
        12,
        "TQM PHARM ENTERPRISE — STAKEHOLDER REGISTER & POWER-INTEREST MATRIX",
        f"Amrapali University • Project Review 3 & 4 Deliverable | Author: Piyush Bhatt | Repo: {GITHUB_REPO_URL}",
    )

    headers = [
        "ID", "Stakeholder Persona", "Category", "Role in Ecosystem",
        "Power (1-5)", "Interest (1-5)", "Engagement Quadrant", "Priority Tier",
        "Real-World Needs & Pain Points", "SRS Requirement IDs", "System Modules", "TQM Quality Gate & Cadence",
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
            s["needs"], s["srs"], s["modules"], f"{s['gate']} ({s['cadence']})",
        ]
        ws.row_dimensions[idx].height = 42
        for c_i, val in enumerate(vals, start=1):
            cell = ws.cell(row=idx, column=c_i, value=val)
            cell.font = Font(name="Segoe UI", size=9.5, bold=(c_i in (1, 2, 7)))
            cell.fill = row_fill
            cell.border = CELL_BORDER
            if c_i in (1, 5, 6, 7, 8):
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)

        # Color-highlight Quadrant & Priority based on known coordinates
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

    widths = [9, 24, 21, 20, 12, 12, 19, 14, 42, 22, 30, 38]
    for ci, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(ci)].width = w
    ws.freeze_panes = "A5"

    # --- Sheet 2: Requirements Traceability ---
    ws2 = wb.create_sheet("Requirements Traceability")
    style_title_banner(
        ws2,
        8,
        "END-TO-END STAKEHOLDER TO CODE & UNIT TEST TRACEABILITY MATRIX",
        "Maps every Layman Stakeholder Need -> SRS Requirement -> Module -> SQLite Schema (26 tables) -> Unit Test Case (tests/test_all_features.py)",
    )
    t_headers = [
        "Trace ID", "Stakeholder", "Real-World Need", "SRS ID",
        "Implemented Module", "SQLite Tables Used", "Poka-Yoke Engineering Control", "Automated Test Proof",
    ]
    style_header_row(ws2, 4, t_headers, fill_hex=TEAL_HEX)
    for idx, row in enumerate(TRACEABILITY_ROWS, start=5):
        ws2.row_dimensions[idx].height = 30
        r_fill = PatternFill("solid", fgColor="FFFFFF" if idx % 2 == 1 else ALT_ROW_HEX)
        for c_i, val in enumerate(row, start=1):
            c = ws2.cell(row=idx, column=c_i, value=val)
            c.font = Font(name="Segoe UI", size=9.5, bold=(c_i in (1, 4)))
            c.fill = r_fill
            c.border = CELL_BORDER
            c.alignment = Alignment(horizontal="center" if c_i in (1, 4) else "left", vertical="center", wrap_text=True)

    for ci, w in enumerate([10, 22, 34, 12, 26, 28, 34, 34], start=1):
        ws2.column_dimensions[get_column_letter(ci)].width = w
    ws2.freeze_panes = "A5"

    # --- Sheet 3: Executive Summary ---
    ws3 = wb.create_sheet("Executive Summary")
    style_title_banner(
        ws3,
        4,
        "STAKEHOLDER GOVERNANCE SUMMARY METRICS (LIVE FORMULAS)",
        "Auto-calculated distribution across Power-Interest Quadrants and Priority Tiers.",
    )
    style_header_row(ws3, 4, ["Metric Category", "Segment", "Stakeholder Count", "Governance Strategy"], fill_hex=NAVY_HEX)

    last_r = 4 + len(STAKEHOLDERS)
    summary_rows = [
        ("Total Scope", "All Mapped Stakeholders", f"=COUNTA('Stakeholder Register'!A5:A{last_r})", "Complete coverage across Patients, Staff, Vendors & Regulators"),
        ("Quadrant (High P, High I)", "Manage Closely", f"=COUNTIF('Stakeholder Register'!G5:G{last_r},\"Manage Closely\")", "Continuous live UI feedback, daily reviews & hard RBAC gates"),
        ("Quadrant (High P, Low I)", "Keep Satisfied", f"=COUNTIF('Stakeholder Register'!G5:G{last_r},\"Keep Satisfied\")", "Audit-ready CSV compliance exports (CDSCO, GST, SaaS SLAs)"),
        ("Quadrant (Low P, High I)", "Keep Informed", f"=COUNTIF('Stakeholder Register'!G5:G{last_r},\"Keep Informed\")", "Guided workflows, exact UPI QR prompts, OTP proof & 1-page receipts"),
        ("Quadrant (Low P, Low I)", "Monitor", f"=COUNTIF('Stakeholder Register'!G5:G{last_r},\"Monitor\")", "Automated Pay-on-Sale weekly settlement vouchers"),
        ("Average Engagement", "Mean Power Score (1-5)", f"=AVERAGE('Stakeholder Register'!E5:E{last_r})", "High institutional authority across Clinical, Admin & Regulatory roles"),
        ("Average Engagement", "Mean Interest Score (1-5)", f"=AVERAGE('Stakeholder Register'!F5:F{last_r})", "Strong daily operational dependence on ERP accuracy"),
    ]
    for idx, sr in enumerate(summary_rows, start=5):
        ws3.row_dimensions[idx].height = 24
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


# ==============================================================================
# 2. GENERATE MODULE-PROCESS FMEA EXCEL WORKBOOK
# ==============================================================================

def build_fmea_workbook():
    wb = openpyxl.Workbook()

    # --- Sheet 1: Module-Process FMEA ---
    ws = wb.active
    ws.title = "Module-Process FMEA"
    style_title_banner(
        ws,
        17,
        "TQM PHARM ENTERPRISE — MODULE & PROCESS FMEA WITH CALCULATED RPN (INITIAL vs POST-MITIGATION)",
        "RPN = Severity (S) × Occurrence (O) × Detection (D). Formula-driven workbook mapping 19 failure modes across all 9 modules.",
    )

    headers = [
        "FMEA ID", "Project Module", "Sub-Process / Stage", "Potential Failure Mode",
        "Potential Clinical / Business Effect", "Root Cause",
        "Init Sev (S)", "Init Occ (O)", "Init Det (D)", "Initial RPN", "Initial Risk Tier",
        "Rev Sev (S')", "Rev Occ (O')", "Rev Det (D')", "Revised RPN", "% Risk Reduction",
        "Implemented TQM Poka-Yoke Control & Unit Test",
    ]
    style_header_row(ws, 4, headers, fill_hex=NAVY_HEX)

    for idx, r in enumerate(FMEA_ROWS, start=5):
        fid, mod, proc, mode, eff, cause, s, o, d, ctrl, rs, ro, rd, test_ref = r
        init_rpn_val = s * o * d
        rev_rpn_val = rs * ro * rd
        r_fill = PatternFill("solid", fgColor="FFFFFF" if idx % 2 == 1 else ALT_ROW_HEX)

        vals = [
            fid, mod, proc, mode, eff, cause,
            s, o, d,
            f"=G{idx}*H{idx}*I{idx}",
            f'=IF(J{idx}>=150,"Critical",IF(J{idx}>=100,"High",IF(J{idx}>=50,"Medium","Low")))',
            rs, ro, rd,
            f"=L{idx}*M{idx}*N{idx}",
            f"=IF(J{idx}>0,(J{idx}-O{idx})/J{idx},0)",
            f"{ctrl} [{test_ref}]",
        ]
        ws.row_dimensions[idx].height = 42
        for ci, val in enumerate(vals, start=1):
            c = ws.cell(row=idx, column=ci, value=val)
            c.font = Font(name="Segoe UI", size=9.5, bold=(ci in (1, 10, 11, 15, 16)))
            c.fill = r_fill
            c.border = CELL_BORDER
            if ci in (1, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16):
                c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            else:
                c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)

        ws.cell(row=idx, column=16).number_format = "0.0%"

        # Color initial RPN tier
        j_cell = ws.cell(row=idx, column=10)
        k_cell = ws.cell(row=idx, column=11)
        if init_rpn_val >= 150:
            j_cell.fill = k_cell.fill = PatternFill("solid", fgColor=RED_BG)
            j_cell.font = k_cell.font = Font(name="Segoe UI", size=9.5, bold=True, color=RED_FG)
        elif init_rpn_val >= 100:
            j_cell.fill = k_cell.fill = PatternFill("solid", fgColor=AMBER_BG)
            j_cell.font = k_cell.font = Font(name="Segoe UI", size=9.5, bold=True, color=AMBER_FG)

        # Green tint on revised RPN after mitigation
        o_cell = ws.cell(row=idx, column=15)
        p_cell = ws.cell(row=idx, column=16)
        o_cell.fill = PatternFill("solid", fgColor=GREEN_BG)
        o_cell.font = Font(name="Segoe UI", size=9.5, bold=True, color=GREEN_FG)
        p_cell.fill = PatternFill("solid", fgColor=TEAL_LIGHT_HEX)
        p_cell.font = Font(name="Segoe UI", size=9.5, bold=True, color="0F766E")

    tot_r = 5 + len(FMEA_ROWS)
    last_data = tot_r - 1
    ws.row_dimensions[tot_r].height = 26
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

    fmea_widths = [9, 24, 24, 30, 28, 30, 10, 10, 10, 12, 13, 10, 10, 10, 12, 14, 42]
    for ci, w in enumerate(fmea_widths, start=1):
        ws.column_dimensions[get_column_letter(ci)].width = w
    ws.freeze_panes = "E5"

    # --- Sheet 2: Module Risk Summary ---
    ws2 = wb.create_sheet("Module Risk Summary")
    style_title_banner(
        ws2,
        7,
        "MODULE-WISE FMEA RISK SUMMARY (INITIAL AVG RPN vs REVISED AVG RPN)",
        "Formula-driven aggregation across all 9 Pharmacy System Modules proving TQM Poka-Yoke effectiveness.",
    )
    m_headers = [
        "Project Module", "Failure Modes Count", "Initial Avg RPN",
        "Initial Total RPN", "Revised Avg RPN", "Revised Total RPN", "Net Risk Reduction %",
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

    for ci, w in enumerate([32, 18, 16, 16, 16, 16, 20], start=1):
        ws2.column_dimensions[get_column_letter(ci)].width = w

    chart = BarChart()
    chart.type = "col"
    chart.grouping = "clustered"
    chart.title = "Average RPN Before vs After TQM Engineering Controls"
    chart.y_axis.title = "Risk Priority Number (RPN)"
    chart.x_axis.title = "Project Module"
    data_ref1 = Reference(ws2, min_col=3, min_row=4, max_row=4 + len(seen_mods))
    data_ref2 = Reference(ws2, min_col=5, min_row=4, max_row=4 + len(seen_mods))
    cats = Reference(ws2, min_col=1, min_row=5, max_row=4 + len(seen_mods))
    chart.add_data(data_ref1, titles_from_data=True)
    chart.add_data(data_ref2, titles_from_data=True)
    chart.set_categories(cats)
    chart.width = 22
    chart.height = 11
    ws2.add_chart(chart, "A15")

    # --- Sheet 3: S-O-D Rating Scales ---
    ws3 = wb.create_sheet("S-O-D Rating Scales")
    style_title_banner(
        ws3,
        4,
        "STANDARD FMEA S-O-D EVALUATION RUBRIC (1-10 SCALE)",
        "Reference rubric used for calculating Initial and Post-Mitigation RPN across all pharmacy workflows.",
    )
    style_header_row(ws3, 4, ["Score", "Severity (S) Criterion", "Occurrence (O) Criterion", "Detection (D) Criterion"], fill_hex=NAVY_HEX)
    scales = [
        ("9–10", "Critical / Fatal harm or license revocation (Anaphylaxis, Expired drug, Schedule X breach)", "Very High (>= 1 in 20 shifts without digital checks)", "Almost Impossible (Manual paper review fails silently)"),
        ("7–8", "High clinical/financial disruption (DDI toxicity, Cold-chain excursion, Budget blowout)", "High (Weekly counter rush occurrence)", "Low (Only caught during end-of-month stock/cash audit)"),
        ("4–6", "Moderate operational rework (Wrong UPI amount, Draft billing cancel, Till mismatch)", "Moderate (Occasional peak-hour slip)", "Moderate (Caught manually if clerk double-checks screen)"),
        ("1–3", "Minor cosmetic/UX defect (1-page vs 2-page print slip)", "Remote / Eliminated via Poka-Yoke (< 1 in 10,000 events)", "Certain Detection (Automated real-time lock & instant alert)"),
    ]
    for idx, sc in enumerate(scales, start=5):
        ws3.row_dimensions[idx].height = 36
        for ci, v in enumerate(sc, start=1):
            c = ws3.cell(row=idx, column=ci, value=v)
            c.font = Font(name="Segoe UI", size=10, bold=(ci == 1))
            c.border = CELL_BORDER
            c.alignment = Alignment(horizontal="center" if ci == 1 else "left", vertical="center", wrap_text=True)
    for ci, w in enumerate([10, 42, 36, 40], start=1):
        ws3.column_dimensions[get_column_letter(ci)].width = w

    wb.save(FMEA_XLSX)


# ==============================================================================
# 3. GENERATE HOUSE OF QUALITY (HOQ) EXCEL WORKBOOK
# ==============================================================================

def build_hoq_workbook():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "House of Quality (HOQ)"
    style_title_banner(
        ws,
        16,
        "TQM PHARM ENTERPRISE — HOUSE OF QUALITY (QFD MATRIX)",
        "Links 10 Voice-of-Customer Requirements (WHATs) to 10 Technical Engineering Controls (HOWs), Roof Correlations & Competitive Benchmarks.",
    )

    # Row 4-13: Roof correlations grid (upper matrix showing Engineering Interdependencies)
    ws.cell(row=4, column=1, value="ROOM 4: ROOF CORRELATION MATRIX (Between Technical HOWs)").font = Font(name="Segoe UI", size=10, bold=True, color=NAVY_HEX)
    ws.cell(row=4, column=1).fill = PatternFill("solid", fgColor=TEAL_LIGHT_HEX)
    ws.merge_cells("A4:C4")

    for j, (hname, hdir, _) in enumerate(TECH_HOWS):
        col = 4 + j
        c_dir = ws.cell(row=5, column=col, value=hdir)
        c_dir.font = Font(name="Segoe UI", size=8.5, bold=True, color="0F766E")
        c_dir.alignment = Alignment(horizontal="center", vertical="center")
        c_dir.fill = PatternFill("solid", fgColor=TEAL_LIGHT_HEX)
        c_dir.border = CELL_BORDER

    # Compact upper-triangle correlation view in rows 6-15? Wait: keep matrix clean!
    # Put Roof Correlation Table cleanly on rows 6..15 in columns 4..13 (row i vs col j), leaving cols 1-3 clear for Room info!
    for i in range(10):
        r = 6 + i
        ws.row_dimensions[r].height = 17
        lbl = ws.cell(row=r, column=3, value=f"HOW-{i+1}: {TECH_HOWS[i][0][:22]}")
        lbl.font = Font(name="Segoe UI", size=8, color="475569")
        lbl.alignment = Alignment(horizontal="right", vertical="center")
        for j in range(10):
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

    # Main Relationship Table Header on Row 17
    hdr_row = 17
    ws.row_dimensions[hdr_row].height = 48
    left_hdrs = ["Req #", "Voice of Customer (WHATs)", "Imp (1-5)"]
    for ci, lh in enumerate(left_hdrs, start=1):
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

    for ci, bh in enumerate(["TQM Pharm (Us)", "Paper Register", "Legacy POS"], start=14):
        c = ws.cell(row=hdr_row, column=ci, value=bh)
        c.font = Font(name="Segoe UI", size=9, bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1E40AF")
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = CELL_BORDER

    start_what = 18
    for i, (voc_text, w, tqm_sc, pap_sc, leg_sc) in enumerate(VOC_WHATS):
        r = start_what + i
        ws.row_dimensions[r].height = 28
        rf = PatternFill("solid", fgColor="FFFFFF" if i % 2 == 0 else ALT_ROW_HEX)
        for ci, val in enumerate([f"VOC-{i+1}", voc_text, w], start=1):
            c = ws.cell(row=r, column=ci, value=val)
            c.font = Font(name="Segoe UI", size=9.5, bold=(ci in (1, 3)))
            c.fill = rf
            c.border = CELL_BORDER
            c.alignment = Alignment(horizontal="center" if ci in (1, 3) else "left", vertical="center", wrap_text=True)

        for j in range(10):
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

        for ci, bval in enumerate([tqm_sc, pap_sc, leg_sc], start=14):
            bc = ws.cell(row=r, column=ci, value=bval)
            bc.font = Font(name="Segoe UI", size=9.5, bold=(ci == 14), color=(GREEN_FG if ci == 14 else "334155"))
            bc.fill = PatternFill("solid", fgColor=GREEN_BG if ci == 14 else rf.start_color.rgb)
            bc.border = CELL_BORDER
            bc.alignment = Alignment(horizontal="center", vertical="center")

    end_what = start_what + len(VOC_WHATS) - 1  # row 27

    # Bottom Engineering Importance Rows (Room 6)
    imp_row = end_what + 1   # 28
    pct_row = end_what + 2   # 29
    rnk_row = end_what + 3   # 30
    tgt_row = end_what + 4   # 31

    row_labels = [
        (imp_row, "Technical Importance (SUMPRODUCT)"),
        (pct_row, "Relative Weight (%)"),
        (rnk_row, "Engineering Priority Rank"),
        (tgt_row, "Target Specification Metric"),
    ]
    for rr, rtxt in row_labels:
        ws.row_dimensions[rr].height = 24 if rr != tgt_row else 34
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

        c_pct = ws.cell(row=pct_row, column=col, value=f"={cl}{imp_row}/SUM($D${imp_row}:$M${imp_row})")
        c_pct.font = Font(name="Segoe UI", size=9.5, bold=True, color="0F766E")
        c_pct.fill = PatternFill("solid", fgColor=TEAL_LIGHT_HEX)
        c_pct.number_format = "0.0%"
        c_pct.alignment = Alignment(horizontal="center", vertical="center")
        c_pct.border = CELL_BORDER

        c_rnk = ws.cell(row=rnk_row, column=col, value=f"=RANK({cl}{imp_row},$D${imp_row}:$M${imp_row},0)")
        c_rnk.font = Font(name="Segoe UI", size=9.5, bold=True, color=BLUE_FG)
        c_rnk.fill = PatternFill("solid", fgColor=BLUE_BG)
        c_rnk.alignment = Alignment(horizontal="center", vertical="center")
        c_rnk.border = CELL_BORDER

        c_tgt = ws.cell(row=tgt_row, column=col, value=target_spec)
        c_tgt.font = Font(name="Segoe UI", size=8.5, color="1E293B")
        c_tgt.fill = PatternFill("solid", fgColor="FFFFFF")
        c_tgt.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c_tgt.border = CELL_BORDER

    # Average Benchmark row
    for ci in range(14, 17):
        cl = get_column_letter(ci)
        c = ws.cell(row=imp_row, column=ci, value=f"=AVERAGE({cl}{start_what}:{cl}{end_what})")
        c.font = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF" if ci == 14 else "1E293B")
        c.fill = PatternFill("solid", fgColor=TEAL_HEX if ci == 14 else "E2E8F0")
        c.number_format = "0.0"
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = CELL_BORDER

    col_widths = [9, 36, 10] + [13] * 10 + [12, 12, 12]
    for ci, w in enumerate(col_widths, start=1):
        ws.column_dimensions[get_column_letter(ci)].width = w

    # --- Sheet 2: Technical Targets & Specs ---
    ws2 = wb.create_sheet("Technical Targets & Specs")
    style_title_banner(
        ws2,
        6,
        "HOQ TECHNICAL SPECIFICATIONS & VERIFIED IMPLEMENTATION BENCHMARKS",
        "Relationship Legend: 9 = Strong (●), 3 = Moderate (○), 1 = Weak (△). All metrics verified in codebase.",
    )
    style_header_row(ws2, 4, ["HOW ID", "Technical Control (HOW)", "Optimization Direction", "Target Benchmark", "Tech Importance", "Rank"], fill_hex=TEAL_HEX)
    for j, (hname, hdir, tgt) in enumerate(TECH_HOWS):
        r = 5 + j
        cl = get_column_letter(4 + j)
        ws2.row_dimensions[r].height = 24
        rf = PatternFill("solid", fgColor="FFFFFF" if j % 2 == 0 else ALT_ROW_HEX)
        row_v = [
            f"HOW-{j+1}",
            hname,
            hdir,
            tgt,
            f"='House of Quality (HOQ)'!{cl}{imp_row}",
            f"='House of Quality (HOQ)'!{cl}{rnk_row}",
        ]
        for ci, val in enumerate(row_v, start=1):
            c = ws2.cell(row=r, column=ci, value=val)
            c.font = Font(name="Segoe UI", size=9.5, bold=(ci in (1, 5, 6)))
            c.fill = rf
            c.border = CELL_BORDER
            c.alignment = Alignment(horizontal="center" if ci in (1, 3, 5, 6) else "left", vertical="center", wrap_text=True)
    for ci, w in enumerate([10, 34, 16, 32, 16, 10], start=1):
        ws2.column_dimensions[get_column_letter(ci)].width = w

    wb.save(HOQ_XLSX)


# ==============================================================================
# 4. GENERATE HIGH-DPI VISUAL CHARTS FOR POWERPOINT SLIDES
# ==============================================================================

def build_power_interest_chart():
    fig, ax = plt.subplots(figsize=(10.6, 5.2), dpi=220)
    fig.patch.set_facecolor("#F8FAFC")
    ax.set_facecolor("#FFFFFF")

    # Quadrant backgrounds (X=Interest 1..5.3, Y=Power 1..5.3, threshold 3.5)
    # Wait: Standard Power-Interest Matrix puts Interest on X-axis (1..5), Power on Y-axis (1..5)!
    ax.add_patch(patches.Rectangle((0.8, 0.8), 2.7, 2.7, facecolor="#F1F5F9", alpha=0.8, zorder=0))   # Low I, Low P: Monitor
    ax.add_patch(patches.Rectangle((3.5, 0.8), 1.9, 2.7, facecolor="#EFF6FF", alpha=0.9, zorder=0))   # High I, Low P: Keep Informed
    ax.add_patch(patches.Rectangle((0.8, 3.5), 2.7, 1.85, facecolor="#FEF3C7", alpha=0.55, zorder=0)) # Low I, High P: Keep Satisfied
    ax.add_patch(patches.Rectangle((3.5, 3.5), 1.9, 1.85, facecolor="#DCFCE7", alpha=0.65, zorder=0)) # High I, High P: Manage Closely

    ax.axvline(3.5, color="#0A2540", linestyle="--", linewidth=1.5, alpha=0.7, zorder=1)
    ax.axhline(3.5, color="#0A2540", linestyle="--", linewidth=1.5, alpha=0.7, zorder=1)

    ax.text(1.0, 5.18, "KEEP SATISFIED (High Power, Lower Interest)", fontsize=9.5, fontweight="bold", color="#92400E")
    ax.text(3.6, 5.18, "MANAGE CLOSELY (High Power, High Interest)", fontsize=9.5, fontweight="bold", color="#166534")
    ax.text(1.0, 1.0, "MONITOR (Low Power, Low Interest)", fontsize=9.5, fontweight="bold", color="#475569")
    ax.text(3.6, 1.0, "KEEP INFORMED (Lower Power, High Interest)", fontsize=9.5, fontweight="bold", color="#1E40AF")

    # Careful non-overlapping display offsets (X=Interest, Y=Power)
    plot_pts = [
        ("Clinical Pharmacist (5,5)", 4.92, 4.92, "#00A389", (-128, -4)),
        ("Store Admin HQ (5,5)", 4.82, 4.42, "#0A2540", (-112, -16)),
        ("Super Admin SaaS (4,5)", 3.92, 4.90, "#7C3AED", (-22, -24)),
        ("Inventory Manager (4,4)", 4.02, 3.98, "#0284C7", (-22, -24)),
        ("Drug Inspector / CDSCO (2,5)", 2.02, 4.88, "#E11D48", (14, -6)),
        ("GST / Tax Auditor (2,4)", 2.05, 4.00, "#D97706", (14, -6)),
        ("Patient / Customer (5,3)", 4.92, 3.00, "#059669", (-128, 12)),
        ("Cashier POS (4,3)", 3.98, 2.85, "#2563EB", (-25, -24)),
        ("Delivery Agent (4,2)", 3.98, 1.95, "#4F46E5", (-25, -24)),
        ("Pharma Wholesaler (2,3)", 2.05, 2.95, "#64748B", (14, -6)),
    ]

    for label, x, y, col, offset in plot_pts:
        ax.scatter([x], [y], s=140, color=col, edgecolors="white", linewidth=1.8, zorder=4)
        ax.annotate(
            label,
            xy=(x, y),
            xytext=offset,
            textcoords="offset points",
            fontsize=8.5,
            fontweight="bold",
            color="#0F172A",
            bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor=col, alpha=0.95, lw=1.1),
            zorder=5,
        )

    ax.set_xlim(0.8, 5.4)
    ax.set_ylim(0.8, 5.35)
    ax.set_xlabel("Stakeholder Interest in Daily System Operations (1 = Low  →  5 = Critical)", fontsize=10, fontweight="bold", color="#0A2540")
    ax.set_ylabel("Institutional Power / Authority (1 = Low  →  5 = High)", fontsize=10, fontweight="bold", color="#0A2540")
    ax.set_xticks([1, 2, 3, 4, 5])
    ax.set_yticks([1, 2, 3, 4, 5])
    ax.grid(True, linestyle=":", alpha=0.45, color="#CBD5E1")
    plt.tight_layout()
    fig.savefig(POWER_CHART_PNG, dpi=220)
    plt.close(fig)


def build_fmea_chart():
    # Compute exact module averages from FMEA_ROWS (matches Excel AVERAGEIF formulas)
    mod_stats = {}
    mod_order = []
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

    b1 = ax.barh(y + h / 2, init_avg, height=h, label="Initial Avg RPN (Before TQM Controls)", color="#E11D48", alpha=0.88)
    b2 = ax.barh(y - h / 2, rev_avg, height=h, label="Post-Mitigation Avg RPN (After Poka-Yoke Controls)", color="#00A389", alpha=0.95)

    for i, (iv, rv) in enumerate(zip(init_avg, rev_avg)):
        pct = ((iv - rv) / iv * 100.0) if iv > 0 else 0.0
        ax.text(iv + 3.0, i + h / 2, f"{iv:.1f}", va="center", fontsize=8.5, fontweight="bold", color="#991B1B")
        ax.text(rv + 3.0, i - h / 2, f"{rv:.1f}  (-{pct:.0f}%)", va="center", fontsize=8.5, fontweight="bold", color="#0F766E")

    ax.axvline(100, color="#D97706", linestyle="--", linewidth=1.3, label="High-Risk RPN Threshold (100)")
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=9, fontweight="bold", color="#0A2540")
    ax.set_xlim(0, max(init_avg) * 1.24)
    ax.set_xlabel("Average Risk Priority Number (RPN = S × O × D)", fontsize=10, fontweight="bold", color="#0A2540")
    ax.legend(loc="lower center", bbox_to_anchor=(0.48, 1.01), ncol=3, frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=8.2)
    ax.grid(axis="x", linestyle=":", alpha=0.5, color="#CBD5E1")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    fig.savefig(FMEA_CHART_PNG, dpi=220)
    plt.close(fig)


def build_hoq_diagram():
    # Calculate exact Technical Importance Scores & % matching Excel SUMPRODUCT
    weights = [v[1] for v in VOC_WHATS]
    tech_imp = [sum(weights[i] * HOQ_REL[i][j] for i in range(10)) for j in range(10)]
    tot_imp = sum(tech_imp)
    tech_pct = [(ti / tot_imp) * 100.0 for ti in tech_imp]

    fig, ax = plt.subplots(figsize=(12.0, 5.6), dpi=220)
    fig.patch.set_facecolor("#F8FAFC")
    ax.set_facecolor("#FFFFFF")
    ax.axis("off")

    # Coordinate layout: X 0..22, Y 0..17
    x0_grid = 7.2
    cell_w = 0.95
    bench_x = x0_grid + 10 * cell_w + 0.25
    bench_w = 1.0

    # --- 1. Draw Triangular Roof (Y from 13.0 up to 16.5) ---
    roof_base_y = 13.0
    roof_h = 3.2
    xs = [x0_grid + (j + 0.5) * cell_w for j in range(10)]
    apex_x = x0_grid + 5 * cell_w
    apex_y = roof_base_y + roof_h

    # Outer roof lines
    ax.plot([x0_grid, apex_x, x0_grid + 10 * cell_w], [roof_base_y, apex_y, roof_base_y], color="#0A2540", lw=1.6)
    for k in range(1, 10):
        # Diagonal roof grid lines
        p_bot = (x0_grid + k * cell_w, roof_base_y)
        right_end = (x0_grid + (5 + k / 2.0) * cell_w, roof_base_y + (10 - k) / 10.0 * roof_h)
        left_end = (x0_grid + (k / 2.0) * cell_w, roof_base_y + k / 10.0 * roof_h)
        ax.plot([p_bot[0], right_end[0]], [p_bot[1], right_end[1]], color="#CBD5E1", lw=0.7)
        ax.plot([p_bot[0], left_end[0]], [p_bot[1], left_end[1]], color="#CBD5E1", lw=0.7)

    for (i, j), corr in HOQ_ROOF.items():
        cx = x0_grid + ((i + j + 1) / 2.0) * cell_w
        cy = roof_base_y + ((j - i) / 10.0) * roof_h
        col = "#166534" if "++" in corr else ("#1D4ED8" if corr == "+" else "#DC2626")
        ax.text(cx, cy, corr, ha="center", va="center", fontsize=7.5, fontweight="bold", color=col)

    ax.text(1.5, 14.5, "HOUSE OF QUALITY (QFD)", fontsize=12, fontweight="bold", color="#0A2540")
    ax.text(1.5, 13.8, "● = 9 (Strong)   ○ = 3 (Moderate)   △ = 1 (Weak)", fontsize=8.2, color="#334155")
    ax.text(1.5, 13.25, "Roof: ++ Strong Synergy   + Synergy   - Trade-off", fontsize=8.2, color="#0F766E")

    # --- 2. Technical HOW Header Row (Y 10.6..13.0) ---
    ax.add_patch(patches.Rectangle((0.2, 10.6), 6.0, 2.4, facecolor="#0A2540", edgecolor="#0A2540"))
    ax.text(3.2, 11.8, "Voice of Customer\n(WHATs — Customer Requirements)", ha="center", va="center", color="white", fontsize=9.5, fontweight="bold")
    ax.add_patch(patches.Rectangle((6.2, 10.6), 1.0, 2.4, facecolor="#123456", edgecolor="white"))
    ax.text(6.7, 11.8, "Wt\n(1-5)", ha="center", va="center", color="white", fontsize=8.5, fontweight="bold")

    short_hows = [
        "CDSS\nShield", "FEFO &\n180d GRN", "2-8°C IoT\nMonitor", "Draft &\n1-Pg Bill", "Dynamic\nUPI QR",
        "Restock\nBudget", "Payroll &\nP&L", "Sched X\n& Audit", "SaaS &\nRBAC", "3-Plat\nParity",
    ]
    for j in range(10):
        hx = x0_grid + j * cell_w
        ax.add_patch(patches.Rectangle((hx, 10.6), cell_w, 2.4, facecolor="#00A389", edgecolor="white", lw=0.8))
        ax.text(hx + cell_w / 2, 12.68, TECH_HOWS[j][1].split()[0], ha="center", va="center", color="#FEF08A", fontsize=8.5, fontweight="bold")
        ax.text(hx + cell_w / 2, 11.6, short_hows[j], ha="center", va="center", color="white", fontsize=6.9, fontweight="bold")

    for b_idx, (b_lbl, b_col) in enumerate([("TQM\n(Us)", "#0F766E"), ("Paper", "#64748B"), ("Legacy\nPOS", "#3B82F6")]):
        bx = bench_x + b_idx * bench_w
        ax.add_patch(patches.Rectangle((bx, 10.6), bench_w, 2.4, facecolor=b_col, edgecolor="white", lw=0.8))
        ax.text(bx + bench_w / 2, 11.8, b_lbl, ha="center", va="center", color="white", fontsize=8.0, fontweight="bold")

    # --- 3. 10 VOC Rows & Relationship Grid (Y 2.4..10.6) ---
    row_h = 0.80
    top_row_y = 10.6 - row_h
    sym_map = {9: ("●", "#0F766E", "#DCFCE7"), 3: ("○", "#1D4ED8", "#EFF6FF"), 1: ("△", "#B45309", "#FEF3C7")}

    for i, (voc_text, w, tqm_sc, pap_sc, leg_sc) in enumerate(VOC_WHATS):
        ry = top_row_y - i * row_h
        bg = "#FFFFFF" if i % 2 == 0 else "#F8FAFC"
        ax.add_patch(patches.Rectangle((0.2, ry), 6.0, row_h, facecolor=bg, edgecolor="#CBD5E1", lw=0.6))
        ax.text(0.35, ry + row_h / 2, f"{i+1}. {voc_text}", ha="left", va="center", fontsize=8.0, color="#0F172A", fontweight="bold")

        ax.add_patch(patches.Rectangle((6.2, ry), 1.0, row_h, facecolor=bg, edgecolor="#CBD5E1", lw=0.6))
        ax.text(6.7, ry + row_h / 2, str(w), ha="center", va="center", fontsize=8.5, fontweight="bold", color="#0A2540")

        for j in range(10):
            cx = x0_grid + j * cell_w
            val = HOQ_REL[i][j]
            sym, s_col, c_bg = sym_map.get(val, ("", "#94A3B8", bg))
            ax.add_patch(patches.Rectangle((cx, ry), cell_w, row_h, facecolor=c_bg, edgecolor="#CBD5E1", lw=0.6))
            if sym:
                ax.text(cx + cell_w / 2, ry + row_h / 2, sym, ha="center", va="center", fontsize=10.5, fontweight="bold", color=s_col)

        for b_idx, (b_val, b_bg, b_fg) in enumerate([
            (tqm_sc, "#DCFCE7", "#166534"),
            (pap_sc, "#F1F5F9", "#475569"),
            (leg_sc, "#EFF6FF", "#1E40AF"),
        ]):
            bx = bench_x + b_idx * bench_w
            ax.add_patch(patches.Rectangle((bx, ry), bench_w, row_h, facecolor=b_bg, edgecolor="#CBD5E1", lw=0.6))
            ax.text(bx + bench_w / 2, ry + row_h / 2, str(b_val), ha="center", va="center", fontsize=8.5, fontweight="bold", color=b_fg)

    # --- 4. Technical Importance Footer Rows ---
    bot_y = top_row_y - 9 * row_h - 0.72
    ax.add_patch(patches.Rectangle((0.2, bot_y), 7.0, 0.72, facecolor="#0A2540", edgecolor="#0A2540"))
    ax.text(3.7, bot_y + 0.36, "Technical Importance Score (SUMPRODUCT)", ha="center", va="center", color="white", fontsize=8.5, fontweight="bold")
    ax.add_patch(patches.Rectangle((0.2, bot_y - 0.65), 7.0, 0.65, facecolor="#123456", edgecolor="#0A2540"))
    ax.text(3.7, bot_y - 0.325, "Relative Engineering Weight (%)", ha="center", va="center", color="#DCF5F0", fontsize=8.5, fontweight="bold")

    for j in range(10):
        cx = x0_grid + j * cell_w
        ax.add_patch(patches.Rectangle((cx, bot_y), cell_w, 0.72, facecolor="#E2E8F0", edgecolor="#94A3B8", lw=0.7))
        ax.text(cx + cell_w / 2, bot_y + 0.36, str(tech_imp[j]), ha="center", va="center", fontsize=8.5, fontweight="bold", color="#0A2540")
        ax.add_patch(patches.Rectangle((cx, bot_y - 0.65), cell_w, 0.65, facecolor="#DCF5F0", edgecolor="#94A3B8", lw=0.7))
        ax.text(cx + cell_w / 2, bot_y - 0.325, f"{tech_pct[j]:.1f}%", ha="center", va="center", fontsize=8.0, fontweight="bold", color="#0F766E")

    # Avg Benchmark footer
    tqm_avg = sum(v[2] for v in VOC_WHATS) / 10.0
    pap_avg = sum(v[3] for v in VOC_WHATS) / 10.0
    leg_avg = sum(v[4] for v in VOC_WHATS) / 10.0
    for b_idx, (avg_v, bg_c) in enumerate([(tqm_avg, "#00A389"), (pap_avg, "#64748B"), (leg_avg, "#3B82F6")]):
        bx = bench_x + b_idx * bench_w
        ax.add_patch(patches.Rectangle((bx, bot_y), bench_w, 0.72, facecolor=bg_c, edgecolor="white"))
        ax.text(bx + bench_w / 2, bot_y + 0.36, f"{avg_v:.1f}/5", ha="center", va="center", fontsize=8.2, fontweight="bold", color="white")

    ax.set_xlim(0.0, bench_x + 3 * bench_w + 0.2)
    ax.set_ylim(bot_y - 0.85, apex_y + 0.3)
    plt.tight_layout()
    fig.savefig(HOQ_CHART_PNG, dpi=220)
    plt.close(fig)


def build_erd_diagram():
    """Render a clean 26-Table Relational Database ERD grouped by 5 functional domains with PK/FK links."""
    fig, ax = plt.subplots(figsize=(11.8, 5.4), dpi=220)
    fig.patch.set_facecolor("#F8FAFC")
    ax.set_facecolor("#FFFFFF")
    ax.axis("off")

    domains = [
        ("1. CLINICAL & EHR CORE (5 Tables)", 0.2, 3.35, 3.45, 2.25, "#00A389", [
            "patients  (PK: id, phone, allergies)",
            "prescriptions  (PK: rx_id, FK: patient_id)",
            "narcotic_register  (PK: entry_id, rx_id, PIN)",
            "clinical_interventions  (PK: intervention_id)",
            "adr_reports  (PK: adr_id, FK: patient_id)",
        ]),
        ("2. POS BILLING & RETURNS (3 Tables)", 4.3, 3.35, 3.45, 2.25, "#0284C7", [
            "invoices  (PK: invoice_id, FK: rx_id, staff_id)",
            "sales_returns  (PK: return_id, FK: invoice_id)",
            "discount_campaigns  (PK: discount_id, author)",
        ]),
        ("3. INVENTORY, FEFO & LOGISTICS (7 Tables)", 8.4, 3.35, 3.5, 2.25, "#D97706", [
            "suppliers  (PK: id, gstin, contact)",
            "purchase_orders  (PK: po_id, FK: supplier)",
            "medicines  (PK: id/sku, batch, expiry, stock)",
            "consignment_batches, supplier_payouts",
            "temperature_logs (2-8°C)  |  refill_schedules",
            "delivery_orders  (PK: order_id, OTP e-POD)",
        ]),
        ("4. STORE ADMIN TREASURY & AUDIT (7 Tables)", 0.2, 0.35, 5.7, 2.25, "#0A2540", [
            "staff  (PK: id, username, role, sha256_hash)",
            "staff_payroll  (PK: staff_id FK -> staff.id, salary, bonus, status)",
            "pharmacy_bank_config  (id=1, bank_name, ifsc, upi_id)",
            "restock_budget & restock_budget_logs  (id=1, limit, spent)",
            "z_reports (PK: report_id, cash_variance)  |  audit_logs & active_sessions",
        ]),
        ("5. MULTI-TENANT SAAS GOVERNANCE (4 Tables)", 6.25, 0.35, 5.65, 2.25, "#7C3AED", [
            "pharmacy_tenants  (PK: tenant_id, license_key, plan, mrr, status)",
            "system_features  (PK: feature_key, enabled, dashboard_id)",
            "SaaS Module Matrix -> governs all 6 RBAC workstation views",
            "Tri-Platform Persistence: SQLite WAL (Desktop/Web) == LocalStorage (Pages)",
        ]),
    ]

    for title, x, y, w, h, hdr_col, lines in domains:
        ax.add_patch(patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.1",
                                            facecolor="#FFFFFF", edgecolor=hdr_col, linewidth=1.6, zorder=2))
        ax.add_patch(patches.FancyBboxPatch((x, y + h - 0.42), w, 0.42, boxstyle="round,pad=0.04,rounding_size=0.08",
                                            facecolor=hdr_col, edgecolor=hdr_col, zorder=3))
        ax.text(x + 0.14, y + h - 0.21, title, va="center", ha="left", fontsize=8.5, fontweight="bold", color="white", zorder=4)
        step_y = (h - 0.56) / max(len(lines), 1)
        for li, line in enumerate(lines):
            ly = y + h - 0.62 - li * step_y
            ax.text(x + 0.14, ly, f"• {line}", va="center", ha="left", fontsize=7.6, color="#1E293B", zorder=4)

    # FK / Cross-Domain Relationship Arrows
    arrow_kw = dict(arrowstyle="-|>", lw=1.6, color="#0F766E", mutation_scale=12, zorder=5)
    ax.annotate("", xy=(4.24, 4.45), xytext=(3.70, 4.45), arrowprops=arrow_kw)
    ax.text(3.97, 4.62, "FK\nrx_id", ha="center", va="bottom", fontsize=7.2, fontweight="bold", color="#0F766E")

    ax.annotate("", xy=(7.81, 4.45), xytext=(8.34, 4.45), arrowprops=dict(arrowstyle="<|-|>", lw=1.6, color="#D97706", mutation_scale=12, zorder=5))
    ax.text(8.08, 4.62, "FEFO /\nOTP", ha="center", va="bottom", fontsize=7.2, fontweight="bold", color="#B45309")

    ax.annotate("", xy=(5.1, 2.66), xytext=(5.1, 3.29), arrowprops=dict(arrowstyle="-|>", lw=1.6, color="#0A2540", mutation_scale=12, zorder=5))
    ax.text(5.22, 2.98, "Bank UPI, Z-Report\n& Audit Trigger", ha="left", va="center", fontsize=7.2, fontweight="bold", color="#0A2540")

    ax.annotate("", xy=(9.6, 2.66), xytext=(9.6, 3.29), arrowprops=dict(arrowstyle="-|>", lw=1.6, color="#D97706", mutation_scale=12, zorder=5))
    ax.text(9.72, 2.98, "Restock Budget\nPO Cap Gate", ha="left", va="center", fontsize=7.2, fontweight="bold", color="#B45309")

    ax.set_xlim(0.0, 12.1)
    ax.set_ylim(0.1, 5.8)
    plt.tight_layout()
    fig.savefig(ERD_CHART_PNG, dpi=220)
    plt.close(fig)


# ==============================================================================
# 5. PPTX THEME & UPDATE + NEW REVIEW 3 & 4 SLIDES
# ==============================================================================

NAVY_DARK = RGBColor(10, 37, 64)
NAVY_CARD = RGBColor(18, 52, 86)
TEAL_ACCENT = RGBColor(0, 163, 137)
TEAL_LIGHT = RGBColor(220, 245, 240)
BG_LIGHT = RGBColor(248, 250, 252)
CARD_BG = RGBColor(255, 255, 255)
BORDER_COLOR = RGBColor(226, 232, 240)
TEXT_MAIN = RGBColor(30, 41, 59)
TEXT_MUTED = RGBColor(100, 116, 139)
TEXT_WHITE = RGBColor(255, 255, 255)
CORAL_DANGER = RGBColor(225, 29, 72)
AMBER_WARN = RGBColor(217, 119, 6)
BLUE_INFO = RGBColor(2, 132, 199)
PURPLE_ACCENT = RGBColor(124, 58, 237)
GREEN_OK = RGBColor(22, 101, 52)


def rewrite_textbox(shape, paragraphs_spec):
    """Replace paragraphs in an existing shape cleanly with [(text, size_pt, bold, color_rgb), ...]."""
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


def apply_review1_2_fixes(prs: Presentation):
    # Slide 3 (index 2): Reframe unsupported absolute claims into measurable quality targets (Prof Review Feedback #8)
    s3 = prs.slides[2]
    rewrite_textbox(s3.shapes[0], [("Measurable Quality Targets Aligned with TQM Principles", 24, True, NAVY_DARK)])
    s3_cards = [
        (3, "Target 1: Minimize Medication Dispensing Defects (<0.05% Target Error Rate)",
            "Poka-Yoke error-proofing: Automated Clinical Decision Support System (CDSS) intercepts allergen cross-reactions (Penicillin, NSAIDs) and toxic DDI events prior to checkout."),
        (6, "Target 2: ≥99.5% Cold-Chain Storage & Transport Compliance (2.0°C–8.0°C)",
            "Biological Integrity: Continuously monitor thermo-sensitive insulin & vaccines via background IoT telemetry and trigger immediate acoustic/visual excursion alarms."),
        (9, "Target 3: <0.5% Expiry Dead-Stock Shrinkage (FEFO Scheduling)",
            "Process Quality: Minimize inventory spoilage by algorithmically prioritizing First-Expiry, First-Out (FEFO) lots and hard-locking expired SKUs at billing."),
        (12, "Target 4: Minimal Cash Register Discrepancy (≤₹0.00 Target Variance)",
            "Fact-Based Management: Reconcile opening float, Cash/UPI/Card receipts, refunds & payouts mathematically through the Daily Z-Report & Money Flow P&L engine."),
        (15, "Target 5: Continuous Regulatory Audit Readiness (ISO 9001 & CDSCO)",
            "Continuous Assurance: Maintain an append-only SQLite audit stream, dual-PIN Schedule X narcotic register, and 1-click CSV export ready for inspection."),
    ]
    for sh_idx, head, body in s3_cards:
        rewrite_textbox(s3.shapes[sh_idx], [(head, 12.5, True, NAVY_DARK), (body, 10.5, False, TEXT_MAIN)])

    # Slide 5 (index 4): Fix Inventory Manager pill wrapping & add Super Admin note
    s5 = prs.slides[4]
    inv_hdr = s5.shapes[12]
    inv_hdr.left = Inches(7.86)
    inv_hdr.width = Inches(2.58)
    for p in inv_hdr.text_frame.paragraphs:
        for run in p.runs:
            run.font.size = Pt(13)
    # Note Super Admin governance on Store Admin column
    s5_admin = s5.shapes[4]
    rewrite_textbox(s5_admin, [
        ("Terminal: Console HQ (plus Super Admin SaaS)", 10.5, True, NAVY_DARK),
        ("• Manage staff accounts, salaries & bonuses", 10, False, TEXT_MAIN),
        ("• Configure Bank/UPI QR & Restock budgets", 10, False, TEXT_MAIN),
        ("• Review Money Flow P&L & Daily Z-Report", 10, False, TEXT_MAIN),
        ("• Execute SQLite snapshot backups & audit log", 10, False, TEXT_MAIN),
    ])

    # Slide 6 (index 5): Accurate updated repository metrics (90 RPCs, 26 tables, 31 tests, website/) + fix card overflow
    s6 = prs.slides[5]
    rewrite_textbox(s6.shapes[2], [
        ("📁 ENTERPRISE MODULAR REPOSITORY LAYOUT", 12, True, TEAL_ACCENT),
        ("Pharmacy_Management_System/", 10.5, True, NAVY_DARK),
        ("├── core/", 10, False, TEXT_MAIN),
        ("│   ├── bridge.py      # RPC Bridge (90 typed methods)", 10, False, TEXT_MAIN),
        ("│   ├── db.py          # SQLite persistence (26 tables)", 10, False, TEXT_MAIN),
        ("│   ├── validators.py  # Input & RBAC safety schemas", 10, False, TEXT_MAIN),
        ("│   └── logger.py      # 21 CFR Part 11 audit logger", 10, False, TEXT_MAIN),
        ("├── config/settings.py # Central Singleton config", 10, False, TEXT_MAIN),
        ("├── ui/ (desktop & web)# Edge WebView2 + FastAPI UI", 10, False, TEXT_MAIN),
        ("├── website/           # Live GitHub Pages SPA bundle", 10, False, TEXT_MAIN),
        ("├── tests/             # 31 Automated unit & E2E tests", 10, False, TEXT_MAIN),
        ("├── backups/           # Automated SQLite snapshots", 10, False, TEXT_MAIN),
        ("└── main.py / web_app.py # Dual-mode entrypoints", 10, False, TEXT_MAIN),
    ])

    # Slide 7 (index 6): Tighten SRS FR-01..FR-10 + remove unsupported absolute claim in NFR-02
    s7 = prs.slides[6]
    s7.shapes[2].top = Inches(1.92)
    s7.shapes[2].height = Inches(4.85)
    rewrite_textbox(s7.shapes[2], [
        ("📋 CORE FUNCTIONAL REQUIREMENTS (FR-01 TO FR-10)", 11.5, True, TEAL_ACCENT),
        ("• FR-01 (Auth & Telemetry): SHA-256 password hash, 6 RBAC roles, 5s heartbeat.", 10, False, TEXT_MAIN),
        ("• FR-02 (CDSS Safety Engine): eRx cross-check for Penicillin allergies & DDI.", 10, False, TEXT_MAIN),
        ("• FR-03 (Schedule X Narcotics): Doctor DMC Reg + Pharmacist 4-digit PIN log.", 10, False, TEXT_MAIN),
        ("• FR-04 (FEFO Batch Picker): Nearest-expiry auto-sort; lock expired stock.", 10, False, TEXT_MAIN),
        ("• FR-05 (POS Express Billing): Draft Edit/Cancel, 1-page print & exact UPI QR.", 10, False, TEXT_MAIN),
        ("• FR-06 (GRN & Restock Budget): Pay-on-Sale GRN + Store Admin PO budget cap.", 10, False, TEXT_MAIN),
        ("• FR-07 (IoT Cold-Chain): Monitor 2-8°C sensors; audible/visual spike alert.", 10, False, TEXT_MAIN),
        ("• FR-08 (Delivery Fleet): Kanban dispatch board with 4-digit OTP e-POD.", 10, False, TEXT_MAIN),
        ("• FR-09 (Payroll, P&L & Z-Report): Salaries/bonuses, Money Flow P&L & till close.", 10, False, TEXT_MAIN),
        ("• FR-10 (SaaS & Audit Log): Multi-pharmacy licensing + 21 CFR Part 11 stream.", 10, False, TEXT_MAIN),
    ])
    rewrite_textbox(s7.shapes[4], [
        ("⚡ NON-FUNCTIONAL REQUIREMENTS & STANDARDS", 11.5, True, BLUE_INFO),
        ("NFR-01 (Performance & Latency): UI click response <50ms; SQLite transaction commit <10ms; 60 FPS hardware acceleration.", 10.2, False, TEXT_MAIN),
        ("NFR-02 (ACID Reliability): Atomic SQLite ACID transaction commits with automated daily snapshot backups in backups/.", 10.2, False, TEXT_MAIN),
        ("NFR-03 (Security & Non-Repudiation): Role-based route shields, session timeout, and append-only audit logging.", 10.2, False, TEXT_MAIN),
        ("NFR-04 (Statutory Compliance): Indian Drugs & Cosmetics Act 1940 (Schedule H1/X) and GST electronic tax calculation.", 10.2, False, TEXT_MAIN),
        ("Formal SRS Artifacts: Submitted as IEEE Std 830-1998 compliant DOCX (`SRS_TQM_Pharm_Enterprise.docx`) and PDF.", 10.2, False, NAVY_DARK),
    ])

    # Slide 10 (index 9): Frame Quality Goals as measurable targets instead of unsupported absolutes
    s10_tbl = prs.slides[9].shapes[1].table
    s10_targets = {
        1: "Target: Minimize Dispensing Defects (<0.05%) / Poka-Yoke Error Proofing (Shingo)",
        2: "Target: Minimize Expiry Dead-Stock (<0.5%) / Process Waste Reduction",
        3: "Target: Prevent Thermal Degradation (≥99.5% 2-8°C Compliance) / QA",
        4: "Target: Minimize Till Variance (≤₹0.00 Target) / Fact-Based Reconciliation (Juran)",
        5: "Target: Prevent Narcotic Diversion / Indian Drugs & Cosmetics Act 1940",
    }
    for ri, goal_txt in s10_targets.items():
        cell = s10_tbl.rows[ri].cells[1]
        p = cell.text_frame.paragraphs[0]
        p.text = goal_txt
        for run in p.runs:
            run.font.name = "Segoe UI"
            run.font.size = Pt(11.5)
            run.font.color.rgb = TEXT_MAIN

    # Slide 11 (index 10): Expand Data Dictionary cleanly to all 26 relational tables without overflow
    s11 = prs.slides[10]
    s11.shapes[3].top = Inches(4.40)
    s11.shapes[3].height = Inches(2.90)
    s11.shapes[5].top = Inches(4.40)
    s11.shapes[5].height = Inches(2.90)
    rewrite_textbox(s11.shapes[3], [
        ("CORE & TREASURY ENTITIES (TABLES 1–13)", 11, True, TEAL_ACCENT),
        ("• staff, active_sessions: 6 RBAC roles, credentials & live terminal heartbeats.", 9.2, False, TEXT_MAIN),
        ("• medicines, consignment_batches: Multi-batch FEFO lots, MRP, rack & quarantine.", 9.2, False, TEXT_MAIN),
        ("• patients, prescriptions, refill_schedules: EHR allergies, eRx & chronic refills.", 9.2, False, TEXT_MAIN),
        ("• invoices, sales_returns: Official 1-page GST invoices, credit notes & refunds.", 9.2, False, TEXT_MAIN),
        ("• suppliers, purchase_orders, supplier_payouts: Vendors, auto-ROP & settlements.", 9.2, False, TEXT_MAIN),
        ("• pharmacy_bank_config: Store Admin receiving Bank/IFSC & dynamic UPI ID.", 9.2, False, TEXT_MAIN),
    ])
    rewrite_textbox(s11.shapes[5], [
        ("COMPLIANCE, SAAS & ANALYTICS ENTITIES (TABLES 14–26)", 11, True, BLUE_INFO),
        ("• narcotic_register, temperature_logs: Dual-PIN Schedule X & 2-8°C IoT log.", 9.2, False, TEXT_MAIN),
        ("• delivery_orders: Dispatch Kanban, insulated cold-bag check & 4-digit OTP.", 9.2, False, TEXT_MAIN),
        ("• restock_budget, restock_budget_logs: Inventory PO allowance caps & spend.", 9.2, False, TEXT_MAIN),
        ("• staff_payroll, discount_campaigns: Salaries, bonuses, Paid/Unpaid & offers.", 9.2, False, TEXT_MAIN),
        ("• z_reports, audit_logs: Daily cash balancing & 21 CFR Part 11 immutable stream.", 9.2, False, TEXT_MAIN),
        ("• pharmacy_tenants, system_features: Multi-store SaaS licenses, MRR & flags.", 9.2, False, TEXT_MAIN),
    ])

    # Slide 13 (index 12): Fix shifted Column-0 entity labels in CRUD Matrix
    s13 = prs.slides[12]
    tbl = s13.shapes[1].table
    corrected_col0 = [
        "Entity / Module (6th Role: Super Admin)",
        "Staff & RBAC Accounts",
        "Medicines & Batch Stock",
        "Prescriptions Intake Queue",
        "Invoices & POS Billing",
        "Delivery Orders & Logistics",
        "Narcotic Register (Sched X)",
        "Daily Z-Report Close",
    ]
    for ri, label in enumerate(corrected_col0):
        cell = tbl.rows[ri].cells[0]
        p = cell.text_frame.paragraphs[0]
        p.text = label
        for run in p.runs:
            run.font.name = "Segoe UI"
            run.font.size = Pt(11 if ri > 0 else 11.5)
            run.font.bold = True
            run.font.color.rgb = TEXT_WHITE if ri == 0 else NAVY_DARK

    # Slide 14 (index 13): Update to 6 roles & avoid unsupported "100%" parity phrasing
    s14 = prs.slides[13]
    rewrite_textbox(s14.shapes[6], [
        ("2. Workstation Persona Login Portal Grid", 13, True, NAVY_DARK),
        ("Interactive visual tiles for all 6 RBAC roles (including Super Admin SaaS), pre-filling workstation credentials and binding active terminal counters.", 11, False, TEXT_MAIN),
    ])
    rewrite_textbox(s14.shapes[12], [
        ("4. Synchronized Tri-Platform Deployment Parity", 13, True, NAVY_DARK),
        ("Desktop app (Edge WebView2), FastAPI Cloud Web portal, and GitHub Pages SPA share synchronized UI views & verified RPC parity across laptops and mobile.", 11, False, TEXT_MAIN),
    ])

    # Slide 22 (index 21): Update Setup, Credentials (include Super Admin), 31/31 tests & GitHub/Live URLs
    s22 = prs.slides[21]
    s22.shapes[3].width = Inches(6.95)
    s22.shapes[4].width = Inches(6.75)
    rewrite_textbox(s22.shapes[4], [
        ("🔑 WORKSTATION PERSONAS & CREDENTIALS (6 RBAC ROLES)", 11.5, True, NAVY_DARK),
        ("• Super Admin: superadmin / super123  (Multi-pharmacy SaaS & feature flags)", 9.5, False, TEXT_MAIN),
        ("• Store Admin HQ: admin / admin123  (Bank/UPI setup, Payroll, Restock Budget, P&L)", 9.5, False, TEXT_MAIN),
        ("• Pharmacist: pharmacist / pharma123  (CDSS allergy shield, Schedule X PIN, MTM)", 9.5, False, TEXT_MAIN),
        ("• POS Cashier: cashier / cash123  (Draft Edit/Cancel, UPI QR, 1-page GST receipt)", 9.5, False, TEXT_MAIN),
        ("• Inventory Mgr: inventory / inv123  (FEFO ledger, Restock Allowance, 2-8°C IoT)", 9.5, False, TEXT_MAIN),
        ("• Delivery Agent: delivery / deliv123  (Kanban fleet dispatch & 4-digit OTP e-POD)", 9.5, False, TEXT_MAIN),
    ])
    s22.shapes[1].width = Inches(6.95)
    s22.shapes[2].width = Inches(6.75)
    s22.shapes[2].top = Inches(4.76)
    rewrite_textbox(s22.shapes[2], [
        ("🚀 APPLICATION LAUNCH, TESTS & WORKING GITHUB LINKS", 11.5, True, TEAL_ACCENT),
        ("• Automated Tests: .\\.venv\\Scripts\\python.exe -m unittest tests.test_all_features -v (31/31 PASS)", 9.5, True, GREEN_OK),
        ("• Desktop / Cloud Web: python main.py  |  python web_app.py (FastAPI @ :8000)", 9.5, False, TEXT_MAIN),
        (f"• GitHub Repo: {GITHUB_REPO_URL}", 9.5, False, BLUE_INFO),
        (f"• Live Web Demo: {LIVE_WEB_URL}", 9.5, False, BLUE_INFO),
    ])

    # Slide 24 (index 23): Mark Review 1 & 2 BOTH Completed, transitioning into Review 3 & 4
    s24 = prs.slides[23]
    rewrite_textbox(s24.shapes[1], [("RUBRIC: COMPLETED FOUNDATIONS & WORKING CHAIN", 10.5, True, TEAL_ACCENT)])
    rewrite_textbox(s24.shapes[2], [("Review 1 & Review 2: Incorporated Corrections & Verified Milestones", 20, True, NAVY_DARK)])
    rewrite_textbox(s24.shapes[5], [("Review 1 Deliverables & Corrections Applied", 12, True, TEXT_WHITE)])
    rewrite_textbox(s24.shapes[6], [
        ("Completed & Verified Foundations for Review 3/4 Continuity:", 10.5, True, NAVY_DARK),
        ("• Complete 17-Step Pharmacy Workflow Mapping & 6 Prioritized Modules.", 10, False, TEXT_MAIN),
        ("• Stakeholder Layman-to-SRS Mapping + Standalone Excel Workbook.", 10, False, TEXT_MAIN),
        ("• Added Role Process Flows, Visual 26-Table ERD & Worked Ledger/Audit Demo.", 10, False, TEXT_MAIN),
        ("• Reframed absolute claims into measurable TQM quality targets + Returns FMEA.", 10, False, TEXT_MAIN),
        ("• Fixed Slide 5 pill, Slide 6/7/11 overflows, Slide 13 CRUD & 31/31 passing tests.", 10, False, TEXT_MAIN),
    ])
    rewrite_textbox(s24.shapes[9], [("Review 2 Working Chain (Verified Live)", 12, True, TEXT_WHITE)])
    rewrite_textbox(s24.shapes[10], [
        ("10-Step End-to-End Pharmacy Workflow Verified:", 10.5, True, NAVY_DARK),
        ("1. Pay-on-Sale GRN inwarding with <180d expiry lock.", 9.8, False, TEXT_MAIN),
        ("2. Perpetual inventory ledger & Automated ROP draft PO.", 9.8, False, TEXT_MAIN),
        ("3. CDSS Penicillin allergy stop + Schedule X dual-PIN sign-off.", 9.8, False, TEXT_MAIN),
        ("4. Cashier 1-click eRx import, FEFO pick & Draft Edit/Cancel gate.", 9.8, False, TEXT_MAIN),
        ("5. Dynamic UPI QR checkout, Delivery OTP handover & Z-Report close.", 9.8, False, TEXT_MAIN),
    ])


def add_header_and_bg(prs, slide, title_text, category_text):
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid()
    bg.fill.fore_color.rgb = BG_LIGHT
    bg.line.fill.background()

    # Top accent tricolor bar matching Slides 2-25 theme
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
    p_t.font.size = Pt(21)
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

    cols = 10
    rows = len(rows_slice) + 1
    tbl_shape = slide.shapes.add_table(rows, cols, Inches(0.68), Inches(1.44), Inches(11.97), Inches(5.18))
    tbl = tbl_shape.table
    col_widths = [0.68, 1.75, 2.35, 0.50, 0.50, 0.50, 0.65, 2.94, 0.65, 1.45]
    for ci, w in enumerate(col_widths):
        tbl.columns[ci].width = Inches(w)

    hdrs = ["ID", "Module & Stage", "Potential Failure Mode", "S", "O", "D", "Init RPN", "TQM Poka-Yoke Engineering Control", "Rev RPN", "Reduction & Test"]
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
            r.font.size = Pt(8.5)
            r.font.bold = True
            r.font.color.rgb = TEXT_WHITE

    for ri, row in enumerate(rows_slice, start=1):
        fid, mod, proc, mode, eff, cause, s, o, d, ctrl, rs, ro, rd, test_ref = row
        init_rpn = s * o * d
        rev_rpn = rs * ro * rd
        red_pct = ((init_rpn - rev_rpn) / init_rpn) * 100.0
        vals = [fid, f"{mod}\n({proc})", mode, str(s), str(o), str(d), str(init_rpn), ctrl, str(rev_rpn), f"-{red_pct:.0f}% ({test_ref})"]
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
                r.font.size = Pt(7.8 if ci in (1, 2, 7) else 8.2)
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
    new_slides_start_idx = len(prs.slides)  # 25 (Right after Slide 24 before old Thank You at 24? Wait: thank you was index 24!)

    # 1. Review 3 & 4 Enterprise Feature Expansion
    sl = prs.slides.add_slide(blank)
    add_header_and_bg(prs, sl, "Review 3 & 4 Milestones — Enterprise & Treasury Expansion", "REVIEW 3 & 4: NEWLY IMPLEMENTED PRODUCTION FEATURES")
    cards = [
        ("Super Admin Multi-Pharmacy SaaS", "Sell, license & monitor multiple client stores, manage MRR, monthly fees, terminal limits, feature flags & remote Suspend/Activate.", PURPLE_ACCENT),
        ("Store Admin HQ Sidebar & Highlighted UX", "Removed supervisor inspection clutter; placed Staff, Payroll, Money Flow P&L, Discounts, Z-Report, Bank/UPI & Restock Budget cleanly in left sidebar.", TEAL_ACCENT),
        ("Dynamic Exact-Amount Cashier UPI QR + Bank Setup", "Store Admin saves Bank/IFSC/UPI ID; Cashier UPI checkout auto-generates an exact-amount UPI QR (upi://pay?am=...) excluded cleanly from printed 1-page bills.", BLUE_INFO),
        ("Inventory Restock Allowance & Guardrails", "Store Admin sets/tops-up Inventory restocking budget caps; PO creation automatically blocks orders exceeding remaining allowance + live progress banner.", AMBER_WARN),
        ("Employee Payroll, Bonuses & Money Flow P&L", "Track staff joining dates, base salaries, extra bonuses & Paid/Unpaid status alongside a unified Pharmacy Inflow vs Outflow P&L cash ledger.", CORAL_DANGER),
        ("Cashier Draft Edit/Cancel, Discounts & Mobile Web UX", "Draft bill review before stock cut, Admin-attributed medicine offers, crisp 1-page @media print invoices & mobile-responsive bottom-sheet controls.", GREEN_OK),
    ]
    cw, ch = Inches(5.92), Inches(1.75)
    for i, (htxt, btxt, col) in enumerate(cards):
        col_i = i % 2
        row_i = i // 2
        x = Inches(0.65) + col_i * Inches(6.14)
        y = Inches(1.42) + row_i * Inches(1.90)
        add_rounded_card(sl, x, y, cw, ch)
        strip = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, Inches(0.11), ch)
        strip.fill.solid()
        strip.fill.fore_color.rgb = col
        strip.line.fill.background()
        tb = sl.shapes.add_textbox(x + Inches(0.24), y + Inches(0.14), cw - Inches(0.36), ch - Inches(0.22))
        rewrite_textbox(tb, [(htxt, 12.5, True, NAVY_DARK), (btxt, 10, False, TEXT_MAIN)])
    sl.notes_slide.notes_text_frame.text = "Highlight how Review 3 & 4 transformed TQM Pharm into a multi-store SaaS + full pharmacy financial treasury platform."

    # 2. Working GitHub Repository & Live Deployment Proof
    sl = prs.slides.add_slide(blank)
    add_header_and_bg(prs, sl, "Working GitHub Repository, Live Website & Test Verification", "REVIEW 3 & 4 DELIVERABLE 1: VERIFIED CODEBASE & CI DEPLOYMENT")
    add_rounded_card(sl, Inches(0.65), Inches(1.42), Inches(6.35), Inches(5.6), bg=CARD_BG, border=BORDER_COLOR)
    tb1 = sl.shapes.add_textbox(Inches(0.90), Inches(1.62), Inches(5.85), Inches(5.2))
    rewrite_textbox(tb1, [
        ("🔗 LIVE WORKING REPOSITORY & HOSTED PORTAL", 12, True, TEAL_ACCENT),
        (f"• GitHub Repo: {GITHUB_REPO_URL}", 10.2, True, BLUE_INFO),
        (f"• Live Website: {LIVE_WEB_URL}", 10.2, True, BLUE_INFO),
        ("• Branch: main (Auto-committed & pushed after every verified milestone)", 10, False, TEXT_MAIN),
        ("• Tri-Platform Parity: Byte-for-byte identical UI/logic across ui/desktop/, ui/web/ & website/", 10, False, TEXT_MAIN),
        ("• Recent Verified Commits on main:", 10.5, True, NAVY_DARK),
        ("  - dbb5296: Single-page 1-sheet @media print receipt fix", 9.5, False, TEXT_MAIN),
        ("  - 99127de: Hide UPI QR from finalized & printed Cashier bills", 9.5, False, TEXT_MAIN),
        ("  - 64fbb64: Bank UPI QR billing, Employee Payroll, Restock Budget & P&L", 9.5, False, TEXT_MAIN),
        ("  - d50869f+: Multi-pharmacy SaaS console, Discount governance & Mobile UX", 9.5, False, TEXT_MAIN),
    ])

    add_rounded_card(sl, Inches(7.25), Inches(1.42), Inches(5.43), Inches(5.6), bg=NAVY_DARK, border=TEAL_ACCENT)
    tb2 = sl.shapes.add_textbox(Inches(7.52), Inches(1.62), Inches(4.90), Inches(5.2))
    rewrite_textbox(tb2, [
        ("✅ AUTOMATED QUALITY VERIFICATION PROOF", 12, True, RGBColor(94, 234, 212)),
        ("31 / 31 Unit & Integration Tests Passing (All Verified)", 13.5, True, TEXT_WHITE),
        ("Command: .\\.venv\\Scripts\\python.exe -m unittest tests.test_all_features -v", 9.5, False, TEAL_LIGHT),
        ("• Schema Integrity: 26 SQLite Relational Tables + WAL Mode", 10, False, TEXT_WHITE),
        ("• Bridge Layer: 90 Typed RPC Methods + Strict Validators", 10, False, TEXT_WHITE),
        ("• RBAC Security: Verified denial checks across all 6 Roles", 10, False, TEXT_WHITE),
        ("• Parity Automated Check: SHA-256 Desktop == Web == Website", 10, False, TEXT_WHITE),
        ("• Excel Deliverables Built & Linked to Module Tests:", 10, True, RGBColor(253, 224, 71)),
        ("  1. TQM_Pharm_Stakeholder_Analysis.xlsx", 9.8, False, TEXT_WHITE),
        ("  2. TQM_Pharm_FMEA_Analysis.xlsx", 9.8, False, TEXT_WHITE),
        ("  3. TQM_Pharm_House_of_Quality_HOQ.xlsx", 9.8, False, TEXT_WHITE),
    ])

    # 3. Stakeholder Analysis & Power-Interest Matrix
    sl = prs.slides.add_slide(blank)
    add_header_and_bg(prs, sl, "Stakeholder Analysis & Power-Interest Matrix (Excel)", "REVIEW 3 & 4 DELIVERABLE 2: TQM_PHARM_STAKEHOLDER_ANALYSIS.XLSX")
    add_rounded_card(sl, Inches(0.55), Inches(1.32), Inches(8.65), Inches(5.78))
    sl.shapes.add_picture(POWER_CHART_PNG, Inches(0.65), Inches(1.42), width=Inches(8.45))

    add_rounded_card(sl, Inches(9.35), Inches(1.32), Inches(3.43), Inches(5.78), bg=CARD_BG, border=BORDER_COLOR)
    tb_st = sl.shapes.add_textbox(Inches(9.52), Inches(1.48), Inches(3.10), Inches(5.45))
    rewrite_textbox(tb_st, [
        ("📊 EXCEL WORKBOOK SUMMARY", 11, True, TEAL_ACCENT),
        ("File: TQM_Pharm_Stakeholder_Analysis.xlsx", 9.2, True, NAVY_DARK),
        ("• Manage Closely (4 Roles): Clinical Pharmacist, Store Admin HQ, Super Admin SaaS, Inventory Manager.", 9.2, False, TEXT_MAIN),
        ("• Keep Satisfied (2 Regulators): State Drug Inspector (CDSCO), GST Tax Auditor.", 9.2, False, TEXT_MAIN),
        ("• Keep Informed (3 Frontline): Patient / Customer, Cashier POS, Delivery Agent.", 9.2, False, TEXT_MAIN),
        ("• Monitor (1 Partner): Pharma Wholesaler (Pay-on-Sale weekly settlement).", 9.2, False, TEXT_MAIN),
        ("• Formulas Used: IF/AND quadrant auto-classification, Priority Scoring (P×I), COUNTIF, AVERAGE & 16-row SRS Traceability.", 9.0, True, BLUE_INFO),
    ])

    # 4. Module-Process FMEA Matrix Part 1 (Rows 0..9)
    sl = prs.slides.add_slide(blank)
    add_fmea_table_slide(
        prs,
        sl,
        "Module-Process FMEA Matrix (Part 1: Clinical, POS & Inventory)",
        "REVIEW 3 & 4 DELIVERABLE 3: TQM_PHARM_FMEA_ANALYSIS.XLSX (RPN = S × O × D)",
        FMEA_ROWS[:10],
        "Excel Workbook (TQM_Pharm_FMEA_Analysis.xlsx) maps all 19 failure modes across 9 modules dynamically using live RPN & % Reduction formulas.",
    )

    # 5. Module-Process FMEA Matrix Part 2 (Rows 10..18, including Returns FM-19)
    sl = prs.slides.add_slide(blank)
    add_fmea_table_slide(
        prs,
        sl,
        "Module-Process FMEA Matrix (Part 2: Cold-Chain, Delivery, Returns & Treasury)",
        "REVIEW 3 & 4 DELIVERABLE 3: TQM_PHARM_FMEA_ANALYSIS.XLSX (RPN = S × O × D)",
        FMEA_ROWS[10:],
        "Covers Purchase, Receiving, Inventory, Clinical, Dispensing, POS, Delivery, Treasury, SaaS & Customer Returns (FM-19) — all pass unittest.",
    )

    # 6. FMEA Risk Reduction Analytics Chart
    sl = prs.slides.add_slide(blank)
    add_header_and_bg(prs, sl, "FMEA Risk Reduction Analytics: Initial vs Post-Mitigation RPN", "REVIEW 3 & 4 FMEA QUANTITATIVE IMPACT ANALYSIS")
    add_rounded_card(sl, Inches(0.55), Inches(1.32), Inches(8.85), Inches(5.75))
    sl.shapes.add_picture(FMEA_CHART_PNG, Inches(0.68), Inches(1.48), width=Inches(8.58))

    init_rpns = [r[6] * r[7] * r[8] for r in FMEA_ROWS]
    rev_rpns = [r[10] * r[11] * r[12] for r in FMEA_ROWS]
    avg_init = sum(init_rpns) / len(init_rpns)
    avg_rev = sum(rev_rpns) / len(rev_rpns)
    overall_red = (avg_init - avg_rev) / avg_init * 100.0

    add_rounded_card(sl, Inches(9.55), Inches(1.32), Inches(3.23), Inches(5.75), bg=NAVY_DARK, border=TEAL_ACCENT)
    tb_fm = sl.shapes.add_textbox(Inches(9.75), Inches(1.52), Inches(2.85), Inches(5.35))
    rewrite_textbox(tb_fm, [
        ("📉 KEY FMEA METRICS", 11.5, True, RGBColor(94, 234, 212)),
        (f"• Initial Mean RPN: {avg_init:.1f}", 12, True, RGBColor(253, 164, 175)),
        (f"• Revised Mean RPN: {avg_rev:.1f}", 12, True, RGBColor(134, 239, 172)),
        (f"• Mean Risk Reduction: {overall_red:.1f}%", 12, True, TEXT_WHITE),
        ("• Peak Initial RPN: 250 (Penicillin allergy release — FM-01) -> Dropped to 10 (-96%).", 9.5, False, TEAL_LIGHT),
        ("• High-Risk Items (>100): Dropped from 16/19 down to 0/19 across all 9 modules (incl. Returns).", 9.5, False, TEXT_WHITE),
        ("• Excel Sheets Included: Module-Process FMEA, Module Risk Summary + Chart & S-O-D Scales.", 9.5, False, RGBColor(253, 224, 71)),
    ])

    # 7. House of Quality (HOQ)
    sl = prs.slides.add_slide(blank)
    add_header_and_bg(prs, sl, "House of Quality (HOQ) — Quality Function Deployment Matrix", "REVIEW 3 & 4 DELIVERABLE 4: TQM_PHARM_HOUSE_OF_QUALITY_HOQ.XLSX")
    add_rounded_card(sl, Inches(0.45), Inches(1.28), Inches(12.43), Inches(5.88))
    sl.shapes.add_picture(HOQ_CHART_PNG, Inches(0.55), Inches(1.34), width=Inches(12.23))
    sl.notes_slide.notes_text_frame.text = "Full 6-room HOQ QFD matrix available interactively with live SUMPRODUCT & RANK formulas in TQM_Pharm_House_of_Quality_HOQ.xlsx."

    # 8. Complete Review 1-4 Readiness & Evaluation Checklist
    sl = prs.slides.add_slide(blank)
    add_header_and_bg(prs, sl, "Complete Review 1–4 Readiness & Deliverable Checklist", "FINAL EVALUATION ALIGNMENT SUMMARY (AMRAPALI UNIVERSITY)")
    rows_chk = [
        ("Review 1 & 2 Corrections", "Reframed absolutes to targets, added ERD, Role Flows, Ledger Demo, Returns FMEA & fixed Slide 5-13", "✅ Verified & Integrated", "TQM_Pharm_Presentation_Piyush_Bhatt.pptx"),
        ("Working GitHub Repository", "Clean main branch, CI deployed static website, 90 RPCs, 26 tables, 31/31 passing unit tests", "✅ Live & Deployed", GITHUB_REPO_URL),
        ("Stakeholder Excel Sheet", "10 stakeholders, Power-Interest IF/AND matrix, 16-row traceability & live KPI formulas", "✅ Ready for Review", "TQM_Pharm_Stakeholder_Analysis.xlsx"),
        ("Module-Process FMEA Excel", "19 failure modes across all 9 modules (incl. Returns), S×O×D RPN formulas & BarChart", "✅ 92%+ Mean Reduction", "TQM_Pharm_FMEA_Analysis.xlsx"),
        ("House of Quality (HOQ)", "6-room QFD matrix (10 WHATs × 10 HOWs, roof correlations, SUMPRODUCT & competitive benchmark)", "✅ Score 5.0 vs 1.4/2.5", "TQM_Pharm_House_of_Quality_HOQ.xlsx"),
        ("Live Software Application", "Super Admin SaaS, Bank UPI QR, 1-Page Print, Draft Edit/Cancel, Payroll, Restock Cap, Money Flow P&L", "✅ Demo Ready", LIVE_WEB_URL),
    ]
    tbl_s = sl.shapes.add_table(len(rows_chk) + 1, 4, Inches(0.65), Inches(1.42), Inches(12.03), Inches(5.55))
    t_chk = tbl_s.table
    for ci, w in enumerate([2.55, 5.15, 1.85, 2.48]):
        t_chk.columns[ci].width = Inches(w)
    for ci, h in enumerate(["Evaluation Criterion", "Implemented Scope & Evidence", "Verification Status", "Deliverable / Link"]):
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
                r.font.size = Pt(9.2 if ci in (1, 3) else 9.8)
                r.font.bold = (ci in (0, 2))
                r.font.color.rgb = GREEN_OK if ci == 2 else (BLUE_INFO if ci == 3 else TEXT_MAIN)

    # 9. Role-Wise Operational Process Flows (Inserted after Slide 5)
    sld_roles = prs.slides.add_slide(blank)
    add_header_and_bg(prs, sld_roles, "Role-Wise Step-by-Step Operational Process Flows (5 Core Roles)", "REVIEW 1 PROCESS COMPLETENESS: ROLE EXECUTION PIPELINES")
    role_pipes = [
        ("👑 Store Admin", NAVY_DARK, ["Login & Bank/UPI Setup", "→", "Set Staff Payroll & Bonuses", "→", "Allocate Restock Budget", "→", "Approve Offers & Z-Report"]),
        ("🩺 Pharmacist", TEAL_ACCENT, ["Review Incoming eRx Queue", "→", "CDSS Allergy & DDI Check", "→", "Dual-PIN Sched X Sign-off", "→", "Approve eRx / Log MTM"]),
        ("💳 Cashier POS", BLUE_INFO, ["1-Click eRx Import & Scan", "→", "Auto FEFO Nearest-Expiry", "→", "Draft Review (UPI QR/Cash)", "→", "Print 1-Pg GST Receipt"]),
        ("📦 Inventory Mgr", AMBER_WARN, ["Receive PO & 180d GRN Check", "→", "Pay-on-Sale Batch Ledger", "→", "Monitor 2-8°C Cold-Chain", "→", "Auto-ROP PO within Cap"]),
        ("🛵 Delivery Agent", PURPLE_ACCENT, ["Accept Kanban Route Order", "→", "Verify Cold-Bag Ice Pack", "→", "Navigate Doorstep Delivery", "→", "4-Digit OTP e-POD Close"]),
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
                rewrite_textbox(sb, [(st, 9.2, True, NAVY_DARK)])
                sb.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
                box_x += Inches(2.26)

    # 10. Visual Relational ERD (Inserted after Slide 11 Data Dictionary)
    sld_erd = prs.slides.add_slide(blank)
    add_header_and_bg(prs, sld_erd, "Relational Database Architecture — Entity-Relationship Diagram (26 Tables)", "REVIEW 1 ARCHITECTURE: 5-DOMAIN NORMALIZED SQLITE SCHEMA + WAL CONCURRENCY")
    add_rounded_card(sld_erd, Inches(0.50), Inches(1.30), Inches(12.33), Inches(5.85))
    sld_erd.shapes.add_picture(ERD_CHART_PNG, Inches(0.62), Inches(1.38), width=Inches(12.08))

    # 11. Worked Inventory Ledger & Immutable Audit Log Demo (Inserted after Slide 17 Balancing Equation)
    sld_ledger = prs.slides.add_slide(blank)
    add_header_and_bg(prs, sld_ledger, "Worked Inventory Ledger & Immutable Audit Log Demonstration", "REVIEW 1 & 2 TRACEABILITY PROOF: SKU MED-001 (DOLO 650 • BATCH DOLO-1299)")
    eq_banner = add_rounded_card(sld_ledger, Inches(0.55), Inches(1.34), Inches(12.23), Inches(0.86), bg=NAVY_DARK, border=TEAL_ACCENT, radius=0.03)
    tb_eq = sld_ledger.shapes.add_textbox(Inches(0.75), Inches(1.42), Inches(11.83), Inches(0.70))
    rewrite_textbox(tb_eq, [
        ("LIVE WORKED BALANCING PROOF (MED-001 • Batch DOLO-1299):", 10, True, RGBColor(94, 234, 212)),
        ("Opening (100) + GRN Receipt (+50) + Customer Return (+2) − POS Sale (−12) − Supplier Return (−5) − Damage/Expired (−1) ± Audit Adj (0)  =  Closing Stock (134 Units)", 11.5, True, TEXT_WHITE),
    ])

    audit_demo = [
        ("TX-INV-2026-0911", "2026-12-11 09:15:10", "Vikram Rathore (Inventory)", "GRN_INWARD", "100 → 150 (+50)", "PO-2026-441 MedLife Consignment Receipt"),
        ("TX-POS-2026-8841", "2026-12-11 11:04:32", "Amit Deshmukh (Cashier)", "POS_SALE_FEFO", "150 → 138 (-12)", "Invoice INV-95428641 (Rx Verified FEFO Pick)"),
        ("TX-RET-2026-1029", "2026-12-11 13:20:05", "Amit Deshmukh (Cashier)", "CUST_RETURN", "138 → 140 (+2)", "Credit Note RET-4091 (Unopened Blister Restock)"),
        ("TX-SUP-2026-0412", "2026-12-11 15:40:18", "Vikram Rathore (Inventory)", "SUPP_RETURN", "140 → 135 (-5)", "Short-Expiry Exchange Credit to Distributor"),
        ("TX-DMG-2026-0087", "2026-12-11 17:12:44", "Vikram Rathore (Inventory)", "DAMAGE_WRITE_OFF", "135 → 134 (-1)", "Crushed Blister Quarantined during Rack Audit"),
        ("TX-AUD-2026-9902", "2026-12-11 19:00:00", "Dr. Rajesh Kulkarni (Admin)", "Z_REPORT_CLOSE", "₹0.00 Variance", "Daily Z-Report & Closing Balance Verified (134)"),
    ]
    tbl_l = sld_ledger.shapes.add_table(len(audit_demo) + 1, 6, Inches(0.55), Inches(2.34), Inches(12.23), Inches(4.52)).table
    for ci, w in enumerate([1.72, 1.78, 2.15, 1.55, 1.65, 3.38]):
        tbl_l.columns[ci].width = Inches(w)
    for ci, h in enumerate(["Transaction ID", "Date & Time", "User & Role", "Action Type", "Old → New Value", "Reason / Linked Reference"]):
        c = tbl_l.rows[0].cells[ci]
        c.fill.solid()
        c.fill.fore_color.rgb = TEAL_ACCENT
        c.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = c.text_frame.paragraphs[0]
        p.text = h
        p.alignment = PP_ALIGN.CENTER
        for r in p.runs:
            r.font.name = "Segoe UI"
            r.font.size = Pt(9.5)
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
                r.font.size = Pt(9.0)
                r.font.bold = (ci in (0, 3, 4))
                r.font.color.rgb = NAVY_DARK if ci in (0, 3) else (TEAL_ACCENT if ci == 4 else TEXT_MAIN)

    # Deterministically arrange all slides in logical Review 1 -> 2 -> 3 -> 4 sequence
    sldIdLst = prs.slides._sldIdLst
    all_els = [el for el in sldIdLst]
    # Baseline 25 slides: all_els[0..23] + all_els[24] (Thank you)
    # Added 8 Review 3&4 slides: all_els[25..32]
    # Added 3 Process Completeness slides: all_els[33]=sld_roles, all_els[34]=sld_erd, all_els[35]=sld_ledger
    ordered = (
        all_els[0:5]        # 1..5 (incl. Scope & User Roles)
        + [all_els[33]]     # 6: Role-Wise Operational Process Flows
        + all_els[5:11]     # 7..12 (incl. 26-table Data Dictionary)
        + [all_els[34]]     # 13: Relational Database ERD (26 Tables)
        + all_els[11:17]    # 14..19 (incl. CRUD Matrix, 17-Stage Workflow, Inventory Equation)
        + [all_els[35]]     # 20: Worked Inventory Ledger & Audit Log Demo
        + all_els[17:24]    # 21..27 (Replenishment, Pareto, FMEA, Setup, Demo, Completed Review 1-2)
        + all_els[25:33]    # 28..35 (Review 3 & 4 Deliverables, Charts, HOQ, Readiness Checklist)
        + [all_els[24]]     # 36: Thank You
    )
    for el in all_els:
        sldIdLst.remove(el)
    for el in ordered:
        sldIdLst.append(el)


def main():
    print("[1/5] Generating Stakeholder Excel Sheet...")
    build_stakeholder_workbook()

    print("[2/5] Generating Module-Process FMEA Excel Sheet...")
    build_fmea_workbook()

    print("[3/5] Generating House of Quality (HOQ) Excel Sheet...")
    build_hoq_workbook()

    print("[4/5] Rendering high-DPI analytical charts...")
    build_power_interest_chart()
    build_fmea_chart()
    build_hoq_diagram()
    build_erd_diagram()

    print("[5/5] Updating PowerPoint deck with Review 1 & 2 fixes + Review 3 & 4 slides...")
    prs = Presentation(PPTX_PATH)
    if len(prs.slides) > 25:
        import subprocess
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
    print(f"DONE: {len(prs.slides)} slides saved to {PPTX_PATH}")


if __name__ == "__main__":
    main()
