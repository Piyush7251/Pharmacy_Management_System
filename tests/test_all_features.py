"""
TQM Pharm Enterprise — Comprehensive Automated Test Suite.
Validates all core features, database integrity, business logic, calculations,
and security workflows across all 5 roles.
"""

import os
import sys
import unittest
from datetime import datetime

# Add root directory to sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.db import (
    init_db, get_connection, authenticate_user, get_all_staff,
    create_staff_user, update_staff_user, delete_staff_user,
    get_all_medicines, add_medicine, update_medicine_stock, delete_medicine,
    get_all_prescriptions, add_prescription, update_prescription_status,
    create_invoice, get_all_invoices,
    get_all_deliveries, create_delivery_order, update_delivery_status,
    get_all_patients, add_patient, get_patient_by_phone, update_patient_loyalty,
    get_narcotic_records, add_narcotic_record,
    get_all_suppliers, get_all_purchase_orders, add_purchase_order, update_purchase_order_status,
    record_goods_receipt, get_supplier_consignment_ledger, get_supplier_consignment_summary,
    settle_supplier_payment, get_supplier_payouts,
    get_temperature_logs, add_temperature_log,
    get_refill_schedules, update_refill_status,
    get_dashboard_analytics, get_daily_z_report_data,
    save_closed_z_report, get_all_z_reports
)
from config.settings import get_settings, save_settings
from core.logger import (
    log_activity, get_activity_logs,
    export_activity_logs_to_csv, backup_sqlite_database
)
import time
import tempfile

class TestTQMPharmFeatures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()

    # --- 1. AUTHENTICATION & STAFF RBAC ---
    def test_01_authentication_all_roles(self):
        roles_creds = [
            ("admin", "admin123", "Admin"),
            ("pharmacist", "pharma123", "Pharmacist"),
            ("cashier", "cash123", "Cashier"),
            ("inventory", "inv123", "Inventory Manager"),
            ("delivery", "deliv123", "Delivery Agent"),
        ]
        for uname, pwd, expected_role in roles_creds:
            user = authenticate_user(uname, pwd)
            self.assertIsNotNone(user, f"Authentication failed for {uname}")
            self.assertEqual(user["role"], expected_role)
            self.assertEqual(user["status"], "Active")

    def test_02_authentication_invalid(self):
        user = authenticate_user("admin", "wrongpassword")
        self.assertIsNone(user)
        user = authenticate_user("nonexistent_user", "pass")
        self.assertIsNone(user)

    def test_03_staff_crud_lifecycle(self):
        test_id = "STF-TEST-99"
        # 1. Create
        success, err = create_staff_user(test_id, "Test User", "Cashier", "test.user99", "testpass", "test@pharma.com", "+91 99999 88888", "Branch #01")
        self.assertTrue(success, f"Create user failed: {err}")
        
        # 2. Authenticate newly created user
        user = authenticate_user("test.user99", "testpass")
        self.assertIsNotNone(user)
        self.assertEqual(user["name"], "Test User")
        
        # 3. Update
        success, err = update_staff_user(test_id, "Test User Updated", "Pharmacist", "test.user99", "newpass", "test@pharma.com", "+91 99999 88888", "Branch #01", "Active")
        self.assertTrue(success, f"Update user failed: {err}")
        user = authenticate_user("test.user99", "newpass")
        self.assertIsNotNone(user)
        self.assertEqual(user["role"], "Pharmacist")
        
        # 4. Delete
        del_success = delete_staff_user(test_id)
        self.assertTrue(del_success)
        user = authenticate_user("test.user99", "newpass")
        self.assertIsNone(user)

    # --- 2. MEDICINES & INVENTORY ---
    def test_04_medicines_catalog_and_stock(self):
        meds = get_all_medicines()
        self.assertGreaterEqual(len(meds), 1)
        
        # Pick first medicine and check stock adjustment
        med = meds[0]
        initial_stock = med["stock"]
        
        # Add 10 stock
        update_medicine_stock(med["id"], 10)
        updated_med = next(m for m in get_all_medicines() if m["id"] == med["id"])
        self.assertEqual(updated_med["stock"], initial_stock + 10)
        
        # Revert
        update_medicine_stock(med["id"], -10)
        reverted_med = next(m for m in get_all_medicines() if m["id"] == med["id"])
        self.assertEqual(reverted_med["stock"], initial_stock)

    def test_05_medicine_crud(self):
        test_med_id = "MED-TEST-999"
        med_data = {
            "id": test_med_id,
            "name": "Test Medicine 500mg",
            "generic": "Test Salt Molecule",
            "category": "Pain / General",
            "schedule": "Schedule H",
            "manufacturer": "Test Pharma Labs",
            "batch": "TEST-BAT-01",
            "expiry": "2027-12-31",
            "days_to_expiry": 450,
            "stock": 50,
            "unit": "Strip (10 tabs)",
            "mrp": 99.00,
            "cost_price": 60.00,
            "gst_pct": 12,
            "rack": "TEST-RACK-01",
            "cold_chain": False,
            "interactions": ["Warfarin"]
        }
        success, err = add_medicine(med_data)
        self.assertTrue(success, f"Add medicine failed: {err}")
        
        # Verify in catalog
        all_meds = get_all_medicines()
        found = next((m for m in all_meds if m["id"] == test_med_id), None)
        self.assertIsNotNone(found)
        self.assertEqual(found["stock"], 50)
        self.assertEqual(found["interactions"], ["Warfarin"])
        
        # Delete
        del_success = delete_medicine(test_med_id)
        self.assertTrue(del_success)
        found_after = next((m for m in get_all_medicines() if m["id"] == test_med_id), None)
        self.assertIsNone(found_after)

    # --- 3. PATIENTS & LOYALTY ---
    def test_06_patient_phone_lookup(self):
        # Look up existing seed patient Rajesh Sharma (+91 98765 43210)
        p1 = get_patient_by_phone("9876543210")
        self.assertIsNotNone(p1)
        self.assertEqual(p1["name"], "Rajesh Sharma")
        self.assertIn("Penicillin", p1["allergies"])
        
        # Phone with country code and spaces
        p2 = get_patient_by_phone("+91 98765 43210")
        self.assertIsNotNone(p2)
        self.assertEqual(p2["id"], p1["id"])

    def test_07_patient_loyalty_update(self):
        p = get_patient_by_phone("9876543210")
        # Ensure a deterministic precondition: the shared SQLite DB may hold < 100 points
        # after earlier runs (balance clamps at 0), which would make deduct/restore asymmetric.
        if p["loyalty_points"] < 100:
            update_patient_loyalty(p["id"], 100 - p["loyalty_points"])
            p = get_patient_by_phone("9876543210")
        initial_points = p["loyalty_points"]
        
        # Deduct 100 points
        update_patient_loyalty(p["id"], -100)
        p_updated = get_patient_by_phone("9876543210")
        self.assertEqual(p_updated["loyalty_points"], max(0, initial_points - 100))
        
        # Restore points
        update_patient_loyalty(p["id"], 100)
        p_restored = get_patient_by_phone("9876543210")
        self.assertEqual(p_restored["loyalty_points"], initial_points)

    # --- 4. PRESCRIPTIONS & CLINICAL APPROVAL ---
    def test_08_prescription_lifecycle(self):
        test_rx_id = f"RX-TEST-{int(datetime.now().timestamp())}"
        rx_data = {
            "rx_id": test_rx_id,
            "patient_name": "Test Patient",
            "patient_id": "PAT-TEST-01",
            "doctor_name": "Dr. Joshi",
            "hospital": "City Care Hospital",
            "date": "2026-10-11",
            "status": "Verification Required",
            "items": [{"medicine": "Augmentin 625 Duo Tablet", "dosage": "1 tab daily", "qty": 10}],
            "notes": "Test notes",
            "verified_by": None,
            "verified_at": None
        }
        success, err = add_prescription(rx_data)
        self.assertTrue(success, f"Add prescription failed: {err}")
        
        # Approve
        appr_success = update_prescription_status(test_rx_id, "Verified & Approved", "Pharmacist Pooja")
        self.assertTrue(appr_success)
        
        rx_list = get_all_prescriptions()
        found = next(r for r in rx_list if r["rx_id"] == test_rx_id)
        self.assertEqual(found["status"], "Verified & Approved")
        self.assertEqual(found["verified_by"], "Pharmacist Pooja")

    # --- 5. INVOICES & AUTOMATIC STOCK DEDUCTION ---
    def test_09_invoice_creation_and_stock_deduction(self):
        meds = get_all_medicines()
        med = meds[0]
        initial_stock = med["stock"]
        
        test_inv_id = f"INV-TEST-{int(datetime.now().timestamp())}"
        inv_data = {
            "invoice_id": test_inv_id,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "patient_name": "Walk-in Test Customer",
            "cashier_name": "Amit Deshmukh",
            "payment_method": "Cash",
            "subtotal": med["mrp"] * 2,
            "gst_amount": (med["mrp"] * 2) * 0.12,
            "total_amount": (med["mrp"] * 2),
            "items": [
                {
                    "med_id": med["id"],
                    "name": med["name"],
                    "batch": med["batch"],
                    "qty": 2,
                    "rate": med["mrp"],
                    "amount": med["mrp"] * 2
                }
            ]
        }
        success, err = create_invoice(inv_data)
        self.assertTrue(success, f"Invoice creation failed: {err}")
        
        # Verify stock was decremented by 2
        updated_med = next(m for m in get_all_medicines() if m["id"] == med["id"])
        self.assertEqual(updated_med["stock"], max(0, initial_stock - 2))
        
        # Restore stock
        update_medicine_stock(med["id"], 2)

    # --- 6. DELIVERY DISPATCH & OTP VERIFICATION ---
    def test_10_delivery_dispatch_and_otp(self):
        test_order_id = f"ORD-TEST-{int(datetime.now().timestamp())}"
        deliv_data = {
            "order_id": test_order_id,
            "patient_name": "Test Home Patient",
            "address": "101, Test Road, Mumbai",
            "phone": "+91 98200 11111",
            "agent_name": "Ramesh Kumar",
            "status": "Packaging & Verification",
            "time_slot": "14:00 - 16:00",
            "items_count": 1,
            "cold_chain_pack": 0,
            "amount": 250.00,
            "payment_status": "Paid (UPI)",
            "otp": "4821"
        }
        success, err = create_delivery_order(deliv_data)
        self.assertTrue(success, f"Create delivery failed: {err}")
        
        # Transition 1: Out for Delivery
        st1 = update_delivery_status(test_order_id, "Out for Delivery")
        self.assertTrue(st1)
        found = next(d for d in get_all_deliveries() if d["order_id"] == test_order_id)
        self.assertEqual(found["status"], "Out for Delivery")
        
        # Transition 2: Delivered (OTP Verified)
        st2 = update_delivery_status(test_order_id, "Delivered (OTP Verified)")
        self.assertTrue(st2)
        found_deliv = next(d for d in get_all_deliveries() if d["order_id"] == test_order_id)
        self.assertEqual(found_deliv["status"], "Delivered (OTP Verified)")

    # --- 7. NARCOTIC REGISTER ---
    def test_11_narcotic_record(self):
        rec_data = {
            "rx_id": "RX-NARCO-01",
            "patient_name": "Test Narcotic Patient",
            "patient_phone": "+91 98200 99999",
            "doctor_name": "Dr. K. Joshi",
            "doctor_reg_no": "DMC-8821",
            "medicine_name": "Alprax 0.5mg Tablet",
            "batch_no": "ALP-9912",
            "quantity": 10,
            "pharmacist_name": "Pooja Sharma, R.Ph",
            "pharmacist_reg_no": "PH-MH-44102"
        }
        success = add_narcotic_record(rec_data)
        self.assertTrue(success)
        
        records = get_narcotic_records()
        self.assertTrue(any(r["rx_id"] == "RX-NARCO-01" for r in records))

    # --- 8. COLD CHAIN TELEMETRY & ALERTS ---
    def test_12_cold_chain_telemetry(self):
        initial_logs = get_temperature_logs(5)
        
        # Add normal temperature
        add_temperature_log("SENSOR-TEST-01", 4.5, "Optimal (2-8°C)")
        logs_after_norm = get_temperature_logs(5)
        self.assertEqual(logs_after_norm[0]["temperature"], 4.5)
        self.assertEqual(logs_after_norm[0]["alert_triggered"], 0)
        
        # Add spike temperature (>8°C)
        add_temperature_log("SENSOR-TEST-01", 9.8, "BREACH ALERT (>8°C)")
        logs_after_spike = get_temperature_logs(5)
        self.assertEqual(logs_after_spike[0]["temperature"], 9.8)
        self.assertEqual(logs_after_spike[0]["alert_triggered"], 1)

    # --- 9. REFILL ADHERENCE ---
    def test_13_refill_schedule_status(self):
        refills = get_refill_schedules()
        self.assertGreaterEqual(len(refills), 1)
        target = refills[0]
        
        success = update_refill_status(target["id"], "Reminder Sent (WhatsApp)")
        self.assertTrue(success)
        
        updated = next(r for r in get_refill_schedules() if r["id"] == target["id"])
        self.assertEqual(updated["status"], "Reminder Sent (WhatsApp)")

    # --- 10. OVERALL STORE ANALYTICS ---
    def test_14_dashboard_analytics_aggregation(self):
        analytics = get_dashboard_analytics()
        self.assertIn("gross_sales", analytics)
        self.assertIn("total_gst", analytics)
        self.assertIn("total_sales_count", analytics)
        self.assertIn("total_meds", analytics)
        self.assertIn("low_stock_count", analytics)
        self.assertIn("total_rx", analytics)
        self.assertIn("total_deliv", analytics)
        self.assertGreater(analytics["total_meds"], 0)
        self.assertGreaterEqual(analytics["gross_sales"], 0.0)

    # --- 11. CENTRALIZED CONFIGURATION SYSTEM ---
    def test_15_config_settings_load_and_save(self):
        cfg = get_settings()
        self.assertIsNotNone(cfg.store)
        self.assertIsNotNone(cfg.inventory)
        self.assertIsNotNone(cfg.receipt)
        self.assertIsNotNone(cfg.system)
        
        orig_name = cfg.store.name
        # Update setting
        test_new_name = "Apex Health Central Test"
        saved = save_settings({"store": {"name": test_new_name}})
        self.assertTrue(saved)
        
        updated_cfg = get_settings()
        self.assertEqual(updated_cfg.store.name, test_new_name)
        
        # Restore original setting
        save_settings({"store": {"name": orig_name}})
        restored_cfg = get_settings()
        self.assertEqual(restored_cfg.store.name, orig_name)

    # --- 12. ACTIVITY LOGGING & DATABASE BACKUP ---
    def test_16_activity_logging_and_backup(self):
        test_act = f"Automated_Test_Action_{int(datetime.now().timestamp())}"
        test_detail = "Automated test audit log entry verification"
        log_activity(
            action=test_act,
            details=test_detail,
            user_name="UnitTester",
            role="Admin",
            level="INFO"
        )
        # Allow background thread to write to SQLite
        time.sleep(0.3)
        
        # Verify in SQLite query
        logs = get_activity_logs(limit=20, search=test_act)
        self.assertTrue(any(l["action"] == test_act for l in logs), f"Log entry {test_act} not found in DB")
        
        # Test CSV Export
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as tmp_csv:
            tmp_path = tmp_csv.name
            
        try:
            success, msg = export_activity_logs_to_csv(tmp_path)
            self.assertTrue(success, f"Export CSV failed: {msg}")
            self.assertTrue(os.path.exists(tmp_path))
            self.assertGreater(os.path.getsize(tmp_path), 0)
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
                
        # Test Database Backup
        temp_dir = tempfile.mkdtemp()
        try:
            bk_success, bk_path = backup_sqlite_database(custom_backup_dir=temp_dir)
            self.assertTrue(bk_success, f"Database backup failed: {bk_path}")
            self.assertTrue(os.path.exists(bk_path))
            self.assertGreater(os.path.getsize(bk_path), 0)
        finally:
            if os.path.exists(temp_dir):
                import shutil
                shutil.rmtree(temp_dir, ignore_errors=True)

    # --- 13. UI DASHBOARD RENDERING & ERROR RESILIENCE ---
    def test_17_dashboard_views_instantiation_and_rendering(self):
        from app import PharmacyApplication
        app = PharmacyApplication()
        app.withdraw()
        try:
            admin_user = authenticate_user("admin", "admin123")
            app.handle_login_success(admin_user)
            app.update()
            self.assertIsNotNone(app.current_dashboard)
            
            roles = [
                "👑 Store Admin",
                "🩺 Pharmacist",
                "💳 Cashier (POS)",
                "📦 Stock Manager",
                "🛵 Delivery Rider"
            ]
            for role_text in roles:
                app.switch_role(role_text)
                app.update()
                self.assertIsNotNone(app.current_dashboard)
        finally:
            if app.connector:
                app.connector.stop()
            app.destroy()

    # --- 14. NEXT-GEN DESKTOP BRIDGE & INTERFACE INTEGRITY ---
    def test_18_desktop_bridge_api_operations(self):
        from core.bridge import PharmacyBridge
        bridge = PharmacyBridge()
        
        # Test authentication
        login_res = bridge.login("admin", "admin123")
        self.assertTrue(login_res["success"])
        self.assertEqual(login_res["user"]["role"], "Admin")
        
        # Test role switching
        sw_res = bridge.switch_role("Cashier")
        self.assertTrue(sw_res["success"])
        self.assertEqual(sw_res["user"]["role"], "Cashier")
        
        # Test data fetch operations
        meds = bridge.get_all_medicines()
        self.assertGreater(len(meds), 0)
        
        rxs = bridge.get_all_prescriptions()
        self.assertGreater(len(rxs), 0)
        
        delivs = bridge.get_all_deliveries()
        self.assertGreater(len(delivs), 0)
        
        analytics = bridge.get_dashboard_analytics()
        self.assertIn("gross_sales", analytics)
        
        settings = bridge.get_settings()
        self.assertIn("store", settings)
        
        # Test logout
        logout_res = bridge.logout()
        self.assertTrue(logout_res["success"])
        self.assertIsNone(bridge.get_current_user())

        # Test Cashier login and strict RBAC enforcement
        cashier_login = bridge.login("cashier", "cash123")
        self.assertTrue(cashier_login["success"])
        self.assertEqual(cashier_login["user"]["role"], "Cashier")

        # Cashier CANNOT switch role to Admin without logging out
        unauth_switch = bridge.switch_role("Admin")
        self.assertFalse(unauth_switch["success"])
        self.assertIn("Access Denied", unauth_switch["error"])

        # Cashier CANNOT manage staff
        unauth_staff = bridge.create_staff_user("STF-99", "Hacker", "Admin", "hack", "hack123", "h@h.com", "9999", "HQ")
        self.assertFalse(unauth_staff["success"])
        self.assertIn("Access Denied", unauth_staff["error"])

        # Cashier CANNOT alter store settings
        unauth_settings = bridge.save_settings({"store": {"name": "Hacked"}})
        self.assertFalse(unauth_settings["success"])
        self.assertIn("Access Denied", unauth_settings["error"])

        # Cashier CANNOT delete catalog medicines
        unauth_del = bridge.delete_medicine("MED-001")
        self.assertFalse(unauth_del["success"])
        self.assertIn("Access Denied", unauth_del["error"])

        bridge.logout()

        # Test desktop HTML presence, RBAC integrity, and Login Dashboard components
        desktop_html = os.path.join(os.path.dirname(os.path.dirname(__file__)), "ui", "desktop", "index.html")
        self.assertTrue(os.path.exists(desktop_html))
        self.assertGreater(os.path.getsize(desktop_html), 1000)
        with open(desktop_html, "r", encoding="utf-8") as f:
            html_text = f.read()
        self.assertIn("login-top-bar", html_text)
        self.assertIn("station-selection-card", html_text)
        self.assertIn("station-tile", html_text)
        self.assertIn("login-form-card", html_text)
        self.assertIn("selectStationRole", html_text)
        self.assertIn("quickInstantLogin", html_text)
        self.assertIn("user-identity-chip", html_text)
        self.assertIn("role-security-badge", html_text)
        self.assertIn("updateSidebarForRole", html_text)
        self.assertIn("supervisorInspect", html_text)
        self.assertNotIn('<select class="role-selector"', html_text)

        # Verify all interactive options & modals are declared and implemented
        required_interactive_options = [
            "openAddStaffModal", "openEditStaffModal", "deleteStaff", "submitAddStaff", "submitEditStaff", "confirmDeleteStaff",
            "openSalesHistoryModal", "viewHistoricReceipt", "lookupCustomer",
            "openAddMedicineModal", "submitAddMedicine", "adjustStockModal", "submitStockAdjust", "deleteMedicineModal", "confirmDeleteMedicine", "filterInventoryCatalog",
            "openInwardGRNModal", "submitInwardGRN",
            "openAddRxModal", "submitAddRx", "approvePrescription", "rejectPrescription",
            "openAddNarcoticModal", "submitAddNarcotic", "sendRefillWhatsApp",
            "openCreateDeliveryModal", "submitCreateDelivery", "advanceDelivery", "openOtpModal", "verifyOtp",
            "openSystemSettingsModal", "saveSystemSettings", "resetSystemSettings",
            "switchPharmacistTab", "switchInventoryTab", "runCDSSAnalysis", "filterNarcotics", "filterPrescriptionQueue",
            "loadDailyZReportView", "recalculateZDrawer", "submitCloseRegisterZReport", "exportZReportCSV", "openZReportPrintSlipModal", "openCashierZReportModal"
        ]
        for opt in required_interactive_options:
            self.assertIn(opt, html_text, f"Interactive option missing in HTML/JS: {opt}")

        self.assertIn("pharma-nav-cdss", html_text)
        self.assertIn("pharma-nav-narcotics", html_text)
        self.assertIn("inv-nav-grn", html_text)
        self.assertIn("inv-nav-coldchain", html_text)


        # Verify zero unhandled inline event callbacks
        import re
        inline_calls = re.findall(r'on[a-zA-Z]+\s*=\s*["\']([^"\']+)["\']', html_text)
        functions_called = set()
        for call in inline_calls:
            for stmt in call.split(';'):
                stmt = stmt.strip()
                m = re.match(r'^([a-zA-Z0-9_$]+)\s*\(', stmt)
                if m:
                    func = m.group(1)
                    if func not in ('alert', 'confirm', 'console', 'preventDefault', 'stopPropagation', 'parseInt', 'parseFloat', 'String', 'Number', 'window'):
                        functions_called.add(func)

        declared_functions = set(re.findall(r'(?:function\s+([a-zA-Z0-9_$]+)|(?:const|let|var)\s+([a-zA-Z0-9_$]+)\s*=\s*(?:async\s*)?\([^)]*\)\s*=>|(?:const|let|var)\s+([a-zA-Z0-9_$]+)\s*=\s*(?:async\s*)?function|window\.([a-zA-Z0-9_$]+)\s*=)', html_text))
        flattened_declared = {item for tup in declared_functions for item in tup if item}
        missing_handlers = [f for f in functions_called if f not in flattened_declared]
        self.assertEqual(len(missing_handlers), 0, f"Found unhandled inline functions in desktop HTML: {missing_handlers}")

    # --- 17. END-OF-DAY FINANCIAL Z-REPORT & CASH RECONCILIATION ---
    def test_17_daily_z_report_and_cash_reconciliation(self):
        # 1. Test fetching daily Z-Report data via core.db
        z_data = get_daily_z_report_data("all")
        self.assertIn("gross_sales", z_data)
        self.assertIn("total_gst", z_data)
        self.assertIn("payment_breakdown", z_data)
        self.assertIn("cash_total", z_data)
        self.assertIn("upi_total", z_data)
        self.assertIn("card_total", z_data)
        self.assertIn("total_bills", z_data)
        self.assertIsInstance(z_data["payment_breakdown"], dict)
        self.assertIn("Cash", z_data["payment_breakdown"])

        # 2. Test saving and closing a register Z-report
        close_payload = {
            "z_report_id": f"Z-TEST-{int(time.time())}",
            "report_date": datetime.now().strftime("%Y-%m-%d"),
            "opening_float": 2000.0,
            "cash_sales": 1500.0,
            "cash_payouts": 100.0,
            "expected_cash": 3400.0,
            "actual_cash": 3400.0,
            "variance": 0.0,
            "upi_sales": 2500.0,
            "card_sales": 800.0,
            "total_sales": 4800.0,
            "total_gst": 240.0,
            "cgst": 120.0,
            "sgst": 120.0,
            "total_bills": 12,
            "notes": "Automated unit test shift close"
        }
        res = save_closed_z_report(close_payload)
        self.assertTrue(res["success"])
        self.assertEqual(res["z_report_id"], close_payload["z_report_id"])

        # 3. Test retrieving historical closed Z-reports
        history = get_all_z_reports(limit=10)
        self.assertIsInstance(history, list)
        self.assertGreater(len(history), 0)
        found = any(r["z_report_id"] == close_payload["z_report_id"] for r in history)
        self.assertTrue(found, "Saved Z-Report must be present in get_all_z_reports()")

        # 4. Test bridge RPC wrappers
        from core.bridge import PharmacyBridge
        bridge = PharmacyBridge()
        bridge.login("admin", "admin123")
        bridge_z = bridge.get_daily_z_report("all")
        self.assertIn("gross_sales", bridge_z)
        self.assertIn("payment_breakdown", bridge_z)

        # 5. Test export Z-Report CSV
        export_res = bridge.export_z_report_csv("all")
        self.assertTrue(export_res["success"])
        self.assertTrue(os.path.exists(export_res["filepath"]))
        self.assertGreater(os.path.getsize(export_res["filepath"]), 50)


    # --- 18. PHARMA CONSIGNMENT & PAY-ON-SALE SETTLEMENT ---
    def test_19_consignment_pay_on_sale_and_supplier_settlement(self):
        """
        Validates the pharma consignment business model:
        1. When new stock arrives & is delivered from company, stock goes high with Rs 0 upfront cost.
        2. When pieces are sold (e.g. 50 pieces @ Rs 100 with dealer cost Rs 10), payable is calculated:
           Payable = 50 * 10 = Rs 500.
           Pharmacy Profit = 50 * (100 - 10) = Rs 4,500.
           Remaining unsold stock = 50 units (Rs 0 owed until sold).
        3. Settlement payment of Rs 500 reduces balance due to Rs 0.00.
        """
        ts = int(datetime.now().timestamp())
        med_name = f"ConsignMed_{ts}"
        med_id = f"MED-CONSIGN-{ts}"
        po_id = f"PO-CONSIGN-{ts}"
        sup_name = "Sunrise Pharma Wholesalers"
        cost_price = 10.0
        selling_price = 100.0
        inward_qty = 100

        # Step 1: Inward New Order (Delivered / Goods Received)
        po_data = {
            "po_id": po_id,
            "date": datetime.now().strftime("%Y-%m-%d"),
            "supplier_name": sup_name,
            "status": "Goods Received",
            "items": [{"medicine": med_name, "qty": inward_qty, "rate": cost_price, "selling_price": selling_price}],
            "total_amount": inward_qty * cost_price,
            "received_date": datetime.now().strftime("%Y-%m-%d"),
            "created_by": "Dr. Rajesh Kulkarni",
            "auto_increment_stock": True
        }
        add_po_success = add_purchase_order(po_data)
        self.assertTrue(add_po_success, "Purchase order with Goods Received should save successfully")

        # Verify initial consignment ledger state: 100 received, 0 sold, 0 payable
        batches = get_supplier_consignment_ledger(sup_name)
        target_b = next((b for b in batches if b["po_id"] == po_id and b["medicine_name"] == med_name), None)
        self.assertIsNotNone(target_b, "Consignment batch must be created automatically upon Goods Received")
        self.assertEqual(target_b["received_qty"], inward_qty)
        self.assertEqual(target_b["units_sold"], 0)
        self.assertEqual(target_b["accrued_payable"], 0.0, "Initial payable to company must be Rs 0 until pieces are sold")
        self.assertEqual(target_b["unsold_stock"], inward_qty)
        self.assertEqual(target_b["balance_due"], 0.0)

        # Step 2: Sell 50 units at POS (Selling Price = Rs 100, Dealer Cost = Rs 10)
        sold_units = 50
        invoice_data = {
            "invoice_id": f"INV-CONSIGN-{ts}",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "patient_name": "Consignment Verification Patient",
            "cashier_name": "Amit Deshmukh",
            "payment_method": "Cash",
            "subtotal": sold_units * selling_price,
            "gst_amount": 0.0,
            "total_amount": sold_units * selling_price,
            "items": [
                {
                    "id": target_b["medicine_id"],
                    "name": med_name,
                    "qty": sold_units,
                    "rate": selling_price,
                    "amount": sold_units * selling_price
                }
            ]
        }
        inv_success, inv_err = create_invoice(invoice_data)
        self.assertTrue(inv_success, f"Invoice creation failed: {inv_err}")

        # Step 3: Verify dynamic calculations after sale
        batches_after = get_supplier_consignment_ledger(sup_name)
        b_after = next((b for b in batches_after if b["id"] == target_b["id"]), None)
        self.assertIsNotNone(b_after)

        expected_payable = sold_units * cost_price            # 50 * 10 = Rs 500
        expected_profit = sold_units * (selling_price - cost_price)  # 50 * 90 = Rs 4,500
        expected_unsold = inward_qty - sold_units            # 100 - 50 = 50 pieces

        self.assertEqual(b_after["units_sold"], sold_units)
        self.assertEqual(b_after["unsold_stock"], expected_unsold)
        self.assertEqual(b_after["accrued_payable"], expected_payable, "Owed to company must equal 50 * Rs 10 = Rs 500.00")
        self.assertEqual(b_after["pharmacy_profit"], expected_profit, "Pharmacy gross margin must equal 50 * Rs 90 = Rs 4,500.00")
        self.assertEqual(b_after["balance_due"], expected_payable)

        # Step 4: Settle Payment to Supplier (Rs 500)
        payout_payload = {
            "supplier_name": sup_name,
            "batch_id": b_after["id"],
            "po_id": po_id,
            "medicine_name": med_name,
            "units_settled": sold_units,
            "rate": cost_price,
            "amount_paid": expected_payable,
            "payment_mode": "NEFT Bank Transfer",
            "reference_no": f"UTR-{ts}",
            "notes": "Full settlement for 50 pieces sold on consignment",
            "paid_by": "Dr. Rajesh Kulkarni"
        }
        settle_success, payout_res = settle_supplier_payment(payout_payload)
        self.assertTrue(settle_success, f"Settlement failed: {payout_res}")
        self.assertTrue(str(payout_res).startswith("PAY-"))

        # Step 5: Verify post-settlement state (Balance Due = Rs 0.00)
        batches_settled = get_supplier_consignment_ledger(sup_name)
        b_settled = next((b for b in batches_settled if b["id"] == target_b["id"]), None)
        self.assertEqual(b_settled["total_paid"], expected_payable)
        self.assertEqual(b_settled["balance_due"], 0.0, "Balance due must be Rs 0.00 after settlement")

        # Verify payout record in supplier_payouts table
        payouts = get_supplier_payouts(sup_name)
        self.assertTrue(any(p["reference_no"] == f"UTR-{ts}" for p in payouts))

        # Step 6: Test Bridge RPC wrappers
        from core.bridge import PharmacyBridge
        bridge = PharmacyBridge()
        bridge.login("admin", "admin123")
        b_summary = bridge.get_supplier_consignment_summary()
        self.assertIn("total_accrued_payable", b_summary)
        self.assertIn("total_profit_earned", b_summary)
        self.assertIn("total_balance_due", b_summary)

    # --- 13. PHONE VALIDATION & SANITIZATION ---
    def test_20_phone_validation_and_sanitization(self):
        import re

        def validate_phone(raw):
            digits = "".join(ch for ch in str(raw) if ch.isdigit())
            if len(digits) == 12 and digits.startswith("91"):
                digits = digits[2:]
            elif len(digits) == 11 and digits.startswith("0"):
                digits = digits[1:]
            digits = digits[:10]
            is_valid = len(digits) == 10 and bool(re.match(r"^[6-9]\d{9}$", digits))
            return digits, is_valid

        # Valid 10-digit cases
        d1, v1 = validate_phone("9876543210")
        self.assertEqual(d1, "9876543210")
        self.assertTrue(v1)

        d2, v2 = validate_phone("+91 98765 43210")
        self.assertEqual(d2, "9876543210")
        self.assertTrue(v2)

        d3, v3 = validate_phone("09876543210")
        self.assertEqual(d3, "9876543210")
        self.assertTrue(v3)

        # Truncation beyond 10 digits
        d4, v4 = validate_phone("98765432109999")
        self.assertEqual(len(d4), 10)
        self.assertEqual(d4, "9876543210")

        # Invalid cases (incomplete, non 6-9 leading digit)
        _, v5 = validate_phone("98765")
        self.assertFalse(v5)

        _, v6 = validate_phone("1234567890")
        self.assertFalse(v6)

        _, v7 = validate_phone("abcdefghij")
        self.assertFalse(v7)

    # --- 14. SUPER ADMIN ENTERPRISE GOVERNANCE & MODULE CONTROL ---
    def test_21_super_admin_feature_flags_and_governance(self):
        from core.db import (
            authenticate_user, get_all_system_features,
            get_feature_flag, update_feature_flag, get_system_overview_stats
        )
        from core.bridge import PharmacyBridge

        # 1. Super Admin authentication
        sa_user = authenticate_user("superadmin", "super123")
        self.assertIsNotNone(sa_user, "Super Admin account must authenticate successfully")
        self.assertEqual(sa_user["role"], "Super Admin")

        # 2. System Features Retrieval
        features = get_all_system_features()
        self.assertGreaterEqual(len(features), 30, "System features must contain all modular feature flags")
        dashboards = [f for f in features if f["category"] == "dashboard"]
        self.assertEqual(len(dashboards), 5, "Must govern 5 master workstation dashboards")

        # 3. Feature Flag Toggle in DB
        key = "cashier.quick_add_med"
        init_val = get_feature_flag(key, True)
        update_success = update_feature_flag(key, not init_val)
        self.assertTrue(update_success)
        self.assertEqual(get_feature_flag(key), not init_val)
        # Restore
        update_feature_flag(key, init_val)
        self.assertEqual(get_feature_flag(key), init_val)

        # 4. Bridge Super Admin RPC Operations
        bridge = PharmacyBridge()
        bridge.login("superadmin", "super123")
        self.assertEqual(bridge._current_user["role"], "Super Admin")

        # Super admin can update features via bridge
        b_res = bridge.update_feature_flag("delivery.otp_verification", False)
        self.assertTrue(b_res.get("success"))
        bridge.update_feature_flag("delivery.otp_verification", True)

        # System overview stats
        stats = bridge.get_system_overview_stats()
        self.assertIn("table_counts", stats)
        self.assertIn("system_features", stats["table_counts"])
        self.assertIn("db_size_kb", stats)

        # 5. Verify Super Admin inspection of Store Admin HQ in HTML files
        for html_rel in [("ui", "desktop", "index.html"), ("ui", "web", "index.html")]:
            html_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), *html_rel)
            with open(html_path, "r", encoding="utf-8") as hf:
                h_content = hf.read()
            self.assertIn('ensureSupervisorBanner', h_content)
            self.assertIn("supervisorInspect('Admin')", h_content)
            self.assertIn('case "Admin":', h_content)
            self.assertIn('case "Store Admin":', h_content)
            self.assertIn('data-role="Admin"', h_content)
            self.assertIn('data-role="Pharmacist"', h_content)
            self.assertIn('data-role="Cashier"', h_content)
            self.assertIn('data-role="Inventory Manager"', h_content)
            self.assertIn('data-role="Delivery Agent"', h_content)

    # --- 15. COMPREHENSIVE INPUT VALIDATION & SANITIZATION ---
    def test_22_comprehensive_input_validation(self):
        from core.validators import (
            contains_unsafe_markup,
            validate_required_text,
            validate_indian_phone,
            validate_email,
            validate_gstin,
            validate_iso_date,
            parse_bounded_int,
            parse_bounded_float,
        )
        from core.db import add_supplier, get_supplier_consignment_ledger
        from core.bridge import PharmacyBridge

        # 1. Primitive validator checks
        self.assertTrue(contains_unsafe_markup("<script>alert(1)</script>"))
        self.assertFalse(validate_required_text("<script>bad</script>", "Name")[0])
        self.assertTrue(validate_indian_phone("9876543210", required=True)[0])
        self.assertTrue(validate_indian_phone("+91 98765 43210", required=True)[0])
        self.assertFalse(validate_indian_phone("98765", required=True)[0])
        self.assertFalse(validate_indian_phone("987654321099", required=True)[0])
        self.assertFalse(validate_indian_phone("5876543210", required=True)[0])
        self.assertFalse(validate_indian_phone("98765abcde", required=True)[0])
        self.assertTrue(validate_email("pharmacist@tqmpharm.com", required=True)[0])
        self.assertFalse(validate_email("not-an-email", required=True)[0])
        self.assertTrue(validate_gstin("27AABCS1429B1Z2", required=True)[0])
        self.assertFalse(validate_gstin("INVALIDGSTIN", required=True)[0])
        self.assertTrue(validate_iso_date("2028-12-31", "Expiry", must_be_future_or_today=True)[0])
        self.assertFalse(validate_iso_date("2020-01-01", "Expiry", must_be_future_or_today=True)[0])
        self.assertFalse(validate_iso_date("2026-02-30", "Date")[0])
        self.assertFalse(parse_bounded_int(True, "Qty", 1, 10)[0])
        self.assertFalse(parse_bounded_int(1.5, "Qty", 1, 10)[0])
        self.assertFalse(parse_bounded_int(0, "Qty", 1, 10)[0])
        self.assertFalse(parse_bounded_float(float("nan"), "MRP", strictly_positive=True)[0])
        self.assertFalse(parse_bounded_float(0, "MRP", strictly_positive=True)[0])

        bridge = PharmacyBridge()

        # 2. Login validation
        empty_login = bridge.login("", "")
        self.assertFalse(empty_login["success"])

        # 3. Admin-authenticated domain validation checks
        self.assertTrue(bridge.login("admin", "admin123")["success"])

        # Staff validation
        self.assertFalse(bridge.create_staff_user("STF-BAD1", "Bad User", "Cashier", "baduser1", "123", "a@b.com", "9876543210", "HQ")["success"])
        self.assertFalse(bridge.create_staff_user("STF-BAD2", "Bad User", "InvalidRole", "baduser2", "secret12", "a@b.com", "9876543210", "HQ")["success"])
        self.assertFalse(bridge.create_staff_user("STF-BAD3", "Bad User", "Cashier", "baduser3", "secret12", "bad-email", "9876543210", "HQ")["success"])
        self.assertFalse(bridge.delete_staff_user("STF-00")["success"])

        # Medicine validation
        self.assertFalse(bridge.add_medicine({"name": "", "batch": "B1", "expiry": "2028-12-31", "stock": 10, "mrp": 50})["success"])
        self.assertFalse(bridge.add_medicine({"name": "Valid Med", "batch": "B1", "expiry": "2028-12-31", "stock": 10, "mrp": -5})["success"])
        self.assertFalse(bridge.add_medicine({"name": "Valid Med", "batch": "B1", "expiry": "2028-12-31", "stock": 10, "mrp": 50, "cost_price": 60})["success"])
        self.assertFalse(bridge.add_medicine({"name": "Valid Med", "batch": "B1", "expiry": "2020-01-01", "stock": 10, "mrp": 50})["success"])

        # Stock adjustment validation
        meds = get_all_medicines()
        first_med = meds[0]
        self.assertFalse(bridge.update_medicine_stock(first_med["id"], 0)["success"])
        self.assertFalse(bridge.update_medicine_stock(first_med["id"], -(first_med["stock"] + 500))["success"])

        # Patient validation
        self.assertFalse(bridge.add_patient({"name": "John Doe", "age": 30, "phone": "12345"})["success"])
        self.assertFalse(bridge.add_patient({"name": "John Doe", "age": 200, "phone": "9876543210"})["success"])

        # Prescription validation
        self.assertFalse(bridge.add_prescription({"patient_name": "John Doe", "doctor_name": "Dr. Rao", "items": []})["success"])

        # Narcotic validation
        self.assertFalse(bridge.add_narcotic_record({
            "rx_id": "RX-BAD-1",
            "patient_name": "Test Patient",
            "doctor_name": "Dr. Rao",
            "doctor_reg_no": "",
            "medicine_name": "Alprax 0.5mg",
            "batch_no": "ALP-01",
            "quantity": 5,
            "pharmacist_name": "Pooja Sharma",
            "pharmacist_reg_no": "PH-MH-44102",
        })["success"])
        self.assertFalse(bridge.add_narcotic_record({
            "rx_id": "RX-BAD-2",
            "patient_name": "Test Patient",
            "doctor_name": "Dr. Rao",
            "doctor_reg_no": "MCI-1234",
            "medicine_name": "Alprax 0.5mg",
            "batch_no": "ALP-01",
            "quantity": 0,
            "pharmacist_name": "Pooja Sharma",
            "pharmacist_reg_no": "PH-MH-44102",
        })["success"])

        # Invoice validation
        self.assertFalse(bridge.create_invoice({"items": [], "total_amount": 100, "payment_method": "Cash"})["success"])
        self.assertFalse(bridge.create_invoice({
            "patient_name": "Test",
            "patient_phone": "12345",
            "payment_method": "Cash",
            "subtotal": 100,
            "gst_amount": 12,
            "total_amount": 112,
            "items": [{"med_id": first_med["id"], "name": first_med["name"], "qty": 1, "rate": first_med["mrp"], "amount": first_med["mrp"]}],
        })["success"])
        self.assertFalse(bridge.create_invoice({
            "patient_name": "Test",
            "payment_method": "Cash",
            "subtotal": 100,
            "gst_amount": 12,
            "total_amount": 112,
            "items": [{"med_id": first_med["id"], "name": first_med["name"], "qty": first_med["stock"] + 500, "rate": first_med["mrp"], "amount": first_med["mrp"]}],
        })["success"])

        # Delivery validation
        self.assertFalse(bridge.create_delivery_order({"patient_name": "Test", "address": "ab", "phone": "9876543210", "amount": 100, "otp": "4821"})["success"])
        self.assertFalse(bridge.create_delivery_order({"patient_name": "Test", "address": "101 MG Road", "phone": "12345", "amount": 100, "otp": "4821"})["success"])
        self.assertFalse(bridge.create_delivery_order({"patient_name": "Test", "address": "101 MG Road", "phone": "9876543210", "amount": -10, "otp": "4821"})["success"])
        self.assertFalse(bridge.create_delivery_order({"patient_name": "Test", "address": "101 MG Road", "phone": "9876543210", "amount": 100, "otp": "ABCD"})["success"])

        # Purchase order & supplier validation
        self.assertFalse(bridge.add_purchase_order({"supplier_name": "MedLife", "items": [], "total_amount": 0})["success"])
        self.assertFalse(bridge.add_purchase_order({"supplier_name": "MedLife", "items": [{"medicine": "Dolo", "qty": 0, "rate": 10}], "total_amount": 0})["success"])
        self.assertFalse(add_supplier({"name": "Valid Supplier", "gstin": "BADGSTIN"})[0])

        # Supplier payout validation
        self.assertFalse(bridge.settle_supplier_payment({"supplier_name": "MedLife", "amount_paid": 0})["success"])
        ledger = get_supplier_consignment_ledger()
        due_batch = next((b for b in ledger if b["balance_due"] > 0), None)
        if due_batch:
            self.assertFalse(bridge.settle_supplier_payment({
                "supplier_name": due_batch["supplier_name"],
                "batch_id": due_batch["id"],
                "amount_paid": due_batch["balance_due"] + 5000.0,
            })["success"])

        # Cold-chain temperature validation
        self.assertFalse(bridge.add_temperature_log("SENSOR-FRIDGE-01", 999.0)["success"])

        # Z-report validation
        self.assertFalse(bridge.close_and_save_z_report({"opening_float": -100.0, "actual_cash": 100.0})["success"])

        # Settings validation
        self.assertFalse(bridge.save_settings({"store": {"name": ""}})["success"])
        self.assertFalse(bridge.save_settings({"store": {"gstin": "INVALID"}})["success"])
        self.assertFalse(bridge.save_settings({"inventory": {"cold_chain_min_temp": 10.0, "cold_chain_max_temp": 5.0}})["success"])

        bridge.logout()

    # --- 16. CLINICAL PHARMACIST PRESCRIBING, MTM, ADR, POS & INVENTORY ---
    def test_23_clinical_pharmacist_expanded_capabilities(self):
        from core.db import get_all_system_features
        from core.bridge import PharmacyBridge

        # 1. Feature flags and OTC seed SKUs exist
        feature_keys = {f["feature_key"] for f in get_all_system_features()}
        for expected_key in (
            "pharma.collaborative_rx",
            "pharma.mtm_counseling",
            "pharma.adr_pharmacovigilance",
            "pharma.dispensary_ops",
        ):
            self.assertIn(expected_key, feature_keys)

        meds = get_all_medicines()
        med_ids = {m["id"] for m in meds}
        for otc_id in ("MED-009", "MED-010", "MED-011"):
            self.assertIn(otc_id, med_ids)

        bridge = PharmacyBridge()
        login_res = bridge.login("pharmacist", "pharma123")
        self.assertTrue(login_res["success"])
        self.assertEqual(login_res["user"]["role"], "Pharmacist")

        ts = int(time.time())

        # 2. OTC Prescribing succeeds for OTC medicine and creates prescription + intervention
        otc_ok = bridge.issue_pharmacist_prescription({
            "rx_id": f"RX-OTC-{ts}",
            "prescribe_mode": "OTC / Minor Ailment",
            "patient_name": "Sunil Deshmukh",
            "patient_phone": "9876543210",
            "indication": "Mild fever and body ache",
            "counseling_notes": "Take after food with water",
            "items": [{"medicine": "Dolo 650 Tablet", "dosage": "1 tab SOS", "qty": 10, "duration": "3 Days"}],
        })
        self.assertTrue(otc_ok["success"], f"OTC prescribing failed: {otc_ok}")
        rxs = bridge.get_all_prescriptions()
        issued_rx = next((r for r in rxs if r["rx_id"] == otc_ok["rx_id"]), None)
        self.assertIsNotNone(issued_rx)
        self.assertEqual(issued_rx["status"], "Verified & Approved")
        interventions = bridge.get_clinical_interventions()
        self.assertTrue(any(iv.get("rx_id") == otc_ok["rx_id"] for iv in interventions))

        # 3. OTC Prescribing rejects Schedule H & Schedule X medicines
        otc_bad_h = bridge.issue_pharmacist_prescription({
            "prescribe_mode": "OTC / Minor Ailment",
            "patient_name": "Sunil Deshmukh",
            "indication": "Bacterial sinusitis",
            "items": [{"medicine": "Augmentin 625 Duo Tablet", "dosage": "1 tab BD", "qty": 10, "duration": "5 Days"}],
        })
        self.assertFalse(otc_bad_h["success"])

        otc_bad_x = bridge.issue_pharmacist_prescription({
            "prescribe_mode": "OTC / Minor Ailment",
            "patient_name": "Sunil Deshmukh",
            "indication": "Insomnia",
            "items": [{"medicine": "Alprax 0.5mg Tablet", "dosage": "1 tab HS", "qty": 10, "duration": "5 Days"}],
        })
        self.assertFalse(otc_bad_x["success"])

        # 4. CPA Prescribing: rejects missing doctor, rejects Penicillin allergy, succeeds on safe Rx
        cpa_no_doc = bridge.issue_pharmacist_prescription({
            "prescribe_mode": "Collaborative Practice (CPA)",
            "collaborating_doctor": "",
            "patient_name": "Rajesh Sharma",
            "indication": "Hypertension",
            "items": [{"medicine": "Telma-H 40mg Tablet", "dosage": "1 tab OD", "qty": 15, "duration": "15 Days"}],
        })
        self.assertFalse(cpa_no_doc["success"])

        cpa_allergy_block = bridge.issue_pharmacist_prescription({
            "prescribe_mode": "Collaborative Practice (CPA)",
            "collaborating_doctor": "Dr. Vivek Mehra",
            "patient_name": "Rajesh Sharma",
            "indication": "Upper respiratory infection",
            "items": [{"medicine": "Augmentin 625 Duo Tablet", "dosage": "1 tab BD", "qty": 10, "duration": "5 Days"}],
        })
        self.assertFalse(cpa_allergy_block["success"])
        self.assertIn("CDSS Contraindication", cpa_allergy_block["error"])

        cpa_ok = bridge.issue_pharmacist_prescription({
            "rx_id": f"RX-CPA-{ts}",
            "prescribe_mode": "Collaborative Practice (CPA)",
            "collaborating_doctor": "Dr. Vivek Mehra",
            "patient_name": "Rajesh Sharma",
            "patient_phone": "9876543210",
            "indication": "Essential hypertension maintenance",
            "counseling_notes": "Monitor BP daily morning",
            "items": [{"medicine": "Telma-H 40mg Tablet", "dosage": "1 tab daily AM", "qty": 15, "duration": "15 Days"}],
        })
        self.assertTrue(cpa_ok["success"], f"Safe CPA Rx failed: {cpa_ok}")

        # 5. ADR Pharmacovigilance validation & persistence
        self.assertFalse(bridge.add_adr_report({
            "patient_name": "Priya Verma",
            "medicine_name": "Dolo 650 Tablet",
            "severity": "Extreme",
            "causality": "Probable",
            "reaction_desc": "Short",
            "action_taken": "Held",
        })["success"])

        adr_ok = bridge.add_adr_report({
            "adr_id": f"ADR-TEST-{ts}",
            "patient_name": "Priya Verma",
            "medicine_name": "Pan-D Capsule",
            "batch_no": "PAND-883",
            "severity": "Moderate",
            "causality": "Probable",
            "reaction_desc": "Persistent headache and mild dry mouth reported after morning dose.",
            "action_taken": "Advised hydration and notified physician.",
        })
        self.assertTrue(adr_ok["success"], f"ADR add failed: {adr_ok}")
        adrs = bridge.get_adr_reports()
        self.assertTrue(any(a["adr_id"] == adr_ok["adr_id"] for a in adrs))
        self.assertTrue(bridge.update_adr_status(adr_ok["adr_id"], "Resolved & Closed")["success"])

        # 6. MTM / Counseling intervention validation & persistence
        self.assertFalse(bridge.add_clinical_intervention({
            "patient_name": "Harish Patel",
            "intervention_type": "MTM Review",
            "medicine_involved": "Dolo 650",
            "clinical_finding": "ok",
            "recommendation_action": "ok",
        })["success"])

        int_ok = bridge.add_clinical_intervention({
            "intervention_id": f"INT-TEST-{ts}",
            "patient_name": "Harish Patel",
            "patient_phone": "9723456789",
            "intervention_type": "Renal Dose Review",
            "medicine_involved": "Dolo 650 Tablet",
            "clinical_finding": "Estimated CrCl 38 mL/min; keep daily paracetamol below 2g.",
            "recommendation_action": "Counseled patient on dose spacing and avoiding OTC NSAIDs.",
            "physician_notified": "Dr. K. N. Joshi",
        })
        self.assertTrue(int_ok["success"], f"MTM intervention failed: {int_ok}")
        self.assertTrue(any(iv["intervention_id"] == int_ok["intervention_id"] for iv in bridge.get_clinical_interventions()))

        # 7. Pharmacist POS & Inventory operations succeed while Cashier remains blocked from delete_medicine
        dolo = next(m for m in meds if m["id"] == "MED-007")
        inv_res = bridge.create_invoice({
            "invoice_id": f"INV-PHARMA-{ts}",
            "patient_name": "Sunil Deshmukh",
            "patient_phone": "9876543210",
            "cashier_name": "Pooja Sharma, R.Ph",
            "payment_method": "UPI / QR",
            "subtotal": dolo["mrp"],
            "gst_amount": round(dolo["mrp"] * 0.12, 2),
            "total_amount": dolo["mrp"],
            "items": [{"med_id": dolo["id"], "name": dolo["name"], "batch": dolo["batch"], "qty": 1, "rate": dolo["mrp"], "amount": dolo["mrp"]}],
        })
        self.assertTrue(inv_res["success"], f"Pharmacist POS invoice failed: {inv_res}")
        self.assertTrue(bridge.update_medicine_stock(dolo["id"], 1)["success"])

        temp_med_id = f"MED-PHARMA-{ts}"
        self.assertTrue(bridge.add_medicine({
            "id": temp_med_id,
            "name": "Pharmacist Test Zinc Tab",
            "batch": "ZNC-01",
            "expiry": "2028-12-31",
            "stock": 25,
            "mrp": 45.0,
        })["success"])
        self.assertTrue(bridge.update_medicine_stock(temp_med_id, 5)["success"])
        self.assertTrue(bridge.delete_medicine(temp_med_id)["success"])

        bridge.logout()

        # Verify Cashier still cannot delete medicines
        self.assertTrue(bridge.login("cashier", "cash123")["success"])
        self.assertFalse(bridge.delete_medicine("MED-001")["success"])
        bridge.logout()

        # 8. Verify new Pharmacist HTML tabs & handlers exist in desktop and web UI
        required_tokens = [
            "pharma-nav-prescribe",
            "pharma-nav-mtm",
            "pharma-nav-adr",
            "pharma-nav-pos",
            "pharma-nav-inventory",
            "submitPharmacistPrescription",
            "calculateRenalCrCl",
            "submitAddAdr",
            "submitAddIntervention",
            "dispenseRxToPos",
        ]
        for html_rel in [("ui", "desktop", "index.html"), ("ui", "web", "index.html")]:
            html_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), *html_rel)
            with open(html_path, "r", encoding="utf-8") as hf:
                h_content = hf.read()
            for tok in required_tokens:
                self.assertIn(tok, h_content, f"Missing {tok} in {html_rel}")

    # --- 24. WEBSITE EDITION PARITY, STANDALONE ENGINE & FASTAPI ENDPOINTS ---
    def test_24_website_mode_and_parity(self):
        import asyncio
        import json
        import re
        import web_app

        root_dir = os.path.dirname(os.path.dirname(__file__))

        def _read_utf8(*parts):
            with open(os.path.join(root_dir, *parts), "r", encoding="utf-8") as fh:
                return fh.read()

        # 1. Verify desktop, web, and standalone website files exist and match byte-for-byte
        desktop_html = _read_utf8("ui", "desktop", "index.html")
        web_html = _read_utf8("ui", "web", "index.html")
        site_html = _read_utf8("website", "index.html")
        self.assertEqual(desktop_html, web_html)
        self.assertEqual(web_html, site_html)

        desktop_js = _read_utf8("ui", "desktop", "local_backend.js")
        web_js = _read_utf8("ui", "web", "local_backend.js")
        site_js = _read_utf8("website", "local_backend.js")
        self.assertEqual(desktop_js, web_js)
        self.assertEqual(web_js, site_js)

        self.assertTrue(os.path.exists(os.path.join(root_dir, "launch_website.bat")))
        self.assertTrue(os.path.exists(os.path.join(root_dir, "website", "README.md")))

        # 2. Verify responsive website markers & every callBridge method exists in local_backend.js
        for marker in ["TQMWebLocalBackend", "toggleMobileSidebar", "@media (max-width: 960px)", "local_backend.js"]:
            self.assertIn(marker, web_html, f"Missing website UI marker: {marker}")

        called_methods = sorted(set(re.findall(r'callBridge\(\s*["\']([a-zA-Z0-9_]+)["\']', web_html)))
        self.assertGreaterEqual(len(called_methods), 50)
        for method_name in called_methods:
            self.assertRegex(
                web_js,
                rf'\b{re.escape(method_name)}\s*\(',
                f"Method '{method_name}' used by callBridge is missing from local_backend.js",
            )

        # 3. Exercise FastAPI route handlers & session RBAC directly
        async def _verify_routes():
            html_resp = await web_app.serve_web_app()
            self.assertTrue(html_resp.path.endswith("index.html"))
            js_resp = await web_app.serve_local_backend_js()
            self.assertTrue(js_resp.path.endswith("local_backend.js"))
            fav_resp = await web_app.favicon()
            self.assertIsNotNone(fav_resp)

            health = await web_app.health_check()
            self.assertEqual(health["status"], "online")

            unauth_resp = await web_app.dispatch_rpc_method(
                "get_all_medicines", web_app.RPCRequest(args=[]), x_session_token=None
            )
            self.assertEqual(unauth_resp.status_code, 401)
            unauth_body = json.loads(unauth_resp.body.decode("utf-8"))
            self.assertTrue(unauth_body.get("auth_required"))

            features = await web_app.dispatch_rpc_method(
                "get_system_features", web_app.RPCRequest(args=[]), x_session_token=None
            )
            self.assertIsInstance(features, list)
            self.assertGreaterEqual(len(features), 20)

            login_res = await web_app.dispatch_rpc_method(
                "login", web_app.RPCRequest(args=["pharmacist", "pharma123"]), x_session_token=None
            )
            self.assertTrue(login_res.get("success"), f"Web login failed: {login_res}")
            token = login_res["token"]

            meds = await web_app.dispatch_rpc_method(
                "get_all_medicines", web_app.RPCRequest(args=[]), x_session_token=token
            )
            self.assertIsInstance(meds, list)
            self.assertGreaterEqual(len(meds), 11)

            logout_res = await web_app.dispatch_rpc_method(
                "logout", web_app.RPCRequest(args=[]), x_session_token=token
            )
            self.assertTrue(logout_res.get("success"))

            after_logout = await web_app.dispatch_rpc_method(
                "get_all_medicines", web_app.RPCRequest(args=[]), x_session_token=token
            )
            self.assertEqual(after_logout.status_code, 401)

        asyncio.run(_verify_routes())

    # --- 25. ENTERPRISE UPGRADE MODULES (RETURNS, ANALYTICS/ALERTS, LOYALTY, AUTO-REORDER & QUARANTINE) ---
    def test_25_enterprise_upgrade_features(self):
        from core.bridge import PharmacyBridge
        init_db()
        bridge = PharmacyBridge()
        ts = int(time.time())

        # 1. Cashier POS Loyalty Redemption & Invoice + Sales Return Lifecycle
        self.assertTrue(bridge.login("cashier", "cash123")["success"])

        # Seed a test medicine with healthy stock and unexpired date
        med_id = f"MED-UPG-{ts}"
        self.assertTrue(bridge.add_medicine({
            "id": med_id,
            "name": "Upgraded Return Test Med",
            "batch": "RET-01",
            "expiry": "2029-12-31",
            "stock": 40,
            "mrp": 100.0,
            "cost_price": 60.0,
        })["success"])

        # Lookup patient PAT-1001 (+91 98765 43210) and ensure loyalty redemption checks balance
        p_before = bridge.get_patient_by_phone("9876543210")
        self.assertIsNotNone(p_before)
        avail_pts = int(p_before["loyalty_points"])
        self.assertGreaterEqual(avail_pts, 50)

        # Excessive loyalty redemption rejected
        bad_loy = bridge.create_invoice({
            "invoice_id": f"INV-BADLOY-{ts}",
            "patient_name": p_before["name"],
            "patient_phone": "9876543210",
            "cashier_name": "Amit Deshmukh",
            "payment_method": "Cash",
            "subtotal": 100.0,
            "gst_amount": 12.0,
            "total_amount": 100.0,
            "loyalty_points_redeemed": avail_pts + 500,
            "items": [{"med_id": med_id, "name": "Upgraded Return Test Med", "batch": "RET-01", "qty": 1, "rate": 100.0, "amount": 100.0}],
        })
        self.assertFalse(bad_loy["success"])

        # Valid checkout redeeming 50 loyalty points and 10% discount
        inv_id = f"INV-UPG-{ts}"
        inv_res = bridge.create_invoice({
            "invoice_id": inv_id,
            "patient_name": p_before["name"],
            "patient_phone": "9876543210",
            "cashier_name": "Amit Deshmukh",
            "payment_method": "UPI / QR",
            "subtotal": 214.29,
            "gst_amount": 28.80,
            "total_amount": 240.0,
            "discount_amount": 60.0,
            "loyalty_points_redeemed": 50,
            "items": [{"med_id": med_id, "name": "Upgraded Return Test Med", "batch": "RET-01", "qty": 3, "rate": 100.0, "amount": 300.0}],
        })
        self.assertTrue(inv_res["success"], f"Loyalty checkout failed: {inv_res}")

        p_after = bridge.get_patient_by_phone("9876543210")
        # Redeemed 50, earned int(240/100 * 1) = +2 => net -48
        self.assertEqual(int(p_after["loyalty_points"]), avail_pts - 50 + 2)

        med_after_sale = next(m for m in bridge.get_all_medicines() if m["id"] == med_id)
        self.assertEqual(med_after_sale["stock"], 37)

        # Over-refund blocked
        over_ret = bridge.create_sales_return({
            "invoice_id": inv_id,
            "reason": "Too high refund check",
            "refund_method": "Cash Refund",
            "refund_amount": 500.0,
            "restocked": True,
            "items": [{"med_id": med_id, "name": "Upgraded Return Test Med", "qty": 1, "rate": 100.0, "amount": 100.0}],
        })
        self.assertFalse(over_ret["success"])

        # Partial valid sales return with restock
        ret_res = bridge.create_sales_return({
            "return_id": f"RET-UPG-{ts}",
            "invoice_id": inv_id,
            "patient_name": p_before["name"],
            "reason": "Sealed strip returned by patient",
            "refund_method": "UPI Reversal",
            "refund_amount": 80.0,
            "restocked": True,
            "items": [{"med_id": med_id, "name": "Upgraded Return Test Med", "qty": 1, "rate": 100.0, "amount": 80.0}],
        })
        self.assertTrue(ret_res["success"], f"Valid sales return failed: {ret_res}")
        self.assertTrue(any(r["return_id"] == f"RET-UPG-{ts}" for r in bridge.get_all_sales_returns()))

        med_after_ret = next(m for m in bridge.get_all_medicines() if m["id"] == med_id)
        self.assertEqual(med_after_ret["stock"], 38)

        # Z-report & Analytics reflect total_refunds and net_revenue
        z_all = bridge.get_daily_z_report("all")
        self.assertGreaterEqual(z_all["total_refunds"], 80.0)
        self.assertLessEqual(z_all["net_revenue"], z_all["gross_sales"])

        # Cashier cannot quarantine batch (RBAC check)
        self.assertFalse(bridge.quarantine_expired_batch(med_id, "Unauthorized test")["success"])
        bridge.logout()

        # 2. Inventory Manager Auto-Reorder & Batch Quarantine
        self.assertTrue(bridge.login("inventory", "inv123")["success"])

        # Top selling medicines & live notification alerts
        top_meds = bridge.get_top_selling_medicines(6)
        self.assertIsInstance(top_meds, list)
        self.assertGreaterEqual(len(top_meds), 1)

        alerts = bridge.get_notification_alerts()
        self.assertIsInstance(alerts, list)
        self.assertGreaterEqual(len(alerts), 1)

        # Auto-reorder low stock SKUs (MED-003 has stock 18 <= 20 threshold)
        reorder_res = bridge.generate_auto_reorder_po(threshold=25, supplier_name="MedLife Pharma Distributors")
        self.assertTrue(reorder_res["success"], f"Auto-reorder failed: {reorder_res}")
        self.assertGreaterEqual(reorder_res["items_count"], 1)
        self.assertTrue(any(po["po_id"] == reorder_res["po_id"] for po in bridge.get_all_purchase_orders()))

        # Quarantine test batch -> stock zeroed and rack set to QUARANTINE
        quar_res = bridge.quarantine_expired_batch(med_id, "Batch seal damaged during inspection")
        self.assertTrue(quar_res["success"], f"Quarantine failed: {quar_res}")
        self.assertEqual(quar_res["removed_units"], 38)
        med_after_quar = next(m for m in bridge.get_all_medicines() if m["id"] == med_id)
        self.assertEqual(med_after_quar["stock"], 0)
        self.assertEqual(med_after_quar["rack"], "QUARANTINE")

        # Cleanup temporary SKU
        self.assertTrue(bridge.delete_medicine(med_id)["success"])
        bridge.logout()

    def test_26_pharmacy_discount_governance(self):
        """Verify Admin-governed pharmacy discounts, RBAC responsibility rules, Schedule X block & Super Admin kill-switch."""
        from core.bridge import PharmacyBridge

        bridge = PharmacyBridge()
        ts = str(int(time.time()))[-6:]

        # 1. Seeded discounts visible on Cashier POS (active_only=True excludes paused ones)
        self.assertTrue(bridge.login("cashier", "cash123")["success"])
        all_disc = bridge.get_all_discounts(False)
        active_disc = bridge.get_all_discounts(True)
        self.assertGreaterEqual(len(all_disc), 3)
        self.assertTrue(any(d["discount_id"] == "DSC-2026-001" and d["approved_by"] for d in active_disc))
        self.assertFalse(any(d["discount_id"] == "DSC-2026-003" for d in active_disc))

        # 2. Cashier strictly blocked from deciding/modifying discounts
        denied_create = bridge.create_discount_campaign({
            "title": "Unauthorized Cashier Promo",
            "scope": "MEDICINE",
            "target_value": "MED-007",
            "discount_pct": 10.0,
        })
        self.assertFalse(denied_create["success"])
        self.assertIn("Access Denied", denied_create["error"])
        self.assertFalse(bridge.toggle_discount_campaign("DSC-2026-001", False)["success"])
        self.assertFalse(bridge.delete_discount_campaign("DSC-2026-001")["success"])
        bridge.logout()

        # 3. Pharmacist also blocked from deciding discount percentages
        self.assertTrue(bridge.login("pharmacist", "pharma123")["success"])
        self.assertFalse(bridge.create_discount_campaign({
            "title": "Pharmacist Override Test",
            "scope": "ALL",
            "discount_pct": 5.0,
        })["success"])
        bridge.logout()

        # 4. Store Admin can authorize, pause, activate & delete discounts + Schedule X blocked
        self.assertTrue(bridge.login("admin", "admin123")["success"])
        meds = bridge.get_all_medicines()
        sched_x_med = next((m for m in meds if "Schedule X" in str(m.get("schedule", ""))), None)
        if sched_x_med:
            x_block = bridge.create_discount_campaign({
                "title": "Illegal Narcotic Offer",
                "scope": "MEDICINE",
                "target_value": sched_x_med["id"],
                "discount_pct": 10.0,
            })
            self.assertFalse(x_block["success"])
            self.assertIn("Schedule X", x_block["error"])

        disc_id = f"DSC-TST-{ts}"
        created = bridge.create_discount_campaign({
            "discount_id": disc_id,
            "title": "Fever & Pain Relief Fest",
            "scope": "MEDICINE",
            "target_value": "MED-007",
            "discount_pct": 12.5,
            "reason": "Unit test Store Admin authorization",
            "is_active": True,
        })
        self.assertTrue(created["success"], f"Admin create discount failed: {created}")
        self.assertEqual(created["approver_role"], "Admin")
        self.assertTrue(any(d["discount_id"] == disc_id for d in bridge.get_all_discounts(True)))

        # Pause and verify removed from active POS feed
        self.assertTrue(bridge.toggle_discount_campaign(disc_id, False)["success"])
        self.assertFalse(any(d["discount_id"] == disc_id for d in bridge.get_all_discounts(True)))

        # Re-activate and then clean up
        self.assertTrue(bridge.toggle_discount_campaign(disc_id, True)["success"])
        self.assertTrue(any(d["discount_id"] == disc_id for d in bridge.get_all_discounts(True)))
        self.assertTrue(bridge.delete_discount_campaign(disc_id)["success"])
        bridge.logout()

        # 5. Super Admin global discount policy kill-switch
        self.assertTrue(bridge.login("superadmin", "super123")["success"])
        self.assertTrue(bridge.update_feature_flag("policy.allow_store_discounts", False)["success"])
        self.assertEqual(bridge.get_all_discounts(True), [])
        self.assertTrue(bridge.update_feature_flag("policy.allow_store_discounts", True)["success"])
        self.assertGreaterEqual(len(bridge.get_all_discounts(True)), 1)
        bridge.logout()

    def test_27_billing_draft_edit_cancel_controls(self):
        """Verify Cashier POS Cash/UPI/Card billing opens a draft preview with Edit and Cancel before Print or Done."""
        root_dir = os.path.dirname(os.path.dirname(__file__))
        for rel_path in ("ui/web/index.html", "ui/desktop/index.html", "website/index.html"):
            with open(os.path.join(root_dir, rel_path), "r", encoding="utf-8") as fh:
                content = fh.read()
            for marker in (
                "pendingDraftBill",
                "editPendingBill()",
                "cancelPendingBill()",
                "finalizePendingBill(true)",
                "finalizePendingBill(false)",
                "changePendingPaymentMethod(this.value)",
                "function editPendingBill()",
                "function cancelPendingBill()",
                "async function finalizePendingBill(",
                "function changePendingPaymentMethod(",
            ):
                self.assertIn(marker, content, f"Missing '{marker}' in {rel_path}")

    def test_28_super_admin_multi_pharmacy_saas(self):
        """Verify Super Admin can sell, license, maintain, suspend, and track MRR for multiple client pharmacies."""
        from core.bridge import PharmacyBridge

        bridge = PharmacyBridge()
        ts = str(int(time.time()))[-5:]

        # 1. Store Admin & Cashier are blocked from creating/modifying client tenants
        self.assertTrue(bridge.login("admin", "admin123")["success"])
        denied = bridge.create_tenant({
            "pharmacy_name": "Unauthorized Store",
            "owner_name": "Test Owner",
            "owner_phone": "9800001111",
            "city": "Pune",
            "drug_license": "MH-01-9999",
        })
        self.assertFalse(denied["success"])
        self.assertIn("Access Denied", denied["error"])
        self.assertFalse(bridge.set_tenant_status("PHM-002", "Suspended")["success"])
        bridge.logout()

        # 2. Super Admin logs in -> seeded portfolio + MRR available
        self.assertTrue(bridge.login("superadmin", "super123")["success"])
        tenants = bridge.get_all_tenants()
        self.assertGreaterEqual(len(tenants), 4)
        self.assertTrue(any(t["tenant_id"] == "PHM-001" for t in tenants))

        summary_before = bridge.get_saas_network_summary()
        self.assertGreaterEqual(summary_before["total_tenants"], 4)
        self.assertGreaterEqual(summary_before["monthly_recurring_revenue"], 14998.0)

        # 3. Cannot delete primary flagship PHM-001
        self.assertFalse(bridge.delete_tenant("PHM-001")["success"])

        # 4. Provision/Sell a new pharmacy license -> increases MRR & tenant count
        new_tid = f"PHM-TST-{ts}"
        created = bridge.create_tenant({
            "tenant_id": new_tid,
            "pharmacy_name": "Apollo Care Wellness Pune",
            "owner_name": "Dr. Neha Kulkarni",
            "owner_phone": "9820099887",
            "owner_email": "neha@apollowellness.in",
            "city": "Pune",
            "drug_license": "MH-PU1-2026-441",
            "plan": "Enterprise Chain",
            "monthly_fee": 9999.0,
            "status": "Active",
            "max_terminals": 10,
            "modules": ["admin", "pharmacist", "pos", "inventory", "delivery"],
        })
        self.assertTrue(created["success"], f"Tenant onboard failed: {created}")
        self.assertTrue(created["tenant"]["license_key"].startswith("TQM-"))

        summary_after = bridge.get_saas_network_summary()
        self.assertEqual(summary_after["total_tenants"], summary_before["total_tenants"] + 1)
        self.assertAlmostEqual(
            summary_after["monthly_recurring_revenue"],
            summary_before["monthly_recurring_revenue"] + 9999.0,
            places=2,
        )

        # 5. Maintain plan/modules & remotely suspend/reactivate
        upd = bridge.update_tenant(new_tid, {
            "plan": "Pro Clinical",
            "monthly_fee": 4999.0,
            "modules": ["admin", "pos", "inventory"],
            "support_notes": "Upgraded GST training",
        })
        self.assertTrue(upd["success"], f"Tenant update failed: {upd}")
        self.assertEqual(upd["tenant"]["plan"], "Pro Clinical")
        self.assertEqual(upd["tenant"]["modules"], ["admin", "pos", "inventory"])

        self.assertTrue(bridge.set_tenant_status(new_tid, "Suspended")["success"])
        suspended_summary = bridge.get_saas_network_summary()
        self.assertEqual(suspended_summary["suspended_count"], summary_before["suspended_count"] + 1)

        self.assertTrue(bridge.set_tenant_status(new_tid, "Active")["success"])
        self.assertTrue(bridge.delete_tenant(new_tid)["success"])
        bridge.logout()

    def test_29_mobile_web_optimization(self):
        """Verify mobile-first responsive layer (bottom-sheet modals, swipeable tabs, safe-area, no iOS zoom)."""
        root_dir = os.path.dirname(os.path.dirname(__file__))
        for rel_path in ("ui/web/index.html", "ui/desktop/index.html", "website/index.html"):
            with open(os.path.join(root_dir, rel_path), "r", encoding="utf-8") as fh:
                content = fh.read()
            for marker in (
                "viewport-fit=cover",
                "MOBILE WEB OPTIMIZATION",
                "modalSheetIn",
                "env(safe-area-inset-bottom)",
                "font-size: 16px !important",
                "@media (max-width: 380px)",
                "@media (hover: none) and (pointer: coarse)",
                "mobile-bottom-nav",
                "mobile-pos-cart-bar",
                "function updateMobileBottomNav(",
                "function scrollToMobilePosCart(",
                "grid-template-columns: 1fr 1fr",
                "#pos-catalog-body tr",
                ".tabs-container",
                "function scrollActiveTabIntoView(",
            ):
                self.assertIn(marker, content, f"Missing '{marker}' in {rel_path}")

    def test_30_admin_treasury_payroll_budget_and_upi_qr(self):
        """Verify Store Admin bank/UPI QR setup, restock allowance caps, payroll bonuses, P&L flow & sidebar UX."""
        root_dir = os.path.dirname(os.path.dirname(__file__))

        # 1. Frontend & JS backend markers: Store Admin sidebar redesign + dynamic exact-amount QR + Inventory banner
        with open(os.path.join(root_dir, "ui/web/index.html"), "r", encoding="utf-8") as fh:
            html = fh.read()
        admin_branch_start = html.index('} else if (role === "Admin" || role === "Store Admin") {')
        admin_branch_end = html.index('} else if (role === "Cashier") {', admin_branch_start)
        admin_sidebar_block = html[admin_branch_start:admin_branch_end]

        for removed in ("Supervisor Inspection", "Clinical Station", "Cashier POS", "Inventory Vault", "Delivery Fleet"):
            self.assertNotIn(removed, admin_sidebar_block)
        for sidebar_tab in (
            "switchAdminTab('overview')",
            "switchAdminTab('payroll')",
            "switchAdminTab('moneyflow')",
            "switchAdminTab('discounts')",
            "switchAdminTab('zreport')",
            "switchAdminTab('analytics')",
            "switchAdminTab('presence')",
            "switchAdminTab('audit')",
            "switchAdminTab('bank')",
            "switchAdminTab('budget')",
        ):
            self.assertIn(sidebar_tab, admin_sidebar_block)

        for marker in (
            "buildUpiQrSectionHtml",
            "upi://pay?",
            "qr-payment-card",
            "nav-badge-pill",
            "treasury-hero",
            '${isDraft ? `<div id="draft-upi-qr-box" class="no-print">',
            "#draft-upi-qr-box, .qr-payment-card, .no-print",
            "body.modal-open .app-body",
            "position: static !important",
            'document.body.classList.add("modal-open")',
        ):
            self.assertIn(marker, html)

        # 2. RBAC checks: Cashier must be denied Store Admin treasury mutations & payroll access
        from core.bridge import PharmacyBridge

        bridge = PharmacyBridge()
        res_cash = bridge.login("cashier", "cash123")
        self.assertTrue(res_cash["success"])
        self.assertFalse(bridge.update_bank_config({"bank_name": "Hack Bank", "upi_id": "x@upi", "account_number": "1234567890", "ifsc_code": "HDFC0000001"})["success"])
        self.assertFalse(bridge.update_restock_budget(50000, "set")["success"])
        self.assertFalse(bridge.update_staff_payroll("STF-03", {"base_salary": 99999})["success"])
        self.assertFalse(bridge.set_payroll_payment_status("STF-03", "Paid")["success"])
        self.assertIn("error", bridge.get_money_flow_analysis())
        # Cashier MUST still be able to read active store bank/UPI config to render exact-amount QR code
        cashier_bank = bridge.get_bank_config()
        self.assertTrue(bool(cashier_bank.get("upi_id")))
        bridge.logout()

        # 3. Store Admin configures Bank & UPI receiving details
        res_admin = bridge.login("admin", "admin123")
        self.assertTrue(res_admin["success"])
        saved_bank = bridge.update_bank_config({
            "account_holder": "Apex Central Pharmacy Pvt Ltd",
            "bank_name": "ICICI Bank",
            "account_number": "998877665544",
            "ifsc_code": "ICIC0001234",
            "upi_id": "apexpay@icici",
            "merchant_name": "Apex Pharmacy HQ",
            "qr_enabled": True,
        })
        self.assertTrue(saved_bank["success"])
        self.assertEqual(saved_bank["bank"]["upi_id"], "apexpay@icici")
        self.assertEqual(bridge.get_bank_config()["bank_name"], "ICICI Bank")

        # 4. Restock Allowance limits auto-reorder PO creation when remaining balance is insufficient
        try:
            cap_res = bridge.update_restock_budget(100.0, mode="set", note="Unit test tight cap")
            self.assertTrue(cap_res["success"])
            expected_cap_rem = round(max(0.0, 100.0 - float(cap_res["budget"]["spent_amount"])), 2)
            self.assertEqual(cap_res["budget"]["remaining_amount"], expected_cap_rem)
            po_blocked = bridge.generate_auto_reorder_po(threshold=5000)
            self.assertFalse(po_blocked["success"])
            self.assertIn("Restock Allowance", po_blocked.get("error", ""))
        finally:
            bridge.update_restock_budget(0.0, mode="reset_spent", note="Unit test reset spent")
            restore_res = bridge.update_restock_budget(150000.0, mode="set", note="Restore standard allowance")
        self.assertTrue(restore_res["success"])
        self.assertEqual(restore_res["budget"]["allocated_limit"], 150000.0)
        self.assertGreater(restore_res["budget"]["remaining_amount"], 100000.0)

        # 5. Employee Payroll: salary, extra bonus, joining date & Paid/Unpaid tracking
        payroll_rows = bridge.get_all_payroll()
        self.assertGreaterEqual(len(payroll_rows), 5)
        upd_pay = bridge.update_staff_payroll("STF-03", {
            "base_salary": 26500.0,
            "bonus_amount": 3500.0,
            "bonus_note": "Festival Peak Counter Bonus",
            "joining_date": "2023-06-15",
            "payment_mode": "UPI",
        })
        self.assertTrue(upd_pay["success"])
        self.assertEqual(upd_pay["payroll"]["total_payable"], 30000.0)
        self.assertEqual(upd_pay["payroll"]["joining_date"], "2023-06-15")

        paid_res = bridge.set_payroll_payment_status("STF-03", "Paid", "UPI")
        self.assertTrue(paid_res["success"])
        self.assertEqual(paid_res["payroll"]["payment_status"], "Paid")

        unpaid_res = bridge.set_payroll_payment_status("STF-03", "Unpaid")
        self.assertTrue(unpaid_res["success"])
        self.assertEqual(unpaid_res["payroll"]["payment_status"], "Unpaid")

        # 6. Money Flow & P&L Analysis
        flow = bridge.get_money_flow_analysis()
        for key in (
            "total_inflow",
            "cash_inflow",
            "upi_inflow",
            "card_inflow",
            "total_outflow",
            "net_cash_flow",
            "payroll_paid_outflow",
            "payroll_pending_liability",
            "restock_outflow",
            "ledger",
        ):
            self.assertIn(key, flow)
        self.assertIsInstance(flow["ledger"], list)
        bridge.logout()

    # --- 24. MARG ERP FEATURE PARITY: PROMISE ORDERS, EXPIRY RETURNS, GSTR-1, CONNECTED BANKING & WHATSAPP ---
    def test_31_marg_erp_feature_parity_and_upgrades(self):
        from core.bridge import PharmacyBridge

        bridge = PharmacyBridge()

        # 1. Cashier Promise Orders + Near-Expiry Supplier Return RBAC denial + GSTR-1 Export
        self.assertTrue(bridge.login("cashier", "cash123")["success"])
        prm_res = bridge.create_promise_order({
            "customer_name": "Rohan Kulkarni",
            "customer_phone": "9820112233",
            "medicine_name": "Telmisartan 40mg H Strip",
            "qty": 2,
            "expected_date": "2026-12-18",
            "notes": "Urgent repeat script",
        })
        self.assertTrue(prm_res["success"], f"Promise order failed: {prm_res}")
        pid = prm_res["promise"]["promise_id"]
        self.assertTrue(pid.startswith("PRM-"))
        self.assertTrue(any(p["promise_id"] == pid for p in bridge.get_all_promise_orders()))

        upd_arr = bridge.update_promise_order_status(pid, "Arrived", whatsapp_notified=True)
        self.assertTrue(upd_arr["success"])
        self.assertEqual(upd_arr["promise"]["status"], "Arrived")
        self.assertEqual(int(upd_arr["promise"]["whatsapp_notified"]), 1)

        upd_ful = bridge.update_promise_order_status(pid, "Fulfilled")
        self.assertTrue(upd_ful["success"])
        self.assertEqual(upd_ful["promise"]["status"], "Fulfilled")

        # Cashier denied supplier expiry return & connected banking reconciliation
        meds = bridge.get_all_medicines()
        target_med = next((m for m in meds if int(m.get("stock") or 0) >= 5), meds[0])
        self.assertFalse(bridge.create_supplier_expiry_return(target_med["id"], 1)["success"])
        self.assertIn("error", bridge.get_bank_reconciliation())

        # GSTN GSTR-1 export allowed for Cashier / Admin
        gstr1 = bridge.export_gstr1_report()
        self.assertTrue(gstr1["success"])
        for gkey in ("gstin", "return_period", "total_invoices", "taxable_value", "cgst_total", "sgst_total", "gross_total", "rows"):
            self.assertIn(gkey, gstr1)
        self.assertIsInstance(gstr1["rows"], list)
        bridge.logout()

        # 2. Inventory Manager Near-Expiry Supplier Return & Stock Deduction (restored afterwards)
        self.assertTrue(bridge.login("inventory", "inv123")["success"])
        orig_stock = int(target_med["stock"])
        ret_res = bridge.create_supplier_expiry_return(target_med["id"], 2, "Near-Expiry Marg ERP Shelf Return")
        self.assertTrue(ret_res["success"], f"Supplier return failed: {ret_res}")
        self.assertEqual(ret_res["supplier_return"]["remaining_stock"], orig_stock - 2)
        self.assertGreater(ret_res["supplier_return"]["credit_value"], 0)
        self.assertTrue(any(r["return_id"] == ret_res["supplier_return"]["return_id"] for r in bridge.get_supplier_returns()))
        # Restore medicine stock so catalog quantities remain clean
        self.assertTrue(bridge.update_medicine_stock(target_med["id"], 2)["success"])
        bridge.logout()

        # 3. Store Admin Connected Banking Auto-Reconciliation
        self.assertTrue(bridge.login("admin", "admin123")["success"])
        recon_before = bridge.get_bank_reconciliation()
        self.assertIn("entries", recon_before)
        self.assertGreater(len(recon_before["entries"]), 0)
        target_ref = next((e["ref_id"] for e in recon_before["entries"] if not e["reconciled"]), recon_before["entries"][0]["ref_id"])
        rec_res = bridge.reconcile_bank_entry(target_ref)
        self.assertTrue(rec_res["success"])
        self.assertTrue(rec_res["entry"]["reconciled"])
        recon_after = bridge.get_bank_reconciliation()
        matched_entry = next((e for e in recon_after["entries"] if e["ref_id"] == target_ref), None)
        self.assertIsNotNone(matched_entry)
        self.assertTrue(matched_entry["reconciled"])
        bridge.logout()

        # 4. Pharmacist WhatsApp Chronic Refill Reminder
        self.assertTrue(bridge.login("pharmacist", "pharma123")["success"])
        refills = bridge.get_refill_schedules()
        self.assertGreater(len(refills), 0)
        rem_res = bridge.send_whatsapp_refill_reminder(refills[0]["id"])
        self.assertTrue(rem_res["success"])
        self.assertEqual(rem_res["refill"]["status"], "Reminded via WhatsApp")
        bridge.logout()

        # 5. Frontend UI markers across Desktop, Web, and Website HTML
        root_dir = os.path.dirname(os.path.dirname(__file__))
        with open(os.path.join(root_dir, "ui", "web", "index.html"), "r", encoding="utf-8") as hf:
            html = hf.read()
        for marker in (
            "openQuickBarcodeFreeModal",
            "openPromiseOrderModal",
            "shareInvoiceOnWhatsApp",
            "openSupplierExpiryReturnModal",
            "reconcileBankEntryUI",
            "exportGstr1File",
        ):
            self.assertIn(marker, html, f"Missing Marg ERP UI hook {marker} in index.html")

    # --- 25. DEDICATED RETURN MEDICINE HUB, PARTIAL QUANTITY RESTOCK & OVER-REFUND GUARD ---
    def test_32_return_medicine_partial_qty_and_hub_ui(self):
        from core.bridge import PharmacyBridge

        bridge = PharmacyBridge()
        ts = int(time.time() * 1000) % 1000000
        self.assertTrue(bridge.login("cashier", "cash123")["success"])

        med_id = f"MED-RET32-{ts}"
        self.assertTrue(bridge.add_medicine({
            "id": med_id,
            "name": "Partial Return Test Tablet",
            "batch": "PRT-32",
            "expiry": "2029-12-31",
            "stock": 20,
            "mrp": 50.0,
            "cost_price": 32.0,
        })["success"])

        # 1. Bill 5 units at Rs 50 each (total Rs 250)
        inv_id = f"INV-RET32-{ts}"
        inv_res = bridge.create_invoice({
            "invoice_id": inv_id,
            "patient_name": "Sunita Joshi",
            "patient_phone": "9819001122",
            "cashier_name": "Amit Deshmukh",
            "payment_method": "Cash",
            "subtotal": 223.21,
            "gst_amount": 26.79,
            "total_amount": 250.0,
            "items": [{
                "med_id": med_id,
                "name": "Partial Return Test Tablet",
                "batch": "PRT-32",
                "qty": 5,
                "rate": 50.0,
                "amount": 250.0,
            }],
        })
        self.assertTrue(inv_res["success"], f"Invoice failed: {inv_res}")
        med_after_sale = next(m for m in bridge.get_all_medicines() if m["id"] == med_id)
        self.assertEqual(int(med_after_sale["stock"]), 15)

        # 2. Partial return of 2 sealed units (restocked=True -> stock goes 15 -> 17)
        ret1 = bridge.create_sales_return({
            "invoice_id": inv_id,
            "patient_name": "Sunita Joshi",
            "reason": "Excess quantity / Patient recovered",
            "refund_method": "Cash Refund",
            "refund_amount": 100.0,
            "restocked": True,
            "items": [{
                "med_id": med_id,
                "name": "Partial Return Test Tablet",
                "qty": 2,
                "rate": 50.0,
                "amount": 100.0,
            }],
        })
        self.assertTrue(ret1["success"], f"Partial restocked return failed: {ret1}")
        med_after_r1 = next(m for m in bridge.get_all_medicines() if m["id"] == med_id)
        self.assertEqual(int(med_after_r1["stock"]), 17)

        # 3. Second partial return of 1 damaged/opened unit (restocked=False -> stock stays 17)
        ret2 = bridge.create_sales_return({
            "invoice_id": inv_id,
            "patient_name": "Sunita Joshi",
            "reason": "Damaged / Crushed strip",
            "refund_method": "Store Credit Note",
            "refund_amount": 50.0,
            "restocked": False,
            "items": [{
                "med_id": med_id,
                "name": "Partial Return Test Tablet",
                "qty": 1,
                "rate": 50.0,
                "amount": 50.0,
            }],
        })
        self.assertTrue(ret2["success"], f"Non-restocked return failed: {ret2}")
        med_after_r2 = next(m for m in bridge.get_all_medicines() if m["id"] == med_id)
        self.assertEqual(int(med_after_r2["stock"]), 17)

        # 4. Over-refund beyond remaining balance (250 - 150 = 100) must be blocked
        ret_over = bridge.create_sales_return({
            "invoice_id": inv_id,
            "patient_name": "Sunita Joshi",
            "reason": "Duplicate refund attempt",
            "refund_method": "Cash Refund",
            "refund_amount": 120.0,
            "restocked": False,
            "items": [{
                "med_id": med_id,
                "name": "Partial Return Test Tablet",
                "qty": 2,
                "rate": 60.0,
                "amount": 120.0,
            }],
        })
        self.assertFalse(ret_over["success"])
        bridge.logout()

        # 5. Verify Return Medicine Hub UI hooks across index.html
        root_dir = os.path.dirname(os.path.dirname(__file__))
        with open(os.path.join(root_dir, "ui", "web", "index.html"), "r", encoding="utf-8") as hf:
            html = hf.read()
        for tok in (
            "openReturnMedicineHub",
            "filterReturnMedicineInvoices",
            "applyReturnReasonPreset",
            "shareCreditNoteOnWhatsApp",
            "ret-item-qty",
        ):
            self.assertIn(tok, html, f"Missing Return Medicine UI hook {tok} in index.html")

    # --- 26. REMAINING MARG ERP FEATURES: SUBSTITUTES, CSV IMPORT, FSN, SCHEDULE H1 & GST AUDIT ---
    def test_33_remaining_marg_erp_features(self):
        from core.bridge import PharmacyBridge

        bridge = PharmacyBridge()
        ts = int(time.time() * 1000) % 1000000

        # 1. Salt / Generic Substitute Finder (Cashier)
        self.assertTrue(bridge.login("cashier", "cash123")["success"])
        s1_id = f"MED-SUBA-{ts}"
        s2_id = f"MED-SUBB-{ts}"
        self.assertTrue(bridge.add_medicine({
            "id": s1_id,
            "name": "BrandCostly PainTab",
            "generic": "Paracetamol 650mg",
            "category": "Analgesic",
            "schedule": "OTC",
            "batch": "SA-01",
            "expiry": "2029-12-31",
            "stock": 25,
            "mrp": 40.0,
            "cost_price": 24.0,
        })["success"])
        self.assertTrue(bridge.add_medicine({
            "id": s2_id,
            "name": "GenSave PainTab",
            "generic": "Paracetamol 650mg",
            "category": "Analgesic",
            "schedule": "OTC",
            "batch": "SB-01",
            "expiry": "2029-12-31",
            "stock": 40,
            "mrp": 25.0,
            "cost_price": 15.0,
        })["success"])

        sub_res = bridge.find_medicine_substitutes(s1_id)
        self.assertIsNotNone(sub_res.get("target"))
        alt = next((x for x in sub_res["substitutes"] if x["id"] == s2_id), None)
        self.assertIsNotNone(alt, "Substitute matching same generic salt must be returned")
        self.assertEqual(alt["match_type"], "Exact Salt Match")
        self.assertEqual(alt["savings_per_unit"], 15.0)

        # Cashier denied supplier CSV purchase import
        csv_deny = bridge.import_supplier_purchase_csv([
            {"name": "CashierDeniedMed", "batch": "B1", "expiry": "2029-12-31", "qty": 10, "mrp": 50.0}
        ])
        self.assertFalse(csv_deny["success"])
        bridge.logout()

        # 2. Inventory Manager Supplier CSV Purchase Import (with 180-day gate)
        self.assertTrue(bridge.login("inventory", "inv123")["success"])
        valid_exp = "2029-10-15"
        short_exp = "2027-01-10"
        imp_res = bridge.import_supplier_purchase_csv([
            {
                "name": f"CSV Imported Atorva {ts}",
                "generic": "Atorvastatin 10mg",
                "category": "Cardiac Care",
                "schedule": "Schedule H1",
                "batch": f"CSV-{ts}",
                "expiry": valid_exp,
                "qty": 30,
                "cost_price": 45.0,
                "mrp": 75.0,
                "rack": "R-04",
            },
            {
                "name": f"CSV Rejected ShortExp {ts}",
                "generic": "Paracetamol",
                "batch": "SHORT-1",
                "expiry": short_exp,
                "qty": 15,
                "mrp": 20.0,
            },
        ], supplier_name="MedLife Pharma Distributors")
        self.assertTrue(imp_res["success"], f"CSV import failed: {imp_res}")
        self.assertEqual(imp_res["imported_count"], 1)
        self.assertEqual(imp_res["skipped_count"], 1)

        # 3. FSN (Fast / Slow / Non-Moving) Stock Analysis
        fsn = bridge.get_fsn_stock_analysis()
        for k in ("fast_count", "slow_count", "non_moving_count", "dead_stock_value", "items"):
            self.assertIn(k, fsn)
        self.assertGreater(len(fsn["items"]), 0)
        bridge.logout()

        # 4. Bill a Schedule H1 medicine & verify Schedule H1 Register + Internal GST Audit
        self.assertTrue(bridge.login("admin", "admin123")["success"])
        h1_med = next((m for m in bridge.get_all_medicines() if f"CSV Imported Atorva {ts}" in m["name"]), None)
        self.assertIsNotNone(h1_med)
        inv_res = bridge.create_invoice({
            "invoice_id": f"INV-H1-{ts}",
            "patient_name": "Meera Kulkarni",
            "patient_phone": "9820998877",
            "cashier_name": "Dr. Rajesh Kulkarni",
            "payment_method": "Cash",
            "subtotal": 133.93,
            "gst_amount": 16.07,
            "total_amount": 150.0,
            "items": [{
                "med_id": h1_med["id"],
                "name": h1_med["name"],
                "schedule": "Schedule H1",
                "batch": h1_med["batch"],
                "qty": 2,
                "rate": 75.0,
                "amount": 150.0,
            }],
        })
        self.assertTrue(inv_res["success"])

        h1_reg = bridge.get_schedule_h1_register()
        self.assertGreaterEqual(h1_reg["total_entries"], 1)
        self.assertTrue(any(e["invoice_id"] == f"INV-H1-{ts}" for e in h1_reg["entries"]))

        gst_audit = bridge.run_internal_gst_audit()
        self.assertTrue(gst_audit["success"])
        for gk in ("total_invoices_checked", "passed_count", "warning_count", "error_count", "filing_ready", "readiness_score_pct", "findings"):
            self.assertIn(gk, gst_audit)
        bridge.logout()

        # 5. Frontend UI markers in index.html
        root_dir = os.path.dirname(os.path.dirname(__file__))
        with open(os.path.join(root_dir, "ui", "web", "index.html"), "r", encoding="utf-8") as hf:
            html = hf.read()
        for tok in (
            "openSubstituteFinderModal",
            "openPurchaseCsvImportModal",
            "exportScheduleH1Csv",
            "runInternalGstAuditModal",
            "switchInventoryTab('fsn')",
        ):
            self.assertIn(tok, html, f"Missing remaining Marg UI hook {tok} in index.html")

    # --- 27. EXPIRED MEDICINE RETURNABILITY TRACKING, POLICY TOGGLE & BULK SUPPLIER RETURN ---
    def test_34_expired_returnable_policy_and_bulk_return(self):
        from core.bridge import PharmacyBridge

        bridge = PharmacyBridge()
        ts = int(time.time() * 1000) % 1000000

        # 1. Verify seeded returnable & non-returnable expired batches exist
        all_meds = bridge.get_all_medicines()
        ret_demo = next((m for m in all_meds if m["id"] == "MED-EXP-RET-01"), None)
        nret_demo = next((m for m in all_meds if m["id"] == "MED-EXP-NRET-01"), None)
        self.assertIsNotNone(ret_demo, "Seeded expired returnable batch MED-EXP-RET-01 must exist")
        self.assertIsNotNone(nret_demo, "Seeded expired non-returnable batch MED-EXP-NRET-01 must exist")
        self.assertTrue(bool(ret_demo["returnable_on_expiry"]))
        self.assertFalse(bool(nret_demo["returnable_on_expiry"]))

        # 2. Cashier is denied returnability policy toggle & bulk return (RBAC)
        self.assertTrue(bridge.login("cashier", "cash123")["success"])
        self.assertFalse(bridge.set_medicine_returnable("MED-EXP-NRET-01", True, "Unauthorized")["success"])
        self.assertFalse(bridge.bulk_return_expired_returnable()["success"])
        bridge.logout()

        # 3. Inventory Manager tests Non-Returnable Poka-Yoke block, Bulk Return & Policy Toggle
        self.assertTrue(bridge.login("inventory", "inv123")["success"])

        # Returning Non-Returnable batch (MED-EXP-NRET-01) must be blocked
        blk = bridge.create_supplier_expiry_return("MED-EXP-NRET-01", 2, "Attempted return")
        self.assertFalse(blk["success"])
        self.assertIn("Non-Returnable", blk.get("error", ""))

        # Record initial stock of returnable & non-returnable expired batches
        orig_ret_stk = int(ret_demo["stock"])
        orig_nret_stk = int(nret_demo["stock"])
        self.assertGreater(orig_ret_stk, 0)

        # Bulk return returns all expired returnable batches (including MED-EXP-RET-01) and leaves MED-EXP-NRET-01 untouched
        bulk_res = bridge.bulk_return_expired_returnable("Test Bulk Expired Credit Note")
        self.assertTrue(bulk_res["success"], f"Bulk return failed: {bulk_res}")
        self.assertGreaterEqual(bulk_res["returned_batches"], 1)
        self.assertGreater(bulk_res["total_credit_value"], 0)
        meds_after_bulk = bridge.get_all_medicines()
        self.assertEqual(int(next(m for m in meds_after_bulk if m["id"] == "MED-EXP-RET-01")["stock"]), 0)
        self.assertEqual(int(next(m for m in meds_after_bulk if m["id"] == "MED-EXP-NRET-01")["stock"]), orig_nret_stk)

        # Toggle MED-EXP-NRET-01 to Returnable (vendor exception), return 2 units, then restore seeded state cleanly
        tog = bridge.set_medicine_returnable("MED-EXP-NRET-01", True, "Supplier Approved Exception")
        self.assertTrue(tog["success"])
        self.assertTrue(tog["medicine"]["returnable_on_expiry"])
        ok_ret = bridge.create_supplier_expiry_return("MED-EXP-NRET-01", 2, "Approved Exception Return")
        self.assertTrue(ok_ret["success"])
        self.assertEqual(ok_ret["supplier_return"]["remaining_stock"], orig_nret_stk - 2)

        # Restore seeded demo batches so repeat test runs stay idempotent
        self.assertTrue(bridge.update_medicine_stock("MED-EXP-RET-01", orig_ret_stk)["success"])
        self.assertTrue(bridge.update_medicine_stock("MED-EXP-NRET-01", 2)["success"])
        self.assertTrue(bridge.set_medicine_returnable("MED-EXP-NRET-01", False, "Non-Returnable (Cold-Chain / Opened Vial Policy)")["success"])
        bridge.logout()

        # 4. Frontend UI markers in index.html
        root_dir = os.path.dirname(os.path.dirname(__file__))
        with open(os.path.join(root_dir, "ui", "web", "index.html"), "r", encoding="utf-8") as hf:
            html = hf.read()
        for tok in (
            "setExpiryReturnFilter",
            "bulkReturnExpiredReturnableUI",
            "quickReturnFullBatch",
            "openToggleReturnableModal",
            "exportExpiryReturnabilityCsv",
        ):
            self.assertIn(tok, html, f"Missing Returnability UI hook {tok} in index.html")


if __name__ == "__main__":
    unittest.main()




