"""
TQM Pharm Enterprise — Native Desktop RPC Bridge.
Exposes secure, thread-safe Python methods directly to the Edge Chromium WebView2 frontend.
Allows instantaneous, zero-latency desktop interaction without HTTP overhead.
"""

import os
import json
from datetime import datetime
from typing import Dict, Any, List, Optional

from core.db import (
    init_db,
    authenticate_user, get_all_staff, create_staff_user, update_staff_user, delete_staff_user,
    get_all_medicines, add_medicine, update_medicine_stock, delete_medicine,
    get_all_prescriptions, add_prescription, update_prescription_status,
    create_invoice, get_all_invoices,
    get_all_deliveries, create_delivery_order, update_delivery_status,
    get_all_patients, add_patient, get_patient_by_phone, update_patient_loyalty,
    get_narcotic_records, add_narcotic_record,
    get_all_suppliers, add_supplier, get_all_purchase_orders, add_purchase_order, update_purchase_order_status,
    record_goods_receipt, get_supplier_consignment_ledger, get_supplier_consignment_summary,
    settle_supplier_payment, get_supplier_payouts,
    get_temperature_logs, add_temperature_log,
    get_refill_schedules, update_refill_status,
    get_dashboard_analytics, get_active_sessions, update_session_heartbeat,
    get_daily_z_report_data, save_closed_z_report, get_all_z_reports,
    get_all_system_features, get_feature_flag, update_feature_flag, update_bulk_features, get_system_overview_stats,
    get_adr_reports, add_adr_report, update_adr_status,
    get_clinical_interventions, add_clinical_intervention,
    create_sales_return, get_all_sales_returns,
    get_top_selling_medicines, get_notification_alerts,
    generate_auto_reorder_po, quarantine_expired_batch,
    get_all_discounts, create_discount_campaign,
    toggle_discount_campaign, delete_discount_campaign,
    get_all_tenants, get_saas_network_summary, create_tenant,
    update_tenant, set_tenant_status, delete_tenant,
    get_bank_config, update_bank_config,
    get_restock_budget, update_restock_budget,
    get_all_payroll, update_staff_payroll, set_payroll_payment_status,
    get_money_flow_analysis,
    get_all_promise_orders, create_promise_order, update_promise_order_status,
    get_supplier_returns, create_supplier_expiry_return,
    export_gstr1_report, get_bank_reconciliation, reconcile_bank_entry,
    send_whatsapp_refill_reminder,
    find_medicine_substitutes, import_supplier_purchase_csv,
    get_fsn_stock_analysis, get_schedule_h1_register, run_internal_gst_audit,
    set_medicine_returnable, bulk_return_expired_returnable,
)
from config.settings import get_settings, save_settings, save_settings_validated, reset_to_defaults
from core.validators import (
    validate_login_input,
    validate_identifier,
    validate_stock_delta,
    validate_patient_data,
    validate_narcotic_data,
    validate_purchase_order_data,
    validate_temperature_reading,
    validate_pharmacist_rx_data,
    parse_bounded_int,
)
from core.logger import (
    log_activity, get_activity_logs,
    export_activity_logs_to_csv, backup_sqlite_database
)
from core.api_client import AppConnector

class PharmacyBridge:
    """
    Python RPC Bridge registered with pywebview.
    Methods on this class can be called directly in JavaScript via:
        const res = await window.pywebview.api.<method_name>(...args);
    """
    def __init__(self, window=None):
        self._window = window
        self._current_user = None
        self._connector = None

    def set_window(self, window):
        self._window = window

    # --- 1. AUTHENTICATION & SESSION MANAGEMENT ---

    def login(self, username: str, password: str) -> Dict[str, Any]:
        """Authenticate user against database credentials."""
        ok, clean, err = validate_login_input(username, password)
        if not ok:
            return {"success": False, "error": err}
        user = authenticate_user(clean["username"], clean["password"])
        if user:
            self._current_user = user
            if self._connector:
                self._connector.stop()
            self._connector = AppConnector(
                user_id=user["id"],
                user_name=user["name"],
                role=user["role"],
                app_name=f"{user['role']} Workstation"
            )
            self._connector.start()
            
            log_activity(
                action="User Login",
                details=f"{user['name']} signed in to {user['role']} session.",
                user_name=user["name"],
                role=user["role"],
                level="INFO"
            )
            return {"success": True, "user": user}
        return {"success": False, "error": "Invalid username or password. Please verify credentials."}

    def logout(self) -> Dict[str, Any]:
        """Sign out current user and terminate presence heartbeat."""
        if self._current_user:
            user_name = self._current_user.get("name", "User")
            role = self._current_user.get("role", "Staff")
            log_activity(
                action="User Sign Out",
                details=f"{user_name} signed out cleanly.",
                user_name=user_name,
                role=role,
                level="INFO"
            )
        if self._connector:
            self._connector.stop()
            self._connector = None
        self._current_user = None
        return {"success": True}

    def get_current_user(self) -> Optional[Dict[str, Any]]:
        """Return currently signed in staff profile."""
        return self._current_user

    def switch_role(self, role_name: str) -> Dict[str, Any]:
        """Switch active role persona for supervisor inspection (Restricted to Store Admin)."""
        if not self._current_user:
            return {"success": False, "error": "Authentication required. Please sign in to a workstation first."}

        # Regulatory & Security Compliance: In production, non-admin staff cannot switch identity without logging out
        if self._current_user.get("role") not in ("Admin", "Super Admin"):
            log_activity(
                action="Unauthorized Role Switch Attempt",
                details=f"{self._current_user.get('name')} ({self._current_user.get('role')}) attempted to switch to {role_name}.",
                user_name=self._current_user.get("name", "Unknown"),
                role=self._current_user.get("role", "Staff"),
                level="WARN"
            )
            return {
                "success": False,
                "error": f"Access Denied: Station identity is locked to {self._current_user.get('name')} ({self._current_user.get('role')}). Please Lock / Sign Out to log in as another user."
            }

        role_map = {
            "Admin": ("Admin", "Dr. Rajesh Kulkarni", "STF-01"),
            "Store Admin": ("Admin", "Dr. Rajesh Kulkarni", "STF-01"),
            "Pharmacist": ("Pharmacist", "Pooja Sharma, R.Ph", "STF-02"),
            "Cashier": ("Cashier", "Amit Deshmukh", "STF-03"),
            "Inventory Manager": ("Inventory Manager", "Vikram Rathore", "STF-04"),
            "Delivery Agent": ("Delivery Agent", "Ramesh Kumar", "STF-05"),
        }
        target = role_map.get(role_name)
        if target:
            self._current_user["role"] = target[0]
            self._current_user["name"] = target[1]
            self._current_user["id"] = target[2]

            if self._connector:
                self._connector.role = target[0]
                self._connector.user_name = target[1]
                self._connector.user_id = target[2]
                self._connector.update_action(f"Supervisor inspected {target[0]}")

            log_activity(
                action="Supervisor View Switched",
                details=f"Admin switched workstation view to {target[0]} for supervisor inspection.",
                user_name=target[1],
                role=target[0],
                level="INFO"
            )
            return {"success": True, "user": self._current_user}
        return {"success": False, "error": f"Unknown role persona: {role_name}"}

    def get_active_sessions(self) -> List[Dict[str, Any]]:
        """Fetch all active online terminal presence heartbeats."""
        return get_active_sessions()

    # --- 2. MEDICINES & INVENTORY ---

    def get_all_medicines(self) -> List[Dict[str, Any]]:
        """Retrieve complete pharmacy inventory catalog."""
        return get_all_medicines()

    def add_medicine(self, med_data: Dict[str, Any]) -> Dict[str, Any]:
        """Insert new medicine SKU into catalog."""
        success, err = add_medicine(med_data)
        if success:
            log_activity(
                action="Medicine Added",
                details=f"Added {med_data.get('name')} (Batch: {med_data.get('batch')}, Stock: {med_data.get('stock')})",
                user_name=self._current_user.get("name", "Staff") if self._current_user else "Staff",
                role=self._current_user.get("role", "Inventory") if self._current_user else "Inventory",
                level="INFO"
            )
            return {"success": True}
        return {"success": False, "error": err}

    def update_medicine_stock(self, med_id: str, delta: int) -> Dict[str, Any]:
        """Adjust medicine stock level by delta."""
        ok, clean, err = validate_stock_delta(med_id, delta)
        if not ok:
            return {"success": False, "error": err}
        med = next((m for m in get_all_medicines() if m["id"] == clean["med_id"]), None)
        if not med:
            return {"success": False, "error": f"Medicine '{clean['med_id']}' not found."}
        if med["stock"] + clean["delta"] < 0:
            return {"success": False, "error": f"Insufficient stock for {med['name']} (Available: {med['stock']})."}

        success = update_medicine_stock(clean["med_id"], clean["delta"])
        if success:
            log_activity(
                action="Stock Adjusted",
                details=f"Adjusted medicine {clean['med_id']} by {clean['delta']:+d} units.",
                user_name=self._current_user.get("name", "Staff") if self._current_user else "Staff",
                role=self._current_user.get("role", "Inventory") if self._current_user else "Inventory",
                level="INFO"
            )
            return {"success": True}
        return {"success": False, "error": "Failed to adjust stock."}

    def delete_medicine(self, med_id: str) -> Dict[str, Any]:
        """Remove medicine item from inventory (Inventory Manager, Pharmacist, or Admin Only)."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Super Admin", "Inventory Manager", "Pharmacist"):
            return {"success": False, "error": "Access Denied: Only Inventory Managers, Clinical Pharmacists, and Administrators can delete items from catalog."}
        success = delete_medicine(med_id)
        if success:
            log_activity(
                action="Medicine Deleted",
                details=f"Removed medicine ID {med_id} from catalog.",
                user_name=self._current_user.get("name", "Staff") if self._current_user else "Staff",
                role=self._current_user.get("role", "Inventory") if self._current_user else "Inventory",
                level="WARN"
            )
            return {"success": True}
        return {"success": False, "error": "Failed to delete medicine."}

    # --- 3. PRESCRIPTIONS & CLINICAL CDSS ---

    def get_all_prescriptions(self) -> List[Dict[str, Any]]:
        """Retrieve all prescriptions in clinical queue."""
        return get_all_prescriptions()

    def add_prescription(self, rx_data: Dict[str, Any]) -> Dict[str, Any]:
        """Register a new digital prescription."""
        success, err = add_prescription(rx_data)
        if success:
            log_activity(
                action="Prescription Created",
                details=f"New prescription {rx_data.get('rx_id')} for {rx_data.get('patient_name')}.",
                user_name=self._current_user.get("name", "Staff") if self._current_user else "Staff",
                role=self._current_user.get("role", "Clinical") if self._current_user else "Clinical",
                level="INFO"
            )
            return {"success": True}
        return {"success": False, "error": err}

    def update_prescription_status(self, rx_id: str, status: str, verified_by: Optional[str] = None) -> Dict[str, Any]:
        """Update e-Prescription status (e.g. Verified & Approved, Dispensed)."""
        v_by = verified_by or (self._current_user.get("name") if self._current_user else "Pharmacist")
        success = update_prescription_status(rx_id, status, v_by)
        if success:
            log_activity(
                action="Prescription Status Updated",
                details=f"{rx_id} transitioned to '{status}' by {v_by}.",
                user_name=v_by,
                role="Pharmacist",
                level="INFO"
            )
            return {"success": True}
        return {"success": False, "error": "Failed to update prescription status."}

    def get_all_patients(self) -> List[Dict[str, Any]]:
        """Retrieve patient EHR directory."""
        return get_all_patients()

    def add_patient(self, p_data: Dict[str, Any]) -> Dict[str, Any]:
        """Add new patient profile with allergies & conditions."""
        ok, clean, err = validate_patient_data(p_data)
        if not ok:
            return {"success": False, "error": err}
        success = add_patient(clean)
        if success:
            log_activity(
                action="Patient Registered",
                details=f"Added patient {clean['name']} (Phone: {clean['phone']}).",
                user_name=self._current_user.get("name", "Staff") if self._current_user else "Staff",
                role="Clinical",
                level="INFO"
            )
            return {"success": True}
        return {"success": False, "error": "Failed to register patient."}

    def get_patient_by_phone(self, phone: str) -> Optional[Dict[str, Any]]:
        """Lookup patient profile by phone number for quick POS counter fill."""
        return get_patient_by_phone(phone)

    def get_narcotic_records(self) -> List[Dict[str, Any]]:
        """Retrieve Schedule X NDPS controlled drug register."""
        return get_narcotic_records()

    def add_narcotic_record(self, rec_data: Dict[str, Any]) -> Dict[str, Any]:
        """Record Schedule X double sign-off into official register (Pharmacist or Admin Only)."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Super Admin", "Pharmacist"):
            return {"success": False, "error": "Access Denied: Schedule X NDPS dispensation requires a Registered Pharmacist."}
        req_reg = get_feature_flag("policy.narcotic_doctor_reg", True)
        ok, clean, err = validate_narcotic_data(rec_data, require_doctor_reg=req_reg)
        if not ok:
            return {"success": False, "error": err}
        success = add_narcotic_record(clean)
        if success:
            log_activity(
                action="Narcotic Dispensed (Schedule X)",
                details=f"Dispensed {clean['medicine_name']} (Qty: {clean['quantity']}) for {clean['patient_name']} by {clean['pharmacist_name']}.",
                user_name=clean["pharmacist_name"],
                role="Pharmacist",
                level="CRITICAL"
            )
            return {"success": True}
        return {"success": False, "error": "Failed to record narcotic entry."}

    # --- 4. POS BILLING & INVOICING ---

    def create_invoice(self, invoice_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate final sales invoice, handle loyalty redemption, and decrement stock."""
        redeemed = 0
        patient_for_redeem = None
        if isinstance(invoice_data, dict) and invoice_data.get("loyalty_points_redeemed"):
            ok_r, redeemed, err_r = parse_bounded_int(invoice_data.get("loyalty_points_redeemed"), "Loyalty points redeemed", 0, 1_000_000)
            if not ok_r:
                return {"success": False, "error": err_r}
            if redeemed > 0:
                raw_phone = invoice_data.get("patient_phone")
                if not raw_phone or not str(raw_phone).strip():
                    return {"success": False, "error": "Patient mobile number is required to redeem loyalty points."}
                patient_for_redeem = get_patient_by_phone(str(raw_phone))
                if not patient_for_redeem:
                    return {"success": False, "error": "Registered patient profile not found for loyalty redemption."}
                avail_pts = int(patient_for_redeem.get("loyalty_points") or 0)
                if redeemed > avail_pts:
                    return {"success": False, "error": f"Insufficient loyalty points (Available: {avail_pts}, Requested: {redeemed})."}

        success, err = create_invoice(invoice_data)
        if success:
            if redeemed > 0 and patient_for_redeem:
                update_patient_loyalty(patient_for_redeem["id"], -redeemed)

            # Award loyalty points if enabled
            cfg = get_settings()
            if cfg.receipt.enable_loyalty_points and invoice_data.get("patient_phone"):
                pts = int((float(invoice_data.get("total_amount", 0.0) or 0.0) / 100.0) * cfg.receipt.loyalty_rate)
                if pts > 0:
                    patient = get_patient_by_phone(str(invoice_data.get("patient_phone")))
                    if patient:
                        update_patient_loyalty(patient["id"], pts)

            log_activity(
                action="Invoice Generated",
                details=f"Bill {invoice_data.get('invoice_id')} (₹ {float(invoice_data.get('total_amount') or 0.0):.2f}, Method: {invoice_data.get('payment_method')}) by {invoice_data.get('cashier_name')}.",
                user_name=invoice_data.get("cashier_name", "Cashier"),
                role="Cashier",
                level="INFO"
            )
            return {"success": True}
        return {"success": False, "error": err}

    def get_all_invoices(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Retrieve recent sales invoices history."""
        return get_all_invoices(limit)

    # --- 5. DELIVERIES & FLEET ---

    def get_all_deliveries(self) -> List[Dict[str, Any]]:
        """Retrieve active delivery dispatch orders."""
        return get_all_deliveries()

    def create_delivery_order(self, deliv_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create new delivery fulfillment task."""
        success, err = create_delivery_order(deliv_data)
        if success:
            log_activity(
                action="Delivery Created",
                details=f"Order {deliv_data.get('order_id')} for {deliv_data.get('patient_name')} (Agent: {deliv_data.get('agent_name')}).",
                user_name=self._current_user.get("name", "Staff") if self._current_user else "Staff",
                role="Delivery",
                level="INFO"
            )
            return {"success": True}
        return {"success": False, "error": err}

    def update_delivery_status(self, order_id: str, status: str) -> Dict[str, Any]:
        """Update delivery order lifecycle status."""
        success = update_delivery_status(order_id, status)
        if success:
            log_activity(
                action="Delivery Status Updated",
                details=f"Order {order_id} marked as '{status}'.",
                user_name=self._current_user.get("name", "Agent") if self._current_user else "Agent",
                role="Delivery",
                level="INFO"
            )
            return {"success": True}
        return {"success": False, "error": "Failed to update delivery status."}

    # --- 6. SUPPLIERS & PURCHASE ORDERS (GRN) ---

    def get_all_suppliers(self) -> List[Dict[str, Any]]:
        """Retrieve suppliers directory."""
        return get_all_suppliers()

    def get_all_purchase_orders(self) -> List[Dict[str, Any]]:
        """Retrieve purchase orders and inwarding GRNs."""
        return get_all_purchase_orders()

    def add_purchase_order(self, po_data: Dict[str, Any]) -> Dict[str, Any]:
        """Add new purchase order."""
        ok, clean, err = validate_purchase_order_data(po_data)
        if not ok:
            return {"success": False, "error": err}
        success = add_purchase_order(clean)
        if success:
            log_activity(
                action="PO Created",
                details=f"Created {clean.get('po_id') or 'PO'} for supplier {clean['supplier_name']} (₹ {clean['total_amount']:.2f}).",
                user_name=self._current_user.get("name", "Staff") if self._current_user else "Staff",
                role="Inventory",
                level="INFO"
            )
            return {"success": True}
        return {"success": False, "error": "Failed to add purchase order."}

    def update_purchase_order_status(self, po_id: str, status: str) -> Dict[str, Any]:
        """Update status of purchase order."""
        success = update_purchase_order_status(po_id, status)
        return {"success": success}

    # --- 6.1 SUPPLIER CONSIGNMENT & PAY-ON-SALE LEDGER ---

    def get_supplier_consignment_ledger(self, supplier_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """Retrieve real-time pay-on-sale consignment batches and payable calculations."""
        return get_supplier_consignment_ledger(supplier_name)

    def get_supplier_consignment_summary(self) -> Dict[str, Any]:
        """Retrieve overall KPI totals for consignment inwarded, sold, payable, and profit."""
        return get_supplier_consignment_summary()

    def settle_supplier_payment(self, payout_data: Dict[str, Any]) -> Dict[str, Any]:
        """Settle payments to company/supplier for sold consignment units."""
        user_name = self._current_user.get("name", "Staff") if self._current_user else "Staff"
        payout_data["paid_by"] = user_name
        success, res = settle_supplier_payment(payout_data)
        if success:
            log_activity(
                action="Supplier Payout Settled",
                details=f"Paid ₹{float(payout_data.get('amount_paid', 0)):.2f} to {payout_data.get('supplier_name')} for {payout_data.get('units_settled', 0)} sold units via {payout_data.get('payment_mode')}.",
                user_name=user_name,
                role=self._current_user.get("role", "Inventory") if self._current_user else "Inventory",
                level="INFO"
            )
            return {"success": True, "payout_id": res}
        return {"success": False, "error": str(res)}

    def get_supplier_payouts(self, supplier_name: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        """Retrieve historical settlement payouts made to suppliers."""
        return get_supplier_payouts(supplier_name, limit)

    def record_goods_receipt(self, po_id: str, received_date: Optional[str] = None) -> Dict[str, Any]:
        """Mark purchase order as delivered/received and inward into consignment stock with 0 upfront payment."""
        success = record_goods_receipt(po_id, received_date)
        if success:
            log_activity(
                action="Goods Received (Consignment)",
                details=f"Marked {po_id} as delivered/received. Stock added to consignment ledger with pay-on-sale terms.",
                user_name=self._current_user.get("name", "Staff") if self._current_user else "Staff",
                role="Inventory",
                level="INFO"
            )
            return {"success": True}
        return {"success": False, "error": "Failed to mark goods received."}


    # --- 7. COLD CHAIN TELEMETRY & REFILL ADHERENCE ---

    def get_temperature_logs(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Retrieve recent IoT fridge telemetry."""
        return get_temperature_logs(limit)

    def add_temperature_log(self, sensor_id: str, temp: float, status: str = "Optimal (2-8°C)") -> Dict[str, Any]:
        """Record temperature measurement from IoT probe."""
        ok, clean, err = validate_temperature_reading(sensor_id, temp)
        if not ok:
            return {"success": False, "error": err}
        saved = add_temperature_log(clean["sensor_id"], clean["temperature"], status)
        if not saved:
            return {"success": False, "error": "Failed to record temperature reading."}
        parsed_temp = clean["temperature"]
        if parsed_temp < 2.0 or parsed_temp > 8.0:
            log_activity(
                action="Cold-Chain Breach Alert",
                details=f"Sensor {clean['sensor_id']} registered {parsed_temp:.1f}°C (Threshold: 2.0-8.0°C).",
                user_name="IoT Sensor",
                role="System",
                level="CRITICAL"
            )
        return {"success": True}

    def get_refill_schedules(self) -> List[Dict[str, Any]]:
        """Retrieve chronic refill schedules."""
        return get_refill_schedules()

    def update_refill_status(self, refill_id: str, status: str) -> Dict[str, Any]:
        """Update chronic refill schedule status."""
        success = update_refill_status(refill_id, status)
        return {"success": success}

    # --- 8. DASHBOARD ANALYTICS & STAFF RBAC ---

    def get_dashboard_analytics(self) -> Dict[str, Any]:
        """Fetch overall business KPIs, financials, and inventory counts."""
        return get_dashboard_analytics()

    def get_daily_z_report(self, target_date: Optional[str] = None) -> Dict[str, Any]:
        """Fetch End-of-Day Z-Report sales data, payment breakdown, and cash reconciliation."""
        return get_daily_z_report_data(target_date)

    def close_and_save_z_report(self, z_data: Dict[str, Any]) -> Dict[str, Any]:
        """Formally close cash register and persist signed Z-Report."""
        user_name = self._current_user.get("name", "Store Staff") if self._current_user else "Store Staff"
        role = self._current_user.get("role", "Admin") if self._current_user else "Admin"
        z_data["generated_by"] = f"{user_name} ({role})"
        res = save_closed_z_report(z_data)
        if res.get("success"):
            log_activity(
                action="Z-Report Closed",
                details=f"End-of-day register closed. Report ID: {res['z_report_id']}. Gross Sales: ₹{z_data.get('total_sales', 0):.2f}, Cash Variance: ₹{z_data.get('variance', 0):.2f}.",
                user_name=user_name,
                role=role,
                level="INFO"
            )
        return res

    def get_z_reports_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Retrieve archive of past closed Z-Reports."""
        return get_all_z_reports(limit)

    def export_z_report_csv(self, target_date: Optional[str] = None) -> Dict[str, Any]:
        """Export Z-Report and shift invoice transactions to CSV format."""
        import csv
        data = get_daily_z_report_data(target_date)
        date_str = str(data.get("report_date", "today")).replace(":", "-").replace(" ", "_")
        backup_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backups")
        os.makedirs(backup_dir, exist_ok=True)
        filename = f"z_report_{date_str}_{int(datetime.now().timestamp())}.csv"
        filepath = os.path.join(backup_dir, filename)
        
        try:
            with open(filepath, mode="w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["TQM PHARM ENTERPRISE — DAILY FINANCIAL Z-REPORT"])
                writer.writerow(["Report Date", data.get("report_date")])
                writer.writerow(["Generated At", datetime.now().strftime("%Y-%m-%d %H:%M:%S")])
                writer.writerow([])
                writer.writerow(["EXECUTIVE SUMMARY"])
                writer.writerow(["Total Invoices Processed", data.get("total_bills")])
                writer.writerow(["Gross Revenue (INR)", data.get("gross_sales")])
                writer.writerow(["Net Taxable Sales (INR)", data.get("net_sales")])
                writer.writerow(["CGST 2.5% (INR)", data.get("cgst")])
                writer.writerow(["SGST 2.5% (INR)", data.get("sgst")])
                writer.writerow(["Total GST (INR)", data.get("total_gst")])
                writer.writerow([])
                writer.writerow(["PAYMENT BREAKDOWN"])
                writer.writerow(["Payment Method", "Count", "Total Amount (INR)"])
                for method, info in data.get("payment_breakdown", {}).items():
                    writer.writerow([method, info.get("count", 0), info.get("total", 0.0)])
                writer.writerow([])
                writer.writerow(["TRANSACTIONS AUDIT LEDGER"])
                writer.writerow(["Invoice ID", "Timestamp", "Patient Name", "Cashier", "Payment Method", "Subtotal", "GST", "Total Amount"])
                for inv in data.get("invoices", []):
                    writer.writerow([
                        inv.get("invoice_id"),
                        inv.get("timestamp"),
                        inv.get("patient_name"),
                        inv.get("cashier_name"),
                        inv.get("payment_method"),
                        inv.get("subtotal"),
                        inv.get("gst_amount"),
                        inv.get("total_amount")
                    ])
            return {"success": True, "filepath": filepath, "filename": filename}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_all_staff(self) -> List[Dict[str, Any]]:
        """Retrieve staff list for admin."""
        return get_all_staff()

    def create_staff_user(self, staff_id: str, name: str, role: str, username: str, password: str, email: str, phone: str, branch: str) -> Dict[str, Any]:
        """Create new staff account (Admin Only)."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Super Admin"):
            return {"success": False, "error": "Access Denied: Only Store Administrators can manage staff accounts."}
        success, err = create_staff_user(staff_id, name, role, username, password, email, phone, branch)
        if success:
            log_activity(
                action="Staff User Created",
                details=f"Created staff account {username} ({name}, Role: {role}).",
                user_name=self._current_user.get("name", "Admin") if self._current_user else "Admin",
                role="Admin",
                level="INFO"
            )
            return {"success": True}
        return {"success": False, "error": err}

    def update_staff_user(self, staff_id: str, name: str, role: str, username: str, password: str, email: str, phone: str, branch: str, status: str = "Active") -> Dict[str, Any]:
        """Update existing staff account (Admin Only)."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Super Admin"):
            return {"success": False, "error": "Access Denied: Only Store Administrators can manage staff accounts."}
        success, err = update_staff_user(staff_id, name, role, username, password, email, phone, branch, status)
        if success:
            log_activity(
                action="Staff User Updated",
                details=f"Updated staff account {username} (Status: {status}).",
                user_name=self._current_user.get("name", "Admin") if self._current_user else "Admin",
                role="Admin",
                level="INFO"
            )
            return {"success": True}
        return {"success": False, "error": err}

    def delete_staff_user(self, staff_id: str) -> Dict[str, Any]:
        """Delete staff account (Admin Only)."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Super Admin"):
            return {"success": False, "error": "Access Denied: Only Store Administrators can delete staff accounts."}
        ok, sid, err = validate_identifier(staff_id, "Staff ID", 2, 30)
        if not ok:
            return {"success": False, "error": err}
        if sid.upper() == "STF-00" or (self._current_user and self._current_user.get("id") == sid):
            return {"success": False, "error": "Cannot delete the primary Super Admin or currently signed-in user."}
        success = delete_staff_user(sid)
        if success:
            log_activity(
                action="Staff User Deleted",
                details=f"Deleted staff user ID {sid}.",
                user_name=self._current_user.get("name", "Admin") if self._current_user else "Admin",
                role="Admin",
                level="WARN"
            )
            return {"success": True}
        return {"success": False, "error": "Failed to delete user."}

    def add_supplier(self, sup_data: Dict[str, Any]) -> Dict[str, Any]:
        """Register a new pharmaceutical supplier."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Super Admin", "Inventory Manager", "Pharmacist"):
            return {"success": False, "error": "Access Denied: Only Inventory Managers, Clinical Pharmacists, and Administrators can add suppliers."}
        success, err = add_supplier(sup_data)
        if success:
            log_activity(
                action="Supplier Added",
                details=f"Registered supplier {sup_data.get('name')}.",
                user_name=self._current_user.get("name", "Staff") if self._current_user else "Staff",
                role=self._current_user.get("role", "Inventory") if self._current_user else "Inventory",
                level="INFO"
            )
            return {"success": True}
        return {"success": False, "error": err or "Failed to register supplier."}

    # --- 9. CONFIGURATION & SYSTEM SETTINGS ---

    def get_settings(self) -> Dict[str, Any]:
        """Retrieve centralized system configuration as dictionary."""
        return get_settings().to_dict()

    def get_system_settings(self) -> Dict[str, Any]:
        """Alias for get_settings used by Super Admin governance console."""
        return self.get_settings()

    def save_settings(self, settings_data: Dict[str, Any]) -> Dict[str, Any]:
        """Persist updated system configuration (Admin Only)."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Super Admin"):
            return {"success": False, "error": "Access Denied: Only Store Administrators can modify system configuration."}
        success, err = save_settings_validated(settings_data)
        if success:
            log_activity(
                action="Settings Updated",
                details="Updated store configuration and parameters.",
                user_name=self._current_user.get("name", "Admin") if self._current_user else "Admin",
                role="Admin",
                level="INFO"
            )
            return {"success": True}
        return {"success": False, "error": err or "Failed to save settings."}

    def update_system_settings(self, settings_data: Dict[str, Any]) -> Dict[str, Any]:
        """Alias for save_settings used by Super Admin governance console."""
        return self.save_settings(settings_data)

    def init_db(self) -> Dict[str, Any]:
        """Re-seed default catalog and system features (Admin / Super Admin Only)."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Super Admin"):
            return {"success": False, "error": "Access Denied: Only Administrators can re-seed system data."}
        init_db()
        log_activity(
            action="Database Re-Seeded",
            details="Verified and seeded default catalog, prescriptions, and system feature flags.",
            user_name=self._current_user.get("name", "Admin") if self._current_user else "Admin",
            role=self._current_user.get("role", "Admin") if self._current_user else "Admin",
            level="WARN"
        )
        return {"success": True}

    def reset_settings(self) -> Dict[str, Any]:
        """Reset system configuration back to factory defaults (Admin Only)."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Super Admin"):
            return {"success": False, "error": "Access Denied: Only Store Administrators can reset system configuration."}
        cfg = reset_to_defaults()
        log_activity(
            action="Settings Reset",
            details="Restored system configuration to out-of-the-box defaults.",
            user_name=self._current_user.get("name", "Admin") if self._current_user else "Admin",
            role="Admin",
            level="WARN"
        )
        return {"success": True, "settings": cfg.to_dict()}

    # --- 10. ACTIVITY LOGGING & DATABASE BACKUP ---

    def get_activity_logs(self, limit: int = 50, level: str = "ALL", search: str = "") -> List[Dict[str, Any]]:
        """Query activity audit logs from SQLite."""
        return get_activity_logs(limit, level, search)

    def export_activity_logs(self, target_path: Optional[str] = None) -> Dict[str, Any]:
        """Export activity logs to CSV."""
        if not target_path:
            os.makedirs("backups", exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            target_path = os.path.abspath(f"backups/audit_export_{timestamp}.csv")
        success, msg = export_activity_logs_to_csv(target_path)
        return {"success": success, "message": msg, "path": target_path}

    def backup_database(self) -> Dict[str, Any]:
        """Create timestamped snapshot of central database (Admin Only)."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Super Admin"):
            return {"success": False, "error": "Access Denied: Only Store Administrators can perform database backups."}
        success, result_path = backup_sqlite_database()
        return {"success": success, "path": result_path if success else "", "error": "" if success else result_path}

    def log_event(self, action: str, details: str, level: str = "INFO") -> None:
        """Generic client-side action logger."""
        u_name = self._current_user.get("name", "User") if self._current_user else "User"
        role = self._current_user.get("role", "Staff") if self._current_user else "Staff"
        log_activity(action, details, u_name, role, level)


    # --- 11. SUPER ADMIN ENTERPRISE GOVERNANCE & MODULE TOGGLES ---

    def get_system_features(self) -> List[Dict[str, Any]]:
        """Retrieve all modular dashboards and feature toggle flags."""
        return get_all_system_features()

    def update_feature_flag(self, feature_key: str, enabled: bool) -> Dict[str, Any]:
        """Enable or disable a specific dashboard module or feature (Super Admin only)."""
        if self._current_user and self._current_user.get("role") != "Super Admin":
            return {"success": False, "error": "Access Denied: Only Super Admin can modify system feature flags."}
        success = update_feature_flag(feature_key, enabled)
        if success:
            u_name = self._current_user.get("name", "Super Admin")
            log_activity(
                action="Feature Flag Updated",
                details=f"{u_name} set feature '{feature_key}' to {'ENABLED' if enabled else 'DISABLED'}.",
                user_name=u_name,
                role="Super Admin",
                level="WARN"
            )
        return {"success": success, "feature_key": feature_key, "enabled": enabled}

    def update_bulk_features(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Batch update modular feature flags (Super Admin only)."""
        if self._current_user and self._current_user.get("role") != "Super Admin":
            return {"success": False, "error": "Access Denied: Only Super Admin can modify system feature flags."}
        success = update_bulk_features(features)
        if success:
            u_name = self._current_user.get("name", "Super Admin")
            log_activity(
                action="Bulk Features Updated",
                details=f"{u_name} updated {len(features)} system feature flags.",
                user_name=u_name,
                role="Super Admin",
                level="WARN"
            )
        return {"success": success}

    def get_system_overview_stats(self) -> Dict[str, Any]:
        """Comprehensive telemetry, table sizes, and system storage metrics."""
        return get_system_overview_stats()

    # --- 12. CLINICAL PHARMACIST PRESCRIBING, MTM & PHARMACOVIGILANCE ---

    def get_adr_reports(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Retrieve Adverse Drug Reaction (ADR) pharmacovigilance reports."""
        return get_adr_reports(limit)

    def add_adr_report(self, adr_data: Dict[str, Any]) -> Dict[str, Any]:
        """Record an Adverse Drug Reaction (ADR) report (Pharmacist or Admin Only)."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Super Admin", "Pharmacist"):
            return {"success": False, "error": "Access Denied: ADR reporting requires a Clinical Pharmacist or Administrator."}
        payload = dict(adr_data) if isinstance(adr_data, dict) else adr_data
        if isinstance(payload, dict) and not payload.get("reported_by") and self._current_user:
            payload["reported_by"] = self._current_user.get("name", "Clinical Pharmacist")

        ok, res = add_adr_report(payload)
        if ok:
            sev = payload.get("severity", "Moderate") if isinstance(payload, dict) else "Moderate"
            log_activity(
                action="ADR Reported",
                details=f"Logged {sev} ADR ({res}) for {payload.get('medicine_name')} in {payload.get('patient_name')}.",
                user_name=payload.get("reported_by", "Clinical Pharmacist"),
                role=self._current_user.get("role", "Pharmacist") if self._current_user else "Pharmacist",
                level="CRITICAL" if sev in ("Severe", "Life-Threatening") else "WARN"
            )
            return {"success": True, "adr_id": res}
        return {"success": False, "error": res or "Failed to record ADR report."}

    def update_adr_status(self, adr_id: str, status: str) -> Dict[str, Any]:
        """Update ADR pharmacovigilance follow-up status."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Super Admin", "Pharmacist"):
            return {"success": False, "error": "Access Denied: Only Clinical Pharmacists or Administrators can update ADR reports."}
        success = update_adr_status(adr_id, status)
        if success:
            log_activity(
                action="ADR Status Updated",
                details=f"ADR {adr_id} marked '{status}'.",
                user_name=self._current_user.get("name", "Clinical Pharmacist") if self._current_user else "Clinical Pharmacist",
                role=self._current_user.get("role", "Pharmacist") if self._current_user else "Pharmacist",
                level="INFO"
            )
            return {"success": True}
        return {"success": False, "error": "Failed to update ADR report status."}

    def get_clinical_interventions(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Retrieve MTM, PPR 2015 patient counseling, and renal dose intervention records."""
        return get_clinical_interventions(limit)

    def add_clinical_intervention(self, int_data: Dict[str, Any]) -> Dict[str, Any]:
        """Record an MTM, counseling, or renal dose optimization intervention."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Super Admin", "Pharmacist"):
            return {"success": False, "error": "Access Denied: Clinical interventions require a Clinical Pharmacist or Administrator."}
        payload = dict(int_data) if isinstance(int_data, dict) else int_data
        if isinstance(payload, dict) and not payload.get("pharmacist_name") and self._current_user:
            payload["pharmacist_name"] = self._current_user.get("name", "Clinical Pharmacist")

        ok, res = add_clinical_intervention(payload)
        if ok:
            log_activity(
                action="Clinical Intervention Logged",
                details=f"{payload.get('intervention_type')} ({res}) for {payload.get('patient_name')} on {payload.get('medicine_involved')}.",
                user_name=payload.get("pharmacist_name", "Clinical Pharmacist"),
                role=self._current_user.get("role", "Pharmacist") if self._current_user else "Pharmacist",
                level="INFO"
            )
            return {"success": True, "intervention_id": res}
        return {"success": False, "error": res or "Failed to record clinical intervention."}

    def issue_pharmacist_prescription(self, rx_payload: Dict[str, Any]) -> Dict[str, Any]:
        """Issue an OTC minor-ailment or Collaborative Practice (CPA) prescription with CDSS checks."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Super Admin", "Pharmacist"):
            return {"success": False, "error": "Access Denied: Only Clinical Pharmacists or Administrators can issue clinical prescriptions."}

        payload = dict(rx_payload) if isinstance(rx_payload, dict) else rx_payload
        if isinstance(payload, dict) and not payload.get("pharmacist_name") and self._current_user:
            payload["pharmacist_name"] = self._current_user.get("name", "Clinical Pharmacist")

        ok, clean, err = validate_pharmacist_rx_data(payload)
        if not ok:
            return {"success": False, "error": err}

        catalog = get_all_medicines()
        patients = get_all_patients()

        patient = None
        if clean["patient_phone"]:
            patient = get_patient_by_phone(clean["patient_phone"])
        if not patient:
            p_name_low = clean["patient_name"].lower()
            patient = next((p for p in patients if (p.get("name") or "").lower() == p_name_low), None)

        for it in clean["items"]:
            med_label = it["medicine"]
            med_id_hint = it.get("med_id") or it.get("id")
            matched = next(
                (
                    m for m in catalog
                    if (med_id_hint and m["id"].lower() == str(med_id_hint).lower())
                    or m["name"].lower() == med_label.lower()
                    or med_label.lower() in m["name"].lower()
                ),
                None,
            )
            if matched:
                sched_low = (matched.get("schedule") or "").lower()
                if "schedule x" in sched_low or "narcotic" in sched_low:
                    return {
                        "success": False,
                        "error": f"'{matched['name']}' is a Schedule X narcotic and requires an original RMP narcotic prescription with NDPS double sign-off.",
                    }
                if clean["prescribe_mode"] == "OTC / Minor Ailment" and matched.get("schedule", "").strip().upper() != "OTC":
                    return {
                        "success": False,
                        "error": f"'{matched['name']}' ({matched['schedule']}) cannot be prescribed under OTC / Minor Ailment protocol. Select an OTC medicine or use Collaborative Practice (CPA) mode with a co-signing physician.",
                    }

            if patient:
                med_generic = ((matched.get("generic") if matched else "") or "").lower()
                med_name_low = ((matched.get("name") if matched else "") or med_label).lower()
                for allergy in patient.get("allergies", []):
                    a = allergy.lower()
                    conflict = (
                        ("penicillin" in a and ("amoxicillin" in med_generic or "penicillin" in med_generic or "augmentin" in med_name_low))
                        or (("nsaid" in a or "aspirin" in a) and ("ibuprofen" in med_generic or "diclofenac" in med_generic or "aspirin" in med_generic or "nsaid" in med_generic))
                        or ("sulfa" in a and ("sulfa" in med_generic or "sulfamethoxazole" in med_generic))
                    )
                    if conflict:
                        return {
                            "success": False,
                            "error": f"CDSS Contraindication: Patient {patient['name']} has a documented '{allergy}' allergy conflicting with '{med_label}'.",
                        }

        pharma_name = clean["pharmacist_name"]
        rx_id = (payload.get("rx_id") or "").strip() if isinstance(payload, dict) else ""
        if not rx_id:
            rx_id = f"RX-CP-{int(datetime.now().timestamp())}"

        if clean["prescribe_mode"] == "Collaborative Practice (CPA)":
            doctor_name = f"{clean['collaborating_doctor']} (CPA w/ {pharma_name})"
        else:
            doctor_name = f"{pharma_name} (OTC Triage Protocol)"

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        notes_text = f"[{clean['prescribe_mode']}] Indication: {clean['indication']}."
        if clean["counseling_notes"]:
            notes_text += f" {clean['counseling_notes']}"

        rx_record = {
            "rx_id": rx_id,
            "patient_id": patient["id"] if patient else None,
            "patient_name": clean["patient_name"],
            "doctor_name": doctor_name,
            "hospital": "TQM Clinical Pharmacy Desk",
            "date": datetime.now().strftime("%Y-%m-%d"),
            "status": "Verified & Approved",
            "items": clean["items"],
            "notes": notes_text,
            "verified_by": pharma_name,
            "verified_at": now_str,
        }
        rx_ok, rx_err = add_prescription(rx_record)
        if not rx_ok:
            return {"success": False, "error": rx_err or "Failed to issue prescription."}

        add_clinical_intervention({
            "patient_name": clean["patient_name"],
            "patient_phone": clean["patient_phone"],
            "intervention_type": clean["prescribe_mode"],
            "rx_id": rx_id,
            "medicine_involved": ", ".join(it["medicine"] for it in clean["items"]),
            "clinical_finding": clean["indication"],
            "recommendation_action": clean["counseling_notes"] or "Pharmacist regimen issued & counseled",
            "physician_notified": clean["collaborating_doctor"],
            "outcome_status": "Issued & Clinically Verified",
            "pharmacist_name": pharma_name,
        })

        log_activity(
            action="Pharmacist Rx Issued",
            details=f"Issued {rx_id} ({clean['prescribe_mode']}) for {clean['patient_name']} by {pharma_name}.",
            user_name=pharma_name,
            role=self._current_user.get("role", "Pharmacist") if self._current_user else "Pharmacist",
            level="INFO"
        )
        return {"success": True, "rx_id": rx_id}

    # --- 13. RETURNS, VISUAL ANALYTICS, NOTIFICATIONS & SMART INVENTORY ---

    def create_sales_return(self, return_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process a customer sales return / credit note and optionally restock unexpired units."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Super Admin", "Pharmacist", "Cashier"):
            return {"success": False, "error": "Access Denied: Returns require Cashier, Pharmacist, or Admin privileges."}
        payload = dict(return_data) if isinstance(return_data, dict) else return_data
        if isinstance(payload, dict) and not payload.get("processed_by") and self._current_user:
            payload["processed_by"] = self._current_user.get("name", "Staff")

        ok, res = create_sales_return(payload)
        if ok:
            log_activity(
                action="Sales Return Processed",
                details=f"Issued {res} for {payload.get('invoice_id')} (₹{float(payload.get('refund_amount') or 0.0):.2f} via {payload.get('refund_method')}).",
                user_name=payload.get("processed_by", "Staff"),
                role=self._current_user.get("role", "Cashier") if self._current_user else "Cashier",
                level="WARN"
            )
            return {"success": True, "return_id": res}
        return {"success": False, "error": res or "Failed to process sales return."}

    def get_all_sales_returns(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Retrieve processed sales returns and credit notes."""
        return get_all_sales_returns(limit)

    def get_top_selling_medicines(self, limit: int = 6) -> List[Dict[str, Any]]:
        """Retrieve top-selling medicines ranked by revenue and volume."""
        return get_top_selling_medicines(limit)

    def get_notification_alerts(self) -> List[Dict[str, Any]]:
        """Retrieve live prioritized alerts for cold-chain, stock, expiry, Rx, and refills."""
        return get_notification_alerts()

    def generate_auto_reorder_po(self, threshold: Optional[int] = None, supplier_name: Optional[str] = None) -> Dict[str, Any]:
        """Generate a draft Purchase Order for all SKUs below safety stock threshold."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Super Admin", "Inventory Manager", "Pharmacist"):
            return {"success": False, "error": "Access Denied: Auto-reorder requires Inventory Manager, Pharmacist, or Admin clearance."}
        created_by = self._current_user.get("name", "Inventory Manager") if self._current_user else "Inventory Manager"
        ok, res = generate_auto_reorder_po(threshold=threshold, supplier_name=supplier_name, created_by=created_by)
        if ok:
            log_activity(
                action="Auto-Reorder PO Generated",
                details=f"Generated {res['po_id']} for {res['items_count']} low-stock SKUs (₹{res['total_amount']:.2f}) -> {res['supplier_name']}.",
                user_name=created_by,
                role=self._current_user.get("role", "Inventory Manager") if self._current_user else "Inventory Manager",
                level="INFO"
            )
            return {"success": True, **res}
        return {"success": False, "error": res.get("error", "Failed to generate auto-reorder PO.")}

    def quarantine_expired_batch(self, med_id: str, reason: str = "Expired Batch Write-Off") -> Dict[str, Any]:
        """Quarantine an expired/damaged batch and zero its sellable shelf stock."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Super Admin", "Inventory Manager", "Pharmacist"):
            return {"success": False, "error": "Access Denied: Batch quarantine requires Inventory Manager, Pharmacist, or Admin clearance."}
        ok, res = quarantine_expired_batch(med_id, reason)
        if ok:
            log_activity(
                action="Batch Quarantined",
                details=f"Quarantined {res['medicine_name']} ({res['med_id']}, Batch {res['batch']}); wrote off {res['removed_units']} units. Reason: {res['reason']}.",
                user_name=self._current_user.get("name", "Inventory Manager") if self._current_user else "Inventory Manager",
                role=self._current_user.get("role", "Inventory Manager") if self._current_user else "Inventory Manager",
                level="WARN"
            )
            return {"success": True, **res}
        return {"success": False, "error": res.get("error", "Failed to quarantine batch.")}

    # --- 14. ADMIN-GOVERNED PHARMACY DISCOUNTS & OFFERS ---

    def get_all_discounts(self, active_only: bool = False) -> List[Dict[str, Any]]:
        """Retrieve pharmacy discount campaigns (or only active unexpired offers for Cashier POS)."""
        return get_all_discounts(bool(active_only))

    def create_discount_campaign(self, discount_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create and authorize a new pharmacy discount campaign (Store Admin / Super Admin Only)."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Store Admin", "Super Admin"):
            return {
                "success": False,
                "error": "Access Denied: Only Store Admin or Super Admin is authorized to decide and approve medicine discounts.",
            }
        payload = dict(discount_data) if isinstance(discount_data, dict) else {}
        if self._current_user:
            payload["approved_by"] = self._current_user.get("name", "Store Admin")
            payload["approver_role"] = self._current_user.get("role", "Admin")
        ok, res = create_discount_campaign(payload)
        if ok:
            log_activity(
                action="Discount Campaign Authorized",
                details=(
                    f"{res['approved_by']} ({res['approver_role']}) created {res['discount_pct']}% OFF "
                    f"[{res['scope']}: {res['target_name']}] ({res['discount_id']}) until {res['valid_until']}."
                ),
                user_name=res["approved_by"],
                role=res["approver_role"],
                level="INFO",
            )
            return {"success": True, **res}
        return {"success": False, "error": res.get("error", "Failed to create discount campaign.")}

    def toggle_discount_campaign(self, discount_id: str, is_active: bool) -> Dict[str, Any]:
        """Activate or pause a pharmacy discount campaign (Store Admin / Super Admin Only)."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Store Admin", "Super Admin"):
            return {
                "success": False,
                "error": "Access Denied: Only Store Admin or Super Admin is authorized to decide and approve medicine discounts.",
            }
        ok, res = toggle_discount_campaign(discount_id, bool(is_active))
        if ok:
            u_name = self._current_user.get("name", "Store Admin") if self._current_user else "Store Admin"
            u_role = self._current_user.get("role", "Admin") if self._current_user else "Admin"
            log_activity(
                action="Discount Campaign Toggled",
                details=f"{u_name} ({u_role}) set discount {res['discount_id']} to {'ACTIVE' if res['is_active'] else 'PAUSED'}.",
                user_name=u_name,
                role=u_role,
                level="WARN" if not res["is_active"] else "INFO",
            )
            return {"success": True, **res}
        return {"success": False, "error": res.get("error", "Failed to update discount status.")}

    def delete_discount_campaign(self, discount_id: str) -> Dict[str, Any]:
        """Delete a pharmacy discount campaign (Store Admin / Super Admin Only)."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Store Admin", "Super Admin"):
            return {
                "success": False,
                "error": "Access Denied: Only Store Admin or Super Admin is authorized to decide and approve medicine discounts.",
            }
        ok, err = delete_discount_campaign(discount_id)
        if ok:
            u_name = self._current_user.get("name", "Store Admin") if self._current_user else "Store Admin"
            u_role = self._current_user.get("role", "Admin") if self._current_user else "Admin"
            log_activity(
                action="Discount Campaign Deleted",
                details=f"{u_name} ({u_role}) deleted discount campaign {discount_id}.",
                user_name=u_name,
                role=u_role,
                level="WARN",
            )
            return {"success": True, "discount_id": discount_id}
        return {"success": False, "error": err or "Failed to delete discount campaign."}

    # --- 15. MULTI-PHARMACY SAAS & CLIENT LICENSE REGISTRY (SUPER ADMIN) ---

    def get_all_tenants(self) -> List[Dict[str, Any]]:
        """List all onboarded client pharmacy installations."""
        return get_all_tenants()

    def get_saas_network_summary(self) -> Dict[str, Any]:
        """Return portfolio MRR, active/trial/suspended counts, and expiring license summary."""
        return get_saas_network_summary()

    def create_tenant(self, tenant_data: Dict[str, Any]) -> Dict[str, Any]:
        """Sell & provision a new client pharmacy system with license key (Super Admin Only)."""
        if self._current_user and self._current_user.get("role") != "Super Admin":
            return {
                "success": False,
                "error": "Access Denied: Multi-pharmacy tenant provisioning requires Super Admin authority.",
            }
        ok, res = create_tenant(tenant_data)
        if ok:
            u_name = self._current_user.get("name", "Super Admin") if self._current_user else "Super Admin"
            log_activity(
                action="Client Pharmacy Onboarded",
                details=(
                    f"{u_name} provisioned {res['pharmacy_name']} ({res['tenant_id']}, {res['plan']} "
                    f"@ ₹{res['monthly_fee']:.0f}/mo) with License Key {res['license_key']}."
                ),
                user_name=u_name,
                role="Super Admin",
                level="INFO",
            )
            return {"success": True, "tenant": res}
        return {"success": False, "error": res.get("error", "Failed to onboard client pharmacy.")}

    def update_tenant(self, tenant_id: str, tenant_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update a client pharmacy's subscription plan, fee, license expiry, or enabled modules (Super Admin Only)."""
        if self._current_user and self._current_user.get("role") != "Super Admin":
            return {
                "success": False,
                "error": "Access Denied: Multi-pharmacy tenant provisioning requires Super Admin authority.",
            }
        ok, res = update_tenant(tenant_id, tenant_data)
        if ok:
            u_name = self._current_user.get("name", "Super Admin") if self._current_user else "Super Admin"
            log_activity(
                action="Client Pharmacy Updated",
                details=(
                    f"{u_name} updated {res['pharmacy_name']} ({res['tenant_id']}): "
                    f"Plan={res['plan']} (₹{res['monthly_fee']:.0f}/mo), Status={res['status']}, Modules={','.join(res.get('modules', []))}."
                ),
                user_name=u_name,
                role="Super Admin",
                level="INFO",
            )
            return {"success": True, "tenant": res}
        return {"success": False, "error": res.get("error", "Failed to update client pharmacy.")}

    def set_tenant_status(self, tenant_id: str, status: str) -> Dict[str, Any]:
        """Suspend, reactivate, trial, or expire a client pharmacy license remotely (Super Admin Only)."""
        if self._current_user and self._current_user.get("role") != "Super Admin":
            return {
                "success": False,
                "error": "Access Denied: Multi-pharmacy tenant provisioning requires Super Admin authority.",
            }
        ok, res = set_tenant_status(tenant_id, status)
        if ok:
            u_name = self._current_user.get("name", "Super Admin") if self._current_user else "Super Admin"
            log_activity(
                action="Client License Status Changed",
                details=f"{u_name} set client {res['tenant_id']} status to {res['status']}.",
                user_name=u_name,
                role="Super Admin",
                level="WARN" if res["status"] in ("Suspended", "Expired") else "INFO",
            )
            return {"success": True, **res}
        return {"success": False, "error": res.get("error", "Failed to change client status.")}

    def delete_tenant(self, tenant_id: str) -> Dict[str, Any]:
        """Remove a decommissioned client pharmacy installation (Super Admin Only)."""
        if self._current_user and self._current_user.get("role") != "Super Admin":
            return {
                "success": False,
                "error": "Access Denied: Multi-pharmacy tenant provisioning requires Super Admin authority.",
            }
        ok, err = delete_tenant(tenant_id)
        if ok:
            u_name = self._current_user.get("name", "Super Admin") if self._current_user else "Super Admin"
            log_activity(
                action="Client Pharmacy Removed",
                details=f"{u_name} removed client pharmacy tenant {tenant_id}.",
                user_name=u_name,
                role="Super Admin",
                level="WARN",
            )
            return {"success": True, "tenant_id": tenant_id}
        return {"success": False, "error": err or "Failed to remove client pharmacy."}

    # --- 16. STORE TREASURY: BANK/UPI SETUP, RESTOCK ALLOWANCE, PAYROLL & MONEY FLOW ---

    def get_bank_config(self) -> Dict[str, Any]:
        """Return active store receiving bank account & UPI ID configuration."""
        return get_bank_config()

    def update_bank_config(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Configure receiving bank account and UPI ID for customer QR payments (Store Admin / Super Admin Only)."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Store Admin", "Super Admin"):
            return {"success": False, "error": "Access Denied: Only Store Admin or Super Admin can update receiving bank details."}
        actor = self._current_user.get("name", "Store Admin") if self._current_user else "Store Admin"
        role = self._current_user.get("role", "Admin") if self._current_user else "Admin"
        ok, res = update_bank_config(data, updated_by=actor)
        if ok:
            log_activity(
                action="Bank & UPI Config Updated",
                details=f"{actor} ({role}) updated receiving account ({res['bank_name']} {res['masked_account']} • UPI: {res['upi_id']}).",
                user_name=actor,
                role=role,
                level="WARN",
            )
            return {"success": True, "bank": res}
        return {"success": False, "error": res.get("error", "Failed to save bank configuration.")}

    def get_restock_budget(self) -> Dict[str, Any]:
        """Return Store Admin allocated Inventory restock allowance, spend, and remaining balance."""
        return get_restock_budget()

    def update_restock_budget(self, amount: Any, mode: str = "set", note: str = "") -> Dict[str, Any]:
        """Allocate or top-up Inventory Manager restocking allowance (Store Admin / Super Admin Only)."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Store Admin", "Super Admin"):
            return {"success": False, "error": "Access Denied: Only Store Admin or Super Admin can allocate Inventory restock allowance."}
        actor = self._current_user.get("name", "Store Admin") if self._current_user else "Store Admin"
        role = self._current_user.get("role", "Admin") if self._current_user else "Admin"
        ok, res = update_restock_budget(amount, mode=mode, note=note, actor=actor)
        if ok:
            log_activity(
                action="Restock Allowance Updated",
                details=f"{actor} set inventory allowance ({mode}) — Limit: ₹{res['allocated_limit']:,.2f}, Remaining: ₹{res['remaining_amount']:,.2f}.",
                user_name=actor,
                role=role,
                level="INFO",
            )
            return {"success": True, "budget": res}
        return {"success": False, "error": res.get("error", "Failed to update restock allowance.")}

    def get_all_payroll(self) -> List[Dict[str, Any]]:
        """Retrieve all employee salaries, joining dates, extra bonuses, and Paid/Unpaid status."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Store Admin", "Super Admin"):
            return []
        return get_all_payroll()

    def update_staff_payroll(self, staff_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Update an employee's base salary, extra bonus, joining date, or payout mode (Store Admin / Super Admin Only)."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Store Admin", "Super Admin"):
            return {"success": False, "error": "Access Denied: Only Store Admin or Super Admin can modify employee salaries or bonuses."}
        ok, res = update_staff_payroll(staff_id, data)
        if ok:
            actor = self._current_user.get("name", "Store Admin") if self._current_user else "Store Admin"
            role = self._current_user.get("role", "Admin") if self._current_user else "Admin"
            log_activity(
                action="Employee Payroll Updated",
                details=f"{actor} updated {res['staff_name']} ({res['staff_id']}): Base ₹{res['base_salary']:,.2f} + Bonus ₹{res['bonus_amount']:,.2f}.",
                user_name=actor,
                role=role,
                level="INFO",
            )
            return {"success": True, "payroll": res}
        return {"success": False, "error": res.get("error", "Failed to update employee payroll.")}

    def set_payroll_payment_status(self, staff_id: str, status: str, payment_mode: Optional[str] = None) -> Dict[str, Any]:
        """Mark an employee salary + bonus payout as Paid or Unpaid (Store Admin / Super Admin Only)."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Store Admin", "Super Admin"):
            return {"success": False, "error": "Access Denied: Only Store Admin or Super Admin can record salary disbursements."}
        ok, res = set_payroll_payment_status(staff_id, status, payment_mode)
        if ok:
            actor = self._current_user.get("name", "Store Admin") if self._current_user else "Store Admin"
            role = self._current_user.get("role", "Admin") if self._current_user else "Admin"
            log_activity(
                action="Salary Payout Recorded" if res["payment_status"] == "Paid" else "Salary Status Reverted",
                details=f"{actor} marked {res['staff_name']} ({res['staff_id']}) salary ₹{res['total_payable']:,.2f} as {res['payment_status']} via {res['payment_mode']}.",
                user_name=actor,
                role=role,
                level="INFO",
            )
            return {"success": True, "payroll": res}
        return {"success": False, "error": res.get("error", "Failed to update salary payment status.")}

    def get_money_flow_analysis(self) -> Dict[str, Any]:
        """Retrieve complete pharmacy income vs outflow P&L and cash-flow ledger."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Store Admin", "Super Admin"):
            return {"error": "Access Denied: Financial money-flow analytics require Store Admin or Super Admin clearance."}
        return get_money_flow_analysis()

    # --- 17. MARG ERP PARITY: PROMISE ORDERS, EXPIRY RETURNS, GSTR-1, CONNECTED BANKING & WHATSAPP ---

    def get_all_promise_orders(self) -> List[Dict[str, Any]]:
        """List customer Promise Orders (unavailable medicines saved during billing)."""
        return get_all_promise_orders()

    def create_promise_order(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a customer Promise Order when an item is unavailable at counter."""
        actor = self._current_user.get("name", "Cashier") if self._current_user else "Cashier"
        ok, res = create_promise_order(data, created_by=actor)
        if ok:
            log_activity(
                action="Promise Order Logged",
                details=f"{actor} saved Promise Order {res['promise_id']} for {res['customer_name']} ({res['medicine_name']} x{res['qty']}).",
                user_name=actor,
                role=self._current_user.get("role", "Cashier") if self._current_user else "Cashier",
                level="INFO",
            )
            return {"success": True, "promise": res}
        return {"success": False, "error": res.get("error", "Failed to save Promise Order.")}

    def update_promise_order_status(self, promise_id: str, status: str, whatsapp_notified: Optional[bool] = None) -> Dict[str, Any]:
        """Update Promise Order procurement status (Pending -> Ordered -> Arrived -> Fulfilled)."""
        ok, res = update_promise_order_status(promise_id, status, whatsapp_notified)
        if ok:
            actor = self._current_user.get("name", "Staff") if self._current_user else "Staff"
            log_activity(
                action="Promise Order Updated",
                details=f"{actor} marked Promise Order {res['promise_id']} as {res['status']}.",
                user_name=actor,
                role=self._current_user.get("role", "Inventory Manager") if self._current_user else "Inventory Manager",
                level="INFO",
            )
            return {"success": True, "promise": res}
        return {"success": False, "error": res.get("error", "Failed to update Promise Order.")}

    def get_supplier_returns(self) -> List[Dict[str, Any]]:
        """Return supplier near-expiry/expired debit notes."""
        return get_supplier_returns()

    def create_supplier_expiry_return(self, med_id: str, qty: Any, reason: str = "Near-Expiry Return to Supplier") -> Dict[str, Any]:
        """Return near-expiry/expired stock to vendor before expiry (Inventory / Admin Only)."""
        if self._current_user and self._current_user.get("role") not in ("Inventory Manager", "Admin", "Store Admin", "Super Admin"):
            return {"success": False, "error": "Access Denied: Only Inventory Manager or Store Admin can process supplier expiry returns."}
        actor = self._current_user.get("name", "Inventory Manager") if self._current_user else "Inventory Manager"
        ok, res = create_supplier_expiry_return(med_id, qty, reason=reason, processed_by=actor)
        if ok:
            log_activity(
                action="Near-Expiry Supplier Return",
                details=f"{actor} returned {res['qty_returned']} units of {res['medicine_name']} ({res['batch_no']}) to {res['supplier_name']} (Credit ₹{res['credit_value']:,.2f}).",
                user_name=actor,
                role=self._current_user.get("role", "Inventory Manager") if self._current_user else "Inventory Manager",
                level="WARN",
            )
            return {"success": True, "supplier_return": res}
        return {"success": False, "error": res.get("error", "Failed to record supplier return.")}

    def export_gstr1_report(self) -> Dict[str, Any]:
        """Generate GSTN-ready GSTR-1 invoice return dataset for CSV/JSON filing."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Store Admin", "Super Admin", "Cashier"):
            return {"success": False, "error": "Access Denied: GST report export requires Cashier or Admin clearance."}
        report = export_gstr1_report()
        report["success"] = True
        return report

    def get_bank_reconciliation(self) -> Dict[str, Any]:
        """Retrieve Connected Banking transactions (UPI, Card, NEFT/RTGS payouts, Payroll)."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Store Admin", "Super Admin"):
            return {"error": "Access Denied: Connected Banking requires Store Admin or Super Admin clearance."}
        return get_bank_reconciliation()

    def reconcile_bank_entry(self, ref_id: str) -> Dict[str, Any]:
        """Mark a Connected Banking ledger entry as reconciled with bank statement."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Store Admin", "Super Admin"):
            return {"success": False, "error": "Access Denied: Bank reconciliation requires Store Admin or Super Admin clearance."}
        actor = self._current_user.get("name", "Store Admin") if self._current_user else "Store Admin"
        ok, res = reconcile_bank_entry(ref_id, actor=actor)
        if ok:
            log_activity(
                action="Bank Entry Reconciled",
                details=f"{actor} reconciled bank reference {res['ref_id']}.",
                user_name=actor,
                role=self._current_user.get("role", "Admin") if self._current_user else "Admin",
                level="INFO",
            )
            return {"success": True, "entry": res}
        return {"success": False, "error": res.get("error", "Failed to reconcile bank entry.")}

    def send_whatsapp_refill_reminder(self, refill_id: str) -> Dict[str, Any]:
        """Mark a chronic Rx refill as Reminded via WhatsApp (Pharmacist / Admin / Cashier)."""
        if self._current_user and self._current_user.get("role") not in ("Pharmacist", "Admin", "Store Admin", "Super Admin", "Cashier"):
            return {"success": False, "error": "Access Denied: Unauthorized to send patient refill reminders."}
        ok, res = send_whatsapp_refill_reminder(refill_id)
        if ok:
            actor = self._current_user.get("name", "Pharmacist") if self._current_user else "Pharmacist"
            log_activity(
                action="WhatsApp Refill Reminder",
                details=f"{actor} sent chronic refill reminder to {res['patient_name']} for {res['medicine_name']}.",
                user_name=actor,
                role=self._current_user.get("role", "Pharmacist") if self._current_user else "Pharmacist",
                level="INFO",
            )
            return {"success": True, "refill": res}
        return {"success": False, "error": res.get("error", "Failed to send refill reminder.")}

    # --- 18. REMAINING MARG ERP FEATURES: SUBSTITUTES, CSV PURCHASE IMPORT, FSN, SCHEDULE H1 & GST AUDIT ---

    def find_medicine_substitutes(self, med_id: str) -> Dict[str, Any]:
        """Find in-stock alternative medicines matching generic salt or therapeutic category."""
        return find_medicine_substitutes(med_id)

    def import_supplier_purchase_csv(self, rows: List[Dict[str, Any]], supplier_name: str = "MedLife Pharma Distributors") -> Dict[str, Any]:
        """Import supplier CSV purchase bill rows into inventory (Inventory / Admin Only)."""
        if self._current_user and self._current_user.get("role") not in ("Inventory Manager", "Admin", "Store Admin", "Super Admin"):
            return {"success": False, "error": "Access Denied: Only Inventory Manager or Store Admin can import supplier purchase bills."}
        actor = self._current_user.get("name", "Inventory Manager") if self._current_user else "Inventory Manager"
        ok, res = import_supplier_purchase_csv(rows, supplier_name=supplier_name)
        if ok:
            log_activity(
                action="Supplier CSV Purchase Imported",
                details=f"{actor} imported {res['imported_count']} batches from {res['supplier_name']} (Cost ₹{res['total_cost']:,.2f}; Skipped {res['skipped_count']}).",
                user_name=actor,
                role=self._current_user.get("role", "Inventory Manager") if self._current_user else "Inventory Manager",
                level="INFO",
            )
            return {"success": True, **res}
        return {"success": False, "error": res.get("error", "Failed to import supplier CSV.")}

    def get_fsn_stock_analysis(self) -> Dict[str, Any]:
        """Return Fast-Moving, Slow-Moving, and Non-Moving stock classification."""
        return get_fsn_stock_analysis()

    def get_schedule_h1_register(self) -> Dict[str, Any]:
        """Return statutory Schedule H / H1 dispensed medicine log."""
        return get_schedule_h1_register()

    def run_internal_gst_audit(self) -> Dict[str, Any]:
        """Run pre-filing internal GST discrepancy checks across invoices and credit notes."""
        if self._current_user and self._current_user.get("role") not in ("Admin", "Store Admin", "Super Admin", "Cashier"):
            return {"success": False, "error": "Access Denied: Internal GST Audit requires Cashier or Admin clearance."}
        return run_internal_gst_audit()

    def set_medicine_returnable(self, med_id: str, is_returnable: bool, policy_note: str = "") -> Dict[str, Any]:
        """Toggle whether a medicine batch is returnable to supplier upon expiry (Inventory / Admin Only)."""
        if self._current_user and self._current_user.get("role") not in ("Inventory Manager", "Admin", "Store Admin", "Super Admin"):
            return {"success": False, "error": "Access Denied: Only Inventory Manager or Store Admin can change returnability policy."}
        actor = self._current_user.get("name", "Inventory Manager") if self._current_user else "Inventory Manager"
        ok, res = set_medicine_returnable(med_id, bool(is_returnable), policy_note=policy_note)
        if ok:
            label = "Returnable" if res["returnable_on_expiry"] else "Non-Returnable"
            log_activity(
                action="Medicine Return Policy Updated",
                details=f"{actor} marked {res['name']} ({res['batch']}) as {label}: {res.get('return_policy_note', '')}.",
                user_name=actor,
                role=self._current_user.get("role", "Inventory Manager") if self._current_user else "Inventory Manager",
                level="INFO",
            )
            return {"success": True, "medicine": res}
        return {"success": False, "error": res.get("error", "Failed to update returnability policy.")}

    def bulk_return_expired_returnable(self, reason: str = "Bulk Expired Returnable Batch Credit Note") -> Dict[str, Any]:
        """Bulk-return all expired returnable batches to supplier for debit-note credit (Inventory / Admin Only)."""
        if self._current_user and self._current_user.get("role") not in ("Inventory Manager", "Admin", "Store Admin", "Super Admin"):
            return {"success": False, "error": "Access Denied: Only Inventory Manager or Store Admin can execute bulk supplier returns."}
        actor = self._current_user.get("name", "Inventory Manager") if self._current_user else "Inventory Manager"
        ok, res = bulk_return_expired_returnable(reason=reason, processed_by=actor)
        if ok:
            log_activity(
                action="Bulk Expired Returnable Dispatch",
                details=f"{actor} returned {res['returned_batches']} expired returnable batches ({res['total_units']} units, Credit ₹{res['total_credit_value']:,.2f}).",
                user_name=actor,
                role=self._current_user.get("role", "Inventory Manager") if self._current_user else "Inventory Manager",
                level="WARN",
            )
            return {"success": True, **res}
        return {"success": False, "error": res.get("error", "Failed to process bulk expired return.")}
