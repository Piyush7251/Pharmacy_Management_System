"""
Centralized SQLite Database & Data Layer for Pharmacy Management System.
Stores persistent data for staff users, credentials, roles, active presence sessions,
audit logs, medicines catalog, prescriptions, sales invoices, delivery orders,
patients, suppliers, purchase orders, narcotic NDPS register, and cold chain logs.
"""

import sqlite3
import os
import re
import json
import secrets
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List, Tuple
from core.validators import (
    validate_login_input,
    validate_staff_input,
    validate_identifier,
    validate_required_text,
    validate_medicine_data,
    validate_stock_delta,
    validate_patient_data,
    validate_prescription_data,
    validate_narcotic_data,
    validate_invoice_data,
    validate_delivery_data,
    validate_purchase_order_data,
    validate_supplier_payout_data,
    validate_supplier_data,
    validate_temperature_reading,
    validate_z_report_data,
    validate_adr_report_data,
    validate_clinical_intervention_data,
    validate_sales_return_data,
    validate_discount_campaign_data,
    validate_tenant_data,
    validate_bank_config_data,
    validate_payroll_update_data,
    ALLOWED_TENANT_STATUSES,
    ALLOWED_PAYROLL_MODES,
    ALLOWED_PAYROLL_STATUSES,
    parse_bounded_int,
    parse_bounded_float,
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _resolve_db_path() -> str:
    """Resolve a writable SQLite database path with safe fallbacks."""
    candidates: List[str] = []
    try:
        from config.settings import get_settings
        _cfg_db = get_settings().system.db_path
        if _cfg_db:
            expanded = os.path.expanduser(_cfg_db)
            if not os.path.isabs(expanded):
                expanded = os.path.join(BASE_DIR, expanded)
            candidates.append(os.path.abspath(expanded))
    except Exception:
        pass

    candidates.append(os.path.abspath(os.path.expanduser("~/.tqmpharm/pharmacy_system.db")))
    candidates.append(os.path.abspath(os.path.join(BASE_DIR, "data", "pharmacy_system.db")))

    for candidate in candidates:
        try:
            os.makedirs(os.path.dirname(candidate), exist_ok=True)
            conn = sqlite3.connect(candidate)
            conn.close()
            return candidate
        except (OSError, sqlite3.Error):
            continue

    return candidates[-1]


DB_PATH = _resolve_db_path()
DATA_DIR = os.path.dirname(DB_PATH)

def get_connection():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


DEFAULT_SYSTEM_FEATURES = [
    # Master Workstation Modules (Super Admin can enable/disable entire dashboards)
    ("dashboard.admin", "dashboard", "Store Admin HQ", "Executive operations, staff RBAC, daily Z-report and system audit trail", 1, "admin"),
    ("dashboard.pharmacist", "dashboard", "Clinical Pharmacist Station", "Prescription queue, CDSS drug interactions, and Schedule X NDPS register", 1, "pharmacist"),
    ("dashboard.cashier", "dashboard", "Cashier (POS) Station", "Express checkout counter, barcode scanning, split payments, and receipt printer", 1, "cashier"),
    ("dashboard.inventory", "dashboard", "Inventory & Supply Chain Hub", "Multi-batch FEFO stock ledger, low stock alerts, GRN inwarding, and IoT cold-chain", 1, "inventory"),
    ("dashboard.delivery", "dashboard", "Home Delivery Fleet Kanban", "Live dispatch board, route tracking, cold-bag checklist, and 4-digit OTP proof", 1, "delivery"),

    # Cashier POS Features
    ("cashier.auto_refresh", "cashier", "Real-Time Stock Auto-Refresh", "Automatic background polling (every 3s) for live inventory synchronization without reload", 1, "cashier"),
    ("cashier.quick_add_med", "cashier", "Quick '+ Add New Medicine'", "Allows cashier to create urgent new medicine SKUs directly from POS billing screen", 1, "cashier"),
    ("cashier.import_rx", "cashier", "Import Approved Prescriptions", "Allows cashier to import clinically-verified doctor prescriptions into billing cart with 1 click", 1, "cashier"),
    ("cashier.sales_ledger", "cashier", "Sales Ledger & Past Receipts", "Historical sales invoice ledger search and instant thermal receipt reprinting", 1, "cashier"),
    ("cashier.z_report", "cashier", "End-of-Day Till Close / Z-Report", "Cashier terminal end-of-shift reconciliation and cash drawer variance tracking", 1, "cashier"),
    ("cashier.home_delivery", "cashier", "Route to Home Delivery Fleet", "Option to dispatch sale orders directly to bike fleet delivery kanban queue", 1, "cashier"),
    ("cashier.loyalty", "cashier", "Customer Loyalty Points", "Redeem loyalty reward points for discounts on counter medicine bills", 1, "cashier"),
    ("cashier.split_payment", "cashier", "Multi-Mode Split Payment", "Supports Cash, Dynamic UPI QR Code, and Credit/Debit Card payments", 1, "cashier"),

    # Clinical Pharmacist Features
    ("pharma.cdss_alerts", "pharma", "CDSS Drug Interaction Shield", "Real-time clinical alerts for contraindications, major drug-drug interactions & allergy collisions", 1, "pharmacist"),
    ("pharma.narcotics_register", "pharma", "Schedule X / NDPS Narcotic Sign-Off", "Controlled substances physical register, tamper-proof sign-off and doctor council verification", 1, "pharmacist"),
    ("pharma.rx_verification", "pharma", "Digital Prescription Intake & Verification", "Full clinical review lifecycle: Pending -> Clinically Verified -> Dispensing Approval", 1, "pharmacist"),
    ("pharma.refill_adherence", "pharma", "Chronic Medication Refill Adherence", "Automatic refill scheduling and adherence alerts for diabetic & cardiac patients", 1, "pharmacist"),
    ("pharma.collaborative_rx", "pharma", "OTC & Collaborative Prescribing", "Allows Clinical Pharmacist to issue OTC minor-ailment regimens and CPA collaborative prescriptions", 1, "pharmacist"),
    ("pharma.mtm_counseling", "pharma", "MTM, Patient Counseling & Renal Dosing", "Medication Therapy Management reviews, PPR 2015 Reg 9.3 counseling logs, and CrCl renal dose calculator", 1, "pharmacist"),
    ("pharma.adr_pharmacovigilance", "pharma", "ADR & Pharmacovigilance (PvPI)", "Adverse Drug Reaction surveillance, WHO-UMC causality grading, and PvPI safety reporting", 1, "pharmacist"),
    ("pharma.dispensary_ops", "pharma", "Pharmacist-in-Charge POS & Inventory", "Direct counter dispensing POS billing and clinical formulary stock management from Pharmacist station", 1, "pharmacist"),

    # Inventory Features
    ("inventory.fefo_enforcement", "inventory", "FEFO Expiry Prioritization", "First-Expiry-First-Out automated batch sorting and near-expiry risk indicators", 1, "inventory"),
    ("inventory.consignment_payout", "inventory", "Pay-on-Sale Consignment Ledger", "Vendor consignment accounting: tracks accrued liability and generates supplier payouts", 1, "inventory"),
    ("inventory.po_grn", "inventory", "Purchase Orders & GRN Inwarding", "Formal supplier procurement workflow: Draft -> Approved -> Inward Goods Receipt Note", 1, "inventory"),
    ("inventory.cold_chain_iot", "inventory", "IoT Cold-Chain Telemetry (2-8°C)", "Live IoT sensor feeds from pharmacy medical refrigerators with out-of-range alarm triggers", 1, "inventory"),
    ("inventory.low_stock_alerts", "inventory", "Automated Safety Stock Alerts", "Calculates Reorder Point (ROP) and highlights products below minimum shelf quantity", 1, "inventory"),

    # Store Admin Features
    ("admin.staff_rbac", "admin", "Staff Role-Based User Management", "Create, edit, reset passwords, and suspend staff accounts across all 5 roles", 1, "admin"),
    ("admin.daily_z_report", "admin", "Executive Daily Z-Report", "Official daily financial closing summary, tax liability breakdown, and drawer sign-off", 1, "admin"),
    ("admin.immutable_audit", "admin", "Immutable Forensic Audit Trail", "Tamper-evident activity logging for all clinical, inventory, and financial events", 1, "admin"),
    ("admin.db_backup", "admin", "Automated Database Backup & Export", "Snapshot database to backup directory and export encrypted system data files", 1, "admin"),
    ("admin.supervisor_inspect", "admin", "Live Workstation Inspection", "Allows supervisors to view real-time operation of any station in audit mode", 1, "admin"),

    # Delivery Fleet Features
    ("delivery.otp_verification", "delivery", "4-Digit OTP Proof-of-Delivery", "Requires customer one-time password verification before completing medicine handoff", 1, "delivery"),
    ("delivery.cold_pack_checklist", "delivery", "Cold-Bag Checklist for Temperature Drugs", "Enforces verified insulated ice-pack packaging before insulin/vaccine dispatch", 1, "delivery"),
    ("delivery.live_kanban", "delivery", "Live Delivery Dispatch Board", "3-Stage Kanban queue: Packaging & Verification -> In Transit -> Delivered & Settled", 1, "delivery"),

    # Global Quality & Safety Policies (TQM Policies)
    ("policy.strict_phone_validation", "policy", "Strict 10-Digit Phone Validation", "Enforces exactly 10-digit numeric mobile starting with 6-9 across all counter transactions", 1, "system"),
    ("policy.fefo_strict_block", "policy", "Block Expired Batch Dispensing", "Hard stops cashier from adding expired or < 30 days batches to billing cart", 1, "system"),
    ("policy.narcotic_doctor_reg", "policy", "Mandatory Doctor Registration No.", "Requires verified Medical Council Registration number for Schedule H and X drugs", 1, "system"),
    ("policy.maintenance_mode", "policy", "Pharmacy Maintenance Mode", "Displays system maintenance broadcast banner across all operational terminals", 0, "system"),
    ("policy.allow_store_discounts", "policy", "Allow Store-Level Discount Campaigns", "Allows Store Admin to run active POS medicine discounts; Super Admin retains kill-switch control", 1, "system")
]

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    # 1. Staff & Users Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS staff (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        role TEXT NOT NULL,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL DEFAULT 'password123',
        email TEXT,
        phone TEXT,
        branch TEXT DEFAULT 'Apex Central - Branch #01',
        status TEXT DEFAULT 'Active'
    );
    """)
    
    # Check if password column exists in older schemas
    cursor.execute("PRAGMA table_info(staff)")
    columns = [row["name"] for row in cursor.fetchall()]
    if "password" not in columns:
        cursor.execute("ALTER TABLE staff ADD COLUMN password TEXT NOT NULL DEFAULT 'password123'")
    if "status" not in columns:
        cursor.execute("ALTER TABLE staff ADD COLUMN status TEXT DEFAULT 'Active'")
    
    # 2. Presence & Active Sessions Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS active_sessions (
        session_id TEXT PRIMARY KEY,
        user_id TEXT NOT NULL,
        name TEXT NOT NULL,
        role TEXT NOT NULL,
        terminal_name TEXT NOT NULL,
        ip_address TEXT DEFAULT '127.0.0.1',
        status TEXT DEFAULT 'Online',
        last_action TEXT DEFAULT 'Logged In',
        login_time TEXT NOT NULL,
        last_heartbeat TEXT NOT NULL,
        FOREIGN KEY (user_id) REFERENCES staff (id)
    );
    """)
    
    # 3. Live Audit / Event Log Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS audit_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT NOT NULL,
        user_name TEXT NOT NULL,
        role TEXT NOT NULL,
        action TEXT NOT NULL,
        details TEXT,
        level TEXT DEFAULT 'INFO'
    );
    """)
    
    # 4. Medicines Catalog Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS medicines (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        generic TEXT NOT NULL,
        category TEXT NOT NULL,
        schedule TEXT NOT NULL,
        manufacturer TEXT NOT NULL,
        batch TEXT NOT NULL,
        expiry TEXT NOT NULL,
        days_to_expiry INTEGER NOT NULL,
        stock INTEGER NOT NULL,
        unit TEXT NOT NULL,
        mrp REAL NOT NULL,
        cost_price REAL NOT NULL,
        gst_pct REAL NOT NULL,
        rack TEXT NOT NULL,
        cold_chain INTEGER DEFAULT 0,
        interactions TEXT DEFAULT '[]'
    );
    """)
    
    # 5. Prescriptions Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS prescriptions (
        rx_id TEXT PRIMARY KEY,
        patient_name TEXT NOT NULL,
        patient_id TEXT NOT NULL,
        doctor_name TEXT NOT NULL,
        hospital TEXT NOT NULL,
        date TEXT NOT NULL,
        status TEXT NOT NULL,
        items TEXT NOT NULL,
        notes TEXT,
        verified_by TEXT,
        verified_at TEXT
    );
    """)
    
    # 6. Sales / Invoices Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS invoices (
        invoice_id TEXT PRIMARY KEY,
        timestamp TEXT NOT NULL,
        patient_name TEXT NOT NULL,
        cashier_name TEXT NOT NULL,
        payment_method TEXT NOT NULL,
        subtotal REAL NOT NULL,
        gst_amount REAL NOT NULL,
        total_amount REAL NOT NULL,
        items_json TEXT NOT NULL
    );
    """)
    
    # 7. Delivery Orders Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS delivery_orders (
        order_id TEXT PRIMARY KEY,
        patient_name TEXT NOT NULL,
        address TEXT NOT NULL,
        phone TEXT NOT NULL,
        agent_name TEXT NOT NULL,
        status TEXT NOT NULL,
        time_slot TEXT NOT NULL,
        items_count INTEGER NOT NULL,
        cold_chain_pack INTEGER DEFAULT 0,
        amount REAL NOT NULL,
        payment_status TEXT NOT NULL,
        otp TEXT DEFAULT '1234'
    );
    """)

    # 8. Patients Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS patients (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        age INTEGER,
        gender TEXT,
        phone TEXT NOT NULL,
        allergies TEXT DEFAULT '[]',
        chronic_conditions TEXT DEFAULT '[]',
        loyalty_points INTEGER DEFAULT 0,
        recent_doctor TEXT
    );
    """)

    # 9. Schedule H1 / Schedule X Narcotic Dispensing Register
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS narcotic_register (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT NOT NULL,
        rx_id TEXT NOT NULL,
        patient_name TEXT NOT NULL,
        patient_phone TEXT,
        doctor_name TEXT NOT NULL,
        doctor_reg_no TEXT,
        medicine_name TEXT NOT NULL,
        batch_no TEXT NOT NULL,
        quantity INTEGER NOT NULL,
        pharmacist_name TEXT NOT NULL,
        pharmacist_reg_no TEXT NOT NULL,
        auth_pin_verified INTEGER DEFAULT 1
    );
    """)

    # 10. Purchase Orders / GRN Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS purchase_orders (
        po_id TEXT PRIMARY KEY,
        date TEXT NOT NULL,
        supplier_name TEXT NOT NULL,
        status TEXT NOT NULL,
        items_json TEXT NOT NULL,
        total_amount REAL NOT NULL,
        received_date TEXT,
        created_by TEXT NOT NULL
    );
    """)

    # 11. Suppliers Directory
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS suppliers (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        contact_person TEXT,
        phone TEXT,
        email TEXT,
        gstin TEXT,
        address TEXT,
        payment_terms TEXT DEFAULT '30 Days Net'
    );
    """)

    # 12. Cold Chain IoT Temperature Logs
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS temperature_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT NOT NULL,
        sensor_id TEXT NOT NULL,
        temperature REAL NOT NULL,
        status TEXT NOT NULL,
        alert_triggered INTEGER DEFAULT 0
    );
    """)

    # 13. Chronic Patient Refill Adherence
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS refill_schedules (
        id TEXT PRIMARY KEY,
        patient_name TEXT NOT NULL,
        patient_phone TEXT NOT NULL,
        medicine_name TEXT NOT NULL,
        last_dispensed TEXT NOT NULL,
        next_due_date TEXT NOT NULL,
        status TEXT DEFAULT 'Scheduled'
    );
    """)

    # 14. End-of-Day Financial Z-Reports & Cash Reconciliation
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS z_reports (
        z_report_id TEXT PRIMARY KEY,
        report_date TEXT NOT NULL,
        generated_at TEXT NOT NULL,
        generated_by TEXT NOT NULL,
        opening_float REAL NOT NULL,
        cash_sales REAL NOT NULL,
        cash_payouts REAL NOT NULL,
        expected_cash REAL NOT NULL,
        actual_cash REAL NOT NULL,
        variance REAL NOT NULL,
        upi_sales REAL NOT NULL,
        card_sales REAL NOT NULL,
        total_sales REAL NOT NULL,
        total_gst REAL NOT NULL,
        cgst REAL NOT NULL,
        sgst REAL NOT NULL,
        total_bills INTEGER NOT NULL,
        status TEXT DEFAULT 'CLOSED & SIGNED',
        notes TEXT
    );
    """)
    
    
    # 15. Consignment Batches (Pay-on-Sale / Sale-or-Return Stock)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS consignment_batches (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        po_id TEXT NOT NULL,
        supplier_name TEXT NOT NULL,
        medicine_id TEXT,
        medicine_name TEXT NOT NULL,
        batch_no TEXT NOT NULL,
        received_date TEXT NOT NULL,
        received_qty INTEGER NOT NULL,
        cost_price REAL NOT NULL,
        selling_price REAL NOT NULL,
        units_sold INTEGER NOT NULL DEFAULT 0,
        units_paid INTEGER NOT NULL DEFAULT 0,
        total_paid REAL NOT NULL DEFAULT 0.0,
        status TEXT DEFAULT 'Active',
        created_at TEXT NOT NULL
    );
    """)

    # 16. Supplier Settlement Payouts (Payments to Company for Sold Stock)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS supplier_payouts (
        payout_id TEXT PRIMARY KEY,
        timestamp TEXT NOT NULL,
        supplier_name TEXT NOT NULL,
        po_id TEXT,
        medicine_name TEXT,
        units_settled INTEGER NOT NULL DEFAULT 0,
        rate REAL NOT NULL DEFAULT 0.0,
        amount_paid REAL NOT NULL,
        payment_mode TEXT NOT NULL DEFAULT 'NEFT Bank Transfer',
        reference_no TEXT,
        notes TEXT,
        paid_by TEXT NOT NULL
    );
    """)

    # 17. System Features & Modular Dashboard Governance
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS system_features (
        feature_key TEXT PRIMARY KEY,
        category TEXT NOT NULL,
        name TEXT NOT NULL,
        description TEXT NOT NULL,
        enabled INTEGER DEFAULT 1,
        dashboard_id TEXT,
        updated_at TEXT
    );
    """)

    # 18. Pharmacovigilance Adverse Drug Reaction (ADR) Reports
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS adr_reports (
        adr_id TEXT PRIMARY KEY,
        timestamp TEXT NOT NULL,
        patient_name TEXT NOT NULL,
        patient_id TEXT,
        medicine_name TEXT NOT NULL,
        batch_no TEXT,
        severity TEXT NOT NULL,
        causality TEXT NOT NULL,
        reaction_desc TEXT NOT NULL,
        action_taken TEXT NOT NULL,
        outcome TEXT DEFAULT 'Recovering',
        reported_by TEXT NOT NULL,
        status TEXT DEFAULT 'Logged & Reported to PvPI'
    );
    """)

    # 19. Clinical Pharmacist MTM, Counseling & Dose Interventions
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS clinical_interventions (
        intervention_id TEXT PRIMARY KEY,
        timestamp TEXT NOT NULL,
        patient_name TEXT NOT NULL,
        patient_phone TEXT,
        intervention_type TEXT NOT NULL,
        rx_id TEXT,
        medicine_involved TEXT NOT NULL,
        clinical_finding TEXT NOT NULL,
        recommendation_action TEXT NOT NULL,
        physician_notified TEXT,
        outcome_status TEXT DEFAULT 'Accepted & Implemented',
        pharmacist_name TEXT NOT NULL
    );
    """)

    # 20. Sales Returns, Refunds & Credit Notes
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS sales_returns (
        return_id TEXT PRIMARY KEY,
        timestamp TEXT NOT NULL,
        invoice_id TEXT NOT NULL,
        patient_name TEXT NOT NULL,
        reason TEXT NOT NULL,
        refund_method TEXT NOT NULL,
        refund_amount REAL NOT NULL,
        restocked INTEGER DEFAULT 1,
        items_json TEXT NOT NULL,
        processed_by TEXT NOT NULL
    );
    """)

    # 21. Admin-Governed Pharmacy Discount Campaigns
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS discount_campaigns (
        discount_id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        scope TEXT NOT NULL,
        target_value TEXT NOT NULL,
        target_name TEXT,
        discount_pct REAL NOT NULL,
        approved_by TEXT NOT NULL,
        approver_role TEXT NOT NULL,
        reason TEXT,
        valid_until TEXT NOT NULL,
        is_active INTEGER DEFAULT 1,
        created_at TEXT NOT NULL
    );
    """)

    # 22. Multi-Pharmacy SaaS Client Tenants & License Registry
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS pharmacy_tenants (
        tenant_id TEXT PRIMARY KEY,
        pharmacy_name TEXT NOT NULL,
        owner_name TEXT NOT NULL,
        owner_phone TEXT NOT NULL,
        owner_email TEXT,
        city TEXT NOT NULL,
        drug_license TEXT NOT NULL,
        gstin TEXT,
        plan TEXT NOT NULL DEFAULT 'Pro Clinical',
        monthly_fee REAL NOT NULL DEFAULT 4999.0,
        status TEXT NOT NULL DEFAULT 'Active',
        license_key TEXT UNIQUE NOT NULL,
        license_expiry TEXT NOT NULL,
        max_terminals INTEGER DEFAULT 5,
        modules_json TEXT NOT NULL,
        admin_username TEXT NOT NULL,
        support_notes TEXT,
        created_at TEXT NOT NULL,
        last_sync TEXT
    );
    """)

    # 23. Store Receiving Bank Account & Dynamic UPI Config
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS pharmacy_bank_config (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        account_holder TEXT NOT NULL,
        bank_name TEXT NOT NULL,
        account_number TEXT NOT NULL,
        ifsc_code TEXT NOT NULL,
        upi_id TEXT NOT NULL,
        merchant_name TEXT NOT NULL,
        branch_name TEXT DEFAULT '',
        updated_by TEXT,
        updated_at TEXT NOT NULL
    );
    """)

    # 24. Inventory Restock Allowance & Spend Logs
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS restock_budget (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        allocated_limit REAL NOT NULL DEFAULT 150000.0,
        spent_amount REAL NOT NULL DEFAULT 0.0,
        cycle_label TEXT NOT NULL,
        updated_by TEXT,
        updated_at TEXT NOT NULL
    );
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS restock_budget_logs (
        log_id TEXT PRIMARY KEY,
        timestamp TEXT NOT NULL,
        entry_type TEXT NOT NULL,
        amount REAL NOT NULL,
        note TEXT,
        actor TEXT
    );
    """)

    # 25. Employee Salary, Bonuses & Joining Payroll Register
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS staff_payroll (
        staff_id TEXT PRIMARY KEY,
        staff_name TEXT NOT NULL,
        role TEXT NOT NULL,
        joining_date TEXT NOT NULL,
        base_salary REAL NOT NULL DEFAULT 0.0,
        bonus_amount REAL NOT NULL DEFAULT 0.0,
        bonus_note TEXT DEFAULT '',
        pay_month TEXT NOT NULL,
        payment_status TEXT NOT NULL DEFAULT 'Unpaid',
        paid_date TEXT DEFAULT '',
        payment_mode TEXT DEFAULT 'Bank Transfer'
    );
    """)

    # 26. Promise Orders (Unavailable Medicines Requested at Billing)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS promise_orders (
        promise_id TEXT PRIMARY KEY,
        created_at TEXT NOT NULL,
        customer_name TEXT NOT NULL,
        customer_phone TEXT NOT NULL,
        medicine_name TEXT NOT NULL,
        qty INTEGER NOT NULL DEFAULT 1,
        expected_date TEXT DEFAULT '',
        notes TEXT DEFAULT '',
        status TEXT NOT NULL DEFAULT 'Pending',
        created_by TEXT DEFAULT 'Cashier',
        whatsapp_notified INTEGER DEFAULT 0
    );
    """)

    # 27. Near-Expiry Supplier Returns & Debit Notes
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS supplier_returns (
        return_id TEXT PRIMARY KEY,
        timestamp TEXT NOT NULL,
        med_id TEXT NOT NULL,
        medicine_name TEXT NOT NULL,
        batch_no TEXT NOT NULL,
        supplier_name TEXT NOT NULL,
        qty_returned INTEGER NOT NULL,
        credit_value REAL NOT NULL,
        reason TEXT DEFAULT 'Near-Expiry Return to Supplier',
        processed_by TEXT NOT NULL
    );
    """)

    # 28. Connected Banking Auto-Reconciliation Marks
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS bank_reconciliation (
        ref_id TEXT PRIMARY KEY,
        reconciled_at TEXT NOT NULL,
        reconciled_by TEXT NOT NULL
    );
    """)

    # Migration: Returnability Policy tracking on Medicines catalog
    cursor.execute("PRAGMA table_info(medicines)")
    med_cols = {row[1] for row in cursor.fetchall()}
    if "returnable_on_expiry" not in med_cols:
        cursor.execute("ALTER TABLE medicines ADD COLUMN returnable_on_expiry INTEGER DEFAULT 1")
    if "return_policy_note" not in med_cols:
        cursor.execute("ALTER TABLE medicines ADD COLUMN return_policy_note TEXT DEFAULT 'Supplier Credit Note Eligible'")
    cursor.execute(
        "UPDATE medicines SET returnable_on_expiry = 0, return_policy_note = 'Non-Returnable (Cold-Chain Biological)' "
        "WHERE cold_chain = 1 AND (return_policy_note IS NULL OR return_policy_note = 'Supplier Credit Note Eligible')"
    )

    # Seed initial default data
    seed_initial_data(cursor)
    
    conn.commit()
    conn.close()

def seed_initial_data(cursor):
    # Ensure Super Admin account exists in staff
    cursor.execute("SELECT COUNT(*) as count FROM staff WHERE username = 'superadmin'")
    if cursor.fetchone()["count"] == 0:
        cursor.execute("""
        INSERT INTO staff (id, name, role, username, password, email, phone, branch, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            "STF-00", "Chief System Architect", "Super Admin", "superadmin", "super123",
            "superadmin@tqmpharm.com", "9820000000", "Apex Enterprise HQ & Franchise Governance", "Active"
        ))

    # Ensure all default system features are seeded in system_features
    now_feature_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for f in DEFAULT_SYSTEM_FEATURES:
        cursor.execute("""
        INSERT OR IGNORE INTO system_features (feature_key, category, name, description, enabled, dashboard_id, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (f[0], f[1], f[2], f[3], f[4], f[5], now_feature_str))

    # 1. Staff default users
    cursor.execute("SELECT COUNT(*) as count FROM staff WHERE username != 'superadmin'")
    if cursor.fetchone()["count"] == 0:
        sample_staff = [
            ("STF-01", "Dr. Rajesh Kulkarni", "Admin", "admin", "admin123", "admin@tqmpharm.com", "+91 98201 00001", "Apex Central - Branch #01", "Active"),
            ("STF-02", "Pooja Sharma, R.Ph", "Pharmacist", "pharmacist", "pharma123", "pooja.pharma@tqmpharm.com", "+91 98201 00002", "Apex Central - Branch #01", "Active"),
            ("STF-03", "Amit Deshmukh", "Cashier", "cashier", "cash123", "amit.pos@tqmpharm.com", "+91 98201 00003", "Apex Central - Branch #01", "Active"),
            ("STF-04", "Vikram Rathore", "Inventory Manager", "inventory", "inv123", "vikram.inv@tqmpharm.com", "+91 98201 00004", "Apex Central - Branch #01", "Active"),
            ("STF-05", "Ramesh Kumar", "Delivery Agent", "delivery", "deliv123", "ramesh.logistics@tqmpharm.com", "+91 98201 00005", "Apex Central - Branch #01", "Active"),
        ]
        cursor.executemany("INSERT OR IGNORE INTO staff VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", sample_staff)

    # 2. Medicines Catalog
    cursor.execute("SELECT COUNT(*) as count FROM medicines")
    if cursor.fetchone()["count"] == 0:
        from data.mock_db import MEDICINES_CATALOG
        for m in MEDICINES_CATALOG:
            is_cold = bool(m.get("cold_chain"))
            ret_flag = 0 if is_cold else 1
            ret_note = "Non-Returnable (Cold-Chain Biological)" if is_cold else "Supplier Credit Note Eligible"
            cursor.execute("""
            INSERT INTO medicines (id, name, generic, category, schedule, manufacturer, batch, expiry, days_to_expiry, stock, unit, mrp, cost_price, gst_pct, rack, cold_chain, interactions, returnable_on_expiry, return_policy_note)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                m["id"], m["name"], m["generic"], m["category"], m["schedule"],
                m["manufacturer"], m["batch"], m["expiry"], m["days_to_expiry"],
                m["stock"], m["unit"], m["mrp"], m["cost_price"], m["gst_pct"],
                m["rack"], 1 if is_cold else 0, json.dumps(m.get("interactions", [])),
                ret_flag, ret_note
            ))

    # Ensure 2 realistic expired demonstration batches exist (1 Returnable + 1 Non-Returnable)
    cursor.execute("""
    INSERT OR IGNORE INTO medicines (id, name, generic, category, schedule, manufacturer, batch, expiry, days_to_expiry, stock, unit, mrp, cost_price, gst_pct, rack, cold_chain, interactions, returnable_on_expiry, return_policy_note)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        "MED-EXP-RET-01", "Pan-D Expired Returnable Lot", "Pantoprazole (40mg) + Domperidone (30mg)",
        "Gastrointestinal", "Schedule H", "Alkem Laboratories", "PD-EXP-24", "2026-11-15", -15,
        24, "Strip (15 caps)", 195.0, 135.0, 12.0, "RET-BIN-01", 0, "[]",
        1, "Returnable to Supplier (Up to 60d post-expiry Credit Note)"
    ))
    cursor.execute("""
    INSERT OR IGNORE INTO medicines (id, name, generic, category, schedule, manufacturer, batch, expiry, days_to_expiry, stock, unit, mrp, cost_price, gst_pct, rack, cold_chain, interactions, returnable_on_expiry, return_policy_note)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        "MED-EXP-NRET-01", "Mixtard Insulin Expired Lot", "Human Insulin (30/70)",
        "Endocrine / Insulin", "Schedule G", "Novo Nordisk", "INS-EXP-24", "2026-11-20", -10,
        22, "Vial (10ml)", 165.0, 120.0, 5.0, "QUARANTINE-FRIDGE", 1, "[]",
        0, "Non-Returnable (Cold-Chain / Opened Vial Policy)"
    ))

    # 3. Prescriptions Queue
    cursor.execute("SELECT COUNT(*) as count FROM prescriptions")
    if cursor.fetchone()["count"] == 0:
        from data.mock_db import PRESCRIPTIONS_QUEUE
        for rx in PRESCRIPTIONS_QUEUE:
            cursor.execute("""
            INSERT INTO prescriptions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                rx["rx_id"], rx["patient"], rx["patient_id"], rx["doctor"],
                rx["hospital"], rx["date"], rx["status"], json.dumps(rx["items"]),
                rx["notes"], None, None
            ))

    # 4. Delivery Orders
    cursor.execute("SELECT COUNT(*) as count FROM delivery_orders")
    if cursor.fetchone()["count"] == 0:
        from data.mock_db import DELIVERY_DISPATCH
        for d in DELIVERY_DISPATCH:
            cursor.execute("""
            INSERT INTO delivery_orders VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                d["order_id"], d["patient"], d["address"], d["phone"],
                d["agent"], d["status"], d["time_slot"], d["items_count"],
                1 if d.get("cold_chain_pack") else 0, d["amount"], d["payment"], "4821"
            ))

    # 5. Patients
    cursor.execute("SELECT COUNT(*) as count FROM patients")
    if cursor.fetchone()["count"] == 0:
        from data.mock_db import PATIENTS
        for p in PATIENTS:
            cursor.execute("""
            INSERT INTO patients VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                p["id"], p["name"], p["age"], p["gender"], p["phone"],
                json.dumps(p["allergies"]), json.dumps(p["chronic_conditions"]),
                p.get("loyalty_points", 100), p.get("recent_doctor", "")
            ))

    # 6. Suppliers
    cursor.execute("SELECT COUNT(*) as count FROM suppliers")
    if cursor.fetchone()["count"] == 0:
        sample_suppliers = [
            ("SUP-01", "MedLife Pharma Distributors", "Suresh Menon", "+91 98220 11223", "orders@medlife.com", "27AABCM1234F1Z5", "Plot 14, MIDC Industrial Area, Mumbai", "30 Days Net"),
            ("SUP-02", "Apex Healthcare Supply Co.", "Rajeev Khanna", "+91 98110 55443", "supply@apexhealth.in", "27AACCA9988G2Z1", "Unit 5, Pharma Logistics Park, Bhiwandi", "15 Days Net"),
            ("SUP-03", "ColdChain Vaccines India", "Dr. Arvind Nair", "+91 97690 44332", "logistics@coldchain.com", "27AABCC7744D1Z9", "Cold Hub 2, Vashi Cold Storage, Navi Mumbai", "Immediate (UPI/NEFT)")
        ]
        cursor.executemany("INSERT INTO suppliers VALUES (?, ?, ?, ?, ?, ?, ?, ?)", sample_suppliers)

    # 7. Initial Purchase Orders
    cursor.execute("SELECT COUNT(*) as count FROM purchase_orders")
    if cursor.fetchone()["count"] == 0:
        sample_pos = [
            ("PO-2026-881", "2026-10-05", "MedLife Pharma Distributors", "Goods Received", json.dumps([
                {"medicine": "Augmentin 625 Duo", "qty": 100, "rate": 148.00},
                {"medicine": "Pan-D Capsule", "qty": 150, "rate": 135.00}
            ]), 35050.00, "2026-10-07", "Vikram Rathore"),
            ("PO-2026-882", "2026-10-08", "ColdChain Vaccines India", "Pending Delivery", json.dumps([
                {"medicine": "Lantus Solostar Insulin Pen", "qty": 50, "rate": 540.00}
            ]), 27000.00, None, "Vikram Rathore")
        ]
        cursor.executemany("INSERT INTO purchase_orders VALUES (?, ?, ?, ?, ?, ?, ?, ?)", sample_pos)

    # 8. Initial Narcotic Register entries
    cursor.execute("SELECT COUNT(*) as count FROM narcotic_register")
    if cursor.fetchone()["count"] == 0:
        now = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("""
        INSERT INTO narcotic_register (timestamp, rx_id, patient_name, patient_phone, doctor_name, doctor_reg_no, medicine_name, batch_no, quantity, pharmacist_name, pharmacist_reg_no, auth_pin_verified)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
        """, (now, "RX-2026-077", "Suresh Mehta", "+91 98200 12345", "Dr. K. N. Joshi", "GMC-8823", "Alprax 0.5mg Tablet", "ALP-7703", 10, "Pooja Sharma, R.Ph", "PH-MH-44102"))

    # 9. Initial Cold Chain Logs
    cursor.execute("SELECT COUNT(*) as count FROM temperature_logs")
    if cursor.fetchone()["count"] == 0:
        base_time = datetime.now()
        for i in range(12):
            t_str = (base_time - timedelta(hours=i*2)).strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("""
            INSERT INTO temperature_logs (timestamp, sensor_id, temperature, status, alert_triggered)
            VALUES (?, ?, ?, ?, 0)
            """, (t_str, "SENSOR-FRIDGE-01", round(3.8 + (i % 4) * 0.3, 1), "Optimal (2-8°C)"))

    # 10. Initial Chronic Refills
    cursor.execute("SELECT COUNT(*) as count FROM refill_schedules")
    if cursor.fetchone()["count"] == 0:
        now_d = datetime.now()
        cursor.execute("""
        INSERT INTO refill_schedules VALUES (?, ?, ?, ?, ?, ?, ?)
        """, ("RF-101", "Rajesh Sharma", "+91 98765 43210", "Telma-H 40mg Tablet", (now_d - timedelta(days=25)).strftime("%Y-%m-%d"), (now_d + timedelta(days=5)).strftime("%Y-%m-%d"), "Due Soon"))
        cursor.execute("""
        INSERT INTO refill_schedules VALUES (?, ?, ?, ?, ?, ?, ?)
        """, ("RF-102", "Priya Verma", "+91 98112 34567", "Montair-LC Tablet", (now_d - timedelta(days=28)).strftime("%Y-%m-%d"), (now_d + timedelta(days=2)).strftime("%Y-%m-%d"), "Due Soon"))

    # 11. Initial Audit Logs
    cursor.execute("SELECT COUNT(*) as count FROM audit_logs")
    if cursor.fetchone()["count"] == 0:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("INSERT INTO audit_logs (timestamp, user_name, role, action, details, level) VALUES (?, ?, ?, ?, ?, ?)",
                       (now, "System", "System", "System Initialized", "All enterprise database tables verified and loaded.", "INFO"))

    # 12. Initial Consignment Batches (Pay-on-Sale Ledger)
    cursor.execute("SELECT COUNT(*) as count FROM consignment_batches")
    if cursor.fetchone()["count"] == 0:
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        date_str = (datetime.now() - timedelta(days=5)).strftime("%Y-%m-%d")
        sample_consignments = [
            ("PO-2026-901", "MedLife Pharma Distributors", "MED-001", "Augmentin 625 Duo Tablet", "AUG-2025-09", date_str, 100, 10.0, 100.0, 50, 0, 0.0, "Active", now_str),
            ("PO-2026-881", "Apex Healthcare Supply Co.", "MED-002", "Pan-D Capsule", "PAND-883", date_str, 150, 135.0, 199.0, 40, 0, 0.0, "Active", now_str),
            ("PO-2026-882", "ColdChain Vaccines India", "MED-005", "Lantus Solostar Insulin Pen", "LAN-4401", date_str, 50, 540.0, 685.0, 15, 0, 0.0, "Active", now_str),
        ]
        cursor.executemany("""
        INSERT INTO consignment_batches (po_id, supplier_name, medicine_id, medicine_name, batch_no, received_date, received_qty, cost_price, selling_price, units_sold, units_paid, total_paid, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, sample_consignments)

    # 13. Ensure staple OTC medicines exist for Pharmacist Minor Ailment prescribing
    otc_medicines = [
        ("MED-009", "Electral WHO ORS Sachet", "Oral Rehydration Salts IP", "Electrolyte / GI", "OTC", "FDC Ltd", "ORS-2026-A", "2028-06-30", 580, 200, "Sachet (21.8g)", 22.00, 14.50, 12.0, "A-02-A", 0, "[]"),
        ("MED-010", "Okacet (Cetirizine 10mg) Tablet", "Cetirizine Hydrochloride (10mg)", "Antiallergic / Antihistamine", "OTC", "Cipla Ltd", "OKA-4410", "2028-03-15", 470, 180, "Strip (10 tabs)", 21.00, 12.00, 12.0, "A-03-B", 0, '["Alcohol", "CNS Depressants"]'),
        ("MED-011", "Digene Acidity & Gas Relief Gel", "Magnesium Hydroxide + Simethicone + Aluminium Hydroxide", "Antacid / GI", "OTC", "Abbott India", "DIG-8820", "2027-11-30", 365, 90, "Bottle (200ml)", 148.00, 102.00, 12.0, "B-01-A", 0, '["Tetracyclines", "Fluoroquinolones"]'),
    ]
    cursor.executemany("""
    INSERT OR IGNORE INTO medicines (id, name, generic, category, schedule, manufacturer, batch, expiry, days_to_expiry, stock, unit, mrp, cost_price, gst_pct, rack, cold_chain, interactions)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, otc_medicines)

    # 14. Sample ADR Pharmacovigilance Reports
    cursor.execute("SELECT COUNT(*) as count FROM adr_reports")
    if cursor.fetchone()["count"] == 0:
        adr_ts = (datetime.now() - timedelta(days=2)).strftime("%Y-%m-%d %H:%M:%S")
        sample_adrs = [
            ("ADR-2026-001", adr_ts, "Rajesh Sharma", "PAT-1001", "Augmentin 625 Duo Tablet", "AUG-2025-09", "Severe", "Probable", "Maculopapular rash and urticaria reported within 2 hours of amoxicillin exposure.", "Discontinued drug; physician alerted for non-beta-lactam macrolide alternative.", "Recovering", "Pooja Sharma, R.Ph", "Logged & Reported to PvPI"),
            ("ADR-2026-002", adr_ts, "Priya Verma", "PAT-1002", "Telma-H 40mg Tablet", "TLM-9912", "Mild", "Possible", "Mild postural dizziness and dry cough noted during morning antihypertensive check-in.", "Counseled on slow posture changes; scheduled BP & electrolyte review with physician.", "Recovered", "Pooja Sharma, R.Ph", "Resolved & Closed"),
        ]
        cursor.executemany("""
        INSERT INTO adr_reports (adr_id, timestamp, patient_name, patient_id, medicine_name, batch_no, severity, causality, reaction_desc, action_taken, outcome, reported_by, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, sample_adrs)

    # 15. Sample Clinical Interventions (MTM, Renal Dosing & PPR 2015 Counseling)
    cursor.execute("SELECT COUNT(*) as count FROM clinical_interventions")
    if cursor.fetchone()["count"] == 0:
        int_ts = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")
        sample_interventions = [
            ("INT-2026-001", int_ts, "Rajesh Sharma", "+91 98765 43210", "Allergy Intervention", "RX-2026-089", "Augmentin 625 Duo Tablet", "Penicillin allergy documented in patient EHR conflicts with Amoxicillin/Clavulanate.", "Flagged Rx for physician substitution to Azithromycin 500mg.", "Dr. Vivek Mehra", "Accepted & Implemented", "Pooja Sharma, R.Ph"),
            ("INT-2026-002", int_ts, "Harish Patel", "+91 97234 56789", "Renal Dose Review", "RX-2026-091", "Dolo 650 Tablet", "Stage 3 CKD (CrCl 42 mL/min); avoid nephrotoxic NSAIDs for analgesia.", "Counseled on paracetamol max 2g/day ceiling and renal hydration precautions.", "Dr. K. N. Joshi", "Accepted & Implemented", "Pooja Sharma, R.Ph"),
            ("INT-2026-003", int_ts, "Priya Verma", "+91 98112 34567", "PPR 2015 Patient Counseling", "RX-2026-090", "Pan-D Capsule & Montair-LC", "Reviewed administration timing and asthma trigger avoidance during refill pickup.", "Instructed 30-min pre-breakfast Pan-D dosing and bedtime Montair-LC adherence.", "", "Completed & Documented", "Pooja Sharma, R.Ph"),
        ]
        cursor.executemany("""
        INSERT INTO clinical_interventions (intervention_id, timestamp, patient_name, patient_phone, intervention_type, rx_id, medicine_involved, clinical_finding, recommendation_action, physician_notified, outcome_status, pharmacist_name)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, sample_interventions)

    # 16. Sample Admin-Governed Pharmacy Discount Campaigns
    cursor.execute("SELECT COUNT(*) as count FROM discount_campaigns")
    if cursor.fetchone()["count"] == 0:
        disc_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        valid_90 = (datetime.now() + timedelta(days=90)).strftime("%Y-%m-%d")
        valid_45 = (datetime.now() + timedelta(days=45)).strftime("%Y-%m-%d")
        valid_30 = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
        sample_discounts = [
            ("DSC-2026-001", "Wellness & OTC Preventive Care", "CATEGORY", "OTC / Antiseptic", "OTC / Antiseptic", 10.0, "Vikram Mehta (Store Admin)", "Admin", "Store Admin quarterly wellness promotion (excludes Schedule H/X drugs).", valid_90, 1, disc_ts),
            ("DSC-2026-002", "Chronic Care Relief — Telma-H", "MEDICINE", "MED-004", "Telma-H 40mg Tablet", 8.0, "Vikram Mehta (Store Admin)", "Admin", "Manufacturer pass-through savings approved for regular hypertensive refills.", valid_45, 1, disc_ts),
            ("DSC-2026-003", "Near-Expiry Clearance (< 120 Days)", "NEAR_EXPIRY", "120", "Batches expiring within 120 days", 15.0, "Vikram Mehta (Store Admin)", "Admin", "FEFO wastage prevention drive — review with Inventory & Store Admin before activating.", valid_30, 0, disc_ts),
        ]
        cursor.executemany("""
        INSERT INTO discount_campaigns (discount_id, title, scope, target_value, target_name, discount_pct, approved_by, approver_role, reason, valid_until, is_active, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, sample_discounts)

    # 17. Sample SaaS Client Pharmacies Managed by Super Admin
    cursor.execute("SELECT COUNT(*) as count FROM pharmacy_tenants")
    if cursor.fetchone()["count"] == 0:
        t_now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        exp_365 = (datetime.now() + timedelta(days=365)).strftime("%Y-%m-%d")
        exp_180 = (datetime.now() + timedelta(days=180)).strftime("%Y-%m-%d")
        exp_14 = (datetime.now() + timedelta(days=14)).strftime("%Y-%m-%d")
        exp_60 = (datetime.now() + timedelta(days=60)).strftime("%Y-%m-%d")
        sample_tenants = [
            ("PHM-001", "Apex Central Pharmacy", "Dr. Rajesh Kulkarni", "9820011223", "rajesh@apexcentral.in", "Navi Mumbai", "MH-TZ2-441902", "27AABCS1429B1Z2", "Enterprise Chain", 9999.0, "Active", "TQM-APEX-9901-ENT", exp_365, 12, '["admin", "pharmacist", "pos", "inventory", "delivery"]', "admin", "Flagship primary terminal with full cold-chain & NDPS suite.", t_now, t_now),
            ("PHM-002", "Sanjeevani Health & Meds", "Ananya Deshpande", "9823045671", "owner@sanjeevani.in", "Pune", "MH-PU4-319204", "27AAECS7841C1Z9", "Pro Clinical", 4999.0, "Active", "TQM-SANJ-4821-PRO", exp_180, 6, '["admin", "pharmacist", "pos", "inventory"]', "admin_sanjeevani", "Annual billing cycle; requested QR + POS discount governance.", t_now, t_now),
            ("PHM-003", "CarePlus Chemist & Druggist", "Sandeep Joshi", "9892177889", "careplus@chemist.in", "Thane", "MH-TH1-208841", "27AABFC5102N1Z4", "Starter", 1999.0, "Trial", "TQM-CARE-2204-TRL", exp_14, 2, '["pos", "inventory"]', "admin_careplus", "14-day evaluation trial — follow up on Day 10 for Pro upgrade.", t_now, t_now),
            ("PHM-004", "Lifeline 24x7 Pharmacy", "Farhan Patel", "9825099812", "farhan@lifeline24x7.in", "Surat", "GJ-SR2-559103", "24AADFL9012M1Z8", "Pro Clinical", 4999.0, "Suspended", "TQM-LIFE-6618-PRO", exp_60, 5, '["admin", "pharmacist", "pos", "inventory"]', "admin_lifeline", "Temporarily suspended pending monthly invoice settlement.", t_now, t_now),
        ]
        cursor.executemany("""
        INSERT INTO pharmacy_tenants (tenant_id, pharmacy_name, owner_name, owner_phone, owner_email, city, drug_license, gstin, plan, monthly_fee, status, license_key, license_expiry, max_terminals, modules_json, admin_username, support_notes, created_at, last_sync)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, sample_tenants)

    # 18. Default Store Receiving Bank Account & UPI Details
    cursor.execute("SELECT COUNT(*) as count FROM pharmacy_bank_config")
    if cursor.fetchone()["count"] == 0:
        b_now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("""
        INSERT INTO pharmacy_bank_config (id, account_holder, bank_name, account_number, ifsc_code, upi_id, merchant_name, branch_name, updated_by, updated_at)
        VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            "Apex Central Pharmacy Pvt Ltd",
            "HDFC Bank",
            "50200048192011",
            "HDFC0001248",
            "apexpharmacy@hdfcbank",
            "Apex Central Pharmacy",
            "Sector 15, Vashi, Navi Mumbai",
            "Dr. Rajesh Kulkarni",
            b_now,
        ))

    # 19. Default Inventory Restock Allowance & Audit Log
    cursor.execute("SELECT COUNT(*) as count FROM restock_budget")
    if cursor.fetchone()["count"] == 0:
        r_now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cycle_lbl = datetime.now().strftime("%B %Y")
        cursor.execute("""
        INSERT INTO restock_budget (id, allocated_limit, spent_amount, cycle_label, updated_by, updated_at)
        VALUES (1, 150000.0, 24500.0, ?, 'Dr. Rajesh Kulkarni', ?)
        """, (cycle_lbl, r_now))
        cursor.executemany("""
        INSERT INTO restock_budget_logs (log_id, timestamp, entry_type, amount, note, actor)
        VALUES (?, ?, ?, ?, ?, ?)
        """, [
            ("RBG-INIT-01", r_now, "ALLOCATE", 150000.0, f"Monthly inventory restocking allowance approved for {cycle_lbl}.", "Dr. Rajesh Kulkarni"),
            ("RBG-INIT-02", r_now, "PO_SPEND", 24500.0, "Initial GRN batch settlement deducted from restock allowance.", "Vikram Rathore"),
        ])

    # 20. Sample Employee Salary, Bonus & Joining Payroll Records
    cursor.execute("SELECT COUNT(*) as count FROM staff_payroll")
    if cursor.fetchone()["count"] == 0:
        pay_month = datetime.now().strftime("%Y-%m")
        today_iso = datetime.now().strftime("%Y-%m-%d")
        sample_payroll = [
            ("STF-01", "Dr. Rajesh Kulkarni", "Admin", "2022-04-01", 72000.0, 5000.0, "Quarterly Store Compliance Bonus", pay_month, "Paid", today_iso, "Bank Transfer"),
            ("STF-02", "Pooja Sharma, R.Ph", "Pharmacist", "2023-01-15", 48000.0, 3500.0, "CDSS Zero-Error Clinical Safety Incentive", pay_month, "Paid", today_iso, "Bank Transfer"),
            ("STF-03", "Amit Deshmukh", "Cashier", "2024-03-10", 26000.0, 2000.0, "Weekend Peak Counter Incentive", pay_month, "Unpaid", "", "UPI"),
            ("STF-04", "Vikram Rathore", "Inventory Manager", "2023-08-20", 34000.0, 2500.0, "Zero-Expired-Shrinkage Bonus", pay_month, "Unpaid", "", "Bank Transfer"),
            ("STF-05", "Ramesh Kumar", "Delivery Agent", "2025-02-01", 21000.0, 1500.0, "On-Time Cold-Chain Delivery Bonus", pay_month, "Unpaid", "", "UPI"),
        ]
        cursor.executemany("""
        INSERT INTO staff_payroll (staff_id, staff_name, role, joining_date, base_salary, bonus_amount, bonus_note, pay_month, payment_status, paid_date, payment_mode)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, sample_payroll)

    # 21. Sample Promise Orders (Backordered Unavailable Medicines)
    cursor.execute("SELECT COUNT(*) as count FROM promise_orders")
    if cursor.fetchone()["count"] == 0:
        p_now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.executemany("""
        INSERT INTO promise_orders (promise_id, created_at, customer_name, customer_phone, medicine_name, qty, expected_date, notes, status, created_by, whatsapp_notified)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, [
            ("PRM-101", p_now, "Suresh Patil", "9820112233", "Rosuvastatin 20mg (Crestor)", 2, datetime.now().strftime("%Y-%m-%d"), "Patient needs evening refill; notify via WhatsApp on arrival.", "Ordered", "Amit Deshmukh", 0),
            ("PRM-102", p_now, "Anjali Verma", "9819445566", "Sitagliptin 50mg + Metformin", 1, datetime.now().strftime("%Y-%m-%d"), "Out of stock at front counter during billing.", "Arrived", "Amit Deshmukh", 0),
        ])

    # 22. Sample Near-Expiry Return to Supplier Debit Note
    cursor.execute("SELECT COUNT(*) as count FROM supplier_returns")
    if cursor.fetchone()["count"] == 0:
        sr_now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("""
        INSERT INTO supplier_returns (return_id, timestamp, med_id, medicine_name, batch_no, supplier_name, qty_returned, credit_value, reason, processed_by)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, ("SRET-101", sr_now, "MED-004", "Atorvastatin 20mg Tablet", "ATV-8802", "MedLife Pharma Distributors", 10, 1450.0, "Proactive 60-day near-expiry supplier exchange credit", "Vikram Rathore"))



# --- USER AUTHENTICATION & STAFF CRUD FUNCTIONS ---

def authenticate_user(username, password):
    ok, clean, _ = validate_login_input(username, password)
    if not ok:
        return None
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM staff WHERE (username = ? OR id = ?) AND status = 'Active'", (clean["username"], clean["username"]))
    user = cur.fetchone()
    conn.close()
    if user and user["password"] == clean["password"]:
        return dict(user)
    return None

def get_all_staff():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, name, role, username, password, email, phone, branch, status FROM staff ORDER BY role ASC, name ASC")
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def create_staff_user(staff_id, name, role, username, password, email, phone, branch):
    ok, clean, err = validate_staff_input(staff_id, name, role, username, password, email, phone, branch)
    if not ok:
        return False, err

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
        INSERT INTO staff (id, name, role, username, password, email, phone, branch, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Active')
        """, (
            clean["staff_id"], clean["name"], clean["role"], clean["username"],
            clean["password"], clean["email"], clean["phone"], clean["branch"]
        ))
        conn.commit()
        success, err = True, None
    except sqlite3.IntegrityError as e:
        success, err = False, f"Username or User ID already exists ({e})"
    except Exception as e:
        success, err = False, str(e)
    finally:
        conn.close()
    return success, err

def update_staff_user(staff_id, name, role, username, password, email, phone, branch, status="Active"):
    ok, clean, err = validate_staff_input(staff_id, name, role, username, password, email, phone, branch, status)
    if not ok:
        return False, err

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
        UPDATE staff 
        SET name = ?, role = ?, username = ?, password = ?, email = ?, phone = ?, branch = ?, status = ?
        WHERE id = ?
        """, (
            clean["name"], clean["role"], clean["username"], clean["password"],
            clean["email"], clean["phone"], clean["branch"], clean["status"], clean["staff_id"]
        ))
        conn.commit()
        if cur.rowcount == 0:
            success, err = False, "Staff user not found."
        else:
            success, err = True, None
    except sqlite3.IntegrityError as e:
        success, err = False, f"Username already exists ({e})"
    except Exception as e:
        success, err = False, str(e)
    finally:
        conn.close()
    return success, err

def delete_staff_user(staff_id):
    ok, sid, _ = validate_identifier(staff_id, "Staff ID", 2, 30)
    if not ok or sid.upper() == "STF-00":
        return False

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT username FROM staff WHERE id = ?", (sid,))
        row = cur.fetchone()
        if row and row["username"] == "superadmin":
            return False
        cur.execute("DELETE FROM staff WHERE id = ?", (sid,))
        conn.commit()
        success = cur.rowcount > 0
    except Exception:
        success = False
    finally:
        conn.close()
    return success


# --- MEDICINES & INVENTORY CRUD FUNCTIONS ---

def get_all_medicines():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM medicines ORDER BY CASE WHEN days_to_expiry > 0 THEN 0 ELSE 1 END, name ASC")
    rows = cur.fetchall()
    conn.close()
    res = []
    for r in rows:
        d = dict(r)
        d["interactions"] = json.loads(d.get("interactions", "[]"))
        d["cold_chain"] = bool(d.get("cold_chain", 0))
        raw_ret = d.get("returnable_on_expiry")
        d["returnable_on_expiry"] = bool(int(raw_ret)) if raw_ret is not None else (not d["cold_chain"])
        d["return_policy_note"] = d.get("return_policy_note") or (
            "Non-Returnable (Cold-Chain Biological)" if d["cold_chain"] else "Supplier Credit Note Eligible"
        )
        res.append(d)
    return res

def add_medicine(med_data):
    ok, clean, err = validate_medicine_data(med_data)
    if not ok:
        return False, err

    raw_ret = med_data.get("returnable_on_expiry") if isinstance(med_data, dict) else None
    is_ret = (0 if clean["cold_chain"] else 1) if raw_ret is None else (1 if bool(int(raw_ret) if str(raw_ret).isdigit() else raw_ret) else 0)
    ret_note = str((med_data.get("return_policy_note") if isinstance(med_data, dict) else "") or "").strip()[:160]
    if not ret_note:
        ret_note = "Supplier Credit Note Eligible" if is_ret else "Non-Returnable (Write-Off on Expiry)"

    conn = get_connection()
    cur = conn.cursor()
    try:
        med_id = clean["id"] or f"MED-{int(datetime.now().timestamp())}"
        cur.execute("""
        INSERT INTO medicines (id, name, generic, category, schedule, manufacturer, batch, expiry, days_to_expiry, stock, unit, mrp, cost_price, gst_pct, rack, cold_chain, interactions, returnable_on_expiry, return_policy_note)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            med_id, clean["name"], clean["generic"], clean["category"], clean["schedule"],
            clean["manufacturer"], clean["batch"], clean["expiry"], clean["days_to_expiry"],
            clean["stock"], clean["unit"], clean["mrp"], clean["cost_price"], clean["gst_pct"],
            clean["rack"], 1 if clean["cold_chain"] else 0, json.dumps(clean["interactions"]),
            is_ret, ret_note
        ))
        conn.commit()
        success, err = True, None
    except sqlite3.IntegrityError as e:
        success, err = False, f"Medicine ID already exists ({e})"
    except Exception as e:
        success, err = False, str(e)
    finally:
        conn.close()
    return success, err

def update_medicine_stock(med_id, delta):
    ok, clean, _ = validate_stock_delta(med_id, delta)
    if not ok:
        return False

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT stock FROM medicines WHERE id = ?", (clean["med_id"],))
        row = cur.fetchone()
        if not row or (row["stock"] + clean["delta"]) < 0:
            return False
        cur.execute("UPDATE medicines SET stock = stock + ? WHERE id = ?", (clean["delta"], clean["med_id"]))
        conn.commit()
        success = cur.rowcount > 0
    except Exception:
        success = False
    finally:
        conn.close()
    return success

def delete_medicine(med_id):
    ok, clean_id, _ = validate_identifier(med_id, "Medicine ID", 2, 40)
    if not ok:
        return False
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM medicines WHERE id = ?", (clean_id,))
        conn.commit()
        success = cur.rowcount > 0
    except Exception:
        success = False
    finally:
        conn.close()
    return success


# --- PRESCRIPTIONS CRUD FUNCTIONS ---

def get_all_prescriptions():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM prescriptions ORDER BY date DESC, rx_id DESC")
    rows = cur.fetchall()
    conn.close()
    res = []
    for r in rows:
        d = dict(r)
        try:
            raw_items = json.loads(d.get("items", "[]"))
        except Exception:
            raw_items = []
        norm_items = []
        for it in raw_items:
            if isinstance(it, dict):
                norm_items.append({
                    "medicine": it.get("medicine", "Medicine"),
                    "dosage": it.get("dosage", "1 tab daily"),
                    "qty": it.get("qty", 10),
                    "duration": it.get("duration", "As directed")
                })
            elif isinstance(it, str):
                norm_items.append({
                    "medicine": it,
                    "dosage": "1 tab daily",
                    "qty": 10,
                    "duration": "As directed"
                })
        d["items"] = norm_items
        res.append(d)
    return res

def add_prescription(rx_data):
    ok, clean, err = validate_prescription_data(rx_data)
    if not ok:
        return False, err

    conn = get_connection()
    cur = conn.cursor()
    try:
        rx_id = clean["rx_id"] or f"RX-2026-{int(datetime.now().timestamp())}"
        patient_name = clean["patient_name"]
        patient_id = clean["patient_id"]

        # If patient_id was not provided, look up patient by name or auto-generate
        if not patient_id:
            cur.execute("SELECT id FROM patients WHERE LOWER(name) = LOWER(?)", (patient_name,))
            p_row = cur.fetchone()
            if p_row:
                patient_id = p_row["id"]
            else:
                patient_id = f"PAT-{secrets.token_hex(2).upper()}"
                cur.execute("""
                INSERT INTO patients (id, name, age, gender, phone, allergies, chronic_conditions, loyalty_points, recent_doctor)
                VALUES (?, ?, 30, 'Unknown', '+91 98200 00000', '[]', '[]', 0, ?)
                """, (patient_id, patient_name, clean["doctor_name"]))

        cur.execute("""
        INSERT INTO prescriptions (rx_id, patient_name, patient_id, doctor_name, hospital, date, status, items, notes, verified_by, verified_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            rx_id, patient_name, patient_id,
            clean["doctor_name"], clean["hospital"], clean["date"],
            clean["status"], json.dumps(clean["items"]), clean["notes"],
            clean["verified_by"], clean["verified_at"]
        ))
        conn.commit()
        success, err = True, None
    except sqlite3.IntegrityError as e:
        success, err = False, f"Prescription ID already exists ({e})"
    except Exception as e:
        success, err = False, str(e)
    finally:
        conn.close()
    return success, err

def update_prescription_status(rx_id, status, verified_by=None):
    ok, clean_id, _ = validate_identifier(rx_id, "Prescription ID", 2, 40)
    if not ok:
        return False
    ok, clean_status, _ = validate_required_text(status, "Prescription status", 2, 80)
    if not ok:
        return False
    clean_verifier = None
    if verified_by is not None and str(verified_by).strip():
        ok, clean_verifier, _ = validate_required_text(str(verified_by), "Verifier", 2, 100)
        if not ok:
            return False

    conn = get_connection()
    cur = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        if clean_verifier:
            cur.execute("UPDATE prescriptions SET status = ?, verified_by = ?, verified_at = ? WHERE rx_id = ?", (clean_status, clean_verifier, now, clean_id))
        else:
            cur.execute("UPDATE prescriptions SET status = ? WHERE rx_id = ?", (clean_status, clean_id))
        conn.commit()
        success = cur.rowcount > 0
    except Exception:
        success = False
    finally:
        conn.close()
    return success


# --- INVOICES / BILLING CRUD FUNCTIONS ---

def create_invoice(invoice_data):
    strict_phone = get_feature_flag("policy.strict_phone_validation", True)
    strict_fefo = get_feature_flag("policy.fefo_strict_block", True)
    ok, clean, err = validate_invoice_data(invoice_data, strict_phone=strict_phone)
    if not ok:
        return False, err

    conn = get_connection()
    cur = conn.cursor()
    try:
        for it in clean["items"]:
            med_id = it.get("med_id") or it.get("id")
            qty = it["qty"]
            if med_id:
                cur.execute("SELECT id, name, stock, days_to_expiry FROM medicines WHERE id = ?", (med_id,))
                med_row = cur.fetchone()
                if med_row:
                    if med_row["stock"] < qty:
                        return False, f"Insufficient stock for {med_row['name']} (Available: {med_row['stock']}, Requested: {qty})."
                    if strict_fefo and med_row["days_to_expiry"] <= 0:
                        return False, f"Cannot dispense expired batch for {med_row['name']}."

        inv_id = clean["invoice_id"] or f"INV-{int(datetime.now().timestamp())}"
        inv_ts = clean["timestamp"] or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        items_list = clean["items"]

        cur.execute("""
        INSERT INTO invoices (invoice_id, timestamp, patient_name, cashier_name, payment_method, subtotal, gst_amount, total_amount, items_json)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            inv_id, inv_ts, clean["patient_name"],
            clean["cashier_name"], clean["payment_method"], clean["subtotal"],
            clean["gst_amount"], clean["total_amount"], json.dumps(items_list)
        ))
        # Deduct stock for all items
        for it in items_list:
            med_id = it.get("med_id") or it.get("id")
            qty = it["qty"]
            if med_id:
                cur.execute("UPDATE medicines SET stock = MAX(0, stock - ?) WHERE id = ?", (qty, med_id))
        # Attribute sold units to active consignment batches for Pay-on-Sale tracking
        for it in items_list:
            med_id = it.get("med_id") or it.get("id")
            med_name = it.get("name") or it.get("medicine")
            qty = it["qty"]
            if not med_id and not med_name:
                continue
            cur.execute("""
            SELECT id, received_qty, units_sold 
            FROM consignment_batches 
            WHERE (medicine_id = ? OR medicine_name = ?) AND (received_qty > units_sold)
            ORDER BY received_date ASC, id ASC
            """, (med_id, med_name))
            c_batches = cur.fetchall()
            rem = qty
            for cb in c_batches:
                avail = cb["received_qty"] - cb["units_sold"]
                if avail > 0:
                    take = min(avail, rem)
                    cur.execute("UPDATE consignment_batches SET units_sold = units_sold + ? WHERE id = ?", (take, cb["id"]))
                    rem -= take
                    if rem <= 0:
                        break
        conn.commit()
        success, err = True, None
    except sqlite3.IntegrityError as e:
        success, err = False, f"Invoice ID already exists ({e})"
    except Exception as e:
        success, err = False, str(e)
    finally:
        conn.close()
    return success, err

def get_all_invoices(limit=100):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM invoices ORDER BY timestamp DESC LIMIT ?", (limit,))
    rows = cur.fetchall()
    conn.close()
    res = []
    for r in rows:
        d = dict(r)
        try:
            raw_items = json.loads(d.get("items_json", "[]"))
        except Exception:
            raw_items = []
        norm_items = []
        for it in raw_items:
            if isinstance(it, dict):
                norm_items.append({
                    "med_id": it.get("med_id", "MED-000"),
                    "name": it.get("name", "Medicine Item"),
                    "batch": it.get("batch", "STD-01"),
                    "qty": it.get("qty", 1),
                    "rate": float(it.get("rate", 0.0)),
                    "amount": float(it.get("amount", it.get("rate", 0.0) * it.get("qty", 1)))
                })
            elif isinstance(it, str):
                tot = float(d.get("total_amount", 0.0))
                cnt = max(1, len(raw_items))
                norm_items.append({
                    "med_id": "MED-GEN",
                    "name": it,
                    "batch": "STD-01",
                    "qty": 1,
                    "rate": round(tot / cnt, 2),
                    "amount": round(tot / cnt, 2)
                })
        d["items"] = norm_items
        res.append(d)
    return res



# --- DELIVERY DISPATCH CRUD FUNCTIONS ---

def get_all_deliveries():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM delivery_orders ORDER BY order_id DESC")
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def create_delivery_order(deliv_data):
    ok, clean, err = validate_delivery_data(deliv_data)
    if not ok:
        return False, err

    conn = get_connection()
    cur = conn.cursor()
    try:
        order_id = clean["order_id"] or f"ORD-{int(datetime.now().timestamp())}"
        cur.execute("""
        INSERT INTO delivery_orders (order_id, patient_name, address, phone, agent_name, status, time_slot, items_count, cold_chain_pack, amount, payment_status, otp)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            order_id, clean["patient_name"], clean["address"],
            clean["phone"], clean["agent_name"], clean["status"],
            clean["time_slot"], clean["items_count"],
            1 if clean["cold_chain_pack"] else 0,
            clean["amount"], clean["payment_status"], clean["otp"]
        ))
        conn.commit()
        success, err = True, None
    except sqlite3.IntegrityError as e:
        success, err = False, f"Order ID already exists ({e})"
    except Exception as e:
        success, err = False, str(e)
    finally:
        conn.close()
    return success, err

def update_delivery_status(order_id, status):
    ok, clean_id, _ = validate_identifier(order_id, "Order ID", 2, 40)
    if not ok:
        return False
    ok, clean_status, _ = validate_required_text(status, "Delivery status", 2, 80)
    if not ok:
        return False

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("UPDATE delivery_orders SET status = ? WHERE order_id = ?", (clean_status, clean_id))
        conn.commit()
        success = cur.rowcount > 0
    except Exception:
        success = False
    finally:
        conn.close()
    return success


# --- NARCOTIC & PATIENTS & LOGS ---

def add_narcotic_record(rec_data):
    req_reg = get_feature_flag("policy.narcotic_doctor_reg", True)
    ok, clean, _ = validate_narcotic_data(rec_data, require_doctor_reg=req_reg)
    if not ok:
        return False

    conn = get_connection()
    cur = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        cur.execute("""
        INSERT INTO narcotic_register (timestamp, rx_id, patient_name, patient_phone, doctor_name, doctor_reg_no, medicine_name, batch_no, quantity, pharmacist_name, pharmacist_reg_no, auth_pin_verified)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            now, clean["rx_id"], clean["patient_name"], clean["patient_phone"],
            clean["doctor_name"], clean["doctor_reg_no"],
            clean["medicine_name"], clean["batch_no"], clean["quantity"],
            clean["pharmacist_name"], clean["pharmacist_reg_no"], 1
        ))
        conn.commit()
        success = True
    except Exception:
        success = False
    finally:
        conn.close()
    return success

def get_narcotic_records():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM narcotic_register ORDER BY id DESC")
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_all_patients():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM patients ORDER BY name ASC")
    rows = cur.fetchall()
    conn.close()
    res = []
    for r in rows:
        d = dict(r)
        d["allergies"] = json.loads(d.get("allergies", "[]"))
        d["chronic_conditions"] = json.loads(d.get("chronic_conditions", "[]"))
        res.append(d)
    return res

def add_patient(p_data):
    ok, clean, _ = validate_patient_data(p_data)
    if not ok:
        return False

    conn = get_connection()
    cur = conn.cursor()
    try:
        p_id = clean["id"] or f"PAT-{secrets.token_hex(2).upper()}"
        cur.execute("""
        INSERT INTO patients (id, name, age, gender, phone, allergies, chronic_conditions, loyalty_points, recent_doctor)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            p_id, clean["name"], clean["age"], clean["gender"], clean["phone"],
            json.dumps(clean["allergies"]), json.dumps(clean["chronic_conditions"]),
            clean["loyalty_points"], clean["recent_doctor"]
        ))
        conn.commit()
        success = True
    except Exception:
        success = False
    finally:
        conn.close()
    return success

def get_all_suppliers():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM suppliers ORDER BY name ASC")
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def add_supplier(sup_data) -> Tuple[bool, Optional[str]]:
    ok, clean, err = validate_supplier_data(sup_data)
    if not ok:
        return False, err

    conn = get_connection()
    cur = conn.cursor()
    try:
        raw_id = clean.get("id")
        if raw_id is not None and str(raw_id).strip():
            ok_id, sup_id, err_id = validate_identifier(raw_id, "Supplier ID", 2, 40)
            if not ok_id:
                return False, err_id
        else:
            sup_id = f"SUP-{secrets.token_hex(2).upper()}"

        cur.execute("""
        INSERT INTO suppliers (id, name, contact_person, phone, email, gstin, address, payment_terms)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            sup_id, clean["name"], clean["contact_person"], clean["phone"],
            clean["email"], clean["gstin"], clean["address"], clean["payment_terms"]
        ))
        conn.commit()
        return True, None
    except sqlite3.IntegrityError as e:
        return False, f"Supplier ID already exists ({e})"
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()

def get_all_purchase_orders():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM purchase_orders ORDER BY date DESC")
    rows = cur.fetchall()
    conn.close()
    res = []
    for r in rows:
        d = dict(r)
        try:
            raw_items = json.loads(d.get("items_json", "[]"))
        except Exception:
            raw_items = []
        norm_items = []
        for it in raw_items:
            if isinstance(it, dict):
                m_label = it.get("medicine") or it.get("name") or it.get("med_name") or it.get("med_id") or "Medicine"
                norm_items.append({
                    "medicine": m_label,
                    "name": m_label,
                    "med_id": it.get("med_id") or it.get("id"),
                    "qty": int(it.get("qty", 10)),
                    "rate": float(it.get("rate") or it.get("cost_price") or it.get("cost") or 0.0)
                })
            elif isinstance(it, str):
                norm_items.append({
                    "medicine": it,
                    "qty": 10,
                    "rate": 0.0
                })
        d["items"] = norm_items
        res.append(d)
    return res

def add_purchase_order(po_data):
    ok, clean, _ = validate_purchase_order_data(po_data)
    if not ok:
        return False

    conn = get_connection()
    cur = conn.cursor()
    try:
        po_id = clean["po_id"] or f"PO-{int(datetime.now().timestamp())}"
        po_date = clean["date"]
        status = clean["status"]
        received_date = clean["received_date"] or (po_date if status in ("Received & Added to Stock", "Goods Received", "Delivered", "Received & Stocked") else None)

        cur.execute("""
        INSERT INTO purchase_orders (po_id, date, supplier_name, status, items_json, total_amount, received_date, created_by)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            po_id, po_date, clean["supplier_name"], status,
            json.dumps(clean["items"]), clean["total_amount"],
            received_date, clean["created_by"]
        ))
        if status in ("Received & Added to Stock", "Goods Received", "Delivered", "Received & Stocked"):
            po_payload = dict(clean)
            po_payload["po_id"] = po_id
            po_payload["received_date"] = received_date
            _internal_inward_consignment(cur, po_payload, auto_increment_stock=clean["auto_increment_stock"])
        conn.commit()
        success = True
    except Exception:
        success = False
    finally:
        conn.close()
    return success

def get_temperature_logs(limit=20):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM temperature_logs ORDER BY id DESC LIMIT ?", (limit,))
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def add_temperature_log(sensor_id, temp, status="Optimal (2-8°C)"):
    ok, clean, _ = validate_temperature_reading(sensor_id, temp)
    if not ok:
        return False
    ok_status, clean_status, _ = validate_required_text(status, "Temperature status", 2, 80)
    if not ok_status:
        return False

    conn = get_connection()
    cur = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    parsed_temp = clean["temperature"]
    alert = 1 if (parsed_temp < 2.0 or parsed_temp > 8.0) else 0
    try:
        cur.execute("""
        INSERT INTO temperature_logs (timestamp, sensor_id, temperature, status, alert_triggered)
        VALUES (?, ?, ?, ?, ?)
        """, (now, clean["sensor_id"], parsed_temp, clean_status, alert))
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        conn.close()

def get_refill_schedules():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM refill_schedules ORDER BY next_due_date ASC")
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def update_refill_status(refill_id, status):
    ok, clean_id, _ = validate_identifier(refill_id, "Refill ID", 2, 40)
    if not ok:
        return False
    ok, clean_status, _ = validate_required_text(status, "Refill status", 2, 80)
    if not ok:
        return False

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("UPDATE refill_schedules SET status = ? WHERE id = ?", (clean_status, clean_id))
        conn.commit()
        success = cur.rowcount > 0
    except Exception:
        success = False
    finally:
        conn.close()
    return success

def get_patient_by_phone(phone):
    conn = get_connection()
    cur = conn.cursor()
    # Normalize comparison by stripping non-digit characters or checking suffix
    clean_p = "".join(ch for ch in phone if ch.isdigit())
    cur.execute("SELECT * FROM patients")
    rows = cur.fetchall()
    conn.close()
    for r in rows:
        db_p = "".join(ch for ch in r["phone"] if ch.isdigit())
        if clean_p and (clean_p in db_p or db_p in clean_p):
            d = dict(r)
            d["allergies"] = json.loads(d.get("allergies", "[]"))
            d["chronic_conditions"] = json.loads(d.get("chronic_conditions", "[]"))
            return d
    return None

def update_patient_loyalty(patient_id, points_delta):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("UPDATE patients SET loyalty_points = MAX(0, loyalty_points + ?) WHERE id = ?", (points_delta, patient_id))
        conn.commit()
        success = True
    except Exception:
        success = False
    finally:
        conn.close()
    return success

def update_purchase_order_status(po_id, status, received_date=None):
    conn = get_connection()
    cur = conn.cursor()
    try:
        if received_date:
            cur.execute("UPDATE purchase_orders SET status = ?, received_date = ? WHERE po_id = ?", (status, received_date, po_id))
        else:
            cur.execute("UPDATE purchase_orders SET status = ? WHERE po_id = ?", (status, po_id))
        if status in ("Goods Received", "Received & Added to Stock", "Delivered"):
            cur.execute("SELECT * FROM purchase_orders WHERE po_id = ?", (po_id,))
            po_row = cur.fetchone()
            if po_row:
                p_dict = dict(po_row)
                try:
                    p_dict["items"] = json.loads(p_dict.get("items_json", "[]"))
                except Exception:
                    p_dict["items"] = []
                _internal_inward_consignment(cur, p_dict, auto_increment_stock=True)
        conn.commit()
        success = True
    except Exception:
        success = False
    finally:
        conn.close()
    return success

def get_dashboard_analytics():
    conn = get_connection()
    cur = conn.cursor()
    
    # Invoices stats
    cur.execute("SELECT COUNT(*) as count, COALESCE(SUM(total_amount), 0) as gross, COALESCE(SUM(gst_amount), 0) as total_gst FROM invoices")
    inv_row = cur.fetchone()
    total_sales_count = inv_row["count"] if inv_row else 0
    gross_sales = inv_row["gross"] if inv_row else 0.0
    total_gst = inv_row["total_gst"] if inv_row else 0.0
    
    # By payment method
    cur.execute("SELECT payment_method, COUNT(*) as cnt, COALESCE(SUM(total_amount), 0) as total FROM invoices GROUP BY payment_method")
    payment_breakdown = {r["payment_method"]: {"count": r["cnt"], "total": r["total"]} for r in cur.fetchall()}
    
    # Medicines count and stock alerts
    cur.execute("SELECT COUNT(*) as total_meds, SUM(CASE WHEN stock <= 20 THEN 1 ELSE 0 END) as low_stock, SUM(CASE WHEN days_to_expiry <= 90 THEN 1 ELSE 0 END) as exp_soon FROM medicines")
    med_row = cur.fetchone()
    total_meds = med_row["total_meds"] if med_row else 0
    low_stock_count = med_row["low_stock"] if med_row else 0
    exp_soon_count = med_row["exp_soon"] if med_row else 0
    
    # Prescriptions
    cur.execute("SELECT COUNT(*) as total_rx, SUM(CASE WHEN status LIKE '%Verification%' OR status LIKE '%Pending%' THEN 1 ELSE 0 END) as pending_rx, SUM(CASE WHEN status LIKE '%Verified%' OR status LIKE '%Approved%' THEN 1 ELSE 0 END) as approved_rx FROM prescriptions")
    rx_row = cur.fetchone()
    total_rx = rx_row["total_rx"] if rx_row else 0
    pending_rx = rx_row["pending_rx"] if rx_row else 0
    approved_rx = rx_row["approved_rx"] if rx_row else 0
    
    # Active sessions
    cur.execute("SELECT COUNT(*) as active_staff FROM active_sessions WHERE status = 'Online'")
    sess_row = cur.fetchone()
    active_staff = sess_row["active_staff"] if sess_row else 0
    
    # Deliveries
    cur.execute("SELECT COUNT(*) as total_deliv, SUM(CASE WHEN status LIKE '%Out for Delivery%' THEN 1 ELSE 0 END) as en_route, SUM(CASE WHEN status LIKE '%Delivered%' THEN 1 ELSE 0 END) as delivered FROM delivery_orders")
    deliv_row = cur.fetchone()
    total_deliv = deliv_row["total_deliv"] if deliv_row else 0
    en_route_deliv = deliv_row["en_route"] if deliv_row else 0
    delivered_deliv = deliv_row["delivered"] if deliv_row else 0

    # Sales Returns & Refunds
    cur.execute("SELECT COUNT(*) as refund_count, COALESCE(SUM(refund_amount), 0) as total_refunds FROM sales_returns")
    ret_row = cur.fetchone()
    refund_count = ret_row["refund_count"] if ret_row else 0
    total_refunds = float(ret_row["total_refunds"]) if ret_row else 0.0
    net_revenue = round(max(0.0, float(gross_sales) - total_refunds), 2)

    conn.close()
    return {
        "gross_sales": gross_sales,
        "total_gst": total_gst,
        "total_sales_count": total_sales_count,
        "total_refunds": round(total_refunds, 2),
        "refund_count": refund_count,
        "net_revenue": net_revenue,
        "payment_breakdown": payment_breakdown,
        "total_meds": total_meds,
        "low_stock_count": low_stock_count,
        "exp_soon_count": exp_soon_count,
        "total_rx": total_rx,
        "pending_rx": pending_rx,
        "approved_rx": approved_rx,
        "active_staff": active_staff,
        "total_deliv": total_deliv,
        "en_route_deliv": en_route_deliv,
        "delivered_deliv": delivered_deliv
    }

def get_active_sessions() -> list:
    """Retrieve all active online staff sessions and terminals."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM active_sessions ORDER BY last_heartbeat DESC")
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def update_session_heartbeat(session_id: str, user_id: str, name: str, role: str, terminal_name: str, status: str = "Online", last_action: str = "Active"):
    """Update or register terminal presence heartbeat in SQLite."""
    conn = get_connection()
    cur = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        cur.execute("""
        INSERT INTO active_sessions (session_id, user_id, name, role, terminal_name, status, last_action, login_time, last_heartbeat)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(session_id) DO UPDATE SET
            status = excluded.status,
            last_action = excluded.last_action,
            last_heartbeat = excluded.last_heartbeat,
            name = excluded.name,
            role = excluded.role
        """, (session_id, user_id, name, role, terminal_name, status, last_action, now, now))
        conn.commit()
    except Exception:
        pass
    finally:
        conn.close()

# --- 14. END-OF-DAY FINANCIAL Z-REPORT & CASH RECONCILIATION ---

def get_daily_z_report_data(target_date: Optional[str] = None) -> Dict[str, Any]:
    """Compile comprehensive End-of-Day Z-Report financial data and cash drawer reconciliation."""
    conn = get_connection()
    cur = conn.cursor()
    
    today_str = datetime.now().strftime("%Y-%m-%d")
    date_query = target_date.strip() if target_date else today_str
    
    if date_query.lower() == "all":
        cur.execute("SELECT * FROM invoices ORDER BY timestamp DESC")
    else:
        cur.execute("SELECT * FROM invoices WHERE timestamp LIKE ? ORDER BY timestamp DESC", (f"{date_query}%",))
        
    rows = cur.fetchall()
    invoices = [dict(r) for r in rows]
    
    total_bills = len(invoices)
    gross_sales = sum(inv.get("total_amount", 0.0) for inv in invoices)
    total_gst = sum(inv.get("gst_amount", 0.0) for inv in invoices)
    net_sales = sum(inv.get("subtotal", 0.0) for inv in invoices)
    cgst = total_gst / 2.0
    sgst = total_gst / 2.0
    
    # Categorize payment types
    cash_bills = [inv for inv in invoices if "cash" in inv.get("payment_method", "").lower()]
    upi_bills = [inv for inv in invoices if "upi" in inv.get("payment_method", "").lower() or "qr" in inv.get("payment_method", "").lower()]
    card_bills = [inv for inv in invoices if "card" in inv.get("payment_method", "").lower()]
    other_bills = [inv for inv in invoices if inv not in cash_bills and inv not in upi_bills and inv not in card_bills]
    
    cash_total = sum(inv.get("total_amount", 0.0) for inv in cash_bills)
    upi_total = sum(inv.get("total_amount", 0.0) for inv in upi_bills)
    card_total = sum(inv.get("total_amount", 0.0) for inv in card_bills)
    other_total = sum(inv.get("total_amount", 0.0) for inv in other_bills)
    
    # Refunds / Sales Returns for target date
    if date_query.lower() == "all":
        cur.execute("SELECT COUNT(*) as cnt, COALESCE(SUM(refund_amount), 0) as total FROM sales_returns")
    else:
        cur.execute("SELECT COUNT(*) as cnt, COALESCE(SUM(refund_amount), 0) as total FROM sales_returns WHERE timestamp LIKE ?", (f"{date_query}%",))
    ret_row = cur.fetchone()
    refund_count = ret_row["cnt"] if ret_row else 0
    total_refunds = float(ret_row["total"]) if ret_row else 0.0
    net_revenue = round(max(0.0, gross_sales - total_refunds), 2)

    # Check if this date has already been formally closed
    closed_report = None
    if date_query.lower() != "all":
        cur.execute("SELECT * FROM z_reports WHERE report_date = ? ORDER BY generated_at DESC LIMIT 1", (date_query,))
        z_row = cur.fetchone()
        if z_row:
            closed_report = dict(z_row)
            
    conn.close()
    
    return {
        "report_date": date_query,
        "is_all_dates": (date_query.lower() == "all"),
        "total_bills": total_bills,
        "gross_sales": round(gross_sales, 2),
        "net_sales": round(net_sales, 2),
        "total_refunds": round(total_refunds, 2),
        "refund_count": refund_count,
        "net_revenue": net_revenue,
        "total_gst": round(total_gst, 2),
        "cgst": round(cgst, 2),
        "sgst": round(sgst, 2),
        "payment_breakdown": {
            "Cash": {"count": len(cash_bills), "total": round(cash_total, 2)},
            "UPI": {"count": len(upi_bills), "total": round(upi_total, 2)},
            "Card": {"count": len(card_bills), "total": round(card_total, 2)},
            "Other": {"count": len(other_bills), "total": round(other_total, 2)}
        },
        "cash_total": round(cash_total, 2),
        "upi_total": round(upi_total, 2),
        "card_total": round(card_total, 2),
        "digital_total": round(upi_total + card_total, 2),
        "invoices": invoices,
        "is_closed": bool(closed_report),
        "closed_report": closed_report
    }

def save_closed_z_report(z_data: Dict[str, Any]) -> Dict[str, Any]:
    """Persist an immutable signed End-of-Day Z-Report into the database."""
    ok, clean, err = validate_z_report_data(z_data)
    if not ok:
        return {"success": False, "error": err}

    conn = get_connection()
    cur = conn.cursor()
    try:
        raw_zid = z_data.get("z_report_id")
        if raw_zid is not None and str(raw_zid).strip():
            ok_id, z_id, err_id = validate_identifier(raw_zid, "Z-Report ID", 2, 50)
            if not ok_id:
                return {"success": False, "error": err_id}
        else:
            z_id = f"Z-{datetime.now().strftime('%Y%m%d-%H%M%S')}"

        report_date = clean["report_date"]
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        gen_by = str(z_data.get("generated_by", "Store Admin")).strip() or "Store Admin"

        op_float = clean["opening_float"]
        cash_s = clean["cash_sales"]
        cash_p = clean["cash_payouts"]
        exp_c = clean["expected_cash"]
        act_c = clean["actual_cash"]
        var_c = clean["variance"]

        upi_s = clean["upi_sales"]
        card_s = clean["card_sales"]
        tot_s = clean["total_sales"]
        tot_gst = clean["total_gst"]
        cgst = float(z_data.get("cgst", tot_gst / 2.0))
        sgst = float(z_data.get("sgst", tot_gst / 2.0))
        bills = clean["total_bills"]
        notes = clean["notes"]

        cur.execute("""
        INSERT INTO z_reports (
            z_report_id, report_date, generated_at, generated_by,
            opening_float, cash_sales, cash_payouts, expected_cash,
            actual_cash, variance, upi_sales, card_sales, total_sales,
            total_gst, cgst, sgst, total_bills, status, notes
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'CLOSED & SIGNED', ?)
        ON CONFLICT(z_report_id) DO UPDATE SET
            actual_cash = excluded.actual_cash,
            variance = excluded.variance,
            notes = excluded.notes,
            generated_at = excluded.generated_at
        """, (
            z_id, report_date, now_str, gen_by,
            op_float, cash_s, cash_p, exp_c,
            act_c, var_c, upi_s, card_s, tot_s,
            tot_gst, cgst, sgst, bills, notes
        ))
        conn.commit()
        return {"success": True, "z_report_id": z_id}
    except Exception as e:
        return {"success": False, "error": str(e)}
    finally:
        conn.close()

def get_all_z_reports(limit: int = 50) -> List[Dict[str, Any]]:
    """Retrieve historical closed Z-Reports."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM z_reports ORDER BY generated_at DESC LIMIT ?", (limit,))
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]

# Initialize database on import
init_db()



# --- SUPPLIER CONSIGNMENT & PAY-ON-SALE FUNCTIONS ---

def _internal_inward_consignment(cur, po_data, auto_increment_stock=True):
    po_id = po_data["po_id"]
    sup_name = po_data.get("supplier_name", "Pharma Supplier")
    items = po_data.get("items", [])
    if isinstance(items, str):
        try:
            items = json.loads(items)
        except Exception:
            items = []
    rec_date = po_data.get("received_date") or po_data.get("date") or datetime.now().strftime("%Y-%m-%d")
    now_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    for it in items:
        if isinstance(it, str):
            med_name = it
            med_id_hint = None
            qty = 10
            rate = 0.0
            custom_mrp = 0.0
        elif isinstance(it, dict):
            med_name = it.get("medicine") or it.get("name") or it.get("med_name")
            med_id_hint = it.get("med_id") or it.get("id")
            qty = int(it.get("qty", 0))
            rate = float(it.get("rate") or it.get("cost_price") or it.get("cost") or 0.0)
            custom_mrp = float(it.get("selling_price") or it.get("mrp") or 0.0)
        else:
            continue
            
        # Resolve medicine from med_id_hint if med_name was not provided
        if not med_name and med_id_hint:
            cur.execute("SELECT id, name, mrp, cost_price, batch FROM medicines WHERE id = ? OR name = ?", (med_id_hint, med_id_hint))
            r = cur.fetchone()
            if r:
                med_name = r["name"]
                if rate <= 0:
                    rate = float(r["cost_price"])
                if custom_mrp <= 0:
                    custom_mrp = float(r["mrp"])

        if not med_name or qty <= 0:
            continue
            
        # Avoid duplicate batch entries for same po_id and medicine
        cur.execute("SELECT id FROM consignment_batches WHERE po_id = ? AND (medicine_name = ? OR medicine_id = ?)", (po_id, med_name, med_id_hint or ''))
        existing_batch = cur.fetchone()
        if existing_batch:
            continue
            
        cur.execute("SELECT id, name, mrp, cost_price, batch FROM medicines WHERE name = ? OR id = ?", (med_name, med_name))
        med_row = cur.fetchone()
        if not med_row and med_id_hint:
            cur.execute("SELECT id, name, mrp, cost_price, batch FROM medicines WHERE id = ?", (med_id_hint,))
            med_row = cur.fetchone()
        
        if med_row:
            med_id = med_row["id"]
            med_name = med_row["name"]
            mrp = custom_mrp if custom_mrp > 0 else float(med_row["mrp"])
            cp = rate if rate > 0 else float(med_row["cost_price"])
            batch_no = med_row["batch"]
            if auto_increment_stock:
                cur.execute("UPDATE medicines SET stock = stock + ? WHERE id = ?", (qty, med_id))
        else:
            med_id = med_id_hint or f"MED-{secrets.token_hex(3).upper()}"
            cp = rate if rate > 0 else 10.0
            mrp = custom_mrp if custom_mrp > 0 else (round(cp * 1.5, 2) if cp > 0 else 100.0)
            batch_no = f"BAT-{datetime.now().strftime('%m%y')}"
            cur.execute("""
            INSERT INTO medicines (id, name, generic, category, schedule, manufacturer, batch, expiry, days_to_expiry, stock, unit, mrp, cost_price, gst_pct, rack, cold_chain, interactions)
            VALUES (?, ?, ?, 'General', 'OTC', ?, ?, ?, 365, ?, 'Strips', ?, ?, 12.0, 'Rack-A1', 0, '[]')
            """, (med_id, med_name, med_name, sup_name, batch_no, (datetime.now() + timedelta(days=365)).strftime("%Y-%m-%d"), qty, mrp, cp))

        # Insert consignment batch: Inwarded stock on consignment, 0 upfront payment
        cur.execute("""
        INSERT INTO consignment_batches (po_id, supplier_name, medicine_id, medicine_name, batch_no, received_date, received_qty, cost_price, selling_price, units_sold, units_paid, total_paid, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, 0.0, 'Active', ?)
        """, (po_id, sup_name, med_id, med_name, batch_no, rec_date, qty, cp, mrp, now_ts))


def record_goods_receipt(po_id, received_date=None, auto_add_stock=True):
    """
    Mark an incoming purchase order as delivered/received.
    Increases inventory stock in medicines table and logs a new consignment batch
    with 0 upfront payment (pay-on-sale terms).
    """
    rec_d = received_date or datetime.now().strftime("%Y-%m-%d")
    return update_purchase_order_status(po_id, "Goods Received", rec_d)


def get_supplier_consignment_ledger(supplier_name=None):
    """
    Retrieve full pay-on-sale consignment ledger.
    Calculates:
    - Inwarded stock quantity (delivered from company)
    - Units sold so far at POS
    - Remaining unsold stock on hand (₹0 liability to pharmacy until sold)
    - Payable to company = Units Sold * Cost Price
    - Pharmacy Gross Profit = Units Sold * (Selling Price - Cost Price)
    - Total Paid and Net Balance Due
    """
    conn = get_connection()
    cur = conn.cursor()
    if supplier_name and supplier_name != "ALL":
        cur.execute("SELECT * FROM consignment_batches WHERE supplier_name = ? ORDER BY id DESC", (supplier_name,))
    else:
        cur.execute("SELECT * FROM consignment_batches ORDER BY id DESC")
    rows = cur.fetchall()
    conn.close()
    
    result = []
    for r in rows:
        d = dict(r)
        cost = float(d["cost_price"])
        mrp = float(d["selling_price"])
        sold = int(d["units_sold"])
        received = int(d["received_qty"])
        paid = float(d["total_paid"])
        
        unit_margin = round(mrp - cost, 2)
        unsold_stock = max(0, received - sold)
        accrued_payable = round(sold * cost, 2)            # Total owed to company for sold pieces
        pharmacy_profit = round(sold * unit_margin, 2)       # Total profit earned by pharmacy
        gross_sales_val = round(sold * mrp, 2)              # Total retail sales collected
        balance_due = round(max(0.0, accrued_payable - paid), 2)  # Remaining amount to pay company
        
        d["unit_margin"] = unit_margin
        d["unsold_stock"] = unsold_stock
        d["accrued_payable"] = accrued_payable
        d["pharmacy_profit"] = pharmacy_profit
        d["gross_sales_val"] = gross_sales_val
        d["balance_due"] = balance_due
        result.append(d)
    return result


def get_supplier_consignment_summary():
    """
    Retrieve overall high-level totals across all consignment batches.
    """
    ledger = get_supplier_consignment_ledger()
    total_inward_units = sum(x["received_qty"] for x in ledger)
    total_units_sold = sum(x["units_sold"] for x in ledger)
    total_unsold_units = sum(x["unsold_stock"] for x in ledger)
    total_accrued_payable = round(sum(x["accrued_payable"] for x in ledger), 2)
    total_profit_earned = round(sum(x["pharmacy_profit"] for x in ledger), 2)
    total_gross_sales = round(sum(x["gross_sales_val"] for x in ledger), 2)
    total_paid = round(sum(x["total_paid"] for x in ledger), 2)
    total_balance_due = round(sum(x["balance_due"] for x in ledger), 2)
    
    return {
        "total_inward_units": total_inward_units,
        "total_units_sold": total_units_sold,
        "total_unsold_units": total_unsold_units,
        "total_accrued_payable": total_accrued_payable,
        "total_profit_earned": total_profit_earned,
        "total_gross_sales": total_gross_sales,
        "total_paid": total_paid,
        "total_balance_due": total_balance_due,
        "total_batches_count": len(ledger)
    }


def settle_supplier_payment(payout_data):
    """
    Record payment to supplier/dealer for sold stock.
    payout_data: {
        'supplier_name': str,
        'batch_id': Optional[int],
        'po_id': Optional[str],
        'medicine_name': Optional[str],
        'units_settled': int,
        'amount_paid': float,
        'payment_mode': str,  # 'UPI', 'NEFT Bank Transfer', 'Cheque', 'Cash'
        'reference_no': str,
        'notes': str,
        'paid_by': str
    }
    """
    ok, clean, err = validate_supplier_payout_data(payout_data)
    if not ok:
        return False, err

    conn = get_connection()
    cur = conn.cursor()
    try:
        payout_id = f"PAY-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        supplier_name = clean["supplier_name"]
        amount_paid = clean["amount_paid"]
        units_settled = clean["units_settled"]
        batch_id = clean["batch_id"]

        if batch_id:
            cur.execute(
                "SELECT id, units_sold, cost_price, total_paid FROM consignment_batches WHERE id = ?",
                (batch_id,),
            )
            b_row = cur.fetchone()
            if not b_row:
                return False, "Selected consignment batch does not exist."
            pending_due = round(
                max(0.0, float(b_row["units_sold"]) * float(b_row["cost_price"]) - float(b_row["total_paid"])),
                2,
            )
            if amount_paid > pending_due + 0.01:
                return False, "Settlement amount exceeds pending balance due for this batch."

        cur.execute("""
        INSERT INTO supplier_payouts (payout_id, timestamp, supplier_name, po_id, medicine_name, units_settled, rate, amount_paid, payment_mode, reference_no, notes, paid_by)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            payout_id, ts, supplier_name,
            clean["po_id"],
            clean["medicine_name"],
            units_settled,
            clean["rate"],
            amount_paid,
            clean["payment_mode"],
            clean["reference_no"],
            clean["notes"],
            clean["paid_by"]
        ))
        
        # Update consignment batch if specified, or distribute across supplier batches
        if batch_id:
            cur.execute("""
            UPDATE consignment_batches 
            SET total_paid = total_paid + ?,
                units_paid = units_paid + ?,
                status = CASE WHEN (units_paid + ?) >= units_sold AND units_sold >= received_qty THEN 'Settled' ELSE status END
            WHERE id = ?
            """, (amount_paid, units_settled, units_settled, batch_id))
        else:
            # Distribute payment to active batches for this supplier
            cur.execute("""
            SELECT id, (units_sold * cost_price - total_paid) as due
            FROM consignment_batches
            WHERE supplier_name = ? AND (units_sold * cost_price) > total_paid
            ORDER BY id ASC
            """, (supplier_name,))
            unpaid_batches = cur.fetchall()
            rem = amount_paid
            for ub in unpaid_batches:
                if rem <= 0:
                    break
                due_val = max(0.0, float(ub["due"]))
                pay_val = min(rem, due_val)
                cur.execute("UPDATE consignment_batches SET total_paid = total_paid + ? WHERE id = ?", (pay_val, ub["id"]))
                rem -= pay_val
                
        conn.commit()
        success, err = True, None
    except Exception as e:
        success, err = False, str(e)
    finally:
        conn.close()
    return success, err or payout_id


def get_supplier_payouts(supplier_name=None, limit=100):
    """
    Retrieve historical settlement payouts made to suppliers.
    """
    conn = get_connection()
    cur = conn.cursor()
    if supplier_name and supplier_name != "ALL":
        cur.execute("SELECT * FROM supplier_payouts WHERE supplier_name = ? ORDER BY timestamp DESC LIMIT ?", (supplier_name, limit))
    else:
        cur.execute("SELECT * FROM supplier_payouts ORDER BY timestamp DESC LIMIT ?", (limit,))
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


# --- SYSTEM FEATURE FLAGS & ENTERPRISE GOVERNANCE ---

def get_all_system_features():
    """Retrieve all system feature and dashboard module flags."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT feature_key, category, name, description, enabled, dashboard_id, updated_at FROM system_features ORDER BY category ASC, name ASC")
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_feature_flag(feature_key, default=True):
    """Check if a specific feature or dashboard is enabled."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT enabled FROM system_features WHERE feature_key = ?", (feature_key,))
    row = cur.fetchone()
    conn.close()
    if row is not None:
        return bool(row["enabled"])
    return default

def update_feature_flag(feature_key, enabled):
    """Toggle an individual feature or dashboard module flag."""
    conn = get_connection()
    cur = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    val = 1 if enabled else 0
    cur.execute("UPDATE system_features SET enabled = ?, updated_at = ? WHERE feature_key = ?", (val, now_str, feature_key))
    success = cur.rowcount > 0
    conn.commit()
    conn.close()
    return success

def update_bulk_features(features_dict):
    """Update multiple feature flags in a single transaction."""
    conn = get_connection()
    cur = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for key, enabled in features_dict.items():
        val = 1 if enabled else 0
        cur.execute("UPDATE system_features SET enabled = ?, updated_at = ? WHERE feature_key = ?", (val, now_str, key))
    conn.commit()
    conn.close()
    return True

def get_system_overview_stats():
    """Comprehensive system metrics, table record counts, and database storage telemetry."""
    conn = get_connection()
    cur = conn.cursor()
    tables = [
        "staff", "medicines", "prescriptions", "invoices", "delivery_orders",
        "patients", "narcotic_register", "purchase_orders", "suppliers",
        "temperature_logs", "refill_schedules", "z_reports",
        "consignment_batches", "supplier_payouts", "audit_logs", "system_features",
        "adr_reports", "clinical_interventions", "sales_returns", "discount_campaigns",
        "pharmacy_tenants", "pharmacy_bank_config", "restock_budget", "staff_payroll",
        "promise_orders", "supplier_returns"
    ]
    counts = {}
    for t in tables:
        try:
            cur.execute(f"SELECT COUNT(*) as count FROM {t}")
            counts[t] = cur.fetchone()["count"]
        except Exception:
            counts[t] = 0
            
    cur.execute("SELECT COUNT(*) as count FROM active_sessions WHERE status = 'Online'")
    counts["active_sessions"] = cur.fetchone()["count"]

    conn.close()

    db_path = DB_PATH
    db_size_kb = 0
    if os.path.exists(db_path):
        db_size_kb = round(os.path.getsize(db_path) / 1024, 1)

    return {
        "db_path": db_path,
        "db_size_kb": db_size_kb,
        "db_size_mb": round(db_size_kb / 1024, 2),
        "table_counts": counts,
        "server_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }


# --- CLINICAL PHARMACOVIGILANCE (ADR) & MTM INTERVENTIONS ---

def get_adr_reports(limit: int = 100) -> List[Dict[str, Any]]:
    """Retrieve Adverse Drug Reaction (ADR) pharmacovigilance logs."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM adr_reports ORDER BY timestamp DESC, adr_id DESC LIMIT ?", (limit,))
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_adr_report(adr_data: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """Validate and record an Adverse Drug Reaction report."""
    ok, clean, err = validate_adr_report_data(adr_data)
    if not ok:
        return False, err

    conn = get_connection()
    cur = conn.cursor()
    try:
        adr_id = clean["adr_id"] or f"ADR-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        now_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur.execute("""
        INSERT INTO adr_reports (
            adr_id, timestamp, patient_name, patient_id, medicine_name, batch_no,
            severity, causality, reaction_desc, action_taken, outcome, reported_by, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            adr_id, now_ts, clean["patient_name"], clean["patient_id"],
            clean["medicine_name"], clean["batch_no"], clean["severity"],
            clean["causality"], clean["reaction_desc"], clean["action_taken"],
            clean["outcome"], clean["reported_by"], clean["status"]
        ))
        conn.commit()
        return True, adr_id
    except sqlite3.IntegrityError as e:
        return False, f"ADR Report ID already exists ({e})"
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()


def update_adr_status(adr_id: str, status: str) -> bool:
    """Update pharmacovigilance ADR report status."""
    ok, clean_id, _ = validate_identifier(adr_id, "ADR ID", 2, 40)
    if not ok:
        return False
    ok, clean_status, _ = validate_required_text(status, "ADR status", 2, 80)
    if not ok:
        return False

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("UPDATE adr_reports SET status = ? WHERE adr_id = ?", (clean_status, clean_id))
        conn.commit()
        return cur.rowcount > 0
    except Exception:
        return False
    finally:
        conn.close()


def get_clinical_interventions(limit: int = 100) -> List[Dict[str, Any]]:
    """Retrieve Clinical Pharmacist MTM, Counseling, and Dose Intervention ledger."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM clinical_interventions ORDER BY timestamp DESC, intervention_id DESC LIMIT ?", (limit,))
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_clinical_intervention(int_data: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """Validate and record an MTM, PPR 2015 Counseling, or Renal Dose intervention."""
    ok, clean, err = validate_clinical_intervention_data(int_data)
    if not ok:
        return False, err

    conn = get_connection()
    cur = conn.cursor()
    try:
        int_id = clean["intervention_id"] or f"INT-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        now_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur.execute("""
        INSERT INTO clinical_interventions (
            intervention_id, timestamp, patient_name, patient_phone, intervention_type,
            rx_id, medicine_involved, clinical_finding, recommendation_action,
            physician_notified, outcome_status, pharmacist_name
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            int_id, now_ts, clean["patient_name"], clean["patient_phone"],
            clean["intervention_type"], clean["rx_id"], clean["medicine_involved"],
            clean["clinical_finding"], clean["recommendation_action"],
            clean["physician_notified"], clean["outcome_status"], clean["pharmacist_name"]
        ))
        conn.commit()
        return True, int_id
    except sqlite3.IntegrityError as e:
        return False, f"Intervention ID already exists ({e})"
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()


# --- RETURNS, ANALYTICS CHARTS, NOTIFICATION CENTER & SMART REORDER ---

def create_sales_return(return_data: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """Validate and record a sales return / credit note, optionally restocking unexpired items."""
    ok, clean, err = validate_sales_return_data(return_data)
    if not ok:
        return False, err

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT invoice_id, patient_name, total_amount FROM invoices WHERE invoice_id = ?", (clean["invoice_id"],))
        inv_row = cur.fetchone()
        if not inv_row:
            return False, f"Invoice '{clean['invoice_id']}' not found."

        cur.execute("SELECT COALESCE(SUM(refund_amount), 0) as refunded FROM sales_returns WHERE invoice_id = ?", (clean["invoice_id"],))
        already_refunded = float(cur.fetchone()["refunded"] or 0.0)
        inv_total = float(inv_row["total_amount"] or 0.0)
        if already_refunded + clean["refund_amount"] > inv_total + 0.01:
            remaining = round(max(0.0, inv_total - already_refunded), 2)
            return False, f"Refund amount (₹{clean['refund_amount']:.2f}) exceeds remaining refundable balance (₹{remaining:.2f}) for {clean['invoice_id']}."

        return_id = clean["return_id"] or f"RET-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(2).upper()}"
        now_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        patient_name = clean["patient_name"] if return_data.get("patient_name") else (inv_row["patient_name"] or "Counter Customer")

        cur.execute("""
        INSERT INTO sales_returns (return_id, timestamp, invoice_id, patient_name, reason, refund_method, refund_amount, restocked, items_json, processed_by)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            return_id,
            now_ts,
            clean["invoice_id"],
            patient_name,
            clean["reason"],
            clean["refund_method"],
            clean["refund_amount"],
            1 if clean["restocked"] else 0,
            json.dumps(clean["items"]),
            clean["processed_by"],
        ))

        if clean["restocked"]:
            for it in clean["items"]:
                med_id = it.get("med_id")
                qty = int(it.get("qty", 0))
                if med_id and qty > 0:
                    cur.execute("UPDATE medicines SET stock = stock + ? WHERE id = ? AND days_to_expiry > 0", (qty, med_id))

        conn.commit()
        return True, return_id
    except sqlite3.IntegrityError as e:
        return False, f"Return ID already exists ({e})"
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()


def get_all_sales_returns(limit: int = 100) -> List[Dict[str, Any]]:
    """Retrieve processed sales returns and credit notes."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM sales_returns ORDER BY timestamp DESC, return_id DESC LIMIT ?", (limit,))
    rows = cur.fetchall()
    conn.close()
    res = []
    for r in rows:
        d = dict(r)
        try:
            d["items"] = json.loads(d.get("items_json", "[]"))
        except Exception:
            d["items"] = []
        d["restocked"] = bool(d.get("restocked", 1))
        res.append(d)
    return res


def get_top_selling_medicines(limit: int = 6) -> List[Dict[str, Any]]:
    """Aggregate top-selling medicines across historical invoices sorted by revenue."""
    invoices = get_all_invoices(limit=500)
    totals: Dict[str, Dict[str, Any]] = {}
    for inv in invoices:
        for it in inv.get("items", []):
            name = (it.get("name") or "Medicine").strip()
            qty = int(it.get("qty", 1) or 1)
            amt = float(it.get("amount", (it.get("rate", 0.0) or 0.0) * qty) or 0.0)
            if name not in totals:
                totals[name] = {"name": name, "qty_sold": 0, "revenue": 0.0}
            totals[name]["qty_sold"] += qty
            totals[name]["revenue"] = round(totals[name]["revenue"] + amt, 2)
    ranked = sorted(totals.values(), key=lambda x: (x["revenue"], x["qty_sold"]), reverse=True)
    return ranked[:max(1, int(limit))]


def get_notification_alerts(low_stock_threshold: Optional[int] = None) -> List[Dict[str, Any]]:
    """Build prioritized live operational alerts across cold chain, stock, expiry, Rx, and refills."""
    if low_stock_threshold is None:
        try:
            from config.settings import get_settings
            low_stock_threshold = int(get_settings().inventory.low_stock_threshold)
        except Exception:
            low_stock_threshold = 20

    alerts: List[Dict[str, Any]] = []
    temp_logs = get_temperature_logs(limit=5)
    for t in temp_logs:
        if t.get("alert_triggered") or float(t.get("temperature", 4.0)) < 2.0 or float(t.get("temperature", 4.0)) > 8.0:
            alerts.append({
                "id": f"TEMP-{t.get('id')}",
                "severity": "CRITICAL",
                "category": "Cold Chain",
                "title": f"Cold-Chain Excursion ({t.get('temperature')}°C)",
                "detail": f"Sensor {t.get('sensor_id')} at {t.get('timestamp')} ({t.get('status')})",
                "target_role": "Inventory Manager",
                "target_tab": "coldchain",
            })

    meds = get_all_medicines()
    for m in meds:
        days_left = int(m.get("days_to_expiry", 365))
        stock = int(m.get("stock", 0))
        if days_left <= 0 and stock > 0:
            alerts.append({
                "id": f"EXP-{m['id']}",
                "severity": "CRITICAL",
                "category": "Expired Batch",
                "title": f"Expired Stock on Shelf: {m['name']}",
                "detail": f"Batch {m.get('batch')} expired ({m.get('expiry')}) with {stock} units remaining.",
                "target_role": "Inventory Manager",
                "target_tab": "catalog",
            })
        elif 0 < days_left <= 90 and stock > 0:
            alerts.append({
                "id": f"NEAR-{m['id']}",
                "severity": "WARN",
                "category": "Near Expiry",
                "title": f"Expiring in {days_left}d: {m['name']}",
                "detail": f"Batch {m.get('batch')} ({stock} units) expires on {m.get('expiry')}.",
                "target_role": "Inventory Manager",
                "target_tab": "catalog",
            })
        if stock <= low_stock_threshold:
            alerts.append({
                "id": f"LOW-{m['id']}",
                "severity": "WARN",
                "category": "Low Stock",
                "title": f"Low Stock Alert: {m['name']}",
                "detail": f"Only {stock} units left (Safety threshold: {low_stock_threshold}).",
                "target_role": "Inventory Manager",
                "target_tab": "catalog",
            })

    for rx in get_all_prescriptions():
        st = (rx.get("status") or "").lower()
        if "verification" in st or "pending" in st:
            alerts.append({
                "id": f"RX-{rx['rx_id']}",
                "severity": "WARN",
                "category": "Clinical Rx",
                "title": f"Rx Review Pending: {rx['rx_id']}",
                "detail": f"{rx.get('patient_name')} — {rx.get('status')}",
                "target_role": "Pharmacist",
                "target_tab": "rxs",
            })

    for rf in get_refill_schedules():
        if "due" in (rf.get("status") or "").lower():
            alerts.append({
                "id": f"RF-{rf['id']}",
                "severity": "INFO",
                "category": "Refill Due",
                "title": f"Refill Adherence Due: {rf.get('patient_name')}",
                "detail": f"{rf.get('medicine_name')} due {rf.get('next_due_date')}",
                "target_role": "Pharmacist",
                "target_tab": "refills",
            })

    rank = {"CRITICAL": 0, "WARN": 1, "INFO": 2}
    alerts.sort(key=lambda a: rank.get(a["severity"], 3))
    return alerts


def generate_auto_reorder_po(
    threshold: Optional[int] = None,
    supplier_name: Optional[str] = None,
    created_by: str = "Inventory Manager",
) -> Tuple[bool, Dict[str, Any]]:
    """Generate a draft Purchase Order for all SKUs at or below safety stock threshold."""
    if threshold is None:
        try:
            from config.settings import get_settings
            threshold = int(get_settings().inventory.low_stock_threshold)
        except Exception:
            threshold = 20
    else:
        ok_th, threshold, err_th = parse_bounded_int(threshold, "Reorder threshold", 1, 5000)
        if not ok_th:
            return False, {"error": err_th}

    meds = get_all_medicines()
    low_items = [m for m in meds if int(m.get("stock", 0)) <= threshold]
    if not low_items:
        return False, {"error": "All catalog SKUs are above the safety stock threshold."}

    suppliers = get_all_suppliers()
    chosen_supplier = (supplier_name or "").strip()
    if not chosen_supplier:
        chosen_supplier = suppliers[0]["name"] if suppliers else "MedLife Pharma Distributors"

    po_items = []
    total_amt = 0.0
    for m in low_items:
        qty = max(50, threshold * 3 - int(m.get("stock", 0)))
        rate = float(m.get("cost_price") or round(float(m.get("mrp", 50.0)) * 0.7, 2))
        po_items.append({
            "med_id": m["id"],
            "medicine": m["name"],
            "qty": qty,
            "rate": round(rate, 2),
        })
        total_amt += qty * rate

    po_total = round(total_amt, 2)
    budget = get_restock_budget()
    if budget and float(budget.get("allocated_limit", 0)) > 0 and po_total > float(budget.get("remaining_amount", 0)):
        return False, {
            "error": (
                f"Restock Allowance Exceeded: Auto-Reorder PO total (₹{po_total:,.2f}) exceeds remaining "
                f"Inventory allowance (₹{float(budget.get('remaining_amount', 0)):,.2f}). "
                "Request a budget top-up from Store Admin HQ."
            )
        }

    po_id = f"PO-AUTO-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    po_payload = {
        "po_id": po_id,
        "date": datetime.now().strftime("%Y-%m-%d"),
        "supplier_name": chosen_supplier,
        "status": "Auto-Reorder Draft",
        "items": po_items,
        "total_amount": po_total,
        "created_by": created_by or "Inventory Manager",
    }
    if add_purchase_order(po_payload):
        record_restock_spend(po_total, po_id, created_by or "Inventory Manager")
        return True, {
            "po_id": po_id,
            "supplier_name": chosen_supplier,
            "items_count": len(po_items),
            "total_amount": po_total,
        }
    return False, {"error": "Failed to generate auto-reorder Purchase Order."}


def quarantine_expired_batch(med_id: str, reason: str = "Expired Batch Write-Off") -> Tuple[bool, Dict[str, Any]]:
    """Quarantine an expired or damaged batch by moving it to QUARANTINE rack and zeroing sellable stock."""
    ok_id, clean_id, err_id = validate_identifier(med_id, "Medicine ID", 2, 40)
    if not ok_id:
        return False, {"error": err_id}
    ok_rs, clean_reason, err_rs = validate_required_text(reason, "Quarantine reason", 3, 200)
    if not ok_rs:
        return False, {"error": err_rs}

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT id, name, batch, stock FROM medicines WHERE id = ?", (clean_id,))
        row = cur.fetchone()
        if not row:
            return False, {"error": f"Medicine '{clean_id}' not found."}
        removed_units = int(row["stock"] or 0)
        cur.execute("UPDATE medicines SET stock = 0, rack = 'QUARANTINE' WHERE id = ?", (clean_id,))
        conn.commit()
        return True, {
            "med_id": clean_id,
            "medicine_name": row["name"],
            "batch": row["batch"],
            "removed_units": removed_units,
            "reason": clean_reason,
        }
    except Exception as e:
        return False, {"error": str(e)}
    finally:
        conn.close()


# --- PHARMACY DISCOUNT CAMPAIGN GOVERNANCE ---

def get_all_discounts(active_only: bool = False) -> List[Dict[str, Any]]:
    """Return all Admin-governed discount campaigns, or active unexpired campaigns when store policy allows."""
    if active_only and not get_feature_flag("policy.allow_store_discounts", True):
        return []

    conn = get_connection()
    cur = conn.cursor()
    today_str = datetime.now().strftime("%Y-%m-%d")
    if active_only:
        cur.execute(
            "SELECT * FROM discount_campaigns WHERE is_active = 1 AND valid_until >= ? ORDER BY discount_pct DESC, created_at DESC",
            (today_str,),
        )
    else:
        cur.execute("SELECT * FROM discount_campaigns ORDER BY is_active DESC, created_at DESC")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    for r in rows:
        r["is_active"] = bool(r.get("is_active", 0))
    return rows


def create_discount_campaign(d_data: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
    """Create a new Admin-governed discount campaign with statutory Schedule X exclusion."""
    ok, clean, err = validate_discount_campaign_data(d_data)
    if not ok:
        return False, {"error": err}

    conn = get_connection()
    cur = conn.cursor()
    try:
        # Enforce statutory NDPS / Schedule X no-discount rule
        if clean["scope"] == "MEDICINE":
            cur.execute("SELECT id, name, schedule FROM medicines WHERE id = ?", (clean["target_value"],))
            med = cur.fetchone()
            if not med:
                return False, {"error": f"Target medicine '{clean['target_value']}' was not found in inventory."}
            if "Schedule X" in (med["schedule"] or ""):
                return False, {"error": f"Statutory Block: Discounts cannot be applied to Schedule X / Narcotic drug '{med['name']}'."}
            if not d_data.get("target_name"):
                clean["target_name"] = med["name"]
        elif clean["scope"] == "CATEGORY" and "schedule x" in clean["target_value"].lower():
            return False, {"error": "Statutory Block: Schedule X / Narcotic categories are ineligible for promotional discounts."}

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur.execute("""
        INSERT INTO discount_campaigns (discount_id, title, scope, target_value, target_name, discount_pct, approved_by, approver_role, reason, valid_until, is_active, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            clean["discount_id"],
            clean["title"],
            clean["scope"],
            clean["target_value"],
            clean["target_name"],
            clean["discount_pct"],
            clean["approved_by"],
            clean["approver_role"],
            clean["reason"],
            clean["valid_until"],
            1 if clean["is_active"] else 0,
            now_str,
        ))
        conn.commit()
        clean["created_at"] = now_str
        return True, clean
    except sqlite3.IntegrityError:
        return False, {"error": f"Discount ID '{clean['discount_id']}' already exists."}
    except Exception as e:
        return False, {"error": str(e)}
    finally:
        conn.close()


def toggle_discount_campaign(discount_id: str, is_active: bool) -> Tuple[bool, Dict[str, Any]]:
    """Activate or pause a pharmacy discount campaign."""
    ok, clean_id, err = validate_identifier(discount_id, "Discount ID", 3, 40)
    if not ok:
        return False, {"error": err}
    conn = get_connection()
    cur = conn.cursor()
    try:
        val = 1 if is_active else 0
        cur.execute("UPDATE discount_campaigns SET is_active = ? WHERE discount_id = ?", (val, clean_id))
        if cur.rowcount == 0:
            return False, {"error": f"Discount campaign '{clean_id}' not found."}
        conn.commit()
        return True, {"discount_id": clean_id, "is_active": bool(val)}
    finally:
        conn.close()


def delete_discount_campaign(discount_id: str) -> Tuple[bool, str]:
    """Delete a pharmacy discount campaign by ID."""
    ok, clean_id, err = validate_identifier(discount_id, "Discount ID", 3, 40)
    if not ok:
        return False, err
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM discount_campaigns WHERE discount_id = ?", (clean_id,))
        if cur.rowcount == 0:
            return False, f"Discount campaign '{clean_id}' not found."
        conn.commit()
        return True, ""
    finally:
        conn.close()


# --- MULTI-PHARMACY SAAS & CLIENT LICENSE REGISTRY (SUPER ADMIN) ---

def _hydrate_tenant_row(row: Dict[str, Any]) -> Dict[str, Any]:
    """Parse JSON modules and calculate days remaining until license expiry."""
    d = dict(row)
    try:
        d["modules"] = json.loads(d.get("modules_json") or "[]")
    except Exception:
        d["modules"] = ["pos", "inventory", "admin"]
    try:
        exp_date = datetime.strptime(str(d.get("license_expiry") or "")[:10], "%Y-%m-%d").date()
        d["days_remaining"] = (exp_date - datetime.now().date()).days
    except Exception:
        d["days_remaining"] = 0
    return d


def get_all_tenants() -> List[Dict[str, Any]]:
    """List all onboarded client pharmacy installations managed by Super Admin."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM pharmacy_tenants ORDER BY CASE status WHEN 'Active' THEN 1 WHEN 'Trial' THEN 2 WHEN 'Suspended' THEN 3 ELSE 4 END, created_at DESC")
    rows = [_hydrate_tenant_row(dict(r)) for r in cur.fetchall()]
    conn.close()
    return rows


def get_saas_network_summary() -> Dict[str, Any]:
    """Compute portfolio MRR, active/trial/suspended counts, and upcoming renewals."""
    tenants = get_all_tenants()
    active_cnt = sum(1 for t in tenants if t.get("status") == "Active")
    trial_cnt = sum(1 for t in tenants if t.get("status") == "Trial")
    suspended_cnt = sum(1 for t in tenants if t.get("status") in ("Suspended", "Expired"))
    expiring_soon = sum(1 for t in tenants if t.get("status") in ("Active", "Trial") and 0 <= int(t.get("days_remaining", 999)) <= 30)
    mrr = sum(float(t.get("monthly_fee") or 0.0) for t in tenants if t.get("status") == "Active")
    return {
        "total_tenants": len(tenants),
        "active_count": active_cnt,
        "trial_count": trial_cnt,
        "suspended_count": suspended_cnt,
        "expiring_soon_count": expiring_soon,
        "monthly_recurring_revenue": round(mrr, 2),
    }


def create_tenant(t_data: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
    """Provision and sell a new client pharmacy tenant with a unique license key."""
    ok, clean, err = validate_tenant_data(t_data)
    if not ok:
        return False, {"error": err}

    tenant_id = clean.get("tenant_id") or f"PHM-{secrets.token_hex(2).upper()}"
    prefix = "".join(ch for ch in clean["pharmacy_name"].upper() if ch.isalnum())[:4].ljust(4, "X")
    license_key = clean.get("license_key") or f"TQM-{prefix}-{secrets.token_hex(2).upper()}-{secrets.token_hex(2).upper()}"
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    modules_json = json.dumps(clean["modules"])

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
        INSERT INTO pharmacy_tenants (
            tenant_id, pharmacy_name, owner_name, owner_phone, owner_email, city,
            drug_license, gstin, plan, monthly_fee, status, license_key,
            license_expiry, max_terminals, modules_json, admin_username,
            support_notes, created_at, last_sync
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            tenant_id,
            clean["pharmacy_name"],
            clean["owner_name"],
            clean["owner_phone"],
            clean["owner_email"],
            clean["city"],
            clean["drug_license"],
            clean["gstin"],
            clean["plan"],
            clean["monthly_fee"],
            clean["status"],
            license_key,
            clean["license_expiry"],
            clean["max_terminals"],
            modules_json,
            clean["admin_username"],
            clean["support_notes"],
            now_str,
            now_str,
        ))
        conn.commit()
        cur.execute("SELECT * FROM pharmacy_tenants WHERE tenant_id = ?", (tenant_id,))
        row = _hydrate_tenant_row(dict(cur.fetchone()))
        return True, row
    except sqlite3.IntegrityError:
        return False, {"error": f"Tenant ID '{tenant_id}' or License Key '{license_key}' already exists."}
    except Exception as e:
        return False, {"error": str(e)}
    finally:
        conn.close()


def update_tenant(tenant_id: str, t_data: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
    """Update a client pharmacy's subscription plan, fee, license expiry, modules, or profile."""
    ok_id, clean_id, err_id = validate_identifier(tenant_id, "Tenant ID", 3, 40)
    if not ok_id:
        return False, {"error": err_id}
    if not isinstance(t_data, dict):
        return False, {"error": "Update payload must be an object."}

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT * FROM pharmacy_tenants WHERE tenant_id = ?", (clean_id,))
        existing = cur.fetchone()
        if not existing:
            return False, {"error": f"Client pharmacy '{clean_id}' not found."}
        merged = _hydrate_tenant_row(dict(existing))
        merged.update(t_data)
        merged["tenant_id"] = clean_id
        merged["license_key"] = dict(existing)["license_key"]

        ok, clean, err = validate_tenant_data(merged)
        if not ok:
            return False, {"error": err}

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur.execute("""
        UPDATE pharmacy_tenants
        SET pharmacy_name = ?, owner_name = ?, owner_phone = ?, owner_email = ?, city = ?,
            drug_license = ?, gstin = ?, plan = ?, monthly_fee = ?, status = ?,
            license_expiry = ?, max_terminals = ?, modules_json = ?, admin_username = ?,
            support_notes = ?, last_sync = ?
        WHERE tenant_id = ?
        """, (
            clean["pharmacy_name"],
            clean["owner_name"],
            clean["owner_phone"],
            clean["owner_email"],
            clean["city"],
            clean["drug_license"],
            clean["gstin"],
            clean["plan"],
            clean["monthly_fee"],
            clean["status"],
            clean["license_expiry"],
            clean["max_terminals"],
            json.dumps(clean["modules"]),
            clean["admin_username"],
            clean["support_notes"],
            now_str,
            clean_id,
        ))
        conn.commit()
        cur.execute("SELECT * FROM pharmacy_tenants WHERE tenant_id = ?", (clean_id,))
        return True, _hydrate_tenant_row(dict(cur.fetchone()))
    except Exception as e:
        return False, {"error": str(e)}
    finally:
        conn.close()


def set_tenant_status(tenant_id: str, status: str) -> Tuple[bool, Dict[str, Any]]:
    """Remotely activate, trial, suspend, or expire a client pharmacy license."""
    ok_id, clean_id, err_id = validate_identifier(tenant_id, "Tenant ID", 3, 40)
    if not ok_id:
        return False, {"error": err_id}
    clean_status = str(status or "").strip()
    if clean_status not in ALLOWED_TENANT_STATUSES:
        return False, {"error": f"Status must be one of: {', '.join(sorted(ALLOWED_TENANT_STATUSES))}."}

    conn = get_connection()
    cur = conn.cursor()
    try:
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur.execute("UPDATE pharmacy_tenants SET status = ?, last_sync = ? WHERE tenant_id = ?", (clean_status, now_str, clean_id))
        if cur.rowcount == 0:
            return False, {"error": f"Client pharmacy '{clean_id}' not found."}
        conn.commit()
        return True, {"tenant_id": clean_id, "status": clean_status}
    finally:
        conn.close()


def delete_tenant(tenant_id: str) -> Tuple[bool, str]:
    """Remove a decommissioned client pharmacy tenant (flagship PHM-001 protected)."""
    ok_id, clean_id, err_id = validate_identifier(tenant_id, "Tenant ID", 3, 40)
    if not ok_id:
        return False, err_id
    if clean_id == "PHM-001":
        return False, "Cannot delete primary flagship installation (PHM-001)."
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM pharmacy_tenants WHERE tenant_id = ?", (clean_id,))
        if cur.rowcount == 0:
            return False, f"Client pharmacy '{clean_id}' not found."
        conn.commit()
        return True, ""
    finally:
        conn.close()


# --- STORE TREASURY: BANK/UPI SETUP, RESTOCK ALLOWANCE, PAYROLL & MONEY FLOW ---

def get_bank_config() -> Dict[str, Any]:
    """Return active receiving bank account & UPI merchant config for Store Admin and Cashier QR."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM pharmacy_bank_config WHERE id = 1")
    row = cur.fetchone()
    conn.close()
    if row:
        d = dict(row)
        acc = str(d.get("account_number") or "")
        d["masked_account"] = ("••••" + acc[-4:]) if len(acc) >= 4 else acc
        return d
    return {
        "id": 1,
        "account_holder": "Apex Central Pharmacy Pvt Ltd",
        "bank_name": "HDFC Bank",
        "account_number": "50200048192011",
        "masked_account": "••••2011",
        "ifsc_code": "HDFC0001248",
        "upi_id": "apexpharmacy@hdfcbank",
        "merchant_name": "Apex Central Pharmacy",
        "branch_name": "Sector 15, Vashi, Navi Mumbai",
        "updated_by": "Store Admin",
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


def update_bank_config(data: Dict[str, Any], updated_by: str = "Store Admin") -> Tuple[bool, Dict[str, Any]]:
    """Save Store Admin receiving bank account and UPI ID."""
    ok, clean, err = validate_bank_config_data(data)
    if not ok:
        return False, {"error": err}
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
        INSERT INTO pharmacy_bank_config (id, account_holder, bank_name, account_number, ifsc_code, upi_id, merchant_name, branch_name, updated_by, updated_at)
        VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            account_holder = excluded.account_holder,
            bank_name = excluded.bank_name,
            account_number = excluded.account_number,
            ifsc_code = excluded.ifsc_code,
            upi_id = excluded.upi_id,
            merchant_name = excluded.merchant_name,
            branch_name = excluded.branch_name,
            updated_by = excluded.updated_by,
            updated_at = excluded.updated_at
        """, (
            clean["account_holder"],
            clean["bank_name"],
            clean["account_number"],
            clean["ifsc_code"],
            clean["upi_id"],
            clean["merchant_name"],
            clean["branch_name"],
            updated_by or "Store Admin",
            now_str,
        ))
        conn.commit()
        return True, get_bank_config()
    except Exception as e:
        return False, {"error": str(e)}
    finally:
        conn.close()


def get_restock_budget() -> Dict[str, Any]:
    """Return current Inventory restocking allowance, spent amount, remaining balance, and logs."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM restock_budget WHERE id = 1")
    row = cur.fetchone()
    cur.execute("SELECT * FROM restock_budget_logs ORDER BY timestamp DESC LIMIT 25")
    logs = [dict(r) for r in cur.fetchall()]
    conn.close()
    if row:
        d = dict(row)
        alloc = float(d.get("allocated_limit") or 0.0)
        spent = float(d.get("spent_amount") or 0.0)
    else:
        alloc, spent = 150000.0, 0.0
        d = {"cycle_label": datetime.now().strftime("%B %Y"), "updated_by": "Store Admin", "updated_at": ""}
    remaining = round(max(0.0, alloc - spent), 2)
    pct_used = round(min(100.0, (spent / alloc) * 100.0), 1) if alloc > 0 else 0.0
    return {
        "allocated_limit": round(alloc, 2),
        "spent_amount": round(spent, 2),
        "remaining_amount": remaining,
        "utilization_pct": pct_used,
        "cycle_label": d.get("cycle_label") or datetime.now().strftime("%B %Y"),
        "updated_by": d.get("updated_by") or "Store Admin",
        "updated_at": d.get("updated_at") or "",
        "logs": logs,
    }


def update_restock_budget(amount: Any, mode: str = "set", note: str = "", actor: str = "Store Admin") -> Tuple[bool, Dict[str, Any]]:
    """Set or top-up the Inventory Manager's restocking allowance."""
    ok_amt, val, err_amt = parse_bounded_float(amount, "Allowance amount", 0.0, 10_000_000.0)
    if not ok_amt:
        return False, {"error": err_amt}
    clean_mode = str(mode or "set").strip().lower()
    if clean_mode not in ("set", "topup", "reset_spent"):
        return False, {"error": "Allowance update mode must be 'set', 'topup', or 'reset_spent'."}

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cycle_lbl = datetime.now().strftime("%B %Y")
    clean_note = str(note or "").strip()[:200]
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT allocated_limit, spent_amount FROM restock_budget WHERE id = 1")
        row = cur.fetchone()
        cur_alloc = float(row["allocated_limit"]) if row else 150000.0
        cur_spent = float(row["spent_amount"]) if row else 0.0

        if clean_mode == "topup":
            new_alloc = round(cur_alloc + val, 2)
            new_spent = cur_spent
            entry_type = "TOPUP"
            log_note = clean_note or f"Added ₹{val:,.2f} top-up to inventory restocking allowance."
        elif clean_mode == "reset_spent":
            new_alloc = round(val if val > 0 else cur_alloc, 2)
            new_spent = 0.0
            entry_type = "CYCLE_RESET"
            log_note = clean_note or f"Started fresh allowance cycle with ₹{new_alloc:,.2f} limit."
        else:
            new_alloc = round(val, 2)
            new_spent = cur_spent
            entry_type = "ALLOCATE"
            log_note = clean_note or f"Store Admin set inventory restocking allowance to ₹{new_alloc:,.2f}."

        cur.execute("""
        INSERT INTO restock_budget (id, allocated_limit, spent_amount, cycle_label, updated_by, updated_at)
        VALUES (1, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            allocated_limit = excluded.allocated_limit,
            spent_amount = excluded.spent_amount,
            cycle_label = excluded.cycle_label,
            updated_by = excluded.updated_by,
            updated_at = excluded.updated_at
        """, (new_alloc, new_spent, cycle_lbl, actor or "Store Admin", now_str))

        log_id = f"RBG-{datetime.now().strftime('%Y%m%d%H%M%S')}-{secrets.token_hex(2).upper()}"
        cur.execute("""
        INSERT INTO restock_budget_logs (log_id, timestamp, entry_type, amount, note, actor)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (log_id, now_str, entry_type, round(val, 2), log_note, actor or "Store Admin"))
        conn.commit()
        return True, get_restock_budget()
    except Exception as e:
        return False, {"error": str(e)}
    finally:
        conn.close()


def record_restock_spend(amount: float, po_id: str, actor: str = "Inventory Manager") -> bool:
    """Deduct PO spend against the active inventory restock allowance."""
    if amount <= 0:
        return True
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("UPDATE restock_budget SET spent_amount = COALESCE(spent_amount, 0) + ?, updated_at = ? WHERE id = 1", (round(amount, 2), now_str))
        log_id = f"RBG-{datetime.now().strftime('%Y%m%d%H%M%S')}-{secrets.token_hex(2).upper()}"
        cur.execute("""
        INSERT INTO restock_budget_logs (log_id, timestamp, entry_type, amount, note, actor)
        VALUES (?, ?, 'PO_SPEND', ?, ?, ?)
        """, (log_id, now_str, round(amount, 2), f"Restock Purchase Order {po_id} committed against allowance.", actor or "Inventory Manager"))
        conn.commit()
        return True
    finally:
        conn.close()


def get_all_payroll() -> List[Dict[str, Any]]:
    """Retrieve all employee payroll rows, auto-provisioning defaults for newly added staff."""
    conn = get_connection()
    cur = conn.cursor()
    pay_month = datetime.now().strftime("%Y-%m")
    today_iso = datetime.now().strftime("%Y-%m-%d")
    role_defaults = {
        "Super Admin": 95000.0,
        "Admin": 72000.0,
        "Store Admin": 72000.0,
        "Pharmacist": 48000.0,
        "Inventory Manager": 34000.0,
        "Cashier": 26000.0,
        "Delivery Agent": 21000.0,
    }
    try:
        cur.execute("SELECT id, name, role FROM staff WHERE role != 'Super Admin'")
        for stf in cur.fetchall():
            cur.execute("SELECT 1 FROM staff_payroll WHERE staff_id = ?", (stf["id"],))
            if not cur.fetchone():
                base_sal = role_defaults.get(stf["role"], 25000.0)
                cur.execute("""
                INSERT INTO staff_payroll (staff_id, staff_name, role, joining_date, base_salary, bonus_amount, bonus_note, pay_month, payment_status, paid_date, payment_mode)
                VALUES (?, ?, ?, ?, ?, 0.0, '', ?, 'Unpaid', '', 'Bank Transfer')
                """, (stf["id"], stf["name"], stf["role"], today_iso, base_sal, pay_month))
        conn.commit()
        cur.execute("SELECT * FROM staff_payroll ORDER BY staff_id ASC")
        rows = []
        for r in cur.fetchall():
            d = dict(r)
            d["total_payable"] = round(float(d.get("base_salary") or 0.0) + float(d.get("bonus_amount") or 0.0), 2)
            rows.append(d)
        return rows
    finally:
        conn.close()


def update_staff_payroll(staff_id: str, data: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
    """Update an employee's salary, bonus, joining date, and preferred payment mode."""
    ok_id, clean_id, err_id = validate_identifier(staff_id, "Staff ID", 2, 40)
    if not ok_id:
        return False, {"error": err_id}
    ok, clean, err = validate_payroll_update_data(data)
    if not ok:
        return False, {"error": err}

    conn = get_connection()
    cur = conn.cursor()
    try:
        # Sync existing staff rows first
        conn.close()
        get_all_payroll()
        conn = get_connection()
        cur = conn.cursor()

        cur.execute("SELECT * FROM staff_payroll WHERE staff_id = ?", (clean_id,))
        existing = cur.fetchone()
        if not existing:
            return False, {"error": f"Employee payroll record '{clean_id}' not found."}

        cur.execute("""
        UPDATE staff_payroll
        SET base_salary = ?, bonus_amount = ?, bonus_note = ?, joining_date = ?, payment_mode = ?
        WHERE staff_id = ?
        """, (
            clean["base_salary"],
            clean["bonus_amount"],
            clean["bonus_note"],
            clean["joining_date"],
            clean["payment_mode"],
            clean_id,
        ))
        conn.commit()
        cur.execute("SELECT * FROM staff_payroll WHERE staff_id = ?", (clean_id,))
        row = dict(cur.fetchone())
        row["total_payable"] = round(float(row["base_salary"]) + float(row["bonus_amount"]), 2)
        return True, row
    except Exception as e:
        return False, {"error": str(e)}
    finally:
        conn.close()


def set_payroll_payment_status(staff_id: str, status: str, payment_mode: Optional[str] = None) -> Tuple[bool, Dict[str, Any]]:
    """Mark an employee salary + bonus as Paid or Unpaid."""
    ok_id, clean_id, err_id = validate_identifier(staff_id, "Staff ID", 2, 40)
    if not ok_id:
        return False, {"error": err_id}
    clean_status = str(status or "").strip()
    if clean_status not in ALLOWED_PAYROLL_STATUSES:
        return False, {"error": f"Payment status must be one of: {', '.join(sorted(ALLOWED_PAYROLL_STATUSES))}."}

    paid_date = datetime.now().strftime("%Y-%m-%d") if clean_status == "Paid" else ""
    conn = get_connection()
    cur = conn.cursor()
    try:
        if payment_mode and str(payment_mode).strip() in ALLOWED_PAYROLL_MODES:
            cur.execute(
                "UPDATE staff_payroll SET payment_status = ?, paid_date = ?, payment_mode = ? WHERE staff_id = ?",
                (clean_status, paid_date, str(payment_mode).strip(), clean_id),
            )
        else:
            cur.execute(
                "UPDATE staff_payroll SET payment_status = ?, paid_date = ? WHERE staff_id = ?",
                (clean_status, paid_date, clean_id),
            )
        if cur.rowcount == 0:
            return False, {"error": f"Employee payroll record '{clean_id}' not found."}
        conn.commit()
        cur.execute("SELECT * FROM staff_payroll WHERE staff_id = ?", (clean_id,))
        row = dict(cur.fetchone())
        row["total_payable"] = round(float(row["base_salary"]) + float(row["bonus_amount"]), 2)
        return True, row
    finally:
        conn.close()


def get_money_flow_analysis() -> Dict[str, Any]:
    """Compute complete pharmacy inflows (Cash/UPI/Card sales) vs outflows (Refunds, Payroll, Supplier Payouts, Restocking)."""
    payroll = get_all_payroll()
    budget = get_restock_budget()

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT invoice_id, timestamp, patient_name, payment_method, total_amount FROM invoices ORDER BY timestamp DESC")
    invs = [dict(r) for r in cur.fetchall()]
    cur.execute("SELECT return_id, timestamp, patient_name, refund_method, refund_amount, invoice_id FROM sales_returns ORDER BY timestamp DESC")
    rets = [dict(r) for r in cur.fetchall()]
    cur.execute("SELECT payout_id, timestamp, supplier_name, amount_paid, payment_mode FROM supplier_payouts ORDER BY timestamp DESC")
    payouts = [dict(r) for r in cur.fetchall()]
    conn.close()

    cash_in = sum(float(i["total_amount"] or 0.0) for i in invs if "cash" in str(i.get("payment_method", "")).lower())
    upi_in = sum(float(i["total_amount"] or 0.0) for i in invs if "upi" in str(i.get("payment_method", "")).lower() or "qr" in str(i.get("payment_method", "")).lower())
    card_in = sum(float(i["total_amount"] or 0.0) for i in invs if "card" in str(i.get("payment_method", "")).lower())
    total_sales = sum(float(i["total_amount"] or 0.0) for i in invs)

    refunds_out = sum(float(r["refund_amount"] or 0.0) for r in rets)
    payroll_paid = sum(float(p["total_payable"] or 0.0) for p in payroll if p.get("payment_status") == "Paid")
    payroll_pending = sum(float(p["total_payable"] or 0.0) for p in payroll if p.get("payment_status") != "Paid")
    bonuses_total = sum(float(p["bonus_amount"] or 0.0) for p in payroll)
    supplier_out = sum(float(sp.get("amount_paid") or 0.0) for sp in payouts)
    restock_spent = float(budget.get("spent_amount") or 0.0)

    total_outflow = round(refunds_out + payroll_paid + supplier_out + restock_spent, 2)
    net_cash_flow = round(total_sales - total_outflow, 2)
    margin_pct = round((net_cash_flow / total_sales) * 100.0, 1) if total_sales > 0 else 0.0

    ledger: List[Dict[str, Any]] = []
    for i in invs[:25]:
        ledger.append({
            "timestamp": i.get("timestamp", ""),
            "category": "Sales Income",
            "direction": "INFLOW",
            "amount": round(float(i.get("total_amount") or 0.0), 2),
            "reference": i.get("invoice_id", ""),
            "description": f"{i.get('patient_name', 'Customer')} ({i.get('payment_method', 'Cash')})",
        })
    for r in rets[:15]:
        ledger.append({
            "timestamp": r.get("timestamp", ""),
            "category": "Customer Refund",
            "direction": "OUTFLOW",
            "amount": round(float(r.get("refund_amount") or 0.0), 2),
            "reference": r.get("return_id", ""),
            "description": f"Refund to {r.get('patient_name', '')} ({r.get('refund_method', '')})",
        })
    for p in payroll:
        if p.get("payment_status") == "Paid":
            ledger.append({
                "timestamp": (p.get("paid_date") or datetime.now().strftime("%Y-%m-%d")) + " 18:00:00",
                "category": "Employee Payroll & Bonus",
                "direction": "OUTFLOW",
                "amount": round(float(p.get("total_payable") or 0.0), 2),
                "reference": p.get("staff_id", ""),
                "description": f"Salary + Bonus paid to {p.get('staff_name', '')} ({p.get('payment_mode', 'Bank Transfer')})",
            })
    for sp in payouts[:15]:
        ledger.append({
            "timestamp": str(sp.get("timestamp") or ""),
            "category": "Supplier Consignment",
            "direction": "OUTFLOW",
            "amount": round(float(sp.get("amount_paid") or 0.0), 2),
            "reference": sp.get("payout_id", ""),
            "description": f"Settlement to {sp.get('supplier_name', '')}",
        })
    for lg in budget.get("logs", []):
        if lg.get("entry_type") == "PO_SPEND":
            ledger.append({
                "timestamp": lg.get("timestamp", ""),
                "category": "Inventory Restock",
                "direction": "OUTFLOW",
                "amount": round(float(lg.get("amount") or 0.0), 2),
                "reference": lg.get("log_id", ""),
                "description": lg.get("note", "Inventory PO Restock"),
            })

    ledger.sort(key=lambda x: str(x.get("timestamp", "")), reverse=True)

    return {
        "total_inflow": round(total_sales, 2),
        "cash_inflow": round(cash_in, 2),
        "upi_inflow": round(upi_in, 2),
        "card_inflow": round(card_in, 2),
        "refunds_outflow": round(refunds_out, 2),
        "payroll_paid_outflow": round(payroll_paid, 2),
        "payroll_pending_liability": round(payroll_pending, 2),
        "bonuses_total": round(bonuses_total, 2),
        "supplier_payouts_outflow": round(supplier_out, 2),
        "restock_outflow": round(restock_spent, 2),
        "total_outflow": total_outflow,
        "net_cash_flow": net_cash_flow,
        "net_margin_pct": margin_pct,
        "restock_remaining": budget.get("remaining_amount", 0.0),
        "ledger": ledger[:40],
    }


# --- 17. MARG ERP PARITY: PROMISE ORDERS, SUPPLIER EXPIRY RETURNS, GSTR-1, CONNECTED BANKING & WHATSAPP REFILLS ---


def get_all_promise_orders() -> List[Dict[str, Any]]:
    """Return customer Promise Orders (unavailable medicines captured during billing)."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM promise_orders ORDER BY created_at DESC, promise_id DESC")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def create_promise_order(data: Dict[str, Any], created_by: str = "Cashier") -> Tuple[bool, Dict[str, Any]]:
    """Save an unavailable/out-of-stock medicine Promise Order linked to a customer."""
    if not isinstance(data, dict):
        return False, {"error": "Promise order payload must be an object."}
    cust = str(data.get("customer_name") or "").strip()
    phone = "".join(ch for ch in str(data.get("customer_phone") or "") if ch.isdigit())[-10:]
    med = str(data.get("medicine_name") or "").strip()
    if len(cust) < 2:
        return False, {"error": "Customer name is required."}
    if len(phone) != 10:
        return False, {"error": "Valid 10-digit customer mobile number is required."}
    if len(med) < 2:
        return False, {"error": "Unavailable medicine name is required."}
    ok_q, qty, err_q = parse_bounded_int(data.get("qty", 1), "Requested Qty", 1, 500)
    if not ok_q:
        return False, {"error": err_q}

    pid = f"PRM-{datetime.now().strftime('%H%M%S')}-{secrets.token_hex(2).upper()}"
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    exp_date = str(data.get("expected_date") or datetime.now().strftime("%Y-%m-%d")).strip()[:20]
    notes = str(data.get("notes") or "").strip()[:300]

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
        INSERT INTO promise_orders (promise_id, created_at, customer_name, customer_phone, medicine_name, qty, expected_date, notes, status, created_by, whatsapp_notified)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Pending', ?, 0)
        """, (pid, now_str, cust, phone, med, qty, exp_date, notes, created_by or "Cashier"))
        conn.commit()
        cur.execute("SELECT * FROM promise_orders WHERE promise_id = ?", (pid,))
        return True, dict(cur.fetchone())
    finally:
        conn.close()


def update_promise_order_status(promise_id: str, status: str, whatsapp_notified: Optional[bool] = None) -> Tuple[bool, Dict[str, Any]]:
    """Advance Promise Order lifecycle ('Pending', 'Ordered', 'Arrived', 'Fulfilled', 'Cancelled')."""
    allowed = {"Pending", "Ordered", "Arrived", "Fulfilled", "Cancelled"}
    clean_status = str(status or "").strip()
    if clean_status not in allowed:
        return False, {"error": f"Status must be one of: {', '.join(sorted(allowed))}."}
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT * FROM promise_orders WHERE promise_id = ?", (str(promise_id or "").strip(),))
        row = cur.fetchone()
        if not row:
            return False, {"error": f"Promise Order '{promise_id}' not found."}
        notif_val = int(bool(whatsapp_notified)) if whatsapp_notified is not None else int(dict(row).get("whatsapp_notified", 0))
        cur.execute("UPDATE promise_orders SET status = ?, whatsapp_notified = ? WHERE promise_id = ?", (clean_status, notif_val, dict(row)["promise_id"]))
        conn.commit()
        cur.execute("SELECT * FROM promise_orders WHERE promise_id = ?", (dict(row)["promise_id"],))
        return True, dict(cur.fetchone())
    finally:
        conn.close()


def get_supplier_returns() -> List[Dict[str, Any]]:
    """Return history of near-expiry/expired supplier returns & debit notes."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM supplier_returns ORDER BY timestamp DESC")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def create_supplier_expiry_return(
    med_id: str,
    qty: Any,
    reason: str = "Near-Expiry Return to Supplier",
    processed_by: str = "Inventory Manager",
) -> Tuple[bool, Dict[str, Any]]:
    """Return near-expiry/expired batch stock to supplier before expiry to prevent write-off loss."""
    ok_id, clean_id, err_id = validate_identifier(med_id, "Medicine ID", 2, 40)
    if not ok_id:
        return False, {"error": err_id}
    ok_q, clean_qty, err_q = parse_bounded_int(qty, "Return Qty", 1, 10000)
    if not ok_q:
        return False, {"error": err_q}

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT * FROM medicines WHERE id = ?", (clean_id,))
        med = cur.fetchone()
        if not med:
            return False, {"error": f"Medicine batch '{clean_id}' not found."}
        med_d = dict(med)
        if int(med_d.get("returnable_on_expiry") if med_d.get("returnable_on_expiry") is not None else 1) == 0:
            policy_msg = med_d.get("return_policy_note") or "Non-Returnable Policy"
            return False, {
                "error": f"'{med_d['name']}' (Batch {med_d.get('batch')}) is marked Non-Returnable to Supplier ({policy_msg}). Use Quarantine / Write-Off instead, or update its returnability policy."
            }
        curr_stock = int(med_d.get("stock") or 0)
        if clean_qty > curr_stock:
            return False, {"error": f"Cannot return {clean_qty} units; only {curr_stock} units available in batch {med_d.get('batch')}."}

        unit_cost = float(med_d.get("cost_price") or round(float(med_d.get("mrp") or 0.0) * 0.7, 2))
        credit_val = round(clean_qty * unit_cost, 2)
        new_stock = curr_stock - clean_qty
        cur.execute("SELECT name FROM suppliers ORDER BY id ASC LIMIT 1")
        sup_row = cur.fetchone()
        supplier_name = dict(sup_row)["name"] if sup_row else str(med_d.get("manufacturer") or "MedLife Pharma Distributors")

        ret_id = f"SRET-{datetime.now().strftime('%H%M%S')}-{secrets.token_hex(2).upper()}"
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur.execute("UPDATE medicines SET stock = ? WHERE id = ?", (new_stock, clean_id))
        cur.execute("""
        INSERT INTO supplier_returns (return_id, timestamp, med_id, medicine_name, batch_no, supplier_name, qty_returned, credit_value, reason, processed_by)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (ret_id, now_str, clean_id, med_d["name"], med_d.get("batch", ""), supplier_name, clean_qty, credit_val, str(reason or "Near-Expiry Return").strip()[:250], processed_by or "Inventory Manager"))
        conn.commit()
        cur.execute("SELECT * FROM supplier_returns WHERE return_id = ?", (ret_id,))
        res = dict(cur.fetchone())
        res["remaining_stock"] = new_stock
        return True, res
    finally:
        conn.close()


def export_gstr1_report() -> Dict[str, Any]:
    """Generate GSTN-ready GSTR-1 tax summary across all pharmacy invoices."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT invoice_id, timestamp, patient_name, payment_method, subtotal, gst_amount, total_amount FROM invoices ORDER BY timestamp DESC")
    invs = [dict(r) for r in cur.fetchall()]
    conn.close()

    rows = []
    taxable_total = 0.0
    cgst_total = 0.0
    sgst_total = 0.0
    gross_total = 0.0
    for i in invs:
        sub = round(float(i.get("subtotal") or 0.0), 2)
        gst = round(float(i.get("gst_amount") or 0.0), 2)
        cgst = round(gst / 2.0, 2)
        sgst = round(gst - cgst, 2)
        tot = round(float(i.get("total_amount") or 0.0), 2)
        taxable_total += sub
        cgst_total += cgst
        sgst_total += sgst
        gross_total += tot
        rows.append({
            "invoice_no": i.get("invoice_id", ""),
            "invoice_date": str(i.get("timestamp", ""))[:10],
            "recipient": i.get("patient_name", "Walk-in"),
            "supply_type": "B2C Retail",
            "gst_rate_pct": 12.0,
            "taxable_value": sub,
            "cgst_amount": cgst,
            "sgst_amount": sgst,
            "igst_amount": 0.0,
            "invoice_value": tot,
            "payment_mode": i.get("payment_method", "Cash"),
        })

    return {
        "gstin": "27AABCS1429B1Z2",
        "return_period": datetime.now().strftime("%m%Y"),
        "total_invoices": len(rows),
        "taxable_value": round(taxable_total, 2),
        "cgst_total": round(cgst_total, 2),
        "sgst_total": round(sgst_total, 2),
        "igst_total": 0.0,
        "gross_total": round(gross_total, 2),
        "rows": rows,
    }


def get_bank_reconciliation() -> Dict[str, Any]:
    """Build Connected Banking feed across digital collections (UPI/Card) and bank disbursements (NEFT/RTGS/Payroll)."""
    bank = get_bank_config()
    payroll = get_all_payroll()
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT invoice_id, timestamp, patient_name, payment_method, total_amount FROM invoices ORDER BY timestamp DESC")
    invs = [dict(r) for r in cur.fetchall()]
    cur.execute("SELECT payout_id, timestamp, supplier_name, amount_paid, payment_mode, reference_no FROM supplier_payouts ORDER BY timestamp DESC")
    payouts = [dict(r) for r in cur.fetchall()]
    cur.execute("SELECT ref_id FROM bank_reconciliation")
    reconciled_ids = {r["ref_id"] for r in cur.fetchall()}
    conn.close()

    entries: List[Dict[str, Any]] = []
    for inv in invs:
        pm = str(inv.get("payment_method") or "")
        if "upi" in pm.lower() or "qr" in pm.lower() or "card" in pm.lower():
            ref = inv["invoice_id"]
            entries.append({
                "ref_id": ref,
                "timestamp": inv.get("timestamp", ""),
                "channel": "UPI / QR Settlement" if "upi" in pm.lower() or "qr" in pm.lower() else "POS Card Settlement",
                "party": inv.get("patient_name", "Customer"),
                "direction": "CREDIT",
                "amount": round(float(inv.get("total_amount") or 0.0), 2),
                "reconciled": ref in reconciled_ids,
            })

    for sp in payouts:
        ref = sp["payout_id"]
        entries.append({
            "ref_id": ref,
            "timestamp": sp.get("timestamp", ""),
            "channel": sp.get("payment_mode") or "NEFT / RTGS Transfer",
            "party": sp.get("supplier_name", "Supplier"),
            "direction": "DEBIT",
            "amount": round(float(sp.get("amount_paid") or 0.0), 2),
            "reconciled": ref in reconciled_ids,
        })

    for p in payroll:
        if p.get("payment_status") == "Paid" and str(p.get("payment_mode") or "").lower() != "cash":
            ref = f"PAY-{p['staff_id']}"
            entries.append({
                "ref_id": ref,
                "timestamp": f"{p.get('paid_date') or datetime.now().strftime('%Y-%m-%d')} 18:00:00",
                "channel": f"Salary ({p.get('payment_mode', 'Bank Transfer')})",
                "party": p.get("staff_name", ""),
                "direction": "DEBIT",
                "amount": round(float(p.get("total_payable") or 0.0), 2),
                "reconciled": ref in reconciled_ids,
            })

    entries.sort(key=lambda x: str(x.get("timestamp", "")), reverse=True)
    inflows = round(sum(e["amount"] for e in entries if e["direction"] == "CREDIT"), 2)
    outflows = round(sum(e["amount"] for e in entries if e["direction"] == "DEBIT"), 2)
    rec_cnt = sum(1 for e in entries if e["reconciled"])
    pend_cnt = len(entries) - rec_cnt

    return {
        "bank_name": bank.get("bank_name", "HDFC Bank"),
        "masked_account": bank.get("masked_account", "••••2011"),
        "upi_id": bank.get("upi_id", ""),
        "bank_inflows": inflows,
        "bank_outflows": outflows,
        "net_bank_balance": round(inflows - outflows, 2),
        "reconciled_count": rec_cnt,
        "pending_count": pend_cnt,
        "entries": entries[:35],
    }


def reconcile_bank_entry(ref_id: str, actor: str = "Store Admin") -> Tuple[bool, Dict[str, Any]]:
    """Mark a Connected Banking settlement/transfer entry as matched against bank statement."""
    clean_ref = str(ref_id or "").strip()
    if len(clean_ref) < 2:
        return False, {"error": "Reference ID is required for bank reconciliation."}
    conn = get_connection()
    cur = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        cur.execute(
            "INSERT OR REPLACE INTO bank_reconciliation (ref_id, reconciled_at, reconciled_by) VALUES (?, ?, ?)",
            (clean_ref, now_str, actor or "Store Admin"),
        )
        conn.commit()
        return True, {"ref_id": clean_ref, "reconciled": True, "reconciled_at": now_str}
    finally:
        conn.close()


def send_whatsapp_refill_reminder(refill_id: str) -> Tuple[bool, Dict[str, Any]]:
    """Mark a chronic patient prescription refill schedule as Reminded via WhatsApp."""
    clean_id = str(refill_id or "").strip()
    if len(clean_id) < 2:
        return False, {"error": "Refill ID is required."}
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT * FROM refill_schedules WHERE id = ?", (clean_id,))
        row = cur.fetchone()
        if not row:
            return False, {"error": f"Refill schedule '{clean_id}' not found."}
        cur.execute("UPDATE refill_schedules SET status = 'Reminded via WhatsApp' WHERE id = ?", (clean_id,))
        conn.commit()
        cur.execute("SELECT * FROM refill_schedules WHERE id = ?", (clean_id,))
        return True, dict(cur.fetchone())
    finally:
        conn.close()


# --- 18. REMAINING MARG ERP FEATURES: SALT SUBSTITUTES, CSV PURCHASE IMPORT, FSN ANALYSIS, SCHEDULE H1 & GST AUDIT ---


def find_medicine_substitutes(med_id: str) -> Dict[str, Any]:
    """Find alternative in-stock medicines sharing generic salt or therapeutic category."""
    clean_id = str(med_id or "").strip()
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM medicines ORDER BY days_to_expiry ASC")
    all_meds = [dict(r) for r in cur.fetchall()]
    conn.close()

    target = next((m for m in all_meds if m.get("id") == clean_id), None)
    if not target:
        return {"target": None, "substitutes": [], "error": f"Medicine '{clean_id}' not found."}

    target_gen = str(target.get("generic") or "").strip().lower()
    target_cat = str(target.get("category") or "").strip().lower()
    target_mrp = float(target.get("mrp") or 0.0)
    gen_tokens = [t for t in re.split(r"[\s+/,\-]+", target_gen) if len(t) >= 4]
    primary_salt = gen_tokens[0] if gen_tokens else target_gen

    subs: List[Dict[str, Any]] = []
    for m in all_meds:
        if m.get("id") == clean_id:
            continue
        if int(m.get("stock") or 0) <= 0 or int(m.get("days_to_expiry") or 0) <= 0:
            continue
        m_gen = str(m.get("generic") or "").strip().lower()
        m_cat = str(m.get("category") or "").strip().lower()
        is_exact_salt = bool(target_gen and (m_gen == target_gen or (len(primary_salt) >= 4 and primary_salt in m_gen)))
        is_same_cat = bool(target_cat and m_cat == target_cat)
        if not (is_exact_salt or is_same_cat):
            continue

        sub_mrp = float(m.get("mrp") or 0.0)
        savings = round(target_mrp - sub_mrp, 2)
        savings_pct = round((savings / target_mrp) * 100.0, 1) if target_mrp > 0 else 0.0
        subs.append({
            **m,
            "match_type": "Exact Salt Match" if is_exact_salt else "Same Therapeutic Class",
            "savings_per_unit": savings,
            "savings_pct": savings_pct,
        })

    subs.sort(key=lambda x: (0 if x["match_type"] == "Exact Salt Match" else 1, float(x.get("mrp") or 0.0)))
    return {"target": target, "substitutes": subs}


def import_supplier_purchase_csv(
    rows: List[Dict[str, Any]],
    supplier_name: str = "MedLife Pharma Distributors",
) -> Tuple[bool, Dict[str, Any]]:
    """Bulk import supplier purchase invoice rows into FEFO inventory, enforcing the 180-day shelf-life gate."""
    if not isinstance(rows, list) or len(rows) == 0:
        return False, {"error": "Upload at least one valid CSV/table row to import."}

    today = datetime.now().date()
    imported_count = 0
    skipped_reasons: List[str] = []
    total_cost = 0.0

    conn = get_connection()
    cur = conn.cursor()
    try:
        for idx, raw in enumerate(rows, start=1):
            if not isinstance(raw, dict):
                skipped_reasons.append(f"Row {idx}: invalid row object.")
                continue
            name = str(raw.get("name") or "").strip()[:120]
            batch = str(raw.get("batch") or "").strip()[:40]
            expiry_str = str(raw.get("expiry") or "").strip()[:20]
            generic = str(raw.get("generic") or name).strip()[:120]
            category = str(raw.get("category") or "General Medicine").strip()[:80]
            schedule = str(raw.get("schedule") or "OTC").strip()[:20]
            rack = str(raw.get("rack") or "R-01").strip()[:20]
            cold_chain = 1 if str(raw.get("cold_chain") or "").strip().lower() in ("1", "true", "yes") else 0

            if len(name) < 2 or len(batch) < 2:
                skipped_reasons.append(f"Row {idx}: missing medicine name or batch number.")
                continue
            try:
                qty = int(float(raw.get("qty") or 0))
                mrp = round(float(raw.get("mrp") or 0.0), 2)
                cost = round(float(raw.get("cost_price") or (mrp * 0.7)), 2)
            except (TypeError, ValueError):
                skipped_reasons.append(f"Row {idx} ({name}): invalid qty/mrp/cost.")
                continue
            if qty <= 0 or mrp <= 0:
                skipped_reasons.append(f"Row {idx} ({name}): qty and MRP must be positive.")
                continue

            try:
                exp_dt = datetime.strptime(expiry_str, "%Y-%m-%d").date()
            except ValueError:
                skipped_reasons.append(f"Row {idx} ({name}): expiry '{expiry_str}' must be YYYY-MM-DD.")
                continue
            days_left = (exp_dt - today).days
            if days_left < 180:
                skipped_reasons.append(f"Row {idx} ({name}, Batch {batch}): rejected by 180-day shelf-life gate ({days_left} days left).")
                continue

            cur.execute("SELECT id, stock FROM medicines WHERE LOWER(name) = LOWER(?) AND LOWER(batch) = LOWER(?)", (name, batch))
            existing = cur.fetchone()
            if existing:
                new_stock = int(existing["stock"] or 0) + qty
                cur.execute("UPDATE medicines SET stock = ?, cost_price = ?, mrp = ? WHERE id = ?", (new_stock, cost, mrp, existing["id"]))
            else:
                new_id = f"MED-IMP-{datetime.now().strftime('%H%M%S')}-{secrets.token_hex(2).upper()}"
                cur.execute("""
                INSERT INTO medicines (id, name, generic, category, schedule, manufacturer, batch, expiry, days_to_expiry, stock, unit, mrp, cost_price, gst_pct, rack, cold_chain, interactions)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'strip', ?, ?, 12.0, ?, ?, '[]')
                """, (new_id, name, generic, category, schedule, str(supplier_name or "MedLife Pharma Distributors")[:80], batch, expiry_str, days_left, qty, mrp, cost, rack, cold_chain))

            imported_count += 1
            total_cost += round(qty * cost, 2)

        conn.commit()
        return True, {
            "imported_count": imported_count,
            "skipped_count": len(skipped_reasons),
            "skipped_reasons": skipped_reasons,
            "total_cost": round(total_cost, 2),
            "supplier_name": str(supplier_name or "MedLife Pharma Distributors"),
        }
    finally:
        conn.close()


def get_fsn_stock_analysis() -> Dict[str, Any]:
    """Classify inventory SKUs into Fast-Moving, Slow-Moving, and Non-Moving (dead stock) bands."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM medicines ORDER BY name ASC")
    meds = [dict(r) for r in cur.fetchall()]
    cur.execute("SELECT items_json FROM invoices")
    inv_rows = cur.fetchall()
    conn.close()

    sold_by_id: Dict[str, int] = {}
    sold_by_name: Dict[str, int] = {}
    for row in inv_rows:
        try:
            items = json.loads(row["items_json"] or "[]")
        except Exception:
            items = []
        for it in items:
            qty = int(it.get("qty") or 0)
            mid = str(it.get("med_id") or "").strip()
            mname = str(it.get("name") or "").strip().lower()
            if mid:
                sold_by_id[mid] = sold_by_id.get(mid, 0) + qty
            if mname:
                sold_by_name[mname] = sold_by_name.get(mname, 0) + qty

    fast_cnt = 0
    slow_cnt = 0
    non_cnt = 0
    dead_val = 0.0
    analyzed: List[Dict[str, Any]] = []
    for m in meds:
        mid = str(m.get("id") or "")
        mname_l = str(m.get("name") or "").strip().lower()
        sold_qty = max(sold_by_id.get(mid, 0), sold_by_name.get(mname_l, 0))
        stock_qty = int(m.get("stock") or 0)
        cost = float(m.get("cost_price") or round(float(m.get("mrp") or 0.0) * 0.7, 2))
        stk_val = round(stock_qty * cost, 2)

        if sold_qty >= 5:
            mv = "Fast-Moving"
            action = "Auto-Reorder Priority"
            fast_cnt += 1
        elif sold_qty >= 1:
            mv = "Slow-Moving"
            action = "Monitor Shelf Turnover"
            slow_cnt += 1
        else:
            mv = "Non-Moving"
            action = "Clearance Discount / Return"
            non_cnt += 1
            dead_val += stk_val

        analyzed.append({
            "id": mid,
            "name": m.get("name", ""),
            "generic": m.get("generic", ""),
            "category": m.get("category", ""),
            "batch": m.get("batch", ""),
            "stock": stock_qty,
            "cost_price": round(cost, 2),
            "mrp": round(float(m.get("mrp") or 0.0), 2),
            "sold_qty": sold_qty,
            "stock_value": stk_val,
            "movement_class": mv,
            "recommended_action": action,
        })

    analyzed.sort(key=lambda x: (-x["sold_qty"], -x["stock_value"]))
    return {
        "fast_count": fast_cnt,
        "slow_count": slow_cnt,
        "non_moving_count": non_cnt,
        "dead_stock_value": round(dead_val, 2),
        "items": analyzed,
    }


def get_schedule_h1_register() -> Dict[str, Any]:
    """Generate statutory Schedule H / H1 dispensed medicine register across sales invoices."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, name, generic, schedule, batch FROM medicines")
    med_rows = [dict(r) for r in cur.fetchall()]
    cur.execute("SELECT invoice_id, timestamp, patient_name, cashier_name, items_json FROM invoices ORDER BY timestamp DESC")
    invs = [dict(r) for r in cur.fetchall()]
    conn.close()

    by_id = {m["id"]: m for m in med_rows}
    by_name = {str(m["name"] or "").strip().lower(): m for m in med_rows}

    entries: List[Dict[str, Any]] = []
    for inv in invs:
        try:
            items = json.loads(inv.get("items_json") or "[]")
        except Exception:
            items = []
        for it in items:
            med_info = by_id.get(str(it.get("med_id") or "")) or by_name.get(str(it.get("name") or "").strip().lower()) or {}
            sched = str(med_info.get("schedule") or it.get("schedule") or "").strip()
            sched_u = sched.upper()
            if sched_u in ("H", "H1") or "H1" in sched_u or "SCHEDULE H" in sched_u:
                entries.append({
                    "invoice_id": inv.get("invoice_id", ""),
                    "date": inv.get("timestamp", ""),
                    "patient_name": inv.get("patient_name", "Counter Customer"),
                    "medicine_name": it.get("name") or med_info.get("name", ""),
                    "generic": med_info.get("generic", ""),
                    "schedule": sched,
                    "batch": it.get("batch") or med_info.get("batch", ""),
                    "qty": int(it.get("qty") or 1),
                    "amount": round(float(it.get("amount") or (float(it.get("rate") or 0.0) * int(it.get("qty") or 1))), 2),
                    "cashier_name": inv.get("cashier_name", "Staff"),
                })

    return {"total_entries": len(entries), "entries": entries}


def run_internal_gst_audit() -> Dict[str, Any]:
    """Run automated pre-filing GST internal audit on all invoices and credit notes."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT invoice_id, timestamp, patient_name, subtotal, gst_amount, total_amount FROM invoices ORDER BY timestamp DESC")
    invs = [dict(r) for r in cur.fetchall()]
    cur.execute("SELECT return_id, invoice_id, refund_amount FROM sales_returns")
    rets = [dict(r) for r in cur.fetchall()]
    conn.close()

    ret_by_inv: Dict[str, float] = {}
    for r in rets:
        iid = str(r.get("invoice_id") or "")
        ret_by_inv[iid] = ret_by_inv.get(iid, 0.0) + float(r.get("refund_amount") or 0.0)

    findings: List[Dict[str, str]] = []
    passed = 0
    warn_cnt = 0
    err_cnt = 0
    for inv in invs:
        iid = inv.get("invoice_id", "")
        sub = float(inv.get("subtotal") or 0.0)
        gst = float(inv.get("gst_amount") or 0.0)
        tot = float(inv.get("total_amount") or 0.0)
        pat = str(inv.get("patient_name") or "").strip()
        inv_ok = True

        if tot <= 0 or sub < 0 or gst < 0:
            err_cnt += 1
            inv_ok = False
            findings.append({
                "severity": "ERROR",
                "doc_id": iid,
                "category": "Negative / Zero Tax Value",
                "message": f"Invoice {iid} has invalid amounts (Subtotal ₹{sub:.2f}, GST ₹{gst:.2f}, Total ₹{tot:.2f}).",
            })
        if ret_by_inv.get(iid, 0.0) > tot + 0.01:
            err_cnt += 1
            inv_ok = False
            findings.append({
                "severity": "ERROR",
                "doc_id": iid,
                "category": "Excess Credit Note Refund",
                "message": f"Refunds on {iid} (₹{ret_by_inv[iid]:.2f}) exceed invoice value (₹{tot:.2f}).",
            })
        if tot >= 2000.0 and (not pat or pat.lower().startswith("walk-in")):
            warn_cnt += 1
            inv_ok = False
            findings.append({
                "severity": "WARNING",
                "doc_id": iid,
                "category": "Missing High-Value Recipient Details",
                "message": f"Invoice {iid} (₹{tot:.2f}) uses generic Walk-in label without named recipient.",
            })
        if inv_ok:
            passed += 1

    total_inv = len(invs)
    score_pct = round((passed / total_inv) * 100.0, 1) if total_inv > 0 else 100.0
    return {
        "success": True,
        "total_invoices_checked": total_inv,
        "total_returns_checked": len(rets),
        "passed_count": passed,
        "warning_count": warn_cnt,
        "error_count": err_cnt,
        "filing_ready": err_cnt == 0,
        "readiness_score_pct": score_pct,
        "findings": findings,
    }


def set_medicine_returnable(med_id: str, is_returnable: bool, policy_note: str = "") -> Tuple[bool, Dict[str, Any]]:
    """Update whether a medicine batch is returnable to supplier on/near expiry."""
    ok_id, clean_id, err_id = validate_identifier(med_id, "Medicine ID", 2, 40)
    if not ok_id:
        return False, {"error": err_id}
    flag = 1 if bool(is_returnable) else 0
    note = str(policy_note or "").strip()[:160]
    if not note:
        note = "Supplier Credit Note Eligible" if flag else "Non-Returnable (Quarantine / Write-Off Only)"

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT id FROM medicines WHERE id = ?", (clean_id,))
        if not cur.fetchone():
            return False, {"error": f"Medicine batch '{clean_id}' not found."}
        cur.execute(
            "UPDATE medicines SET returnable_on_expiry = ?, return_policy_note = ? WHERE id = ?",
            (flag, note, clean_id),
        )
        conn.commit()
        cur.execute("SELECT * FROM medicines WHERE id = ?", (clean_id,))
        d = dict(cur.fetchone())
        d["returnable_on_expiry"] = bool(int(d.get("returnable_on_expiry", 1)))
        d["cold_chain"] = bool(d.get("cold_chain", 0))
        return True, d
    finally:
        conn.close()


def bulk_return_expired_returnable(
    reason: str = "Bulk Expired Returnable Batch Credit Note",
    processed_by: str = "Inventory Manager",
) -> Tuple[bool, Dict[str, Any]]:
    """Return all expired, in-stock, returnable batches to supplier in one click and issue debit notes."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, stock FROM medicines WHERE days_to_expiry <= 0 AND stock > 0 AND COALESCE(returnable_on_expiry, 1) = 1"
    )
    targets = [dict(r) for r in cur.fetchall()]
    conn.close()

    if not targets:
        return False, {"error": "No expired returnable batches with remaining stock found."}

    created_returns: List[Dict[str, Any]] = []
    total_units = 0
    total_credit = 0.0
    for t in targets:
        ok, res = create_supplier_expiry_return(t["id"], int(t["stock"]), reason=reason, processed_by=processed_by)
        if ok:
            created_returns.append(res)
            total_units += int(res.get("qty_returned") or 0)
            total_credit += float(res.get("credit_value") or 0.0)

    if not created_returns:
        return False, {"error": "Could not process bulk expired supplier return."}
    return True, {
        "returned_batches": len(created_returns),
        "total_units": total_units,
        "total_credit_value": round(total_credit, 2),
        "returns": created_returns,
    }
