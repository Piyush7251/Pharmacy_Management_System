# TQM Pharm Enterprise — Website Edition

This folder contains the standalone, zero-install website version of **TQM Pharm Enterprise**, visually and functionally identical to the desktop application across all 6 operational workstations:

- **Super Admin (`superadmin / super123`)**: Feature Flags Matrix, TQM Policies, Store Profile & DL, System Diagnostics, Master Staff RBAC
- **Store Admin (`admin / admin123`)**: Executive KPIs, Staff Management, Live Terminals, Daily Z-Report & Cash Reconciliation, Audit Log & CSV/JSON Exports, Live Supervisor Inspection
- **Clinical Pharmacist (`pharmacist / pharma123`)**: Prescription Verification, OTC & CPA Prescribing, Patient EHR & MTM / CrCl Dosing Calculator, CDSS Drug Interactions, ADR Pharmacovigilance (PvPI), Schedule X NDPS Register, Refill Adherence, Integrated Counter POS & Inventory
- **Cashier POS (`cashier / cash123`)**: Express Billing, Barcode/FEFO Cart, Import Approved Rx, Split Payments, Sales Ledger History, End-of-Day Z-Report
- **Inventory Manager (`inventory / inv123`)**: Stock Catalog & FEFO Ledger, Purchase Orders & GRN Inwarding, Pay-on-Sale Consignment Payouts, IoT Cold-Chain Telemetry (2–8°C)
- **Delivery Rider (`delivery / deliv123`)**: 3-Stage Dispatch Kanban, Cold-Bag Checklists, 4-Digit OTP Proof-of-Delivery

---

## Mode 1: Standalone Static Website (No Backend Required)
1. Double-click `website/index.html` in File Explorer (or deploy the `website/` folder to GitHub Pages, Netlify, Vercel, or any static web server).
2. All 60+ backend operations automatically run against browser `localStorage` (`tqmpharm_web_db_v25`) pre-seeded with the full pharmacy catalog, prescriptions, patients, suppliers, and compliance logs.

## Mode 2: Live Full-Stack Web Server (FastAPI + SQLite)
Run any of these from the project root directory:
- Double-click `launch_website.bat`, **or**
- `uv run python main.py --web` (or `.venv\Scripts\python.exe web_app.py`)

Then open **http://127.0.0.1:8000** in any web browser (or open to LAN devices with `--host 0.0.0.0 --port 8000`).
