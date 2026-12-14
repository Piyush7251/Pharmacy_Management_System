/**
 * TQM Pharm Enterprise — Standalone Browser LocalStorage Backend Engine
 * Mirrors all Python PharmacyBridge RPC methods in pure JavaScript so the website
 * operates 100% identically when opened directly via file:// or static web hosting
 * (GitHub Pages / Netlify / Vercel) without a Python FastAPI backend running.
 */
(function (global) {
    "use strict";

    const DB_KEY = "tqmpharm_web_db_v25";
    const USER_KEY = "tqmpharm_web_current_user";
    let memoryFallback = null;

    function nowDateTime() {
        const d = new Date();
        const pad = (n) => String(n).padStart(2, "0");
        return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
    }

    function todayDate() {
        const d = new Date();
        const pad = (n) => String(n).padStart(2, "0");
        return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
    }

    function dateOffsetDays(days) {
        const d = new Date(Date.now() + days * 86400000);
        const pad = (n) => String(n).padStart(2, "0");
        return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
    }

    function dateOffsetHours(hours) {
        const d = new Date(Date.now() + hours * 3600000);
        const pad = (n) => String(n).padStart(2, "0");
        return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
    }

    function deepClone(obj) {
        return JSON.parse(JSON.stringify(obj));
    }

    function normalizePhone10(raw) {
        const digits = String(raw || "").replace(/\D/g, "");
        return digits.length >= 10 ? digits.slice(-10) : digits;
    }

    function isValidIndianMobile(raw) {
        const d = normalizePhone10(raw);
        return /^[6-9]\d{9}$/.test(d);
    }

    function hasUnsafeMarkup(val) {
        if (val === null || val === undefined) return false;
        return /<\s*\/?\s*[a-zA-Z!]|javascript\s*:|on[a-zA-Z]+\s*=/i.test(String(val));
    }

    function defaultSettings() {
        return {
            store: {
                name: "Apex Central Pharmacy",
                branch: "Branch #01, Navi Mumbai",
                address: "Shop 4-5, Commercial Complex, Sector 15, Navi Mumbai, MH 400614",
                phone: "+91 98200 12345",
                email: "support@apexpharmacy.com",
                gstin: "27AABCS1429B1Z2",
                dl_number: "MH-TZ2-441902",
                currency_symbol: "₹"
            },
            inventory: {
                low_stock_threshold: 20,
                expiring_days_threshold: 180,
                cold_chain_min_temp: 2.0,
                cold_chain_max_temp: 8.0,
                default_gst_percent: 12.0
            },
            receipt: {
                header_message: "Thank you for choosing Apex Central Pharmacy!",
                footer_message: "Prescription medicines cannot be returned without original batch receipt.",
                enable_loyalty_points: true,
                loyalty_rate: 1.0
            },
            system: {
                db_path: "Browser LocalStorage (Standalone Web Mode)",
                log_dir: "browser-storage",
                backup_dir: "browser-downloads",
                server_url: typeof window !== "undefined" && window.location ? window.location.origin : "http://127.0.0.1:8000",
                auto_refresh_interval_ms: 4000,
                default_theme: "light",
                session_timeout_minutes: 60
            }
        };
    }

    function defaultSystemFeatures() {
        const ts = nowDateTime();
        const raw = [
            ["dashboard.admin", "dashboard", "Store Admin HQ", "Executive operations, staff RBAC, daily Z-report and system audit trail", 1, "admin"],
            ["dashboard.pharmacist", "dashboard", "Clinical Pharmacist Station", "Prescription queue, CDSS drug interactions, and Schedule X NDPS register", 1, "pharmacist"],
            ["dashboard.cashier", "dashboard", "Cashier (POS) Station", "Express checkout counter, barcode scanning, split payments, and receipt printer", 1, "cashier"],
            ["dashboard.inventory", "dashboard", "Inventory & Supply Chain Hub", "Multi-batch FEFO stock ledger, low stock alerts, GRN inwarding, and IoT cold-chain", 1, "inventory"],
            ["dashboard.delivery", "dashboard", "Home Delivery Fleet Kanban", "Live dispatch board, route tracking, cold-bag checklist, and 4-digit OTP proof", 1, "delivery"],

            ["cashier.auto_refresh", "cashier", "Real-Time Stock Auto-Refresh", "Automatic background polling (every 3s) for live inventory synchronization without reload", 1, "cashier"],
            ["cashier.quick_add_med", "cashier", "Quick '+ Add New Medicine'", "Allows cashier to create urgent new medicine SKUs directly from POS billing screen", 1, "cashier"],
            ["cashier.import_rx", "cashier", "Import Approved Prescriptions", "Allows cashier to import clinically-verified doctor prescriptions into billing cart with 1 click", 1, "cashier"],
            ["cashier.sales_ledger", "cashier", "Sales Ledger & Past Receipts", "Historical sales invoice ledger search and instant thermal receipt reprinting", 1, "cashier"],
            ["cashier.z_report", "cashier", "End-of-Day Till Close / Z-Report", "Cashier terminal end-of-shift reconciliation and cash drawer variance tracking", 1, "cashier"],
            ["cashier.home_delivery", "cashier", "Route to Home Delivery Fleet", "Option to dispatch sale orders directly to bike fleet delivery kanban queue", 1, "cashier"],
            ["cashier.loyalty", "cashier", "Customer Loyalty Points", "Redeem loyalty reward points for discounts on counter medicine bills", 1, "cashier"],
            ["cashier.split_payment", "cashier", "Multi-Mode Split Payment", "Supports Cash, Dynamic UPI QR Code, and Credit/Debit Card payments", 1, "cashier"],

            ["pharma.cdss_alerts", "pharma", "CDSS Drug Interaction Shield", "Real-time clinical alerts for contraindications, major drug-drug interactions & allergy collisions", 1, "pharmacist"],
            ["pharma.narcotics_register", "pharma", "Schedule X / NDPS Narcotic Sign-Off", "Controlled substances physical register, tamper-proof sign-off and doctor council verification", 1, "pharmacist"],
            ["pharma.rx_verification", "pharma", "Digital Prescription Intake & Verification", "Full clinical review lifecycle: Pending -> Clinically Verified -> Dispensing Approval", 1, "pharmacist"],
            ["pharma.refill_adherence", "pharma", "Chronic Medication Refill Adherence", "Automatic refill scheduling and adherence alerts for diabetic & cardiac patients", 1, "pharmacist"],
            ["pharma.collaborative_rx", "pharma", "OTC & Collaborative Prescribing", "Allows Clinical Pharmacist to issue OTC minor-ailment regimens and CPA collaborative prescriptions", 1, "pharmacist"],
            ["pharma.mtm_counseling", "pharma", "MTM, Patient Counseling & Renal Dosing", "Medication Therapy Management reviews, PPR 2015 Reg 9.3 counseling logs, and CrCl renal dose calculator", 1, "pharmacist"],
            ["pharma.adr_pharmacovigilance", "pharma", "ADR & Pharmacovigilance (PvPI)", "Adverse Drug Reaction surveillance, WHO-UMC causality grading, and PvPI safety reporting", 1, "pharmacist"],
            ["pharma.dispensary_ops", "pharma", "Pharmacist-in-Charge POS & Inventory", "Direct counter dispensing POS billing and clinical formulary stock management from Pharmacist station", 1, "pharmacist"],

            ["inventory.fefo_enforcement", "inventory", "FEFO Expiry Prioritization", "First-Expiry-First-Out automated batch sorting and near-expiry risk indicators", 1, "inventory"],
            ["inventory.consignment_payout", "inventory", "Pay-on-Sale Consignment Ledger", "Vendor consignment accounting: tracks accrued liability and generates supplier payouts", 1, "inventory"],
            ["inventory.po_grn", "inventory", "Purchase Orders & GRN Inwarding", "Formal supplier procurement workflow: Draft -> Approved -> Inward Goods Receipt Note", 1, "inventory"],
            ["inventory.cold_chain_iot", "inventory", "IoT Cold-Chain Telemetry (2-8°C)", "Live IoT sensor feeds from pharmacy medical refrigerators with out-of-range alarm triggers", 1, "inventory"],
            ["inventory.low_stock_alerts", "inventory", "Automated Safety Stock Alerts", "Calculates Reorder Point (ROP) and highlights products below minimum shelf quantity", 1, "inventory"],

            ["admin.staff_rbac", "admin", "Staff Role-Based User Management", "Create, edit, reset passwords, and suspend staff accounts across all 5 roles", 1, "admin"],
            ["admin.daily_z_report", "admin", "Executive Daily Z-Report", "Official daily financial closing summary, tax liability breakdown, and drawer sign-off", 1, "admin"],
            ["admin.immutable_audit", "admin", "Immutable Forensic Audit Trail", "Tamper-evident activity logging for all clinical, inventory, and financial events", 1, "admin"],
            ["admin.db_backup", "admin", "Automated Database Backup & Export", "Snapshot database to backup directory and export encrypted system data files", 1, "admin"],
            ["admin.supervisor_inspect", "admin", "Live Workstation Inspection", "Allows supervisors to view real-time operation of any station in audit mode", 1, "admin"],

            ["delivery.otp_verification", "delivery", "4-Digit OTP Proof-of-Delivery", "Requires customer one-time password verification before completing medicine handoff", 1, "delivery"],
            ["delivery.cold_pack_checklist", "delivery", "Cold-Bag Checklist for Temperature Drugs", "Enforces verified insulated ice-pack packaging before insulin/vaccine dispatch", 1, "delivery"],
            ["delivery.live_kanban", "delivery", "Live Delivery Dispatch Board", "3-Stage Kanban queue: Packaging & Verification -> In Transit -> Delivered & Settled", 1, "delivery"],

            ["policy.strict_phone_validation", "policy", "Strict 10-Digit Phone Validation", "Enforces exactly 10-digit numeric mobile starting with 6-9 across all counter transactions", 1, "system"],
            ["policy.fefo_strict_block", "policy", "Block Expired Batch Dispensing", "Hard stops cashier from adding expired or < 30 days batches to billing cart", 1, "system"],
            ["policy.narcotic_doctor_reg", "policy", "Mandatory Doctor Registration No.", "Requires verified Medical Council Registration number for Schedule H and X drugs", 1, "system"],
            ["policy.maintenance_mode", "policy", "Pharmacy Maintenance Mode", "Displays system maintenance broadcast banner across all operational terminals", 0, "system"],
            ["policy.allow_store_discounts", "policy", "Allow Store-Level Discount Campaigns", "Allows Store Admin to run active POS medicine discounts; Super Admin retains kill-switch control", 1, "system"]
        ];
        return raw.map((r) => ({
            feature_key: r[0],
            category: r[1],
            name: r[2],
            description: r[3],
            enabled: r[4],
            dashboard_id: r[5],
            updated_at: ts
        }));
    }

    function createSeedDb() {
        const nowStr = nowDateTime();
        const today = todayDate();
        const tempLogs = [];
        for (let i = 0; i < 12; i++) {
            tempLogs.push({
                id: 12 - i,
                timestamp: dateOffsetHours(-i * 2),
                sensor_id: "SENSOR-FRIDGE-01",
                temperature: Number((3.8 + (i % 4) * 0.3).toFixed(1)),
                status: "Optimal (2-8°C)",
                alert_triggered: 0
            });
        }

        return {
            staff: [
                { id: "STF-00", name: "Chief System Architect", role: "Super Admin", username: "superadmin", password: "super123", email: "superadmin@tqmpharm.com", phone: "9820000000", branch: "Apex Enterprise HQ & Franchise Governance", status: "Active" },
                { id: "STF-01", name: "Dr. Rajesh Kulkarni", role: "Admin", username: "admin", password: "admin123", email: "admin@tqmpharm.com", phone: "+91 98201 00001", branch: "Apex Central - Branch #01", status: "Active" },
                { id: "STF-02", name: "Pooja Sharma, R.Ph", role: "Pharmacist", username: "pharmacist", password: "pharma123", email: "pooja.pharma@tqmpharm.com", phone: "+91 98201 00002", branch: "Apex Central - Branch #01", status: "Active" },
                { id: "STF-03", name: "Amit Deshmukh", role: "Cashier", username: "cashier", password: "cash123", email: "amit.pos@tqmpharm.com", phone: "+91 98201 00003", branch: "Apex Central - Branch #01", status: "Active" },
                { id: "STF-04", name: "Vikram Rathore", role: "Inventory Manager", username: "inventory", password: "inv123", email: "vikram.inv@tqmpharm.com", phone: "+91 98201 00004", branch: "Apex Central - Branch #01", status: "Active" },
                { id: "STF-05", name: "Ramesh Kumar", role: "Delivery Agent", username: "delivery", password: "deliv123", email: "ramesh.del@tqmpharm.com", phone: "+91 98201 00005", branch: "Apex Central - Branch #01", status: "Active" }
            ],
            medicines: [
                { id: "MED-001", name: "Augmentin 625 Duo Tablet", generic: "Amoxicillin (500mg) + Clavulanic Acid (125mg)", category: "Antibiotic", schedule: "Schedule H", manufacturer: "GSK Healthcare", batch: "AUG-2025-09", expiry: dateOffsetDays(420), days_to_expiry: 420, stock: 145, unit: "Strip (10 tabs)", mrp: 204.50, cost_price: 148.00, gst_pct: 12, rack: "A-12-B", cold_chain: false, interactions: ["Methotrexate", "Warfarin"] },
                { id: "MED-002", name: "Pan-D Capsule", generic: "Pantoprazole (40mg) + Domperidone (30mg)", category: "Gastrointestinal", schedule: "Schedule H", manufacturer: "Alkem Laboratories", batch: "PAND-883", expiry: dateOffsetDays(560), days_to_expiry: 560, stock: 280, unit: "Strip (15 caps)", mrp: 199.00, cost_price: 135.00, gst_pct: 12, rack: "B-04-A", cold_chain: false, interactions: ["Ketoconazole", "Atazanavir"] },
                { id: "MED-003", name: "Glycomet-GP 2 Forte Tablet", generic: "Metformin (1000mg) + Glimepiride (2mg)", category: "Antidiabetic", schedule: "Schedule H", manufacturer: "USV Pharma", batch: "GLY-4102", expiry: dateOffsetDays(170), days_to_expiry: 170, stock: 18, unit: "Strip (15 tabs)", mrp: 142.50, cost_price: 98.00, gst_pct: 12, rack: "C-01-D", cold_chain: false, interactions: ["Furosemide", "Nifedipine", "Alcohol"] },
                { id: "MED-004", name: "Telma-H 40mg Tablet", generic: "Telmisartan (40mg) + Hydrochlorothiazide (12.5mg)", category: "Cardiovascular / BP", schedule: "Schedule H", manufacturer: "Glenmark Pharma", batch: "TLM-9912", expiry: dateOffsetDays(100), days_to_expiry: 100, stock: 95, unit: "Strip (15 tabs)", mrp: 268.00, cost_price: 185.00, gst_pct: 12, rack: "C-08-A", cold_chain: false, interactions: ["Lithium", "Potassium Supplements", "NSAIDs"] },
                { id: "MED-005", name: "Lantus Solostar Insulin Pen (100IU/ml)", generic: "Insulin Glargine (rDNA origin)", category: "Endocrine / Insulin", schedule: "Schedule G", manufacturer: "Sanofi India", batch: "LAN-5521", expiry: dateOffsetDays(315), days_to_expiry: 315, stock: 32, unit: "Pen (3ml)", mrp: 725.00, cost_price: 540.00, gst_pct: 5, rack: "FRIDGE-01 (2-8°C)", cold_chain: true, interactions: ["Beta Blockers", "Corticosteroids"] },
                { id: "MED-006", name: "Alprax 0.5mg Tablet", generic: "Alprazolam (0.5mg)", category: "Psychotropic / Sedative", schedule: "Schedule X / Narcotic", manufacturer: "Torrent Pharma", batch: "ALP-7703", expiry: dateOffsetDays(485), days_to_expiry: 485, stock: 60, unit: "Strip (15 tabs)", mrp: 78.00, cost_price: 45.00, gst_pct: 12, rack: "LOCKER-SECURE-A", cold_chain: false, interactions: ["Opioids", "Alcohol", "Fluconazole", "Cimetidine"] },
                { id: "MED-007", name: "Dolo 650 Tablet", generic: "Paracetamol (650mg)", category: "Analgesic / Antipyretic", schedule: "OTC", manufacturer: "Micro Labs", batch: "DOLO-1299", expiry: dateOffsetDays(710), days_to_expiry: 710, stock: 450, unit: "Strip (15 tabs)", mrp: 34.00, cost_price: 22.00, gst_pct: 12, rack: "A-01-A", cold_chain: false, interactions: ["Warfarin (high dose)", "Isoniazid"] },
                { id: "MED-008", name: "Montair-LC Tablet", generic: "Montelukast (10mg) + Levocetirizine (5mg)", category: "Antiallergic / Respiratory", schedule: "Schedule H", manufacturer: "Cipla Ltd", batch: "MLC-6610", expiry: dateOffsetDays(240), days_to_expiry: 240, stock: 120, unit: "Strip (10 tabs)", mrp: 215.00, cost_price: 140.00, gst_pct: 12, rack: "B-15-C", cold_chain: false, interactions: ["Phenobarbital", "Rifampicin"] },
                { id: "MED-009", name: "Electral WHO ORS Sachet", generic: "Oral Rehydration Salts IP", category: "Electrolyte / GI", schedule: "OTC", manufacturer: "FDC Ltd", batch: "ORS-2026-A", expiry: "2028-06-30", days_to_expiry: 600, stock: 580, unit: "Sachet (21.8g)", mrp: 22.00, cost_price: 14.50, gst_pct: 12, rack: "A-02-A", cold_chain: false, interactions: [] },
                { id: "MED-010", name: "Okacet (Cetirizine 10mg) Tablet", generic: "Cetirizine Hydrochloride (10mg)", category: "Antiallergic / Antihistamine", schedule: "OTC", manufacturer: "Cipla Ltd", batch: "OKA-4410", expiry: "2028-03-15", days_to_expiry: 520, stock: 470, unit: "Strip (10 tabs)", mrp: 21.00, cost_price: 12.00, gst_pct: 12, rack: "A-03-B", cold_chain: false, interactions: ["Alcohol", "CNS Depressants"] },
                { id: "MED-011", name: "Digene Acidity & Gas Relief Gel", generic: "Magnesium Hydroxide + Simethicone + Aluminium Hydroxide", category: "Antacid / GI", schedule: "OTC", manufacturer: "Abbott India", batch: "DIG-8820", expiry: "2027-11-30", days_to_expiry: 400, stock: 365, unit: "Bottle (200ml)", mrp: 148.00, cost_price: 102.00, gst_pct: 12, rack: "B-01-A", cold_chain: false, interactions: ["Tetracyclines", "Fluoroquinolones"], returnable_on_expiry: true, return_policy_note: "Supplier Credit Note Eligible" },
                { id: "MED-EXP-RET-01", name: "Pan-D Expired Returnable Lot", generic: "Pantoprazole (40mg) + Domperidone (30mg)", category: "Gastrointestinal", schedule: "Schedule H", manufacturer: "Alkem Laboratories", batch: "PD-EXP-24", expiry: dateOffsetDays(-15), days_to_expiry: -15, stock: 24, unit: "Strip (15 caps)", mrp: 195.00, cost_price: 135.00, gst_pct: 12, rack: "RET-BIN-01", cold_chain: false, interactions: [], returnable_on_expiry: true, return_policy_note: "Returnable to Supplier (Up to 60d post-expiry Credit Note)" },
                { id: "MED-EXP-NRET-01", name: "Mixtard Insulin Expired Lot", generic: "Human Insulin (30/70)", category: "Endocrine / Insulin", schedule: "Schedule G", manufacturer: "Novo Nordisk", batch: "INS-EXP-24", expiry: dateOffsetDays(-10), days_to_expiry: -10, stock: 22, unit: "Vial (10ml)", mrp: 165.00, cost_price: 120.00, gst_pct: 5, rack: "QUARANTINE-FRIDGE", cold_chain: true, interactions: [], returnable_on_expiry: false, return_policy_note: "Non-Returnable (Cold-Chain / Opened Vial Policy)" }
            ],
            patients: [
                { id: "PAT-1001", name: "Rajesh Sharma", age: 52, gender: "Male", phone: "+91 98765 43210", allergies: ["Penicillin", "Sulfa drugs"], chronic_conditions: ["Type 2 Diabetes", "Hypertension"], loyalty_points: 450, recent_doctor: "Dr. Vivek Mehra (MD Cardiology)" },
                { id: "PAT-1002", name: "Priya Verma", age: 34, gender: "Female", phone: "+91 98112 34567", allergies: ["Aspirin / NSAIDs"], chronic_conditions: ["Asthma", "GERD"], loyalty_points: 180, recent_doctor: "Dr. Sunita Rao (Pulmonologist)" },
                { id: "PAT-1003", name: "Harish Patel", age: 68, gender: "Male", phone: "+91 97234 56789", allergies: [], chronic_conditions: ["Chronic Kidney Disease", "Hypertension"], loyalty_points: 820, recent_doctor: "Dr. K. N. Joshi (Nephrologist)" }
            ],
            prescriptions: [
                {
                    rx_id: "RX-2026-089",
                    patient_name: "Rajesh Sharma",
                    patient_id: "PAT-1001",
                    doctor_name: "Dr. Vivek Mehra (Reg #DMC-44910)",
                    hospital: "Apex Heart & Multispeciality Clinic",
                    date: today,
                    status: "Verification Required",
                    items: [
                        { medicine: "Telma-H 40mg Tablet", dosage: "1 tab daily morning", qty: 30, duration: "30 Days" },
                        { medicine: "Glycomet-GP 2 Forte Tablet", dosage: "1 tab with breakfast", qty: 30, duration: "30 Days" },
                        { medicine: "Augmentin 625 Duo Tablet", dosage: "1 tab twice daily", qty: 10, duration: "5 Days" }
                    ],
                    notes: "Patient allergic to Penicillin. WARNING: Augmentin contains Amoxicillin (Penicillin group)!",
                    verified_by: null,
                    verified_at: null
                },
                {
                    rx_id: "RX-2026-090",
                    patient_name: "Priya Verma",
                    patient_id: "PAT-1002",
                    doctor_name: "Dr. Sunita Rao (Reg #KMC-11029)",
                    hospital: "City Chest Care Hospital",
                    date: today,
                    status: "Ready for Dispensing",
                    items: [
                        { medicine: "Montair-LC Tablet", dosage: "1 tab at bedtime", qty: 20, duration: "20 Days" },
                        { medicine: "Pan-D Capsule", dosage: "1 cap before food in morning", qty: 15, duration: "15 Days" }
                    ],
                    notes: "Standard seasonal allergy prescription.",
                    verified_by: null,
                    verified_at: null
                },
                {
                    rx_id: "RX-2026-091",
                    patient_name: "Harish Patel",
                    patient_id: "PAT-1003",
                    doctor_name: "Dr. K. N. Joshi (Reg #GMC-8823)",
                    hospital: "Kidney Care & Dialysis Institute",
                    date: dateOffsetDays(-1),
                    status: "Schedule X Approval Pending",
                    items: [
                        { medicine: "Alprax 0.5mg Tablet", dosage: "0.5 tab SOS for anxiety/insomnia", qty: 15, duration: "15 Days" },
                        { medicine: "Dolo 650 Tablet", dosage: "1 tab SOS for body ache/fever", qty: 15, duration: "As needed" }
                    ],
                    notes: "Requires Pharmacist Double-Signature & ID proof verification.",
                    verified_by: null,
                    verified_at: null
                }
            ],
            delivery_orders: [
                { order_id: "ORD-9901", patient_name: "Mrs. Anita Deshmukh", address: "Flat 402, Green Glen Heights, Sector 14, Navi Mumbai", phone: "+91 99881 22334", agent_name: "Ramesh Kumar (ID #DL-104)", status: "Out for Delivery", time_slot: "14:00 - 15:30", items_count: 4, cold_chain_pack: 1, amount: 1420.00, payment_status: "Prepaid (UPI)", otp: "4821" },
                { order_id: "ORD-9902", patient_name: "Sanjay Gupta", address: "B-12, Palm Springs Residency, Vashi", phone: "+91 98200 44556", agent_name: "Vikas Shinde (ID #DL-108)", status: "Packaging & Verification", time_slot: "15:00 - 16:30", items_count: 2, cold_chain_pack: 0, amount: 485.00, payment_status: "Cash on Delivery", otp: "4821" },
                { order_id: "ORD-9903", patient_name: "Kavita Nair", address: "Villa 9, Sea View Enclave, Nerul", phone: "+91 97690 11223", agent_name: "Auto-Assigning...", status: "Pending Dispatch", time_slot: "16:30 - 18:00", items_count: 5, cold_chain_pack: 1, amount: 2340.00, payment_status: "Prepaid (Card)", otp: "4821" }
            ],
            suppliers: [
                { id: "SUP-01", name: "MedLife Pharma Distributors", contact_person: "Suresh Menon", phone: "+91 98220 11223", email: "orders@medlife.com", gstin: "27AABCM1234F1Z5", address: "Plot 14, MIDC Industrial Area, Mumbai", payment_terms: "30 Days Net" },
                { id: "SUP-02", name: "Apex Healthcare Supply Co.", contact_person: "Rajeev Khanna", phone: "+91 98110 55443", email: "supply@apexhealth.in", gstin: "27AACCA9988G2Z1", address: "Unit 5, Pharma Logistics Park, Bhiwandi", payment_terms: "15 Days Net" },
                { id: "SUP-03", name: "ColdChain Vaccines India", contact_person: "Dr. Arvind Nair", phone: "+91 97690 44332", email: "logistics@coldchain.com", gstin: "27AABCC7744D1Z9", address: "Cold Hub 2, Vashi Cold Storage, Navi Mumbai", payment_terms: "Immediate (UPI/NEFT)" }
            ],
            purchase_orders: [
                { po_id: "PO-2026-881", date: dateOffsetDays(-5), supplier_name: "MedLife Pharma Distributors", status: "Goods Received", items: [{ medicine: "Augmentin 625 Duo", qty: 100, rate: 148.00 }, { medicine: "Pan-D Capsule", qty: 150, rate: 135.00 }], total_amount: 35050.00, received_date: dateOffsetDays(-3), created_by: "Vikram Rathore" },
                { po_id: "PO-2026-882", date: dateOffsetDays(-2), supplier_name: "ColdChain Vaccines India", status: "Pending Delivery", items: [{ medicine: "Lantus Solostar Insulin Pen", qty: 50, rate: 540.00 }], total_amount: 27000.00, received_date: null, created_by: "Vikram Rathore" }
            ],
            consignment_batches: [
                { id: 1, po_id: "PO-2026-901", supplier_name: "MedLife Pharma Distributors", medicine_id: "MED-001", medicine_name: "Augmentin 625 Duo Tablet", batch_no: "AUG-2025-09", received_date: dateOffsetDays(-5), received_qty: 100, cost_price: 10.0, selling_price: 100.0, units_sold: 50, units_paid: 0, total_paid: 0.0, status: "Active", created_at: nowStr },
                { id: 2, po_id: "PO-2026-881", supplier_name: "Apex Healthcare Supply Co.", medicine_id: "MED-002", medicine_name: "Pan-D Capsule", batch_no: "PAND-883", received_date: dateOffsetDays(-5), received_qty: 150, cost_price: 135.0, selling_price: 199.0, units_sold: 40, units_paid: 0, total_paid: 0.0, status: "Active", created_at: nowStr },
                { id: 3, po_id: "PO-2026-882", supplier_name: "ColdChain Vaccines India", medicine_id: "MED-005", medicine_name: "Lantus Solostar Insulin Pen", batch_no: "LAN-4401", received_date: dateOffsetDays(-5), received_qty: 50, cost_price: 540.0, selling_price: 685.0, units_sold: 15, units_paid: 0, total_paid: 0.0, status: "Active", created_at: nowStr }
            ],
            supplier_payouts: [],
            narcotic_register: [
                { id: 1, timestamp: dateOffsetHours(-24), rx_id: "RX-2026-077", patient_name: "Suresh Mehta", patient_phone: "+91 98200 12345", doctor_name: "Dr. K. N. Joshi", doctor_reg_no: "GMC-8823", medicine_name: "Alprax 0.5mg Tablet", batch_no: "ALP-7703", quantity: 10, pharmacist_name: "Pooja Sharma, R.Ph", pharmacist_reg_no: "PH-MH-44102", auth_pin_verified: 1 }
            ],
            temperature_logs: tempLogs,
            refill_schedules: [
                { id: "RF-101", patient_name: "Rajesh Sharma", patient_phone: "+91 98765 43210", medicine_name: "Telma-H 40mg Tablet", last_dispensed: dateOffsetDays(-25), next_due_date: dateOffsetDays(5), status: "Due Soon" },
                { id: "RF-102", patient_name: "Priya Verma", patient_phone: "+91 98112 34567", medicine_name: "Montair-LC Tablet", last_dispensed: dateOffsetDays(-28), next_due_date: dateOffsetDays(2), status: "Due Soon" }
            ],
            adr_reports: [
                { adr_id: "ADR-2026-001", timestamp: dateOffsetHours(-48), patient_name: "Rajesh Sharma", patient_id: "PAT-1001", medicine_name: "Augmentin 625 Duo Tablet", batch_no: "AUG-2025-09", severity: "Severe", causality: "Probable", reaction_desc: "Maculopapular rash and urticaria reported within 2 hours of amoxicillin exposure.", action_taken: "Discontinued drug; physician alerted for non-beta-lactam macrolide alternative.", outcome: "Recovering", reported_by: "Pooja Sharma, R.Ph", status: "Logged & Reported to PvPI" },
                { adr_id: "ADR-2026-002", timestamp: dateOffsetHours(-48), patient_name: "Priya Verma", patient_id: "PAT-1002", medicine_name: "Telma-H 40mg Tablet", batch_no: "TLM-9912", severity: "Mild", causality: "Possible", reaction_desc: "Mild postural dizziness and dry cough noted during morning antihypertensive check-in.", action_taken: "Counseled on slow posture changes; scheduled BP & electrolyte review with physician.", outcome: "Recovered", reported_by: "Pooja Sharma, R.Ph", status: "Resolved & Closed" }
            ],
            clinical_interventions: [
                { intervention_id: "INT-2026-001", timestamp: dateOffsetHours(-24), patient_name: "Rajesh Sharma", patient_phone: "+91 98765 43210", intervention_type: "Allergy Intervention", rx_id: "RX-2026-089", medicine_involved: "Augmentin 625 Duo Tablet", clinical_finding: "Penicillin allergy documented in patient EHR conflicts with Amoxicillin/Clavulanate.", recommendation_action: "Flagged Rx for physician substitution to Azithromycin 500mg.", physician_notified: "Dr. Vivek Mehra", outcome_status: "Accepted & Implemented", pharmacist_name: "Pooja Sharma, R.Ph" },
                { intervention_id: "INT-2026-002", timestamp: dateOffsetHours(-24), patient_name: "Harish Patel", patient_phone: "+91 97234 56789", intervention_type: "Renal Dose Review", rx_id: "RX-2026-091", medicine_involved: "Dolo 650 Tablet", clinical_finding: "Stage 3 CKD (CrCl 42 mL/min); avoid nephrotoxic NSAIDs for analgesia.", recommendation_action: "Counseled on paracetamol max 2g/day ceiling and renal hydration precautions.", physician_notified: "Dr. K. N. Joshi", outcome_status: "Accepted & Implemented", pharmacist_name: "Pooja Sharma, R.Ph" },
                { intervention_id: "INT-2026-003", timestamp: dateOffsetHours(-24), patient_name: "Priya Verma", patient_phone: "+91 98112 34567", intervention_type: "PPR 2015 Patient Counseling", rx_id: "RX-2026-090", medicine_involved: "Pan-D Capsule & Montair-LC", clinical_finding: "Reviewed administration timing and asthma trigger avoidance during refill pickup.", recommendation_action: "Instructed 30-min pre-breakfast Pan-D dosing and bedtime Montair-LC adherence.", physician_notified: "", outcome_status: "Completed & Documented", pharmacist_name: "Pooja Sharma, R.Ph" }
            ],
            invoices: [
                {
                    invoice_id: "INV-2026-1001",
                    timestamp: `${today} 10:15:00`,
                    patient_name: "Rajesh Sharma",
                    cashier_name: "Amit Deshmukh",
                    payment_method: "UPI / QR",
                    subtotal: 416.00,
                    gst_amount: 49.92,
                    total_amount: 465.92,
                    items: [
                        { med_id: "MED-004", name: "Telma-H 40mg Tablet", batch: "TLM-9912", qty: 1, rate: 268.00, amount: 268.00 },
                        { med_id: "MED-002", name: "Pan-D Capsule", batch: "PAND-883", qty: 1, rate: 199.00, amount: 199.00 }
                    ]
                },
                {
                    invoice_id: "INV-2026-1002",
                    timestamp: `${today} 11:42:00`,
                    patient_name: "Priya Verma",
                    cashier_name: "Amit Deshmukh",
                    payment_method: "Cash",
                    subtotal: 222.32,
                    gst_amount: 26.68,
                    total_amount: 249.00,
                    items: [
                        { med_id: "MED-008", name: "Montair-LC Tablet", batch: "MLC-6610", qty: 1, rate: 215.00, amount: 215.00 },
                        { med_id: "MED-007", name: "Dolo 650 Tablet", batch: "DOLO-1299", qty: 1, rate: 34.00, amount: 34.00 }
                    ]
                }
            ],
            z_reports: [],
            sales_returns: [],
            discount_campaigns: defaultDiscountCampaigns(),
            pharmacy_tenants: defaultPharmacyTenants(),
            bank_config: defaultBankConfig(),
            restock_budget: defaultRestockBudget(),
            staff_payroll: defaultStaffPayroll(),
            promise_orders: defaultPromiseOrders(),
            supplier_returns: defaultSupplierReturns(),
            reconciled_bank_refs: [],
            system_features: defaultSystemFeatures(),
            settings: defaultSettings(),
            audit_logs: [
                { id: 1, timestamp: nowStr, user_name: "System", role: "System", action: "System Initialized", details: "All enterprise web storage datasets verified and loaded.", level: "INFO" }
            ]
        };
    }

    function readRawDb() {
        try {
            if (typeof window !== "undefined" && window.localStorage) {
                const raw = window.localStorage.getItem(DB_KEY);
                if (raw) return JSON.parse(raw);
            }
        } catch (_err) {
            // Fallback to memory below
        }
        return memoryFallback;
    }

    function writeRawDb(db) {
        memoryFallback = db;
        try {
            if (typeof window !== "undefined" && window.localStorage) {
                window.localStorage.setItem(DB_KEY, JSON.stringify(db));
            }
        } catch (_err) {
            // Ignore storage quota errors cleanly
        }
    }

    function futureDate(daysAhead) {
        const d = new Date(Date.now() + daysAhead * 86400000);
        return d.toISOString().slice(0, 10);
    }

    function defaultDiscountCampaigns() {
        const nowStr = nowDateTime();
        return [
            {
                discount_id: "DSC-2026-001",
                title: "Wellness & OTC Preventive Care",
                scope: "CATEGORY",
                target_value: "OTC / Antiseptic",
                target_name: "OTC / Antiseptic",
                discount_pct: 10.0,
                approved_by: "Vikram Mehta (Store Admin)",
                approver_role: "Admin",
                reason: "Store Admin quarterly wellness promotion (excludes Schedule H/X drugs).",
                valid_until: futureDate(90),
                is_active: true,
                created_at: nowStr
            },
            {
                discount_id: "DSC-2026-002",
                title: "Chronic Care Relief — Telma-H",
                scope: "MEDICINE",
                target_value: "MED-004",
                target_name: "Telma-H 40mg Tablet",
                discount_pct: 8.0,
                approved_by: "Vikram Mehta (Store Admin)",
                approver_role: "Admin",
                reason: "Manufacturer pass-through savings approved for regular hypertensive refills.",
                valid_until: futureDate(45),
                is_active: true,
                created_at: nowStr
            },
            {
                discount_id: "DSC-2026-003",
                title: "Near-Expiry Clearance (< 120 Days)",
                scope: "NEAR_EXPIRY",
                target_value: "120",
                target_name: "Batches expiring within 120 days",
                discount_pct: 15.0,
                approved_by: "Vikram Mehta (Store Admin)",
                approver_role: "Admin",
                reason: "FEFO wastage prevention drive — review with Inventory & Store Admin before activating.",
                valid_until: futureDate(30),
                is_active: false,
                created_at: nowStr
            }
        ];
    }

    function defaultPharmacyTenants() {
        const nowStr = nowDateTime();
        return [
            {
                tenant_id: "PHM-001",
                pharmacy_name: "Apex Central Pharmacy",
                owner_name: "Dr. Rajesh Kulkarni",
                owner_phone: "9820011223",
                owner_email: "rajesh@apexcentral.in",
                city: "Navi Mumbai",
                drug_license: "MH-TZ2-441902",
                gstin: "27AABCS1429B1Z2",
                plan: "Enterprise Chain",
                monthly_fee: 9999.0,
                status: "Active",
                license_key: "TQM-APEX-9901-ENT",
                license_expiry: futureDate(365),
                max_terminals: 12,
                modules: ["admin", "pharmacist", "pos", "inventory", "delivery"],
                admin_username: "admin",
                support_notes: "Flagship primary terminal with full cold-chain & NDPS suite.",
                created_at: nowStr,
                last_sync: nowStr
            },
            {
                tenant_id: "PHM-002",
                pharmacy_name: "Sanjeevani Health & Meds",
                owner_name: "Ananya Deshpande",
                owner_phone: "9823045671",
                owner_email: "owner@sanjeevani.in",
                city: "Pune",
                drug_license: "MH-PU4-319204",
                gstin: "27AAECS7841C1Z9",
                plan: "Pro Clinical",
                monthly_fee: 4999.0,
                status: "Active",
                license_key: "TQM-SANJ-4821-PRO",
                license_expiry: futureDate(180),
                max_terminals: 6,
                modules: ["admin", "pharmacist", "pos", "inventory"],
                admin_username: "admin_sanjeevani",
                support_notes: "Annual billing cycle; requested QR + POS discount governance.",
                created_at: nowStr,
                last_sync: nowStr
            },
            {
                tenant_id: "PHM-003",
                pharmacy_name: "CarePlus Chemist & Druggist",
                owner_name: "Sandeep Joshi",
                owner_phone: "9892177889",
                owner_email: "careplus@chemist.in",
                city: "Thane",
                drug_license: "MH-TH1-208841",
                gstin: "27AABFC5102N1Z4",
                plan: "Starter",
                monthly_fee: 1999.0,
                status: "Trial",
                license_key: "TQM-CARE-2204-TRL",
                license_expiry: futureDate(14),
                max_terminals: 2,
                modules: ["pos", "inventory"],
                admin_username: "admin_careplus",
                support_notes: "14-day evaluation trial — follow up on Day 10 for Pro upgrade.",
                created_at: nowStr,
                last_sync: nowStr
            },
            {
                tenant_id: "PHM-004",
                pharmacy_name: "Lifeline 24x7 Pharmacy",
                owner_name: "Farhan Patel",
                owner_phone: "9825099812",
                owner_email: "farhan@lifeline24x7.in",
                city: "Surat",
                drug_license: "GJ-SR2-559103",
                gstin: "24AADFL9012M1Z8",
                plan: "Pro Clinical",
                monthly_fee: 4999.0,
                status: "Suspended",
                license_key: "TQM-LIFE-6618-PRO",
                license_expiry: futureDate(60),
                max_terminals: 5,
                modules: ["admin", "pharmacist", "pos", "inventory"],
                admin_username: "admin_lifeline",
                support_notes: "Temporarily suspended pending monthly invoice settlement.",
                created_at: nowStr,
                last_sync: nowStr
            }
        ];
    }

    function defaultBankConfig() {
        return {
            id: 1,
            account_holder: "Apex Central Pharmacy Pvt Ltd",
            bank_name: "HDFC Bank",
            account_number: "50200048192011",
            masked_account: "••••2011",
            ifsc_code: "HDFC0001248",
            upi_id: "apexpharmacy@hdfcbank",
            merchant_name: "Apex Central Pharmacy",
            branch_name: "Sector 15, Vashi, Navi Mumbai",
            updated_by: "Dr. Rajesh Kulkarni",
            updated_at: nowDateTime()
        };
    }

    function defaultRestockBudget() {
        const nowStr = nowDateTime();
        const cycle = new Date().toLocaleString("en-IN", { month: "long", year: "numeric" });
        return {
            allocated_limit: 150000.0,
            spent_amount: 24500.0,
            cycle_label: cycle,
            updated_by: "Dr. Rajesh Kulkarni",
            updated_at: nowStr,
            logs: [
                { log_id: "RBG-INIT-01", timestamp: nowStr, entry_type: "ALLOCATE", amount: 150000.0, note: `Monthly inventory restocking allowance approved for ${cycle}.`, actor: "Dr. Rajesh Kulkarni" },
                { log_id: "RBG-INIT-02", timestamp: nowStr, entry_type: "PO_SPEND", amount: 24500.0, note: "Initial GRN batch settlement deducted from restock allowance.", actor: "Vikram Rathore" }
            ]
        };
    }

    function defaultStaffPayroll() {
        const payMonth = todayDate().slice(0, 7);
        const todayIso = todayDate();
        return [
            { staff_id: "STF-01", staff_name: "Dr. Rajesh Kulkarni", role: "Admin", joining_date: "2022-04-01", base_salary: 72000.0, bonus_amount: 5000.0, bonus_note: "Quarterly Store Compliance Bonus", pay_month: payMonth, payment_status: "Paid", paid_date: todayIso, payment_mode: "Bank Transfer" },
            { staff_id: "STF-02", staff_name: "Pooja Sharma, R.Ph", role: "Pharmacist", joining_date: "2023-01-15", base_salary: 48000.0, bonus_amount: 3500.0, bonus_note: "CDSS Zero-Error Clinical Safety Incentive", pay_month: payMonth, payment_status: "Paid", paid_date: todayIso, payment_mode: "Bank Transfer" },
            { staff_id: "STF-03", staff_name: "Amit Deshmukh", role: "Cashier", joining_date: "2024-03-10", base_salary: 26000.0, bonus_amount: 2000.0, bonus_note: "Weekend Peak Counter Incentive", pay_month: payMonth, payment_status: "Unpaid", paid_date: "", payment_mode: "UPI" },
            { staff_id: "STF-04", staff_name: "Vikram Rathore", role: "Inventory Manager", joining_date: "2023-08-20", base_salary: 34000.0, bonus_amount: 2500.0, bonus_note: "Zero-Expired-Shrinkage Bonus", pay_month: payMonth, payment_status: "Unpaid", paid_date: "", payment_mode: "Bank Transfer" },
            { staff_id: "STF-05", staff_name: "Ramesh Kumar", role: "Delivery Agent", joining_date: "2025-02-01", base_salary: 21000.0, bonus_amount: 1500.0, bonus_note: "On-Time Cold-Chain Delivery Bonus", pay_month: payMonth, payment_status: "Unpaid", paid_date: "", payment_mode: "UPI" }
        ];
    }

    function defaultPromiseOrders() {
        const nowStr = nowDateTime();
        const todayIso = todayDate();
        return [
            { promise_id: "PRM-101", created_at: nowStr, customer_name: "Suresh Patil", customer_phone: "9820112233", medicine_name: "Rosuvastatin 20mg (Crestor)", qty: 2, expected_date: todayIso, notes: "Patient needs evening refill; notify via WhatsApp on arrival.", status: "Ordered", created_by: "Amit Deshmukh", whatsapp_notified: 0 },
            { promise_id: "PRM-102", created_at: nowStr, customer_name: "Anjali Verma", customer_phone: "9819445566", medicine_name: "Sitagliptin 50mg + Metformin", qty: 1, expected_date: todayIso, notes: "Out of stock at front counter during billing.", status: "Arrived", created_by: "Amit Deshmukh", whatsapp_notified: 0 }
        ];
    }

    function defaultSupplierReturns() {
        return [
            { return_id: "SRET-101", timestamp: nowDateTime(), med_id: "MED-004", medicine_name: "Atorvastatin 20mg Tablet", batch_no: "ATV-8802", supplier_name: "MedLife Pharma Distributors", qty_returned: 10, credit_value: 1450.0, reason: "Proactive 60-day near-expiry supplier exchange credit", processed_by: "Vikram Rathore" }
        ];
    }

    function hydrateTenant(t) {
        const copy = deepClone(t);
        if (!Array.isArray(copy.modules)) copy.modules = ["pos", "inventory", "admin"];
        const expMs = Date.parse(String(copy.license_expiry || "").slice(0, 10));
        const todayMs = Date.parse(todayDate());
        copy.days_remaining = Number.isFinite(expMs) && Number.isFinite(todayMs)
            ? Math.round((expMs - todayMs) / 86400000)
            : 0;
        return copy;
    }

    function getDb() {
        let db = readRawDb();
        if (!db || !Array.isArray(db.staff) || !Array.isArray(db.medicines)) {
            db = createSeedDb();
            writeRawDb(db);
        }
        if (!Array.isArray(db.sales_returns)) db.sales_returns = [];
        if (!Array.isArray(db.discount_campaigns)) db.discount_campaigns = defaultDiscountCampaigns();
        if (!Array.isArray(db.pharmacy_tenants)) db.pharmacy_tenants = defaultPharmacyTenants();
        if (!db.bank_config || typeof db.bank_config !== "object") db.bank_config = defaultBankConfig();
        if (!db.restock_budget || typeof db.restock_budget !== "object") db.restock_budget = defaultRestockBudget();
        if (!Array.isArray(db.staff_payroll)) db.staff_payroll = defaultStaffPayroll();
        if (!Array.isArray(db.promise_orders)) db.promise_orders = defaultPromiseOrders();
        if (!Array.isArray(db.supplier_returns)) db.supplier_returns = defaultSupplierReturns();
        if (!Array.isArray(db.reconciled_bank_refs)) db.reconciled_bank_refs = [];
        db.medicines.forEach((m) => {
            if (m.returnable_on_expiry === undefined) m.returnable_on_expiry = !m.cold_chain;
            if (!m.return_policy_note) {
                m.return_policy_note = m.returnable_on_expiry ? "Supplier Credit Note Eligible" : "Non-Returnable (Cold-Chain Biological)";
            }
        });
        return db;
    }

    function getStoredUser() {
        try {
            if (typeof window !== "undefined" && window.localStorage) {
                const raw = window.localStorage.getItem(USER_KEY);
                return raw ? JSON.parse(raw) : null;
            }
        } catch (_err) {}
        return null;
    }

    function setStoredUser(user) {
        try {
            if (typeof window !== "undefined" && window.localStorage) {
                if (user) window.localStorage.setItem(USER_KEY, JSON.stringify(user));
                else window.localStorage.removeItem(USER_KEY);
            }
        } catch (_err) {}
    }

    function appendAudit(db, action, details, user, level) {
        const nextId = db.audit_logs.reduce((acc, row) => Math.max(acc, Number(row.id) || 0), 0) + 1;
        db.audit_logs.unshift({
            id: nextId,
            timestamp: nowDateTime(),
            user_name: (user && user.name) || "Staff",
            role: (user && user.role) || "Staff",
            action: String(action || "Event"),
            details: String(details || ""),
            level: String(level || "INFO").toUpperCase()
        });
        if (db.audit_logs.length > 500) db.audit_logs.length = 500;
    }

    function isFeatureEnabled(db, key, fallbackVal) {
        const flag = (db.system_features || []).find((f) => f.feature_key === key);
        if (!flag) return fallbackVal !== undefined ? fallbackVal : true;
        return Boolean(flag.enabled);
    }

    function requireRoles(allowedRoles, msg) {
        const user = getStoredUser();
        if (user && !allowedRoles.includes(user.role)) {
            return { ok: false, user, err: msg || `Access Denied: Requires ${allowedRoles.join(" / ")}.` };
        }
        return { ok: true, user };
    }

    function computeConsignmentRows(db, supplierFilter) {
        const filterActive = supplierFilter && supplierFilter !== "ALL";
        const rows = (db.consignment_batches || [])
            .filter((b) => !filterActive || b.supplier_name === supplierFilter)
            .slice()
            .sort((a, b) => Number(b.id) - Number(a.id));

        return rows.map((b) => {
            const cost = Number(b.cost_price) || 0;
            const mrp = Number(b.selling_price) || 0;
            const sold = parseInt(b.units_sold, 10) || 0;
            const received = parseInt(b.received_qty, 10) || 0;
            const paid = Number(b.total_paid) || 0;
            const unit_margin = Number((mrp - cost).toFixed(2));
            const unsold_stock = Math.max(0, received - sold);
            const accrued_payable = Number((sold * cost).toFixed(2));
            const pharmacy_profit = Number((sold * unit_margin).toFixed(2));
            const gross_sales_val = Number((sold * mrp).toFixed(2));
            const balance_due = Number(Math.max(0, accrued_payable - paid).toFixed(2));
            return Object.assign({}, b, {
                unit_margin,
                unsold_stock,
                accrued_payable,
                pharmacy_profit,
                gross_sales_val,
                balance_due
            });
        });
    }

    function inwardConsignment(db, po, autoIncrementStock) {
        const poId = po.po_id;
        const supName = po.supplier_name || "Pharma Supplier";
        const recDate = po.received_date || po.date || todayDate();
        const ts = nowDateTime();
        const items = Array.isArray(po.items) ? po.items : [];
        let nextBatchId = db.consignment_batches.reduce((m, x) => Math.max(m, Number(x.id) || 0), 0) + 1;

        items.forEach((raw) => {
            const it = typeof raw === "string" ? { medicine: raw, qty: 10, rate: 0 } : (raw || {});
            let medName = it.medicine || it.name || it.med_name || "";
            const medIdHint = it.med_id || it.id || null;
            const qty = parseInt(it.qty, 10) || 0;
            let rate = Number(it.rate || it.cost_price || it.cost || 0) || 0;
            let customMrp = Number(it.selling_price || it.mrp || 0) || 0;

            let medRow = db.medicines.find((m) => (medIdHint && m.id === medIdHint) || (medName && m.name === medName) || (medName && m.id === medName));
            if (!medName && medRow) medName = medRow.name;
            if (!medName || qty <= 0) return;

            const dup = db.consignment_batches.find((b) => b.po_id === poId && (b.medicine_name === medName || (medIdHint && b.medicine_id === medIdHint)));
            if (dup) return;

            let medId, cp, mrp, batchNo;
            if (medRow) {
                medId = medRow.id;
                medName = medRow.name;
                mrp = customMrp > 0 ? customMrp : Number(medRow.mrp);
                cp = rate > 0 ? rate : Number(medRow.cost_price);
                batchNo = medRow.batch;
                if (autoIncrementStock !== false) {
                    medRow.stock = (parseInt(medRow.stock, 10) || 0) + qty;
                }
            } else {
                medId = medIdHint || `MED-${Math.floor(1000 + Math.random() * 9000)}`;
                cp = rate > 0 ? rate : 10.0;
                mrp = customMrp > 0 ? customMrp : Number((cp * 1.5).toFixed(2));
                batchNo = `BAT-${new Date().getMonth() + 1}${String(new Date().getFullYear()).slice(-2)}`;
                db.medicines.push({
                    id: medId,
                    name: medName,
                    generic: medName,
                    category: "General",
                    schedule: "OTC",
                    manufacturer: supName,
                    batch: batchNo,
                    expiry: dateOffsetDays(365),
                    days_to_expiry: 365,
                    stock: qty,
                    unit: "Strips",
                    mrp,
                    cost_price: cp,
                    gst_pct: 12.0,
                    rack: "Rack-A1",
                    cold_chain: false,
                    interactions: []
                });
            }

            db.consignment_batches.push({
                id: nextBatchId++,
                po_id: poId,
                supplier_name: supName,
                medicine_id: medId,
                medicine_name: medName,
                batch_no: batchNo,
                received_date: recDate,
                received_qty: qty,
                cost_price: cp,
                selling_price: mrp,
                units_sold: 0,
                units_paid: 0,
                total_paid: 0.0,
                status: "Active",
                created_at: ts
            });
        });
    }

    function compileZReport(db, targetDate) {
        const query = targetDate && String(targetDate).trim() ? String(targetDate).trim() : todayDate();
        const isAll = query.toLowerCase() === "all";
        const invoices = (db.invoices || [])
            .filter((inv) => isAll || String(inv.timestamp || "").startsWith(query))
            .slice()
            .sort((a, b) => String(b.timestamp || "").localeCompare(String(a.timestamp || "")));

        const total_bills = invoices.length;
        const gross_sales = invoices.reduce((s, inv) => s + (Number(inv.total_amount) || 0), 0);
        const total_gst = invoices.reduce((s, inv) => s + (Number(inv.gst_amount) || 0), 0);
        const net_sales = invoices.reduce((s, inv) => s + (Number(inv.subtotal) || 0), 0);
        const cgst = total_gst / 2;
        const sgst = total_gst / 2;

        const cashBills = invoices.filter((i) => String(i.payment_method || "").toLowerCase().includes("cash"));
        const upiBills = invoices.filter((i) => {
            const m = String(i.payment_method || "").toLowerCase();
            return m.includes("upi") || m.includes("qr");
        });
        const cardBills = invoices.filter((i) => String(i.payment_method || "").toLowerCase().includes("card"));
        const otherBills = invoices.filter((i) => !cashBills.includes(i) && !upiBills.includes(i) && !cardBills.includes(i));

        const sumAmt = (arr) => Number(arr.reduce((s, x) => s + (Number(x.total_amount) || 0), 0).toFixed(2));
        const cash_total = sumAmt(cashBills);
        const upi_total = sumAmt(upiBills);
        const card_total = sumAmt(cardBills);
        const other_total = sumAmt(otherBills);

        const closed_report = !isAll
            ? (db.z_reports || []).find((z) => z.report_date === query) || null
            : null;

        const returns = (db.sales_returns || []).filter((ret) => isAll || String(ret.timestamp || "").startsWith(query));
        const refund_count = returns.length;
        const total_refunds = Number(returns.reduce((s, r) => s + (Number(r.refund_amount) || 0), 0).toFixed(2));
        const net_revenue = Number(Math.max(0, gross_sales - total_refunds).toFixed(2));

        return {
            report_date: query,
            is_all_dates: isAll,
            total_bills,
            gross_sales: Number(gross_sales.toFixed(2)),
            net_sales: Number(net_sales.toFixed(2)),
            total_refunds,
            refund_count,
            net_revenue,
            total_gst: Number(total_gst.toFixed(2)),
            cgst: Number(cgst.toFixed(2)),
            sgst: Number(sgst.toFixed(2)),
            payment_breakdown: {
                Cash: { count: cashBills.length, total: cash_total },
                UPI: { count: upiBills.length, total: upi_total },
                Card: { count: cardBills.length, total: card_total },
                Other: { count: otherBills.length, total: other_total }
            },
            cash_total,
            upi_total,
            card_total,
            digital_total: Number((upi_total + card_total).toFixed(2)),
            invoices,
            is_closed: Boolean(closed_report),
            closed_report
        };
    }

    const Handlers = {
        login(username, password) {
            const u = String(username || "").trim();
            const p = String(password || "").trim();
            if (!u || !p) return { success: false, error: "Username and password are required." };
            const db = getDb();
            const staff = db.staff.find((s) => (s.username === u || s.id === u) && s.status === "Active");
            if (!staff || staff.password !== p) {
                return { success: false, error: "Invalid username or password. Please verify credentials." };
            }
            const userCopy = deepClone(staff);
            setStoredUser(userCopy);
            appendAudit(db, "User Login", `${userCopy.name} signed in to ${userCopy.role} web session.`, userCopy, "INFO");
            writeRawDb(db);
            return { success: true, user: userCopy, token: `local-${userCopy.id}-${Date.now()}` };
        },

        logout() {
            const user = getStoredUser();
            if (user) {
                const db = getDb();
                appendAudit(db, "User Sign Out", `${user.name} signed out cleanly.`, user, "INFO");
                writeRawDb(db);
            }
            setStoredUser(null);
            return { success: true };
        },

        get_current_user() {
            return getStoredUser();
        },

        switch_role(roleName) {
            const user = getStoredUser();
            if (!user) return { success: false, error: "Authentication required. Please sign in to a workstation first." };
            if (!["Admin", "Super Admin"].includes(user.role)) {
                return { success: false, error: `Access Denied: Station identity is locked to ${user.name} (${user.role}).` };
            }
            const roleMap = {
                "Admin": ["Admin", "Dr. Rajesh Kulkarni", "STF-01"],
                "Store Admin": ["Admin", "Dr. Rajesh Kulkarni", "STF-01"],
                "Pharmacist": ["Pharmacist", "Pooja Sharma, R.Ph", "STF-02"],
                "Cashier": ["Cashier", "Amit Deshmukh", "STF-03"],
                "Inventory Manager": ["Inventory Manager", "Vikram Rathore", "STF-04"],
                "Delivery Agent": ["Delivery Agent", "Ramesh Kumar", "STF-05"]
            };
            const target = roleMap[roleName];
            if (!target) return { success: false, error: `Unknown role persona: ${roleName}` };
            user.role = target[0];
            user.name = target[1];
            user.id = target[2];
            setStoredUser(user);
            const db = getDb();
            appendAudit(db, "Supervisor View Switched", `Admin switched workstation view to ${target[0]} for supervisor inspection.`, user, "INFO");
            writeRawDb(db);
            return { success: true, user };
        },

        get_active_sessions() {
            const user = getStoredUser() || { id: "STF-01", name: "Dr. Rajesh Kulkarni", role: "Admin" };
            const ts = nowDateTime();
            return [{
                session_id: "WEB-BROWSER-LOCAL",
                user_id: user.id,
                user_name: user.name,
                name: user.name,
                role: user.role,
                app_name: `${user.role} Web Terminal`,
                terminal_name: `${user.role} Web Terminal`,
                status: "Online",
                last_action: "Active",
                last_seen: ts,
                last_heartbeat: ts
            }];
        },

        init_db() {
            const check = requireRoles(["Admin", "Super Admin"], "Access Denied: Only Administrators can re-seed system data.");
            if (!check.ok) return { success: false, error: check.err };
            const existing = getDb();
            const fresh = createSeedDb();
            // Preserve custom invoices while ensuring seed catalog/features are present
            const existingInvIds = new Set((fresh.invoices || []).map((i) => i.invoice_id));
            (existing.invoices || []).forEach((inv) => {
                if (!existingInvIds.has(inv.invoice_id)) fresh.invoices.push(inv);
            });
            appendAudit(fresh, "Database Re-Seeded", "Verified and seeded default catalog, prescriptions, and system feature flags.", check.user, "WARN");
            writeRawDb(fresh);
            return { success: true };
        },

        get_system_features() {
            const db = getDb();
            return deepClone(db.system_features || []);
        },

        update_feature_flag(featureKey, enabled) {
            const check = requireRoles(["Super Admin"], "Access Denied: Only Super Admin can modify system feature flags.");
            if (!check.ok) return { success: false, error: check.err };
            const db = getDb();
            const flag = (db.system_features || []).find((f) => f.feature_key === featureKey);
            if (!flag) return { success: false, error: `Unknown feature flag: ${featureKey}` };
            flag.enabled = enabled ? 1 : 0;
            flag.updated_at = nowDateTime();
            appendAudit(db, "Feature Flag Updated", `${check.user ? check.user.name : "Super Admin"} set '${featureKey}' to ${enabled ? "ENABLED" : "DISABLED"}.`, check.user, "WARN");
            writeRawDb(db);
            return { success: true, feature_key: featureKey, enabled: Boolean(enabled) };
        },

        update_bulk_features(features) {
            const check = requireRoles(["Super Admin"], "Access Denied: Only Super Admin can modify system feature flags.");
            if (!check.ok) return { success: false, error: check.err };
            const db = getDb();
            const entries = Object.entries(features || {});
            entries.forEach(([key, val]) => {
                const flag = (db.system_features || []).find((f) => f.feature_key === key);
                if (flag) {
                    flag.enabled = val ? 1 : 0;
                    flag.updated_at = nowDateTime();
                }
            });
            appendAudit(db, "Bulk Features Updated", `Updated ${entries.length} system feature flags.`, check.user, "WARN");
            writeRawDb(db);
            return { success: true };
        },

        get_settings() {
            return deepClone(getDb().settings || defaultSettings());
        },

        get_system_settings() {
            return Handlers.get_settings();
        },

        save_settings(settingsData) {
            const check = requireRoles(["Admin", "Super Admin"], "Access Denied: Only Store Administrators can modify system configuration.");
            if (!check.ok) return { success: false, error: check.err };
            const db = getDb();
            const cur = db.settings || defaultSettings();
            if (settingsData && typeof settingsData === "object") {
                if (settingsData.store) Object.assign(cur.store, settingsData.store);
                if (settingsData.inventory) Object.assign(cur.inventory, settingsData.inventory);
                if (settingsData.receipt) Object.assign(cur.receipt, settingsData.receipt);
                if (settingsData.system) Object.assign(cur.system, settingsData.system);
            }
            db.settings = cur;
            appendAudit(db, "Settings Updated", "Updated store configuration and parameters.", check.user, "INFO");
            writeRawDb(db);
            return { success: true };
        },

        update_system_settings(settingsData) {
            return Handlers.save_settings(settingsData);
        },

        reset_settings() {
            const check = requireRoles(["Admin", "Super Admin"], "Access Denied: Only Store Administrators can reset system configuration.");
            if (!check.ok) return { success: false, error: check.err };
            const db = getDb();
            db.settings = defaultSettings();
            appendAudit(db, "Settings Reset", "Restored system configuration to out-of-the-box defaults.", check.user, "WARN");
            writeRawDb(db);
            return { success: true, settings: deepClone(db.settings) };
        },

        get_system_overview_stats() {
            const db = getDb();
            const serializedLen = JSON.stringify(db).length;
            const kb = Number((serializedLen / 1024).toFixed(1));
            return {
                db_path: "Browser LocalStorage (Standalone Web Edition)",
                db_size_kb: kb,
                db_size_mb: Number((kb / 1024).toFixed(2)),
                active_sessions: 1,
                table_counts: {
                    staff: db.staff.length,
                    medicines: db.medicines.length,
                    prescriptions: db.prescriptions.length,
                    invoices: db.invoices.length,
                    delivery_orders: db.delivery_orders.length,
                    patients: db.patients.length,
                    narcotic_register: db.narcotic_register.length,
                    purchase_orders: db.purchase_orders.length,
                    suppliers: db.suppliers.length,
                    temperature_logs: db.temperature_logs.length,
                    refill_schedules: db.refill_schedules.length,
                    z_reports: db.z_reports.length,
                    consignment_batches: db.consignment_batches.length,
                    supplier_payouts: db.supplier_payouts.length,
                    audit_logs: db.audit_logs.length,
                    system_features: db.system_features.length,
                    adr_reports: db.adr_reports.length,
                    clinical_interventions: db.clinical_interventions.length,
                    sales_returns: (db.sales_returns || []).length,
                    discount_campaigns: (db.discount_campaigns || []).length,
                    pharmacy_tenants: (db.pharmacy_tenants || []).length,
                    staff_payroll: (db.staff_payroll || []).length,
                    promise_orders: (db.promise_orders || []).length,
                    supplier_returns: (db.supplier_returns || []).length
                },
                server_time: nowDateTime()
            };
        },

        backup_database() {
            const check = requireRoles(["Admin", "Super Admin"], "Access Denied: Only Store Administrators can perform database backups.");
            if (!check.ok) return { success: false, error: check.err };
            const db = getDb();
            const filename = `tqmpharm_web_snapshot_${todayDate()}_${Date.now()}.json`;
            try {
                if (typeof document !== "undefined" && typeof Blob !== "undefined") {
                    const blob = new Blob([JSON.stringify(db, null, 2)], { type: "application/json;charset=utf-8;" });
                    const url = URL.createObjectURL(blob);
                    const a = document.createElement("a");
                    a.href = url;
                    a.download = filename;
                    document.body.appendChild(a);
                    a.click();
                    document.body.removeChild(a);
                    URL.revokeObjectURL(url);
                }
            } catch (_err) {}
            appendAudit(db, "Database Snapshot Backup", `Created downloadable browser snapshot (${filename}).`, check.user, "INFO");
            writeRawDb(db);
            return { success: true, path: `Browser Download: ${filename}` };
        },

        get_all_staff() {
            return deepClone(getDb().staff || []);
        },

        create_staff_user(staff_id, name, role, username, password, email, phone, branch) {
            const check = requireRoles(["Admin", "Super Admin"], "Access Denied: Only Store Administrators can manage staff accounts.");
            if (!check.ok) return { success: false, error: check.err };
            const db = getDb();
            if (!staff_id || !name || !username || !password) return { success: false, error: "Staff ID, name, username, and password are required." };
            if (hasUnsafeMarkup(name) || hasUnsafeMarkup(branch)) return { success: false, error: "Input contains disallowed markup characters." };
            if (db.staff.some((s) => s.id === staff_id || s.username === username)) {
                return { success: false, error: "Username or Staff ID already exists." };
            }
            db.staff.push({ id: staff_id, name, role, username, password, email: email || "", phone: phone || "", branch: branch || "Apex Central - Branch #01", status: "Active" });
            appendAudit(db, "Staff User Created", `Created staff account ${username} (${name}, Role: ${role}).`, check.user, "INFO");
            writeRawDb(db);
            return { success: true };
        },

        update_staff_user(staff_id, name, role, username, password, email, phone, branch, status = "Active") {
            const check = requireRoles(["Admin", "Super Admin"], "Access Denied: Only Store Administrators can manage staff accounts.");
            if (!check.ok) return { success: false, error: check.err };
            const db = getDb();
            const row = db.staff.find((s) => s.id === staff_id);
            if (!row) return { success: false, error: "Staff user not found." };
            if (db.staff.some((s) => s.id !== staff_id && s.username === username)) {
                return { success: false, error: "Username already exists." };
            }
            Object.assign(row, { name, role, username, password, email: email || "", phone: phone || "", branch: branch || row.branch, status: status || "Active" });
            appendAudit(db, "Staff User Updated", `Updated staff account ${username} (Status: ${row.status}).`, check.user, "INFO");
            writeRawDb(db);
            return { success: true };
        },

        delete_staff_user(staff_id) {
            const check = requireRoles(["Admin", "Super Admin"], "Access Denied: Only Store Administrators can delete staff accounts.");
            if (!check.ok) return { success: false, error: check.err };
            const sid = String(staff_id || "").trim();
            if (sid.toUpperCase() === "STF-00" || (check.user && check.user.id === sid)) {
                return { success: false, error: "Cannot delete the primary Super Admin or currently signed-in user." };
            }
            const db = getDb();
            const target = db.staff.find((s) => s.id === sid);
            if (!target || target.username === "superadmin") return { success: false, error: "Failed to delete user." };
            db.staff = db.staff.filter((s) => s.id !== sid);
            appendAudit(db, "Staff User Deleted", `Deleted staff user ID ${sid}.`, check.user, "WARN");
            writeRawDb(db);
            return { success: true };
        },

        get_all_medicines() {
            const meds = deepClone(getDb().medicines || []);
            meds.sort((a, b) => String(a.name).localeCompare(String(b.name)));
            return meds;
        },

        add_medicine(medData) {
            if (!medData || !medData.name || !medData.batch) return { success: false, error: "Medicine name and batch number are required." };
            if (hasUnsafeMarkup(medData.name) || hasUnsafeMarkup(medData.generic)) return { success: false, error: "Disallowed markup in medicine fields." };
            const db = getDb();
            const medId = (medData.id && String(medData.id).trim()) || `MED-${Date.now()}`;
            if (db.medicines.some((m) => m.id === medId)) return { success: false, error: `Medicine ID '${medId}' already exists.` };

            const expiryStr = medData.expiry || dateOffsetDays(365);
            const expMs = Date.parse(expiryStr);
            const daysLeft = Number.isFinite(expMs) ? Math.max(0, Math.round((expMs - Date.now()) / 86400000)) : 365;
            const mrp = Number(medData.mrp) || 0;
            const cp = Number(medData.cost_price) || Number((mrp * 0.7).toFixed(2));
            const newMed = {
                id: medId,
                name: String(medData.name).trim(),
                generic: String(medData.generic || medData.name).trim(),
                category: String(medData.category || "General").trim(),
                schedule: String(medData.schedule || "OTC").trim(),
                manufacturer: String(medData.manufacturer || "Standard Pharma").trim(),
                batch: String(medData.batch).trim(),
                expiry: expiryStr,
                days_to_expiry: medData.days_to_expiry !== undefined ? Number(medData.days_to_expiry) : daysLeft,
                stock: parseInt(medData.stock, 10) || 0,
                unit: String(medData.unit || "Strip (10 tabs)").trim(),
                mrp,
                cost_price: cp,
                gst_pct: Number(medData.gst_pct) || 12,
                rack: String(medData.rack || "A-01-A").trim(),
                cold_chain: Boolean(medData.cold_chain),
                interactions: Array.isArray(medData.interactions) ? medData.interactions : [],
                returnable_on_expiry: medData.returnable_on_expiry !== undefined ? Boolean(Number(medData.returnable_on_expiry)) : !Boolean(medData.cold_chain),
                return_policy_note: String(medData.return_policy_note || "").trim() || ((medData.returnable_on_expiry !== undefined ? Boolean(Number(medData.returnable_on_expiry)) : !Boolean(medData.cold_chain)) ? "Supplier Credit Note Eligible" : "Non-Returnable (Write-Off on Expiry)")
            };
            db.medicines.push(newMed);
            appendAudit(db, "Medicine Added", `Added ${newMed.name} (Batch: ${newMed.batch}, Stock: ${newMed.stock})`, getStoredUser(), "INFO");
            writeRawDb(db);
            return { success: true, id: medId };
        },

        update_medicine_stock(medId, delta) {
            const db = getDb();
            const d = parseInt(delta, 10);
            if (!Number.isFinite(d)) return { success: false, error: "Invalid stock delta." };
            const med = db.medicines.find((m) => m.id === medId);
            if (!med) return { success: false, error: `Medicine '${medId}' not found.` };
            if (med.stock + d < 0) return { success: false, error: `Insufficient stock for ${med.name} (Available: ${med.stock}).` };
            med.stock += d;
            appendAudit(db, "Stock Adjusted", `Adjusted medicine ${medId} by ${d >= 0 ? "+" : ""}${d} units.`, getStoredUser(), "INFO");
            writeRawDb(db);
            return { success: true };
        },

        delete_medicine(medId) {
            const check = requireRoles(["Admin", "Super Admin", "Inventory Manager", "Pharmacist"], "Access Denied: Only Inventory Managers, Clinical Pharmacists, and Administrators can delete items from catalog.");
            if (!check.ok) return { success: false, error: check.err };
            const db = getDb();
            const before = db.medicines.length;
            db.medicines = db.medicines.filter((m) => m.id !== medId);
            if (db.medicines.length === before) return { success: false, error: "Failed to delete medicine." };
            appendAudit(db, "Medicine Deleted", `Removed medicine ID ${medId} from catalog.`, check.user, "WARN");
            writeRawDb(db);
            return { success: true };
        },

        get_all_patients() {
            const pts = deepClone(getDb().patients || []);
            pts.sort((a, b) => String(a.name).localeCompare(String(b.name)));
            return pts;
        },

        add_patient(pData) {
            if (!pData || !pData.name || !pData.phone) return { success: false, error: "Patient name and phone are required." };
            const db = getDb();
            if (isFeatureEnabled(db, "policy.strict_phone_validation", true) && !isValidIndianMobile(pData.phone)) {
                return { success: false, error: "Please provide a valid 10-digit Indian mobile number starting with 6-9." };
            }
            const pId = (pData.id && String(pData.id).trim()) || `PAT-${Math.floor(1000 + Math.random() * 9000)}`;
            const toList = (val) => {
                if (Array.isArray(val)) return val.map((x) => String(x).trim()).filter(Boolean);
                return String(val || "").split(",").map((x) => x.trim()).filter(Boolean);
            };
            db.patients.push({
                id: pId,
                name: String(pData.name).trim(),
                age: parseInt(pData.age, 10) || 30,
                gender: String(pData.gender || "Other"),
                phone: String(pData.phone).trim(),
                allergies: toList(pData.allergies),
                chronic_conditions: toList(pData.chronic_conditions),
                loyalty_points: parseInt(pData.loyalty_points, 10) || 0,
                recent_doctor: String(pData.recent_doctor || "")
            });
            appendAudit(db, "Patient Registered", `Added patient ${pData.name} (Phone: ${pData.phone}).`, getStoredUser(), "INFO");
            writeRawDb(db);
            return { success: true, id: pId };
        },

        get_patient_by_phone(phone) {
            const target = normalizePhone10(phone);
            if (!target) return null;
            const db = getDb();
            const found = db.patients.find((p) => normalizePhone10(p.phone) === target || normalizePhone10(p.phone).endsWith(target));
            return found ? deepClone(found) : null;
        },

        get_all_prescriptions() {
            const rxs = deepClone(getDb().prescriptions || []);
            rxs.sort((a, b) => String(b.date || "").localeCompare(String(a.date || "")) || String(b.rx_id).localeCompare(String(a.rx_id)));
            return rxs;
        },

        add_prescription(rxData) {
            if (!rxData || !rxData.patient_name || !rxData.doctor_name) {
                return { success: false, error: "Patient name and prescribing doctor are required." };
            }
            const db = getDb();
            const rxId = (rxData.rx_id && String(rxData.rx_id).trim()) || `RX-2026-${Math.floor(Date.now() / 1000)}`;
            if (db.prescriptions.some((r) => r.rx_id === rxId)) return { success: false, error: "Prescription ID already exists." };
            let patientId = rxData.patient_id;
            if (!patientId) {
                const match = db.patients.find((p) => p.name.toLowerCase() === String(rxData.patient_name).trim().toLowerCase());
                patientId = match ? match.id : `PAT-${Math.floor(1000 + Math.random() * 9000)}`;
            }
            const items = (rxData.items || []).map((it) => typeof it === "string"
                ? { medicine: it, dosage: "1 tab daily", qty: 10, duration: "As directed" }
                : { medicine: it.medicine || it.name || "Medicine", dosage: it.dosage || "1 tab daily", qty: parseInt(it.qty, 10) || 10, duration: it.duration || "As directed" }
            );
            db.prescriptions.unshift({
                rx_id: rxId,
                patient_name: String(rxData.patient_name).trim(),
                patient_id: patientId,
                doctor_name: String(rxData.doctor_name).trim(),
                hospital: String(rxData.hospital || "Partner Clinic").trim(),
                date: String(rxData.date || todayDate()),
                status: String(rxData.status || "Verification Required"),
                items,
                notes: String(rxData.notes || ""),
                verified_by: rxData.verified_by || null,
                verified_at: rxData.verified_at || null
            });
            appendAudit(db, "Prescription Created", `New prescription ${rxId} for ${rxData.patient_name}.`, getStoredUser(), "INFO");
            writeRawDb(db);
            return { success: true, rx_id: rxId };
        },

        update_prescription_status(rxId, status, verifiedBy) {
            const db = getDb();
            const rx = db.prescriptions.find((r) => r.rx_id === rxId);
            if (!rx) return { success: false, error: "Failed to update prescription status." };
            const user = getStoredUser();
            const vBy = verifiedBy || (user && user.name) || "Pharmacist";
            rx.status = status;
            rx.verified_by = vBy;
            rx.verified_at = nowDateTime();
            appendAudit(db, "Prescription Status Updated", `${rxId} transitioned to '${status}' by ${vBy}.`, user, "INFO");
            writeRawDb(db);
            return { success: true };
        },

        issue_pharmacist_prescription(rxPayload) {
            const check = requireRoles(["Admin", "Super Admin", "Pharmacist"], "Access Denied: Only Clinical Pharmacists or Administrators can issue clinical prescriptions.");
            if (!check.ok) return { success: false, error: check.err };

            const p = rxPayload || {};
            const patientName = String(p.patient_name || "").trim();
            const patientPhone = String(p.patient_phone || "").trim();
            const mode = String(p.prescribe_mode || "OTC / Minor Ailment").trim();
            const indication = String(p.indication || "").trim();
            const collabDoc = String(p.collaborating_doctor || "").trim();
            const counsel = String(p.counseling_notes || "").trim();
            const items = Array.isArray(p.items) ? p.items : [];

            if (patientName.length < 2) return { success: false, error: "Patient name must be at least 2 characters." };
            if (indication.length < 3) return { success: false, error: "Clinical indication / symptom is required." };
            if (mode === "Collaborative Practice (CPA)" && collabDoc.length < 3) {
                return { success: false, error: "Collaborating physician name is required for CPA protocol." };
            }
            if (items.length === 0) return { success: false, error: "Select at least one medication." };

            const db = getDb();
            let patient = patientPhone ? Handlers.get_patient_by_phone(patientPhone) : null;
            if (!patient) {
                patient = db.patients.find((pt) => pt.name.toLowerCase() === patientName.toLowerCase()) || null;
            }

            for (const it of items) {
                const medLabel = String(it.medicine || it.name || "").trim();
                const medIdHint = it.med_id || it.id;
                const matched = db.medicines.find((m) => (medIdHint && m.id.toLowerCase() === String(medIdHint).toLowerCase()) || m.name.toLowerCase() === medLabel.toLowerCase() || m.name.toLowerCase().includes(medLabel.toLowerCase()));
                if (matched) {
                    const sched = String(matched.schedule || "").toLowerCase();
                    if (sched.includes("schedule x") || sched.includes("narcotic")) {
                        return { success: false, error: `'${matched.name}' is a Schedule X narcotic and requires an original RMP narcotic prescription with NDPS double sign-off.` };
                    }
                    if (mode === "OTC / Minor Ailment" && String(matched.schedule || "").trim().toUpperCase() !== "OTC") {
                        return { success: false, error: `'${matched.name}' (${matched.schedule}) cannot be prescribed under OTC / Minor Ailment protocol. Select an OTC medicine or use Collaborative Practice (CPA) mode with a co-signing physician.` };
                    }
                }
                if (patient && Array.isArray(patient.allergies)) {
                    const gen = ((matched && matched.generic) || "").toLowerCase();
                    const mName = ((matched && matched.name) || medLabel).toLowerCase();
                    for (const allergy of patient.allergies) {
                        const a = String(allergy).toLowerCase();
                        const conflict =
                            (a.includes("penicillin") && (gen.includes("amoxicillin") || gen.includes("penicillin") || mName.includes("augmentin"))) ||
                            ((a.includes("nsaid") || a.includes("aspirin")) && (gen.includes("ibuprofen") || gen.includes("diclofenac") || gen.includes("aspirin") || gen.includes("nsaid"))) ||
                            (a.includes("sulfa") && (gen.includes("sulfa") || gen.includes("sulfamethoxazole")));
                        if (conflict) {
                            return { success: false, error: `CDSS Contraindication: Patient ${patient.name} has a documented '${allergy}' allergy conflicting with '${medLabel}'.` };
                        }
                    }
                }
            }

            const pharmaName = p.pharmacist_name || (check.user && check.user.name) || "Clinical Pharmacist";
            const rxId = (p.rx_id && String(p.rx_id).trim()) || `RX-CP-${Math.floor(Date.now() / 1000)}`;
            const doctorName = mode === "Collaborative Practice (CPA)" ? `${collabDoc} (CPA w/ ${pharmaName})` : `${pharmaName} (OTC Triage Protocol)`;
            let notes = `[${mode}] Indication: ${indication}.`;
            if (counsel) notes += ` ${counsel}`;

            db.prescriptions.unshift({
                rx_id: rxId,
                patient_id: patient ? patient.id : `PAT-${Math.floor(1000 + Math.random() * 9000)}`,
                patient_name: patientName,
                doctor_name: doctorName,
                hospital: "TQM Clinical Pharmacy Desk",
                date: todayDate(),
                status: "Verified & Approved",
                items: items.map((it) => ({ medicine: it.medicine, dosage: it.dosage || "As directed", qty: parseInt(it.qty, 10) || 10, duration: it.duration || "As directed" })),
                notes,
                verified_by: pharmaName,
                verified_at: nowDateTime()
            });

            db.clinical_interventions.unshift({
                intervention_id: `INT-${Date.now()}`,
                timestamp: nowDateTime(),
                patient_name: patientName,
                patient_phone: patientPhone,
                intervention_type: mode,
                rx_id: rxId,
                medicine_involved: items.map((i) => i.medicine).join(", "),
                clinical_finding: indication,
                recommendation_action: counsel || "Pharmacist regimen issued & counseled",
                physician_notified: collabDoc,
                outcome_status: "Issued & Clinically Verified",
                pharmacist_name: pharmaName
            });

            appendAudit(db, "Pharmacist Rx Issued", `Issued ${rxId} (${mode}) for ${patientName} by ${pharmaName}.`, check.user, "INFO");
            writeRawDb(db);
            return { success: true, rx_id: rxId };
        },

        get_narcotic_records() {
            return deepClone(getDb().narcotic_register || []);
        },

        add_narcotic_record(recData) {
            const check = requireRoles(["Admin", "Super Admin", "Pharmacist"], "Access Denied: Schedule X NDPS dispensation requires a Registered Pharmacist.");
            if (!check.ok) return { success: false, error: check.err };
            const r = recData || {};
            if (!r.rx_id || !r.patient_name || !r.doctor_name || !r.medicine_name || !r.pharmacist_name) {
                return { success: false, error: "Complete Schedule X NDPS prescription and pharmacist details are required." };
            }
            const db = getDb();
            if (isFeatureEnabled(db, "policy.narcotic_doctor_reg", true) && !String(r.doctor_reg_no || "").trim()) {
                return { success: false, error: "Doctor Medical Council Registration No. is mandatory under active policy." };
            }
            const nextId = db.narcotic_register.reduce((m, x) => Math.max(m, Number(x.id) || 0), 0) + 1;
            db.narcotic_register.unshift({
                id: nextId,
                timestamp: nowDateTime(),
                rx_id: String(r.rx_id).trim(),
                patient_name: String(r.patient_name).trim(),
                patient_phone: String(r.patient_phone || "").trim(),
                doctor_name: String(r.doctor_name).trim(),
                doctor_reg_no: String(r.doctor_reg_no || "").trim(),
                medicine_name: String(r.medicine_name).trim(),
                batch_no: String(r.batch_no || "NDPS-01").trim(),
                quantity: parseInt(r.quantity, 10) || 1,
                pharmacist_name: String(r.pharmacist_name).trim(),
                pharmacist_reg_no: String(r.pharmacist_reg_no || "PH-MH-44102").trim(),
                auth_pin_verified: 1
            });
            appendAudit(db, "Narcotic Dispensed (Schedule X)", `Dispensed ${r.medicine_name} (Qty: ${r.quantity}) for ${r.patient_name}.`, check.user, "CRITICAL");
            writeRawDb(db);
            return { success: true };
        },

        get_refill_schedules() {
            return deepClone(getDb().refill_schedules || []);
        },

        update_refill_status(refillId, status) {
            const db = getDb();
            const row = db.refill_schedules.find((r) => r.id === refillId);
            if (!row) return { success: false };
            row.status = status;
            appendAudit(db, "Refill Status Updated", `Refill ${refillId} marked '${status}'.`, getStoredUser(), "INFO");
            writeRawDb(db);
            return { success: true };
        },

        get_adr_reports(limit = 100) {
            return deepClone((getDb().adr_reports || []).slice(0, limit));
        },

        add_adr_report(adrData) {
            const check = requireRoles(["Admin", "Super Admin", "Pharmacist"], "Access Denied: ADR reporting requires a Clinical Pharmacist or Administrator.");
            if (!check.ok) return { success: false, error: check.err };
            const a = adrData || {};
            if (!a.patient_name || !a.medicine_name || !a.reaction_desc || !a.action_taken) {
                return { success: false, error: "Patient, suspected drug, reaction description, and clinical action are required." };
            }
            const db = getDb();
            const adrId = (a.adr_id && String(a.adr_id).trim()) || `ADR-${Date.now()}`;
            const reportedBy = a.reported_by || (check.user && check.user.name) || "Clinical Pharmacist";
            db.adr_reports.unshift({
                adr_id: adrId,
                timestamp: nowDateTime(),
                patient_name: String(a.patient_name).trim(),
                patient_id: String(a.patient_id || "").trim(),
                medicine_name: String(a.medicine_name).trim(),
                batch_no: String(a.batch_no || "").trim(),
                severity: String(a.severity || "Moderate"),
                causality: String(a.causality || "Possible"),
                reaction_desc: String(a.reaction_desc).trim(),
                action_taken: String(a.action_taken).trim(),
                outcome: String(a.outcome || "Recovering"),
                reported_by: reportedBy,
                status: String(a.status || "Logged & Reported to PvPI")
            });
            appendAudit(db, "ADR Reported", `Logged ${a.severity || "Moderate"} ADR (${adrId}) for ${a.medicine_name} in ${a.patient_name}.`, check.user, (a.severity === "Severe" || a.severity === "Life-Threatening") ? "CRITICAL" : "WARN");
            writeRawDb(db);
            return { success: true, adr_id: adrId };
        },

        update_adr_status(adrId, status) {
            const check = requireRoles(["Admin", "Super Admin", "Pharmacist"], "Access Denied: Only Clinical Pharmacists or Administrators can update ADR reports.");
            if (!check.ok) return { success: false, error: check.err };
            const db = getDb();
            const row = db.adr_reports.find((r) => r.adr_id === adrId);
            if (!row) return { success: false, error: "ADR report not found." };
            row.status = status;
            appendAudit(db, "ADR Status Updated", `ADR ${adrId} marked '${status}'.`, check.user, "INFO");
            writeRawDb(db);
            return { success: true };
        },

        get_clinical_interventions(limit = 100) {
            return deepClone((getDb().clinical_interventions || []).slice(0, limit));
        },

        add_clinical_intervention(intData) {
            const check = requireRoles(["Admin", "Super Admin", "Pharmacist"], "Access Denied: Clinical interventions require a Clinical Pharmacist or Administrator.");
            if (!check.ok) return { success: false, error: check.err };
            const d = intData || {};
            if (!d.patient_name || !d.medicine_involved || !d.clinical_finding || !d.recommendation_action) {
                return { success: false, error: "Patient name, medicine involved, clinical finding, and recommendation are required." };
            }
            const db = getDb();
            const intId = (d.intervention_id && String(d.intervention_id).trim()) || `INT-${Date.now()}`;
            const pharmaName = d.pharmacist_name || (check.user && check.user.name) || "Clinical Pharmacist";
            db.clinical_interventions.unshift({
                intervention_id: intId,
                timestamp: nowDateTime(),
                patient_name: String(d.patient_name).trim(),
                patient_phone: String(d.patient_phone || "").trim(),
                intervention_type: String(d.intervention_type || "MTM Review"),
                rx_id: String(d.rx_id || "").trim(),
                medicine_involved: String(d.medicine_involved).trim(),
                clinical_finding: String(d.clinical_finding).trim(),
                recommendation_action: String(d.recommendation_action).trim(),
                physician_notified: String(d.physician_notified || "").trim(),
                outcome_status: String(d.outcome_status || "Accepted & Implemented"),
                pharmacist_name: pharmaName
            });
            appendAudit(db, "Clinical Intervention Logged", `${d.intervention_type || "MTM"} (${intId}) for ${d.patient_name}.`, check.user, "INFO");
            writeRawDb(db);
            return { success: true, intervention_id: intId };
        },

        create_invoice(invoiceData) {
            const inv = invoiceData || {};
            const items = Array.isArray(inv.items) ? inv.items : [];
            if (!inv.patient_name || items.length === 0) return { success: false, error: "Patient name and at least one bill item are required." };

            const db = getDb();
            const strictPhone = isFeatureEnabled(db, "policy.strict_phone_validation", true);
            const strictFefo = isFeatureEnabled(db, "policy.fefo_strict_block", true);
            if (strictPhone && inv.patient_phone && String(inv.patient_phone).trim() && !isValidIndianMobile(inv.patient_phone)) {
                return { success: false, error: "Customer phone must be a valid 10-digit Indian mobile number starting with 6-9." };
            }

            for (const it of items) {
                const medId = it.med_id || it.id;
                const qty = parseInt(it.qty, 10) || 1;
                const med = db.medicines.find((m) => m.id === medId);
                if (med) {
                    if (med.stock < qty) return { success: false, error: `Insufficient stock for ${med.name} (Available: ${med.stock}, Requested: ${qty}).` };
                    if (strictFefo && Number(med.days_to_expiry) <= 0) return { success: false, error: `Cannot dispense expired batch for ${med.name}.` };
                }
            }

            const invId = (inv.invoice_id && String(inv.invoice_id).trim()) || `INV-${Math.floor(Date.now() / 1000)}`;
            if (db.invoices.some((i) => i.invoice_id === invId)) return { success: false, error: "Invoice ID already exists." };

            const redeemed = parseInt(inv.loyalty_points_redeemed || 0, 10) || 0;
            let redeemPatient = null;
            if (redeemed > 0) {
                if (!inv.patient_phone || !String(inv.patient_phone).trim()) {
                    return { success: false, error: "Patient mobile number is required to redeem loyalty points." };
                }
                redeemPatient = db.patients.find((p) => normalizePhone10(p.phone) === normalizePhone10(inv.patient_phone));
                if (!redeemPatient) {
                    return { success: false, error: "Registered patient profile not found for loyalty redemption." };
                }
                const availPts = Number(redeemPatient.loyalty_points) || 0;
                if (redeemed > availPts) {
                    return { success: false, error: `Insufficient loyalty points (Available: ${availPts}, Requested: ${redeemed}).` };
                }
            }

            // Decrement stock & update consignment units_sold
            for (const it of items) {
                const medId = it.med_id || it.id;
                const medName = it.name || it.medicine;
                const qty = parseInt(it.qty, 10) || 1;
                const med = db.medicines.find((m) => m.id === medId);
                if (med) med.stock = Math.max(0, med.stock - qty);

                let rem = qty;
                for (const cb of db.consignment_batches) {
                    if ((cb.medicine_id === medId || cb.medicine_name === medName) && cb.received_qty > cb.units_sold) {
                        const take = Math.min(cb.received_qty - cb.units_sold, rem);
                        cb.units_sold += take;
                        rem -= take;
                        if (rem <= 0) break;
                    }
                }
            }

            if (redeemPatient && redeemed > 0) {
                redeemPatient.loyalty_points = Math.max(0, (Number(redeemPatient.loyalty_points) || 0) - redeemed);
            }

            const totalAmt = Number(inv.total_amount) || 0;
            db.invoices.unshift({
                invoice_id: invId,
                timestamp: inv.timestamp || nowDateTime(),
                patient_name: String(inv.patient_name).trim(),
                cashier_name: String(inv.cashier_name || "Cashier").trim(),
                payment_method: String(inv.payment_method || "Cash").trim(),
                subtotal: Number(inv.subtotal) || totalAmt,
                gst_amount: Number(inv.gst_amount) || 0,
                total_amount: totalAmt,
                discount_amount: Number(inv.discount_amount) || 0,
                loyalty_points_redeemed: redeemed,
                items: deepClone(items)
            });

            if (db.settings && db.settings.receipt && db.settings.receipt.enable_loyalty_points && inv.patient_phone) {
                const pts = Math.floor((totalAmt / 100) * (Number(db.settings.receipt.loyalty_rate) || 1));
                const pt = db.patients.find((p) => normalizePhone10(p.phone) === normalizePhone10(inv.patient_phone));
                if (pt && pts > 0) pt.loyalty_points = (Number(pt.loyalty_points) || 0) + pts;
            }

            appendAudit(db, "Invoice Generated", `Bill ${invId} (₹ ${totalAmt.toFixed(2)}, Method: ${inv.payment_method}) by ${inv.cashier_name || "Cashier"}.`, getStoredUser(), "INFO");
            writeRawDb(db);
            return { success: true, invoice_id: invId };
        },

        get_all_invoices(limit = 100) {
            return deepClone((getDb().invoices || []).slice(0, limit));
        },

        get_daily_z_report(targetDate) {
            return compileZReport(getDb(), targetDate);
        },

        close_and_save_z_report(zData) {
            const db = getDb();
            const z = zData || {};
            const user = getStoredUser();
            const zId = (z.z_report_id && String(z.z_report_id).trim()) || `Z-${todayDate().replace(/-/g, "")}-${Date.now().toString().slice(-4)}`;
            const record = {
                z_report_id: zId,
                report_date: z.report_date || todayDate(),
                generated_at: nowDateTime(),
                generated_by: user ? `${user.name} (${user.role})` : "Store Admin",
                opening_float: Number(z.opening_float) || 0,
                cash_sales: Number(z.cash_sales) || 0,
                cash_payouts: Number(z.cash_payouts) || 0,
                expected_cash: Number(z.expected_cash) || 0,
                actual_cash: Number(z.actual_cash) || 0,
                variance: Number(z.variance) || 0,
                upi_sales: Number(z.upi_sales) || 0,
                card_sales: Number(z.card_sales) || 0,
                total_sales: Number(z.total_sales) || 0,
                total_gst: Number(z.total_gst) || 0,
                cgst: Number(z.cgst) || (Number(z.total_gst) || 0) / 2,
                sgst: Number(z.sgst) || (Number(z.total_gst) || 0) / 2,
                total_bills: parseInt(z.total_bills, 10) || 0,
                status: "CLOSED & SIGNED",
                notes: String(z.notes || "")
            };
            const existingIdx = db.z_reports.findIndex((r) => r.z_report_id === zId);
            if (existingIdx >= 0) db.z_reports[existingIdx] = record;
            else db.z_reports.unshift(record);
            appendAudit(db, "Z-Report Closed", `End-of-day register closed (${zId}). Gross Sales: ₹${record.total_sales.toFixed(2)}.`, user, "INFO");
            writeRawDb(db);
            return { success: true, z_report_id: zId };
        },

        get_z_reports_history(limit = 50) {
            return deepClone((getDb().z_reports || []).slice(0, limit));
        },

        export_z_report_csv(targetDate) {
            const filename = `z_report_${targetDate || todayDate()}.csv`;
            return { success: true, filename, filepath: filename };
        },

        get_all_deliveries() {
            return deepClone(getDb().delivery_orders || []);
        },

        create_delivery_order(delivData) {
            const d = delivData || {};
            if (!d.patient_name || !d.address) return { success: false, error: "Patient name and delivery address are required." };
            const db = getDb();
            const orderId = (d.order_id && String(d.order_id).trim()) || `ORD-${Date.now().toString().slice(-6)}`;
            db.delivery_orders.unshift({
                order_id: orderId,
                patient_name: String(d.patient_name).trim(),
                address: String(d.address).trim(),
                phone: String(d.phone || d.patient_phone || "+91 98200 00000").trim(),
                agent_name: String(d.agent_name || "Ramesh Kumar").trim(),
                status: String(d.status || "Packaging & Verification"),
                time_slot: String(d.time_slot || "Standard Delivery (Today)"),
                items_count: parseInt(d.items_count, 10) || 1,
                cold_chain_pack: d.cold_chain_pack ? 1 : 0,
                amount: Number(d.amount) || 0,
                payment_status: String(d.payment_status || "Prepaid"),
                otp: String(d.otp || "4821")
            });
            appendAudit(db, "Delivery Created", `Order ${orderId} for ${d.patient_name}.`, getStoredUser(), "INFO");
            writeRawDb(db);
            return { success: true, order_id: orderId };
        },

        update_delivery_status(orderId, status) {
            const db = getDb();
            const ord = db.delivery_orders.find((o) => o.order_id === orderId);
            if (!ord) return { success: false, error: "Failed to update delivery status." };
            ord.status = status;
            appendAudit(db, "Delivery Status Updated", `Order ${orderId} marked as '${status}'.`, getStoredUser(), "INFO");
            writeRawDb(db);
            return { success: true };
        },

        get_all_suppliers() {
            const sups = deepClone(getDb().suppliers || []);
            sups.sort((a, b) => String(a.name).localeCompare(String(b.name)));
            return sups;
        },

        add_supplier(supData) {
            const check = requireRoles(["Admin", "Super Admin", "Inventory Manager", "Pharmacist"], "Access Denied: Only Inventory Managers, Clinical Pharmacists, and Administrators can add suppliers.");
            if (!check.ok) return { success: false, error: check.err };
            const s = supData || {};
            if (!s.name) return { success: false, error: "Supplier name is required." };
            const db = getDb();
            const id = (s.id && String(s.id).trim()) || `SUP-${Date.now().toString().slice(-4)}`;
            db.suppliers.push({
                id,
                name: String(s.name).trim(),
                contact_person: String(s.contact_person || ""),
                phone: String(s.phone || ""),
                email: String(s.email || ""),
                gstin: String(s.gstin || ""),
                address: String(s.address || ""),
                payment_terms: String(s.payment_terms || "30 Days Net")
            });
            appendAudit(db, "Supplier Added", `Registered supplier ${s.name}.`, check.user, "INFO");
            writeRawDb(db);
            return { success: true, id };
        },

        get_all_purchase_orders() {
            return deepClone(getDb().purchase_orders || []);
        },

        add_purchase_order(poData) {
            const p = poData || {};
            if (!p.supplier_name) return { success: false, error: "Supplier name is required." };
            const db = getDb();
            const poId = (p.po_id && String(p.po_id).trim()) || `PO-${Math.floor(Date.now() / 1000)}`;
            const status = String(p.status || "Pending Delivery");
            const date = String(p.date || todayDate());
            const recStatuses = ["Received & Added to Stock", "Goods Received", "Delivered", "Received & Stocked"];
            const isReceived = recStatuses.includes(status);
            const recDate = p.received_date || (isReceived ? date : null);

            const poRecord = {
                po_id: poId,
                date,
                supplier_name: String(p.supplier_name).trim(),
                status,
                items: deepClone(p.items || []),
                total_amount: Number(p.total_amount) || 0,
                received_date: recDate,
                created_by: String(p.created_by || (getStoredUser() && getStoredUser().name) || "Inventory Manager")
            };
            db.purchase_orders.unshift(poRecord);
            if (isReceived) inwardConsignment(db, poRecord, p.auto_increment_stock !== false);
            appendAudit(db, "PO Created", `Created ${poId} for supplier ${poRecord.supplier_name} (₹ ${poRecord.total_amount.toFixed(2)}).`, getStoredUser(), "INFO");
            writeRawDb(db);
            return { success: true, po_id: poId };
        },

        update_purchase_order_status(poId, status) {
            const db = getDb();
            const po = db.purchase_orders.find((x) => x.po_id === poId);
            if (!po) return { success: false };
            po.status = status;
            if (["Received & Added to Stock", "Goods Received", "Delivered", "Received & Stocked"].includes(status)) {
                po.received_date = po.received_date || todayDate();
                inwardConsignment(db, po, true);
            }
            writeRawDb(db);
            return { success: true };
        },

        record_goods_receipt(poId, receivedDate) {
            const db = getDb();
            const po = db.purchase_orders.find((x) => x.po_id === poId);
            if (!po) return { success: false, error: "Failed to mark goods received." };
            po.status = "Goods Received";
            po.received_date = receivedDate || todayDate();
            inwardConsignment(db, po, true);
            appendAudit(db, "Goods Received (Consignment)", `Marked ${poId} as delivered/received with pay-on-sale terms.`, getStoredUser(), "INFO");
            writeRawDb(db);
            return { success: true };
        },

        get_supplier_consignment_ledger(supplierName) {
            return computeConsignmentRows(getDb(), supplierName);
        },

        get_supplier_consignment_summary() {
            const ledger = computeConsignmentRows(getDb(), "ALL");
            return {
                total_inward_units: ledger.reduce((s, x) => s + (Number(x.received_qty) || 0), 0),
                total_units_sold: ledger.reduce((s, x) => s + (Number(x.units_sold) || 0), 0),
                total_unsold_units: ledger.reduce((s, x) => s + (Number(x.unsold_stock) || 0), 0),
                total_accrued_payable: Number(ledger.reduce((s, x) => s + (Number(x.accrued_payable) || 0), 0).toFixed(2)),
                total_profit_earned: Number(ledger.reduce((s, x) => s + (Number(x.pharmacy_profit) || 0), 0).toFixed(2)),
                total_gross_sales: Number(ledger.reduce((s, x) => s + (Number(x.gross_sales_val) || 0), 0).toFixed(2)),
                total_paid: Number(ledger.reduce((s, x) => s + (Number(x.total_paid) || 0), 0).toFixed(2)),
                total_balance_due: Number(ledger.reduce((s, x) => s + (Number(x.balance_due) || 0), 0).toFixed(2)),
                total_batches_count: ledger.length
            };
        },

        settle_supplier_payment(payoutData) {
            const d = payoutData || {};
            const db = getDb();
            const amountPaid = Number(d.amount_paid) || 0;
            if (!d.supplier_name || amountPaid <= 0) return { success: false, error: "Supplier name and positive payout amount are required." };
            const batchId = d.batch_id ? parseInt(d.batch_id, 10) : null;
            const unitsSettled = parseInt(d.units_settled, 10) || 0;

            if (batchId) {
                const b = db.consignment_batches.find((x) => Number(x.id) === batchId);
                if (!b) return { success: false, error: "Selected consignment batch does not exist." };
                const pendingDue = Math.max(0, Number(b.units_sold) * Number(b.cost_price) - Number(b.total_paid));
                if (amountPaid > pendingDue + 0.01) {
                    return { success: false, error: "Settlement amount exceeds pending balance due for this batch." };
                }
                b.total_paid = Number((Number(b.total_paid) + amountPaid).toFixed(2));
                b.units_paid = (parseInt(b.units_paid, 10) || 0) + unitsSettled;
                if (b.units_paid >= b.units_sold && b.units_sold >= b.received_qty) b.status = "Settled";
            } else {
                let rem = amountPaid;
                for (const b of db.consignment_batches) {
                    if (b.supplier_name === d.supplier_name && rem > 0) {
                        const due = Math.max(0, Number(b.units_sold) * Number(b.cost_price) - Number(b.total_paid));
                        if (due > 0) {
                            const pay = Math.min(rem, due);
                            b.total_paid = Number((Number(b.total_paid) + pay).toFixed(2));
                            rem -= pay;
                        }
                    }
                }
            }

            const user = getStoredUser();
            const payoutId = `PAY-${Date.now()}`;
            db.supplier_payouts.unshift({
                payout_id: payoutId,
                timestamp: nowDateTime(),
                supplier_name: d.supplier_name,
                po_id: d.po_id || "",
                medicine_name: d.medicine_name || "",
                units_settled: unitsSettled,
                rate: Number(d.rate) || 0,
                amount_paid: amountPaid,
                payment_mode: d.payment_mode || "NEFT Bank Transfer",
                reference_no: d.reference_no || "",
                notes: d.notes || "",
                paid_by: d.paid_by || (user && user.name) || "Staff"
            });
            appendAudit(db, "Supplier Payout Settled", `Paid ₹${amountPaid.toFixed(2)} to ${d.supplier_name}.`, user, "INFO");
            writeRawDb(db);
            return { success: true, payout_id: payoutId };
        },

        get_supplier_payouts(supplierName, limit = 100) {
            const db = getDb();
            const filterActive = supplierName && supplierName !== "ALL";
            return deepClone((db.supplier_payouts || []).filter((p) => !filterActive || p.supplier_name === supplierName).slice(0, limit));
        },

        get_temperature_logs(limit = 20) {
            return deepClone((getDb().temperature_logs || []).slice(0, limit));
        },

        add_temperature_log(sensorId, temp, status = "Optimal (2-8°C)") {
            const t = Number(temp);
            if (!sensorId || !Number.isFinite(t) || t < -50 || t > 60) return { success: false, error: "Invalid sensor or temperature." };
            const db = getDb();
            const nextId = db.temperature_logs.reduce((m, x) => Math.max(m, Number(x.id) || 0), 0) + 1;
            const breach = t < 2.0 || t > 8.0;
            db.temperature_logs.unshift({
                id: nextId,
                timestamp: nowDateTime(),
                sensor_id: String(sensorId).trim(),
                temperature: Number(t.toFixed(1)),
                status: String(status || (breach ? "BREACH ALERT (Out of Range)" : "Optimal (2-8°C)")),
                alert_triggered: breach ? 1 : 0
            });
            if (breach) {
                appendAudit(db, "Cold-Chain Breach Alert", `Sensor ${sensorId} registered ${t.toFixed(1)}°C.`, { name: "IoT Sensor", role: "System" }, "CRITICAL");
            }
            writeRawDb(db);
            return { success: true };
        },

        get_dashboard_analytics() {
            const db = getDb();
            const invoices = db.invoices || [];
            const meds = db.medicines || [];
            const rxs = db.prescriptions || [];
            const delivs = db.delivery_orders || [];
            const payment_breakdown = {};
            invoices.forEach((i) => {
                const k = i.payment_method || "Cash";
                if (!payment_breakdown[k]) payment_breakdown[k] = { count: 0, total: 0 };
                payment_breakdown[k].count += 1;
                payment_breakdown[k].total = Number((payment_breakdown[k].total + (Number(i.total_amount) || 0)).toFixed(2));
            });

            const returns = db.sales_returns || [];
            const gross_sales = Number(invoices.reduce((s, i) => s + (Number(i.total_amount) || 0), 0).toFixed(2));
            const total_refunds = Number(returns.reduce((s, r) => s + (Number(r.refund_amount) || 0), 0).toFixed(2));

            return {
                gross_sales,
                total_gst: Number(invoices.reduce((s, i) => s + (Number(i.gst_amount) || 0), 0).toFixed(2)),
                total_sales_count: invoices.length,
                total_refunds,
                refund_count: returns.length,
                net_revenue: Number(Math.max(0, gross_sales - total_refunds).toFixed(2)),
                payment_breakdown,
                total_meds: meds.length,
                low_stock_count: meds.filter((m) => Number(m.stock) <= 20).length,
                exp_soon_count: meds.filter((m) => Number(m.days_to_expiry) <= 90).length,
                total_rx: rxs.length,
                pending_rx: rxs.filter((r) => /Verification|Pending/i.test(r.status || "")).length,
                approved_rx: rxs.filter((r) => /Verified|Approved/i.test(r.status || "")).length,
                active_staff: 1,
                total_deliv: delivs.length,
                en_route_deliv: delivs.filter((d) => String(d.status || "").includes("Out for Delivery")).length,
                delivered_deliv: delivs.filter((d) => String(d.status || "").includes("Delivered")).length
            };
        },

        create_sales_return(returnData) {
            const check = requireRoles(["Admin", "Super Admin", "Pharmacist", "Cashier"], "Access Denied: Returns require Cashier, Pharmacist, or Admin privileges.");
            if (!check.ok) return { success: false, error: check.err };
            const r = returnData || {};
            const invId = String(r.invoice_id || "").trim();
            const reason = String(r.reason || "").trim();
            const method = String(r.refund_method || "Cash Refund").trim();
            const refundAmt = Number(r.refund_amount);
            const items = Array.isArray(r.items) ? r.items : [];
            const restocked = r.restocked !== undefined ? Boolean(r.restocked) : true;

            if (!invId) return { success: false, error: "Invoice ID is required." };
            if (reason.length < 3 || hasUnsafeMarkup(reason)) return { success: false, error: "Valid return reason (3+ chars) is required." };
            if (!Number.isFinite(refundAmt) || refundAmt <= 0) return { success: false, error: "Refund amount must be greater than 0." };
            if (items.length === 0) return { success: false, error: "At least one return item is required." };

            const db = getDb();
            const inv = (db.invoices || []).find((i) => i.invoice_id === invId);
            if (!inv) return { success: false, error: `Invoice '${invId}' not found.` };

            const alreadyRefunded = (db.sales_returns || [])
                .filter((x) => x.invoice_id === invId)
                .reduce((s, x) => s + (Number(x.refund_amount) || 0), 0);
            if (alreadyRefunded + refundAmt > (Number(inv.total_amount) || 0) + 0.01) {
                const rem = Math.max(0, (Number(inv.total_amount) || 0) - alreadyRefunded);
                return { success: false, error: `Refund amount (₹${refundAmt.toFixed(2)}) exceeds remaining refundable balance (₹${rem.toFixed(2)}) for ${invId}.` };
            }

            const returnId = (r.return_id && String(r.return_id).trim()) || `RET-${Date.now()}-${Math.floor(100 + Math.random() * 900)}`;
            const processedBy = r.processed_by || (check.user && check.user.name) || "Staff";
            db.sales_returns.unshift({
                return_id: returnId,
                timestamp: nowDateTime(),
                invoice_id: invId,
                patient_name: String(r.patient_name || inv.patient_name || "Counter Customer").trim(),
                reason,
                refund_method: method,
                refund_amount: Number(refundAmt.toFixed(2)),
                restocked,
                items: deepClone(items),
                processed_by: processedBy
            });

            if (restocked) {
                items.forEach((it) => {
                    const med = db.medicines.find((m) => m.id === it.med_id);
                    const qty = parseInt(it.qty, 10) || 0;
                    if (med && qty > 0 && Number(med.days_to_expiry) > 0) {
                        med.stock = (parseInt(med.stock, 10) || 0) + qty;
                    }
                });
            }

            appendAudit(db, "Sales Return Processed", `Issued ${returnId} for ${invId} (₹${refundAmt.toFixed(2)} via ${method}).`, check.user, "WARN");
            writeRawDb(db);
            return { success: true, return_id: returnId };
        },

        get_all_sales_returns(limit = 100) {
            return deepClone((getDb().sales_returns || []).slice(0, limit));
        },

        get_top_selling_medicines(limit = 6) {
            const db = getDb();
            const map = {};
            (db.invoices || []).forEach((inv) => {
                (inv.items || []).forEach((it) => {
                    const name = String(it.name || "Medicine").trim();
                    const qty = parseInt(it.qty, 10) || 1;
                    const amt = Number(it.amount !== undefined ? it.amount : (Number(it.rate) || 0) * qty) || 0;
                    if (!map[name]) map[name] = { name, qty_sold: 0, revenue: 0 };
                    map[name].qty_sold += qty;
                    map[name].revenue = Number((map[name].revenue + amt).toFixed(2));
                });
            });
            return Object.values(map)
                .sort((a, b) => (b.revenue - a.revenue) || (b.qty_sold - a.qty_sold))
                .slice(0, Math.max(1, parseInt(limit, 10) || 6));
        },

        get_notification_alerts() {
            const db = getDb();
            const th = Number((db.settings && db.settings.inventory && db.settings.inventory.low_stock_threshold) || 20);
            const alerts = [];

            (db.temperature_logs || []).slice(0, 5).forEach((t) => {
                const temp = Number(t.temperature);
                if (t.alert_triggered || temp < 2.0 || temp > 8.0) {
                    alerts.push({
                        id: `TEMP-${t.id}`,
                        severity: "CRITICAL",
                        category: "Cold Chain",
                        title: `Cold-Chain Excursion (${temp}°C)`,
                        detail: `Sensor ${t.sensor_id} at ${t.timestamp} (${t.status})`,
                        target_role: "Inventory Manager",
                        target_tab: "coldchain"
                    });
                }
            });

            (db.medicines || []).forEach((m) => {
                const days = Number(m.days_to_expiry);
                const stock = parseInt(m.stock, 10) || 0;
                if (days <= 0 && stock > 0) {
                    alerts.push({
                        id: `EXP-${m.id}`,
                        severity: "CRITICAL",
                        category: "Expired Batch",
                        title: `Expired Stock on Shelf: ${m.name}`,
                        detail: `Batch ${m.batch} expired (${m.expiry}) with ${stock} units remaining.`,
                        target_role: "Inventory Manager",
                        target_tab: "catalog"
                    });
                } else if (days > 0 && days <= 90 && stock > 0) {
                    alerts.push({
                        id: `NEAR-${m.id}`,
                        severity: "WARN",
                        category: "Near Expiry",
                        title: `Expiring in ${days}d: ${m.name}`,
                        detail: `Batch ${m.batch} (${stock} units) expires on ${m.expiry}.`,
                        target_role: "Inventory Manager",
                        target_tab: "catalog"
                    });
                }
                if (stock <= th) {
                    alerts.push({
                        id: `LOW-${m.id}`,
                        severity: "WARN",
                        category: "Low Stock",
                        title: `Low Stock Alert: ${m.name}`,
                        detail: `Only ${stock} units left (Safety threshold: ${th}).`,
                        target_role: "Inventory Manager",
                        target_tab: "catalog"
                    });
                }
            });

            (db.prescriptions || []).forEach((rx) => {
                if (/verification|pending/i.test(rx.status || "")) {
                    alerts.push({
                        id: `RX-${rx.rx_id}`,
                        severity: "WARN",
                        category: "Clinical Rx",
                        title: `Rx Review Pending: ${rx.rx_id}`,
                        detail: `${rx.patient_name} — ${rx.status}`,
                        target_role: "Pharmacist",
                        target_tab: "rxs"
                    });
                }
            });

            (db.refill_schedules || []).forEach((rf) => {
                if (/due/i.test(rf.status || "")) {
                    alerts.push({
                        id: `RF-${rf.id}`,
                        severity: "INFO",
                        category: "Refill Due",
                        title: `Refill Adherence Due: ${rf.patient_name}`,
                        detail: `${rf.medicine_name} due ${rf.next_due_date}`,
                        target_role: "Pharmacist",
                        target_tab: "refills"
                    });
                }
            });

            const rank = { CRITICAL: 0, WARN: 1, INFO: 2 };
            return alerts.sort((a, b) => (rank[a.severity] ?? 3) - (rank[b.severity] ?? 3));
        },

        generate_auto_reorder_po(threshold = null, supplierName = null) {
            const check = requireRoles(["Admin", "Super Admin", "Inventory Manager", "Pharmacist"], "Access Denied: Auto-reorder requires Inventory Manager, Pharmacist, or Admin clearance.");
            if (!check.ok) return { success: false, error: check.err };
            const db = getDb();
            const th = threshold !== null && threshold !== undefined && threshold !== ""
                ? parseInt(threshold, 10)
                : Number((db.settings && db.settings.inventory && db.settings.inventory.low_stock_threshold) || 20);
            if (!Number.isFinite(th) || th < 1 || th > 5000) return { success: false, error: "Reorder threshold must be between 1 and 5000." };

            const lowItems = (db.medicines || []).filter((m) => (parseInt(m.stock, 10) || 0) <= th);
            if (lowItems.length === 0) return { success: false, error: "All catalog SKUs are above the safety stock threshold." };

            const sup = (supplierName && String(supplierName).trim())
                || ((db.suppliers && db.suppliers[0] && db.suppliers[0].name) || "MedLife Pharma Distributors");
            let totalAmt = 0;
            const poItems = lowItems.map((m) => {
                const qty = Math.max(50, th * 3 - (parseInt(m.stock, 10) || 0));
                const rate = Number(m.cost_price || (Number(m.mrp || 50) * 0.7).toFixed(2));
                totalAmt += qty * rate;
                return { med_id: m.id, medicine: m.name, qty, rate: Number(rate.toFixed(2)) };
            });

            const poTotal = Number(totalAmt.toFixed(2));
            const rb = db.restock_budget || defaultRestockBudget();
            const alloc = Number(rb.allocated_limit || 0);
            const spent = Number(rb.spent_amount || 0);
            const remaining = Math.max(0, alloc - spent);
            if (alloc > 0 && poTotal > remaining) {
                return {
                    success: false,
                    error: `Restock Allowance Exceeded: Auto-Reorder PO total (₹${poTotal.toFixed(2)}) exceeds remaining Inventory allowance (₹${remaining.toFixed(2)}). Request a budget top-up from Store Admin HQ.`
                };
            }

            const poId = `PO-AUTO-${Date.now()}`;
            const createdBy = (check.user && check.user.name) || "Inventory Manager";
            db.purchase_orders.unshift({
                po_id: poId,
                date: todayDate(),
                supplier_name: sup,
                status: "Auto-Reorder Draft",
                items: poItems,
                total_amount: poTotal,
                received_date: null,
                created_by: createdBy
            });
            rb.spent_amount = Number((spent + poTotal).toFixed(2));
            rb.updated_at = nowDateTime();
            rb.logs = Array.isArray(rb.logs) ? rb.logs : [];
            rb.logs.unshift({
                log_id: `RBG-${Date.now().toString().slice(-6)}`,
                timestamp: nowDateTime(),
                entry_type: "PO_SPEND",
                amount: poTotal,
                note: `Restock Purchase Order ${poId} committed against allowance.`,
                actor: createdBy
            });
            db.restock_budget = rb;
            appendAudit(db, "Auto-Reorder PO Generated", `Generated ${poId} for ${poItems.length} low-stock SKUs (₹${poTotal.toFixed(2)}) -> ${sup}.`, check.user, "INFO");
            writeRawDb(db);
            return { success: true, po_id: poId, supplier_name: sup, items_count: poItems.length, total_amount: poTotal };
        },

        quarantine_expired_batch(medId, reason = "Expired Batch Write-Off") {
            const check = requireRoles(["Admin", "Super Admin", "Inventory Manager", "Pharmacist"], "Access Denied: Batch quarantine requires Inventory Manager, Pharmacist, or Admin clearance.");
            if (!check.ok) return { success: false, error: check.err };
            const rs = String(reason || "").trim();
            if (rs.length < 3 || hasUnsafeMarkup(rs)) return { success: false, error: "Quarantine reason must be at least 3 safe characters." };
            const db = getDb();
            const med = (db.medicines || []).find((m) => m.id === medId);
            if (!med) return { success: false, error: `Medicine '${medId}' not found.` };
            const removedUnits = parseInt(med.stock, 10) || 0;
            med.stock = 0;
            med.rack = "QUARANTINE";
            appendAudit(db, "Batch Quarantined", `Quarantined ${med.name} (${med.id}, Batch ${med.batch}); wrote off ${removedUnits} units. Reason: ${rs}.`, check.user, "WARN");
            writeRawDb(db);
            return { success: true, med_id: med.id, medicine_name: med.name, batch: med.batch, removed_units: removedUnits, reason: rs };
        },

        // --- 14. ADMIN-GOVERNED PHARMACY DISCOUNTS & OFFERS ---

        get_all_discounts(activeOnly = false) {
            const db = getDb();
            const list = Array.isArray(db.discount_campaigns) ? db.discount_campaigns : [];
            if (activeOnly) {
                const policyFlag = (db.system_features || []).find((f) => f.feature_key === "policy.allow_store_discounts");
                if (policyFlag && !policyFlag.enabled) return [];
                const today = todayDate();
                return deepClone(
                    list
                        .filter((d) => Boolean(d.is_active) && String(d.valid_until || "9999-12-31") >= today)
                        .sort((a, b) => (Number(b.discount_pct) || 0) - (Number(a.discount_pct) || 0))
                );
            }
            return deepClone(
                list.slice().sort((a, b) => (Number(Boolean(b.is_active)) - Number(Boolean(a.is_active))) || (Number(b.discount_pct) || 0) - (Number(a.discount_pct) || 0))
            );
        },

        create_discount_campaign(discountData) {
            const check = requireRoles(["Admin", "Store Admin", "Super Admin"], "Access Denied: Only Store Admin or Super Admin is authorized to decide and approve medicine discounts.");
            if (!check.ok) return { success: false, error: check.err };
            const payload = discountData && typeof discountData === "object" ? discountData : {};
            const title = String(payload.title || "").trim();
            if (title.length < 3 || hasUnsafeMarkup(title)) return { success: false, error: "Campaign title must be at least 3 safe characters." };

            const scope = String(payload.scope || "MEDICINE").trim().toUpperCase();
            if (!["ALL", "CATEGORY", "MEDICINE", "NEAR_EXPIRY"].includes(scope)) {
                return { success: false, error: "Discount scope must be ALL, CATEGORY, MEDICINE, or NEAR_EXPIRY." };
            }

            const pct = Number(payload.discount_pct);
            if (!Number.isFinite(pct) || pct < 0.5 || pct > 50) {
                return { success: false, error: "Discount percentage must be between 0.5% and 50%." };
            }

            const db = getDb();
            let targetValue = String(payload.target_value || "").trim();
            let targetName = String(payload.target_name || "").trim();

            if (scope === "ALL") {
                targetValue = "Store-Wide (Non-Schedule X)";
                targetName = targetName || "All OTC & Eligible Medicines";
            } else if (scope === "NEAR_EXPIRY") {
                const days = parseInt(targetValue || "120", 10);
                if (!Number.isFinite(days) || days < 1 || days > 365) return { success: false, error: "Near-expiry days must be 1..365." };
                targetValue = String(days);
                targetName = targetName || `Batches expiring within ${days} days`;
            } else if (scope === "MEDICINE") {
                const med = (db.medicines || []).find((m) => m.id === targetValue);
                if (!med) return { success: false, error: `Target medicine '${targetValue}' was not found in inventory.` };
                if (String(med.schedule || "").includes("Schedule X")) {
                    return { success: false, error: `Statutory Block: Discounts cannot be applied to Schedule X / Narcotic drug '${med.name}'.` };
                }
                targetName = targetName || med.name;
            } else if (scope === "CATEGORY") {
                if (targetValue.length < 2 || hasUnsafeMarkup(targetValue)) return { success: false, error: "Target category is required." };
                if (targetValue.toLowerCase().includes("schedule x")) {
                    return { success: false, error: "Statutory Block: Schedule X / Narcotic categories are ineligible for promotional discounts." };
                }
                targetName = targetName || targetValue;
            }

            const validUntil = String(payload.valid_until || futureDate(90)).trim();
            if (!/^\d{4}-\d{2}-\d{2}$/.test(validUntil)) return { success: false, error: "Valid until date must be YYYY-MM-DD." };

            const reason = String(payload.reason || "Store Admin Authorized Offer").trim();
            if (hasUnsafeMarkup(reason)) return { success: false, error: "Governance note contains unsafe characters." };

            const discountId = String(payload.discount_id || `DSC-${Date.now().toString().slice(-6)}`).trim();
            const approver = check.user ? check.user.name : "Store Admin";
            const approverRole = check.user ? check.user.role : "Admin";
            const record = {
                discount_id: discountId,
                title,
                scope,
                target_value: targetValue,
                target_name: targetName,
                discount_pct: Number(pct.toFixed(2)),
                approved_by: approver,
                approver_role: approverRole,
                reason,
                valid_until: validUntil,
                is_active: payload.is_active !== false,
                created_at: nowDateTime()
            };
            db.discount_campaigns = db.discount_campaigns || [];
            db.discount_campaigns.unshift(record);
            appendAudit(db, "Discount Campaign Authorized", `${approver} (${approverRole}) created ${record.discount_pct}% OFF [${scope}: ${targetName}] (${discountId}) until ${validUntil}.`, check.user, "INFO");
            writeRawDb(db);
            return { success: true, ...deepClone(record) };
        },

        toggle_discount_campaign(discountId, isActive) {
            const check = requireRoles(["Admin", "Store Admin", "Super Admin"], "Access Denied: Only Store Admin or Super Admin is authorized to decide and approve medicine discounts.");
            if (!check.ok) return { success: false, error: check.err };
            const db = getDb();
            const rec = (db.discount_campaigns || []).find((d) => d.discount_id === discountId);
            if (!rec) return { success: false, error: `Discount campaign '${discountId}' not found.` };
            rec.is_active = Boolean(isActive);
            appendAudit(db, "Discount Campaign Toggled", `${check.user ? check.user.name : "Store Admin"} set discount ${discountId} to ${rec.is_active ? "ACTIVE" : "PAUSED"}.`, check.user, rec.is_active ? "INFO" : "WARN");
            writeRawDb(db);
            return { success: true, discount_id: discountId, is_active: rec.is_active };
        },

        delete_discount_campaign(discountId) {
            const check = requireRoles(["Admin", "Store Admin", "Super Admin"], "Access Denied: Only Store Admin or Super Admin is authorized to decide and approve medicine discounts.");
            if (!check.ok) return { success: false, error: check.err };
            const db = getDb();
            const before = (db.discount_campaigns || []).length;
            db.discount_campaigns = (db.discount_campaigns || []).filter((d) => d.discount_id !== discountId);
            if (db.discount_campaigns.length === before) return { success: false, error: `Discount campaign '${discountId}' not found.` };
            appendAudit(db, "Discount Campaign Deleted", `${check.user ? check.user.name : "Store Admin"} deleted discount campaign ${discountId}.`, check.user, "WARN");
            writeRawDb(db);
            return { success: true, discount_id: discountId };
        },

        // --- 15. MULTI-PHARMACY SAAS & CLIENT LICENSE REGISTRY (SUPER ADMIN) ---

        get_all_tenants() {
            const db = getDb();
            const order = { Active: 1, Trial: 2, Suspended: 3, Expired: 4 };
            return (db.pharmacy_tenants || [])
                .map(hydrateTenant)
                .sort((a, b) => (order[a.status] || 9) - (order[b.status] || 9));
        },

        get_saas_network_summary() {
            const list = Handlers.get_all_tenants();
            const activeCount = list.filter((t) => t.status === "Active").length;
            const trialCount = list.filter((t) => t.status === "Trial").length;
            const suspendedCount = list.filter((t) => t.status === "Suspended" || t.status === "Expired").length;
            const expiringSoon = list.filter((t) => (t.status === "Active" || t.status === "Trial") && t.days_remaining >= 0 && t.days_remaining <= 30).length;
            const mrr = list.filter((t) => t.status === "Active").reduce((acc, t) => acc + (Number(t.monthly_fee) || 0), 0);
            return {
                total_tenants: list.length,
                active_count: activeCount,
                trial_count: trialCount,
                suspended_count: suspendedCount,
                expiring_soon_count: expiringSoon,
                monthly_recurring_revenue: Number(mrr.toFixed(2))
            };
        },

        create_tenant(tenantData) {
            const check = requireRoles(["Super Admin"], "Access Denied: Multi-pharmacy tenant provisioning requires Super Admin authority.");
            if (!check.ok) return { success: false, error: check.err };
            const p = tenantData && typeof tenantData === "object" ? tenantData : {};
            const name = String(p.pharmacy_name || "").trim();
            const owner = String(p.owner_name || "").trim();
            const phone = String(p.owner_phone || "").trim();
            const city = String(p.city || "").trim();
            const dl = String(p.drug_license || "").trim();
            if (name.length < 3 || hasUnsafeMarkup(name)) return { success: false, error: "Pharmacy name must be at least 3 safe characters." };
            if (owner.length < 2 || hasUnsafeMarkup(owner)) return { success: false, error: "Owner / Director name is required." };
            if (phone.length < 7 || hasUnsafeMarkup(phone)) return { success: false, error: "Valid owner contact phone is required." };
            if (city.length < 2 || hasUnsafeMarkup(city)) return { success: false, error: "City / Region is required." };
            if (dl.length < 3 || hasUnsafeMarkup(dl)) return { success: false, error: "Valid Drug License number is required." };

            const plan = ["Starter", "Pro Clinical", "Enterprise Chain"].includes(p.plan) ? p.plan : "Pro Clinical";
            const defaultFee = plan === "Starter" ? 1999 : (plan === "Enterprise Chain" ? 9999 : 4999);
            const fee = Number(p.monthly_fee !== undefined ? p.monthly_fee : defaultFee);
            if (!Number.isFinite(fee) || fee < 0 || fee > 500000) return { success: false, error: "Invalid monthly license fee." };

            const status = ["Active", "Trial", "Suspended", "Expired"].includes(p.status) ? p.status : "Active";
            const expiry = String(p.license_expiry || futureDate(status === "Trial" ? 14 : 365)).trim();
            if (!/^\d{4}-\d{2}-\d{2}$/.test(expiry)) return { success: false, error: "License expiry must be YYYY-MM-DD." };

            const maxTerms = Math.max(1, Math.min(200, parseInt(p.max_terminals || 5, 10) || 5));
            const modules = Array.isArray(p.modules) && p.modules.length > 0 ? p.modules.map(String) : ["admin", "pos", "inventory"];
            const db = getDb();
            const slug = name.replace(/[^a-zA-Z0-9]/g, "").toUpperCase().slice(0, 4).padEnd(4, "X");
            const randHex = Math.floor(1000 + Math.random() * 9000);
            const tenantId = String(p.tenant_id || `PHM-${randHex}`).trim();
            if ((db.pharmacy_tenants || []).some((t) => t.tenant_id === tenantId)) {
                return { success: false, error: `Tenant ID '${tenantId}' already exists.` };
            }
            const licenseKey = String(p.license_key || `TQM-${slug}-${randHex}-${plan.slice(0, 3).toUpperCase()}`).trim();
            const nowStr = nowDateTime();
            const rec = {
                tenant_id: tenantId,
                pharmacy_name: name,
                owner_name: owner,
                owner_phone: phone,
                owner_email: String(p.owner_email || "").trim(),
                city,
                drug_license: dl,
                gstin: String(p.gstin || "").trim(),
                plan,
                monthly_fee: Number(fee.toFixed(2)),
                status,
                license_key: licenseKey,
                license_expiry: expiry,
                max_terminals: maxTerms,
                modules,
                admin_username: String(p.admin_username || `admin_${slug.toLowerCase()}`).trim(),
                support_notes: String(p.support_notes || "").trim(),
                created_at: nowStr,
                last_sync: nowStr
            };
            db.pharmacy_tenants = db.pharmacy_tenants || [];
            db.pharmacy_tenants.unshift(rec);
            appendAudit(db, "Client Pharmacy Onboarded", `${check.user ? check.user.name : "Super Admin"} provisioned ${name} (${tenantId}, ${plan} @ ₹${rec.monthly_fee}/mo) with key ${licenseKey}.`, check.user, "INFO");
            writeRawDb(db);
            return { success: true, tenant: hydrateTenant(rec) };
        },

        update_tenant(tenantId, tenantData) {
            const check = requireRoles(["Super Admin"], "Access Denied: Multi-pharmacy tenant provisioning requires Super Admin authority.");
            if (!check.ok) return { success: false, error: check.err };
            const db = getDb();
            const idx = (db.pharmacy_tenants || []).findIndex((t) => t.tenant_id === tenantId);
            if (idx === -1) return { success: false, error: `Client pharmacy '${tenantId}' not found.` };
            const cur = db.pharmacy_tenants[idx];
            const p = tenantData && typeof tenantData === "object" ? tenantData : {};
            const next = {
                ...cur,
                pharmacy_name: p.pharmacy_name !== undefined ? String(p.pharmacy_name).trim() : cur.pharmacy_name,
                owner_name: p.owner_name !== undefined ? String(p.owner_name).trim() : cur.owner_name,
                owner_phone: p.owner_phone !== undefined ? String(p.owner_phone).trim() : cur.owner_phone,
                owner_email: p.owner_email !== undefined ? String(p.owner_email).trim() : cur.owner_email,
                city: p.city !== undefined ? String(p.city).trim() : cur.city,
                drug_license: p.drug_license !== undefined ? String(p.drug_license).trim() : cur.drug_license,
                gstin: p.gstin !== undefined ? String(p.gstin).trim() : cur.gstin,
                plan: ["Starter", "Pro Clinical", "Enterprise Chain"].includes(p.plan) ? p.plan : cur.plan,
                monthly_fee: p.monthly_fee !== undefined ? Number(p.monthly_fee) : cur.monthly_fee,
                status: ["Active", "Trial", "Suspended", "Expired"].includes(p.status) ? p.status : cur.status,
                license_expiry: p.license_expiry !== undefined ? String(p.license_expiry).trim() : cur.license_expiry,
                max_terminals: p.max_terminals !== undefined ? Math.max(1, Math.min(200, parseInt(p.max_terminals, 10) || cur.max_terminals)) : cur.max_terminals,
                modules: Array.isArray(p.modules) && p.modules.length > 0 ? p.modules.map(String) : cur.modules,
                admin_username: p.admin_username !== undefined ? String(p.admin_username).trim() : cur.admin_username,
                support_notes: p.support_notes !== undefined ? String(p.support_notes).trim() : cur.support_notes,
                last_sync: nowDateTime()
            };
            db.pharmacy_tenants[idx] = next;
            appendAudit(db, "Client Pharmacy Updated", `${check.user ? check.user.name : "Super Admin"} updated ${next.pharmacy_name} (${tenantId}): Plan=${next.plan}, Status=${next.status}.`, check.user, "INFO");
            writeRawDb(db);
            return { success: true, tenant: hydrateTenant(next) };
        },

        set_tenant_status(tenantId, status) {
            const check = requireRoles(["Super Admin"], "Access Denied: Multi-pharmacy tenant provisioning requires Super Admin authority.");
            if (!check.ok) return { success: false, error: check.err };
            if (!["Active", "Trial", "Suspended", "Expired"].includes(status)) {
                return { success: false, error: "Status must be Active, Trial, Suspended, or Expired." };
            }
            const db = getDb();
            const rec = (db.pharmacy_tenants || []).find((t) => t.tenant_id === tenantId);
            if (!rec) return { success: false, error: `Client pharmacy '${tenantId}' not found.` };
            rec.status = status;
            rec.last_sync = nowDateTime();
            appendAudit(db, "Client License Status Changed", `${check.user ? check.user.name : "Super Admin"} set client ${tenantId} status to ${status}.`, check.user, status === "Suspended" || status === "Expired" ? "WARN" : "INFO");
            writeRawDb(db);
            return { success: true, tenant_id: tenantId, status };
        },

        delete_tenant(tenantId) {
            const check = requireRoles(["Super Admin"], "Access Denied: Multi-pharmacy tenant provisioning requires Super Admin authority.");
            if (!check.ok) return { success: false, error: check.err };
            if (tenantId === "PHM-001") return { success: false, error: "Cannot delete primary flagship installation (PHM-001)." };
            const db = getDb();
            const before = (db.pharmacy_tenants || []).length;
            db.pharmacy_tenants = (db.pharmacy_tenants || []).filter((t) => t.tenant_id !== tenantId);
            if (db.pharmacy_tenants.length === before) return { success: false, error: `Client pharmacy '${tenantId}' not found.` };
            appendAudit(db, "Client Pharmacy Removed", `${check.user ? check.user.name : "Super Admin"} removed client pharmacy tenant ${tenantId}.`, check.user, "WARN");
            writeRawDb(db);
            return { success: true, tenant_id: tenantId };
        },

        // --- 16. STORE TREASURY: BANK/UPI SETUP, RESTOCK ALLOWANCE, PAYROLL & MONEY FLOW ---

        get_bank_config() {
            const db = getDb();
            const b = deepClone(db.bank_config || defaultBankConfig());
            const acc = String(b.account_number || "");
            b.masked_account = acc.length >= 4 ? `••••${acc.slice(-4)}` : acc;
            return b;
        },

        update_bank_config(data) {
            const check = requireRoles(["Admin", "Store Admin", "Super Admin"], "Access Denied: Only Store Admin or Super Admin can update receiving bank details.");
            if (!check.ok) return { success: false, error: check.err };
            const p = data && typeof data === "object" ? data : {};
            const holder = String(p.account_holder || "").trim();
            const bankName = String(p.bank_name || "").trim();
            const acc = String(p.account_number || "").replace(/\s+/g, "").trim();
            const ifsc = String(p.ifsc_code || "").trim().toUpperCase();
            const upi = String(p.upi_id || "").trim();
            const merchant = String(p.merchant_name || holder).trim();
            const branch = String(p.branch_name || "").trim();

            if (holder.length < 2 || hasUnsafeMarkup(holder)) return { success: false, error: "Account holder name is required." };
            if (bankName.length < 2 || hasUnsafeMarkup(bankName)) return { success: false, error: "Bank name is required." };
            if (!/^[A-Za-z0-9]{6,24}$/.test(acc)) return { success: false, error: "Account number must be 6-24 alphanumeric characters." };
            if (!/^[A-Z0-9]{4,20}$/.test(ifsc)) return { success: false, error: "IFSC code must be 4-20 alphanumeric characters." };
            if (upi.length < 5 || !upi.includes("@") || /\s/.test(upi) || hasUnsafeMarkup(upi)) return { success: false, error: "Valid UPI ID required (e.g. apexpharmacy@hdfcbank)." };

            const db = getDb();
            const actor = check.user ? check.user.name : "Store Admin";
            db.bank_config = {
                id: 1,
                account_holder: holder,
                bank_name: bankName,
                account_number: acc,
                masked_account: `••••${acc.slice(-4)}`,
                ifsc_code: ifsc,
                upi_id: upi,
                merchant_name: merchant,
                branch_name: branch,
                updated_by: actor,
                updated_at: nowDateTime()
            };
            appendAudit(db, "Bank & UPI Config Updated", `${actor} updated receiving bank (${bankName} ${db.bank_config.masked_account} • UPI: ${upi}).`, check.user, "WARN");
            writeRawDb(db);
            return { success: true, bank: deepClone(db.bank_config) };
        },

        get_restock_budget() {
            const db = getDb();
            const rb = deepClone(db.restock_budget || defaultRestockBudget());
            const alloc = Number(rb.allocated_limit || 0);
            const spent = Number(rb.spent_amount || 0);
            const remaining = Number(Math.max(0, alloc - spent).toFixed(2));
            const pct = alloc > 0 ? Number(Math.min(100, (spent / alloc) * 100).toFixed(1)) : 0;
            return {
                allocated_limit: Number(alloc.toFixed(2)),
                spent_amount: Number(spent.toFixed(2)),
                remaining_amount: remaining,
                utilization_pct: pct,
                cycle_label: rb.cycle_label || todayDate().slice(0, 7),
                updated_by: rb.updated_by || "Store Admin",
                updated_at: rb.updated_at || "",
                logs: Array.isArray(rb.logs) ? rb.logs.slice(0, 25) : []
            };
        },

        update_restock_budget(amount, mode = "set", note = "") {
            const check = requireRoles(["Admin", "Store Admin", "Super Admin"], "Access Denied: Only Store Admin or Super Admin can allocate Inventory restock allowance.");
            if (!check.ok) return { success: false, error: check.err };
            const val = Number(amount);
            if (!Number.isFinite(val) || val < 0 || val > 10000000) return { success: false, error: "Allowance amount must be between ₹0 and ₹1,00,00,000." };
            const cleanMode = String(mode || "set").trim().toLowerCase();
            if (!["set", "topup", "reset_spent"].includes(cleanMode)) return { success: false, error: "Invalid budget update mode." };

            const db = getDb();
            const rb = db.restock_budget || defaultRestockBudget();
            const actor = check.user ? check.user.name : "Store Admin";
            const cleanNote = String(note || "").trim();
            const nowStr = nowDateTime();
            let entryType = "ALLOCATE";
            let logNote = cleanNote;

            if (cleanMode === "topup") {
                rb.allocated_limit = Number((Number(rb.allocated_limit || 0) + val).toFixed(2));
                entryType = "TOPUP";
                logNote = logNote || `Added ₹${val.toFixed(2)} top-up to inventory restocking allowance.`;
            } else if (cleanMode === "reset_spent") {
                rb.allocated_limit = Number((val > 0 ? val : Number(rb.allocated_limit || 150000)).toFixed(2));
                rb.spent_amount = 0;
                entryType = "CYCLE_RESET";
                logNote = logNote || `Started fresh allowance cycle with ₹${rb.allocated_limit.toFixed(2)} limit.`;
            } else {
                rb.allocated_limit = Number(val.toFixed(2));
                logNote = logNote || `Store Admin set inventory restocking allowance to ₹${rb.allocated_limit.toFixed(2)}.`;
            }
            rb.updated_by = actor;
            rb.updated_at = nowStr;
            rb.logs = Array.isArray(rb.logs) ? rb.logs : [];
            rb.logs.unshift({
                log_id: `RBG-${Date.now().toString().slice(-6)}`,
                timestamp: nowStr,
                entry_type: entryType,
                amount: Number(val.toFixed(2)),
                note: logNote,
                actor
            });
            db.restock_budget = rb;
            appendAudit(db, "Restock Allowance Updated", `${actor} (${cleanMode}) set Inventory allowance limit to ₹${rb.allocated_limit.toFixed(2)}.`, check.user, "INFO");
            writeRawDb(db);
            return { success: true, budget: Handlers.get_restock_budget() };
        },

        get_all_payroll() {
            const check = requireRoles(["Admin", "Store Admin", "Super Admin"], "Access Denied: Only Store Admin can view payroll.");
            if (!check.ok) return [];
            const db = getDb();
            const payMonth = todayDate().slice(0, 7);
            const todayIso = todayDate();
            const roleDefaults = { "Admin": 72000, "Store Admin": 72000, "Pharmacist": 48000, "Inventory Manager": 34000, "Cashier": 26000, "Delivery Agent": 21000 };
            let changed = false;
            (db.staff || []).forEach((s) => {
                if (s.role === "Super Admin") return;
                if (!(db.staff_payroll || []).some((p) => p.staff_id === s.id)) {
                    db.staff_payroll.push({
                        staff_id: s.id,
                        staff_name: s.name,
                        role: s.role,
                        joining_date: todayIso,
                        base_salary: roleDefaults[s.role] || 25000,
                        bonus_amount: 0,
                        bonus_note: "",
                        pay_month: payMonth,
                        payment_status: "Unpaid",
                        paid_date: "",
                        payment_mode: "Bank Transfer"
                    });
                    changed = true;
                }
            });
            if (changed) writeRawDb(db);
            return deepClone((db.staff_payroll || []).map((p) => ({
                ...p,
                total_payable: Number((Number(p.base_salary || 0) + Number(p.bonus_amount || 0)).toFixed(2))
            })));
        },

        update_staff_payroll(staffId, data) {
            const check = requireRoles(["Admin", "Store Admin", "Super Admin"], "Access Denied: Only Store Admin or Super Admin can modify employee salaries or bonuses.");
            if (!check.ok) return { success: false, error: check.err };
            Handlers.get_all_payroll();
            const db = getDb();
            const rec = (db.staff_payroll || []).find((p) => p.staff_id === staffId);
            if (!rec) return { success: false, error: `Employee payroll record '${staffId}' not found.` };
            const p = data && typeof data === "object" ? data : {};
            const baseSal = Number(p.base_salary !== undefined ? p.base_salary : rec.base_salary);
            const bonus = Number(p.bonus_amount !== undefined ? p.bonus_amount : rec.bonus_amount);
            if (!Number.isFinite(baseSal) || baseSal < 0 || baseSal > 1000000) return { success: false, error: "Invalid base salary." };
            if (!Number.isFinite(bonus) || bonus < 0 || bonus > 500000) return { success: false, error: "Invalid bonus amount." };
            const joinDate = String(p.joining_date || rec.joining_date).trim();
            if (!/^\d{4}-\d{2}-\d{2}$/.test(joinDate)) return { success: false, error: "Joining date must be YYYY-MM-DD." };
            const mode = ["Bank Transfer", "UPI", "Cash", "Cheque"].includes(p.payment_mode) ? p.payment_mode : rec.payment_mode;

            rec.base_salary = Number(baseSal.toFixed(2));
            rec.bonus_amount = Number(bonus.toFixed(2));
            rec.bonus_note = String(p.bonus_note !== undefined ? p.bonus_note : rec.bonus_note).trim();
            rec.joining_date = joinDate;
            rec.payment_mode = mode;

            appendAudit(db, "Employee Payroll Updated", `${check.user ? check.user.name : "Store Admin"} updated ${rec.staff_name}: Base ₹${rec.base_salary} + Bonus ₹${rec.bonus_amount}.`, check.user, "INFO");
            writeRawDb(db);
            return { success: true, payroll: { ...deepClone(rec), total_payable: Number((rec.base_salary + rec.bonus_amount).toFixed(2)) } };
        },

        set_payroll_payment_status(staffId, status, paymentMode = null) {
            const check = requireRoles(["Admin", "Store Admin", "Super Admin"], "Access Denied: Only Store Admin or Super Admin can record salary disbursements.");
            if (!check.ok) return { success: false, error: check.err };
            if (!["Paid", "Unpaid"].includes(status)) return { success: false, error: "Payment status must be Paid or Unpaid." };
            const db = getDb();
            const rec = (db.staff_payroll || []).find((p) => p.staff_id === staffId);
            if (!rec) return { success: false, error: `Employee payroll record '${staffId}' not found.` };
            rec.payment_status = status;
            rec.paid_date = status === "Paid" ? todayDate() : "";
            if (paymentMode && ["Bank Transfer", "UPI", "Cash", "Cheque"].includes(paymentMode)) rec.payment_mode = paymentMode;
            const totalPay = Number((Number(rec.base_salary || 0) + Number(rec.bonus_amount || 0)).toFixed(2));
            appendAudit(db, status === "Paid" ? "Salary Payout Recorded" : "Salary Status Reverted", `${check.user ? check.user.name : "Store Admin"} marked ${rec.staff_name} salary ₹${totalPay.toFixed(2)} as ${status}.`, check.user, "INFO");
            writeRawDb(db);
            return { success: true, payroll: { ...deepClone(rec), total_payable: totalPay } };
        },

        get_money_flow_analysis() {
            const check = requireRoles(["Admin", "Store Admin", "Super Admin"], "Access Denied: Financial money-flow analytics require Store Admin or Super Admin clearance.");
            if (!check.ok) return { error: check.err };
            const db = getDb();
            const payroll = Handlers.get_all_payroll();
            const budget = Handlers.get_restock_budget();
            const invs = db.invoices || [];
            const rets = db.sales_returns || [];
            const payouts = db.supplier_payouts || [];

            const cashIn = invs.filter((i) => String(i.payment_method || "").toLowerCase().includes("cash")).reduce((a, b) => a + Number(b.total_amount || 0), 0);
            const upiIn = invs.filter((i) => /upi|qr/i.test(i.payment_method || "")).reduce((a, b) => a + Number(b.total_amount || 0), 0);
            const cardIn = invs.filter((i) => /card/i.test(i.payment_method || "")).reduce((a, b) => a + Number(b.total_amount || 0), 0);
            const totalSales = invs.reduce((a, b) => a + Number(b.total_amount || 0), 0);

            const refundsOut = rets.reduce((a, r) => a + Number(r.refund_amount || 0), 0);
            const payrollPaid = payroll.filter((p) => p.payment_status === "Paid").reduce((a, p) => a + Number(p.total_payable || 0), 0);
            const payrollPending = payroll.filter((p) => p.payment_status !== "Paid").reduce((a, p) => a + Number(p.total_payable || 0), 0);
            const bonusesTotal = payroll.reduce((a, p) => a + Number(p.bonus_amount || 0), 0);
            const supplierOut = payouts.reduce((a, s) => a + Number(s.amount_paid ?? s.amount ?? 0), 0);
            const restockOut = Number(budget.spent_amount || 0);
            const totalOutflow = Number((refundsOut + payrollPaid + supplierOut + restockOut).toFixed(2));
            const netCashFlow = Number((totalSales - totalOutflow).toFixed(2));
            const marginPct = totalSales > 0 ? Number(((netCashFlow / totalSales) * 100).toFixed(1)) : 0;

            const ledger = [];
            invs.slice(0, 25).forEach((i) => ledger.push({ timestamp: i.timestamp || "", category: "Sales Income", direction: "INFLOW", amount: Number(Number(i.total_amount || 0).toFixed(2)), reference: i.invoice_id || "", description: `${i.patient_name || "Customer"} (${i.payment_method || "Cash"})` }));
            rets.slice(0, 15).forEach((r) => ledger.push({ timestamp: r.timestamp || "", category: "Customer Refund", direction: "OUTFLOW", amount: Number(Number(r.refund_amount || 0).toFixed(2)), reference: r.return_id || "", description: `Refund to ${r.patient_name || ""} (${r.refund_method || ""})` }));
            payroll.filter((p) => p.payment_status === "Paid").forEach((p) => ledger.push({ timestamp: `${p.paid_date || todayDate()} 18:00:00`, category: "Employee Payroll & Bonus", direction: "OUTFLOW", amount: Number(Number(p.total_payable || 0).toFixed(2)), reference: p.staff_id, description: `Salary + Bonus paid to ${p.staff_name} (${p.payment_mode})` }));
            payouts.slice(0, 15).forEach((s) => ledger.push({ timestamp: s.timestamp || `${s.payout_date || todayDate()} 12:00:00`, category: "Supplier Consignment", direction: "OUTFLOW", amount: Number(Number(s.amount_paid ?? s.amount ?? 0).toFixed(2)), reference: s.payout_id || "", description: `Settlement to ${s.supplier_name || ""}` }));
            (budget.logs || []).filter((l) => l.entry_type === "PO_SPEND").forEach((l) => ledger.push({ timestamp: l.timestamp || "", category: "Inventory Restock", direction: "OUTFLOW", amount: Number(Number(l.amount || 0).toFixed(2)), reference: l.log_id || "", description: l.note || "Inventory PO Restock" }));
            ledger.sort((a, b) => String(b.timestamp || "").localeCompare(String(a.timestamp || "")));

            return {
                total_inflow: Number(totalSales.toFixed(2)),
                cash_inflow: Number(cashIn.toFixed(2)),
                upi_inflow: Number(upiIn.toFixed(2)),
                card_inflow: Number(cardIn.toFixed(2)),
                refunds_outflow: Number(refundsOut.toFixed(2)),
                payroll_paid_outflow: Number(payrollPaid.toFixed(2)),
                payroll_pending_liability: Number(payrollPending.toFixed(2)),
                bonuses_total: Number(bonusesTotal.toFixed(2)),
                supplier_payouts_outflow: Number(supplierOut.toFixed(2)),
                restock_outflow: Number(restockOut.toFixed(2)),
                total_outflow: totalOutflow,
                net_cash_flow: netCashFlow,
                net_margin_pct: marginPct,
                restock_remaining: budget.remaining_amount || 0,
                ledger: ledger.slice(0, 40)
            };
        },

        get_all_promise_orders() {
            const db = getDb();
            return deepClone(db.promise_orders || []);
        },

        create_promise_order(data) {
            const d = data || {};
            const cust = String(d.customer_name || "").trim();
            const phone = String(d.customer_phone || "").replace(/\D/g, "").slice(-10);
            const med = String(d.medicine_name || "").trim();
            if (cust.length < 2) return { success: false, error: "Customer name is required." };
            if (phone.length !== 10) return { success: false, error: "Valid 10-digit customer mobile number is required." };
            if (med.length < 2) return { success: false, error: "Unavailable medicine name is required." };
            const qty = Math.max(1, parseInt(d.qty, 10) || 1);
            const db = getDb();
            const user = getStoredUser();
            const rec = {
                promise_id: `PRM-${Date.now().toString().slice(-6)}`,
                created_at: nowDateTime(),
                customer_name: cust,
                customer_phone: phone,
                medicine_name: med,
                qty,
                expected_date: String(d.expected_date || todayDate()).slice(0, 20),
                notes: String(d.notes || "").trim().slice(0, 300),
                status: "Pending",
                created_by: (user && user.name) || "Cashier",
                whatsapp_notified: 0
            };
            db.promise_orders.unshift(rec);
            appendAudit(db, "Promise Order Logged", `${rec.created_by} saved Promise Order ${rec.promise_id} for ${rec.customer_name} (${rec.medicine_name} x${qty}).`, user, "INFO");
            writeRawDb(db);
            return { success: true, promise: deepClone(rec) };
        },

        update_promise_order_status(promiseId, status, whatsappNotified) {
            const allowed = ["Pending", "Ordered", "Arrived", "Fulfilled", "Cancelled"];
            const cleanSt = String(status || "").trim();
            if (!allowed.includes(cleanSt)) return { success: false, error: `Status must be one of: ${allowed.join(", ")}.` };
            const db = getDb();
            const rec = (db.promise_orders || []).find((p) => p.promise_id === String(promiseId || "").trim());
            if (!rec) return { success: false, error: `Promise Order '${promiseId}' not found.` };
            rec.status = cleanSt;
            if (whatsappNotified !== undefined && whatsappNotified !== null) rec.whatsapp_notified = whatsappNotified ? 1 : 0;
            appendAudit(db, "Promise Order Updated", `Marked Promise Order ${rec.promise_id} as ${cleanSt}.`, getStoredUser(), "INFO");
            writeRawDb(db);
            return { success: true, promise: deepClone(rec) };
        },

        get_supplier_returns() {
            const db = getDb();
            return deepClone(db.supplier_returns || []);
        },

        create_supplier_expiry_return(medId, qty, reason = "Near-Expiry Return to Supplier") {
            const check = requireRoles(["Inventory Manager", "Admin", "Store Admin", "Super Admin"], "Access Denied: Only Inventory Manager or Store Admin can process supplier expiry returns.");
            if (!check.ok) return { success: false, error: check.err };
            const q = parseInt(qty, 10) || 0;
            if (q < 1) return { success: false, error: "Return quantity must be at least 1 unit." };
            const db = getDb();
            const med = (db.medicines || []).find((m) => m.id === String(medId || "").trim());
            if (!med) return { success: false, error: `Medicine batch '${medId}' not found.` };
            if (med.returnable_on_expiry === false || Number(med.returnable_on_expiry) === 0) {
                return {
                    success: false,
                    error: `'${med.name}' (Batch ${med.batch}) is marked Non-Returnable to Supplier (${med.return_policy_note || 'Non-Returnable Policy'}). Use Quarantine / Write-Off instead, or update its returnability policy.`
                };
            }
            const currStock = Number(med.stock) || 0;
            if (q > currStock) return { success: false, error: `Cannot return ${q} units; only ${currStock} available in batch ${med.batch}.` };

            const unitCost = Number(med.cost_price || (Number(med.mrp || 0) * 0.7).toFixed(2));
            const creditVal = Number((q * unitCost).toFixed(2));
            med.stock = currStock - q;
            const supName = (db.suppliers && db.suppliers[0] && db.suppliers[0].name) || med.manufacturer || "MedLife Pharma Distributors";
            const actor = (check.user && check.user.name) || "Inventory Manager";
            const retRec = {
                return_id: `SRET-${Date.now().toString().slice(-6)}`,
                timestamp: nowDateTime(),
                med_id: med.id,
                medicine_name: med.name,
                batch_no: med.batch || "",
                supplier_name: supName,
                qty_returned: q,
                credit_value: creditVal,
                reason: String(reason || "Near-Expiry Return to Supplier").slice(0, 250),
                processed_by: actor,
                remaining_stock: med.stock
            };
            db.supplier_returns.unshift(retRec);
            appendAudit(db, "Near-Expiry Supplier Return", `${actor} returned ${q} units of ${med.name} (${med.batch}) to ${supName} (Credit ₹${creditVal.toFixed(2)}).`, check.user, "WARN");
            writeRawDb(db);
            return { success: true, supplier_return: deepClone(retRec) };
        },

        export_gstr1_report() {
            const check = requireRoles(["Admin", "Store Admin", "Super Admin", "Cashier"], "Access Denied: GST report export requires Cashier or Admin clearance.");
            if (!check.ok) return { success: false, error: check.err };
            const db = getDb();
            const invs = db.invoices || [];
            let taxableTotal = 0, cgstTotal = 0, sgstTotal = 0, grossTotal = 0;
            const rows = invs.map((i) => {
                const sub = Number(Number(i.subtotal || 0).toFixed(2));
                const gst = Number(Number(i.gst_amount || 0).toFixed(2));
                const cgst = Number((gst / 2).toFixed(2));
                const sgst = Number((gst - cgst).toFixed(2));
                const tot = Number(Number(i.total_amount || 0).toFixed(2));
                taxableTotal += sub; cgstTotal += cgst; sgstTotal += sgst; grossTotal += tot;
                return {
                    invoice_no: i.invoice_id || "",
                    invoice_date: String(i.timestamp || "").slice(0, 10),
                    recipient: i.patient_name || "Walk-in",
                    supply_type: "B2C Retail",
                    gst_rate_pct: 12.0,
                    taxable_value: sub,
                    cgst_amount: cgst,
                    sgst_amount: sgst,
                    igst_amount: 0.0,
                    invoice_value: tot,
                    payment_mode: i.payment_method || "Cash"
                };
            });
            const d = new Date();
            return {
                success: true,
                gstin: "27AABCS1429B1Z2",
                return_period: `${String(d.getMonth() + 1).padStart(2, "0")}${d.getFullYear()}`,
                total_invoices: rows.length,
                taxable_value: Number(taxableTotal.toFixed(2)),
                cgst_total: Number(cgstTotal.toFixed(2)),
                sgst_total: Number(sgstTotal.toFixed(2)),
                igst_total: 0.0,
                gross_total: Number(grossTotal.toFixed(2)),
                rows
            };
        },

        get_bank_reconciliation() {
            const check = requireRoles(["Admin", "Store Admin", "Super Admin"], "Access Denied: Connected Banking requires Store Admin or Super Admin clearance.");
            if (!check.ok) return { error: check.err };
            const db = getDb();
            const bank = Handlers.get_bank_config();
            const payroll = Handlers.get_all_payroll();
            const recSet = new Set(db.reconciled_bank_refs || []);
            const entries = [];
            (db.invoices || []).forEach((inv) => {
                const pm = String(inv.payment_method || "");
                if (/upi|qr|card/i.test(pm)) {
                    entries.push({
                        ref_id: inv.invoice_id,
                        timestamp: inv.timestamp || "",
                        channel: /upi|qr/i.test(pm) ? "UPI / QR Settlement" : "POS Card Settlement",
                        party: inv.patient_name || "Customer",
                        direction: "CREDIT",
                        amount: Number(Number(inv.total_amount || 0).toFixed(2)),
                        reconciled: recSet.has(inv.invoice_id)
                    });
                }
            });
            (db.supplier_payouts || []).forEach((sp) => {
                entries.push({
                    ref_id: sp.payout_id,
                    timestamp: sp.timestamp || "",
                    channel: sp.payment_mode || "NEFT / RTGS Transfer",
                    party: sp.supplier_name || "Supplier",
                    direction: "DEBIT",
                    amount: Number(Number(sp.amount_paid || 0).toFixed(2)),
                    reconciled: recSet.has(sp.payout_id)
                });
            });
            payroll.filter((p) => p.payment_status === "Paid" && String(p.payment_mode || "").toLowerCase() !== "cash").forEach((p) => {
                const ref = `PAY-${p.staff_id}`;
                entries.push({
                    ref_id: ref,
                    timestamp: `${p.paid_date || todayDate()} 18:00:00`,
                    channel: `Salary (${p.payment_mode || "Bank Transfer"})`,
                    party: p.staff_name || "",
                    direction: "DEBIT",
                    amount: Number(Number(p.total_payable || 0).toFixed(2)),
                    reconciled: recSet.has(ref)
                });
            });
            entries.sort((a, b) => String(b.timestamp || "").localeCompare(String(a.timestamp || "")));
            const inflows = Number(entries.filter((e) => e.direction === "CREDIT").reduce((a, b) => a + b.amount, 0).toFixed(2));
            const outflows = Number(entries.filter((e) => e.direction === "DEBIT").reduce((a, b) => a + b.amount, 0).toFixed(2));
            const recCnt = entries.filter((e) => e.reconciled).length;
            return {
                bank_name: bank.bank_name || "HDFC Bank",
                masked_account: bank.masked_account || "••••2011",
                upi_id: bank.upi_id || "",
                bank_inflows: inflows,
                bank_outflows: outflows,
                net_bank_balance: Number((inflows - outflows).toFixed(2)),
                reconciled_count: recCnt,
                pending_count: entries.length - recCnt,
                entries: entries.slice(0, 35)
            };
        },

        reconcile_bank_entry(refId) {
            const check = requireRoles(["Admin", "Store Admin", "Super Admin"], "Access Denied: Bank reconciliation requires Store Admin or Super Admin clearance.");
            if (!check.ok) return { success: false, error: check.err };
            const cleanRef = String(refId || "").trim();
            if (cleanRef.length < 2) return { success: false, error: "Reference ID is required." };
            const db = getDb();
            if (!Array.isArray(db.reconciled_bank_refs)) db.reconciled_bank_refs = [];
            if (!db.reconciled_bank_refs.includes(cleanRef)) db.reconciled_bank_refs.push(cleanRef);
            appendAudit(db, "Bank Entry Reconciled", `${(check.user && check.user.name) || "Store Admin"} reconciled bank reference ${cleanRef}.`, check.user, "INFO");
            writeRawDb(db);
            return { success: true, entry: { ref_id: cleanRef, reconciled: true, reconciled_at: nowDateTime() } };
        },

        send_whatsapp_refill_reminder(refillId) {
            const check = requireRoles(["Pharmacist", "Admin", "Store Admin", "Super Admin", "Cashier"], "Access Denied: Unauthorized to send refill reminders.");
            if (!check.ok) return { success: false, error: check.err };
            const db = getDb();
            const rec = (db.refill_schedules || []).find((r) => r.id === String(refillId || "").trim());
            if (!rec) return { success: false, error: `Refill schedule '${refillId}' not found.` };
            rec.status = "Reminded via WhatsApp";
            appendAudit(db, "WhatsApp Refill Reminder", `Sent chronic refill reminder to ${rec.patient_name} for ${rec.medicine_name}.`, check.user, "INFO");
            writeRawDb(db);
            return { success: true, refill: deepClone(rec) };
        },

        get_activity_logs(limit = 50, level = "ALL", search = "") {
            const db = getDb();
            const q = String(search || "").trim().toLowerCase();
            const lvl = String(level || "ALL").toUpperCase();
            return deepClone(
                (db.audit_logs || [])
                    .filter((row) => (lvl === "ALL" || String(row.level).toUpperCase() === lvl))
                    .filter((row) => !q || `${row.user_name} ${row.role} ${row.action} ${row.details}`.toLowerCase().includes(q))
                    .slice(0, limit)
            );
        },

        export_activity_logs() {
            const filename = `audit_export_${todayDate()}.csv`;
            return { success: true, message: `Exported activity logs (${filename})`, path: filename };
        },

        log_event(action, details, level = "INFO") {
            const db = getDb();
            appendAudit(db, action, details, getStoredUser(), level);
            writeRawDb(db);
        },

        // --- 18. REMAINING MARG ERP FEATURES ---

        find_medicine_substitutes(medId) {
            const db = getDb();
            const cleanId = String(medId || "").trim();
            const meds = db.medicines || [];
            const target = meds.find((m) => m.id === cleanId);
            if (!target) return { target: null, substitutes: [], error: `Medicine '${cleanId}' not found.` };
            const tGen = String(target.generic || "").trim().toLowerCase();
            const tCat = String(target.category || "").trim().toLowerCase();
            const tMrp = Number(target.mrp || 0);
            const tokens = tGen.split(/[\s+/,\-]+/).filter((t) => t.length >= 4);
            const primarySalt = tokens[0] || tGen;

            const subs = [];
            meds.forEach((m) => {
                if (m.id === cleanId || (Number(m.stock) || 0) <= 0 || (Number(m.days_to_expiry) || 0) <= 0) return;
                const mGen = String(m.generic || "").trim().toLowerCase();
                const mCat = String(m.category || "").trim().toLowerCase();
                const isExact = Boolean(tGen && (mGen === tGen || (primarySalt.length >= 4 && mGen.includes(primarySalt))));
                const isSameCat = Boolean(tCat && mCat === tCat);
                if (!isExact && !isSameCat) return;
                const subMrp = Number(m.mrp || 0);
                const savings = Number((tMrp - subMrp).toFixed(2));
                const savingsPct = tMrp > 0 ? Number(((savings / tMrp) * 100).toFixed(1)) : 0;
                subs.push(Object.assign(deepClone(m), {
                    match_type: isExact ? "Exact Salt Match" : "Same Therapeutic Class",
                    savings_per_unit: savings,
                    savings_pct: savingsPct
                }));
            });
            subs.sort((a, b) => {
                const ar = a.match_type === "Exact Salt Match" ? 0 : 1;
                const br = b.match_type === "Exact Salt Match" ? 0 : 1;
                return ar !== br ? ar - br : (Number(a.mrp || 0) - Number(b.mrp || 0));
            });
            return { target: deepClone(target), substitutes: subs };
        },

        import_supplier_purchase_csv(rows, supplierName = "MedLife Pharma Distributors") {
            const check = requireRoles(["Inventory Manager", "Admin", "Store Admin", "Super Admin"], "Access Denied: Only Inventory Manager or Store Admin can import supplier purchase bills.");
            if (!check.ok) return { success: false, error: check.err };
            if (!Array.isArray(rows) || rows.length === 0) return { success: false, error: "Upload at least one valid CSV/table row to import." };

            const db = getDb();
            const todayMs = new Date(todayDate()).getTime();
            let importedCount = 0;
            const skippedReasons = [];
            let totalCost = 0;
            const supLabel = String(supplierName || "MedLife Pharma Distributors").slice(0, 80);

            rows.forEach((raw, idx) => {
                const rNo = idx + 1;
                if (!raw || typeof raw !== "object") { skippedReasons.push(`Row ${rNo}: invalid row object.`); return; }
                const name = String(raw.name || "").trim().slice(0, 120);
                const batch = String(raw.batch || "").trim().slice(0, 40);
                const expiryStr = String(raw.expiry || "").trim().slice(0, 20);
                const generic = String(raw.generic || name).trim().slice(0, 120);
                const category = String(raw.category || "General Medicine").trim().slice(0, 80);
                const schedule = String(raw.schedule || "OTC").trim().slice(0, 20);
                const rack = String(raw.rack || "R-01").trim().slice(0, 20);
                const coldChain = ["1", "true", "yes"].includes(String(raw.cold_chain || "").trim().toLowerCase());
                if (name.length < 2 || batch.length < 2) { skippedReasons.push(`Row ${rNo}: missing medicine name or batch.`); return; }
                const qty = parseInt(Number(raw.qty || 0), 10);
                const mrp = Number(Number(raw.mrp || 0).toFixed(2));
                const cost = Number(Number(raw.cost_price || (mrp * 0.7)).toFixed(2));
                if (!Number.isFinite(qty) || qty <= 0 || !Number.isFinite(mrp) || mrp <= 0) {
                    skippedReasons.push(`Row ${rNo} (${name}): qty and MRP must be positive.`);
                    return;
                }
                if (!/^\d{4}-\d{2}-\d{2}$/.test(expiryStr)) {
                    skippedReasons.push(`Row ${rNo} (${name}): expiry '${expiryStr}' must be YYYY-MM-DD.`);
                    return;
                }
                const daysLeft = Math.round((new Date(expiryStr).getTime() - todayMs) / 86400000);
                if (!Number.isFinite(daysLeft) || daysLeft < 180) {
                    skippedReasons.push(`Row ${rNo} (${name}, Batch ${batch}): rejected by 180-day shelf-life gate (${daysLeft} days left).`);
                    return;
                }
                const existing = (db.medicines || []).find((m) => m.name.toLowerCase() === name.toLowerCase() && m.batch.toLowerCase() === batch.toLowerCase());
                if (existing) {
                    existing.stock = (parseInt(existing.stock, 10) || 0) + qty;
                    existing.cost_price = cost;
                    existing.mrp = mrp;
                } else {
                    db.medicines.push({
                        id: `MED-IMP-${Date.now().toString().slice(-5)}-${rNo}`,
                        name, generic, category, schedule, manufacturer: supLabel,
                        batch, expiry: expiryStr, days_to_expiry: daysLeft,
                        stock: qty, unit: "strip", mrp, cost_price: cost, gst_pct: 12.0,
                        rack, cold_chain: coldChain, interactions: []
                    });
                }
                importedCount += 1;
                totalCost += qty * cost;
            });
            appendAudit(db, "Supplier CSV Purchase Imported", `${(check.user && check.user.name) || 'Inventory Manager'} imported ${importedCount} batches from ${supLabel}.`, check.user, "INFO");
            writeRawDb(db);
            return {
                success: true,
                imported_count: importedCount,
                skipped_count: skippedReasons.length,
                skipped_reasons: skippedReasons,
                total_cost: Number(totalCost.toFixed(2)),
                supplier_name: supLabel
            };
        },

        get_fsn_stock_analysis() {
            const db = getDb();
            const soldById = {}, soldByName = {};
            (db.invoices || []).forEach((inv) => {
                (inv.items || []).forEach((it) => {
                    const q = parseInt(it.qty || 0, 10) || 0;
                    const mid = String(it.med_id || "").trim();
                    const mn = String(it.name || "").trim().toLowerCase();
                    if (mid) soldById[mid] = (soldById[mid] || 0) + q;
                    if (mn) soldByName[mn] = (soldByName[mn] || 0) + q;
                });
            });
            let fastCount = 0, slowCount = 0, nonCount = 0, deadVal = 0;
            const items = (db.medicines || []).map((m) => {
                const sold = Math.max(soldById[m.id] || 0, soldByName[(m.name || "").trim().toLowerCase()] || 0);
                const stk = parseInt(m.stock || 0, 10) || 0;
                const cost = Number(m.cost_price || (Number(m.mrp || 0) * 0.7).toFixed(2));
                const val = Number((stk * cost).toFixed(2));
                let mv = "Non-Moving", action = "Clearance Discount / Return";
                if (sold >= 5) { mv = "Fast-Moving"; action = "Auto-Reorder Priority"; fastCount += 1; }
                else if (sold >= 1) { mv = "Slow-Moving"; action = "Monitor Shelf Turnover"; slowCount += 1; }
                else { nonCount += 1; deadVal += val; }
                return {
                    id: m.id, name: m.name, generic: m.generic, category: m.category, batch: m.batch,
                    stock: stk, cost_price: Number(cost.toFixed(2)), mrp: Number(Number(m.mrp || 0).toFixed(2)),
                    sold_qty: sold, stock_value: val, movement_class: mv, recommended_action: action
                };
            }).sort((a, b) => (b.sold_qty - a.sold_qty) || (b.stock_value - a.stock_value));
            return { fast_count: fastCount, slow_count: slowCount, non_moving_count: nonCount, dead_stock_value: Number(deadVal.toFixed(2)), items };
        },

        get_schedule_h1_register() {
            const db = getDb();
            const byId = {}, byName = {};
            (db.medicines || []).forEach((m) => {
                byId[m.id] = m;
                byName[String(m.name || "").trim().toLowerCase()] = m;
            });
            const entries = [];
            (db.invoices || []).forEach((inv) => {
                (inv.items || []).forEach((it) => {
                    const med = byId[it.med_id] || byName[String(it.name || "").trim().toLowerCase()] || {};
                    const sched = String(med.schedule || it.schedule || "").trim();
                    const su = sched.toUpperCase();
                    if (su === "H" || su === "H1" || su.includes("H1") || su.includes("SCHEDULE H")) {
                        entries.push({
                            invoice_id: inv.invoice_id || "",
                            date: inv.timestamp || "",
                            patient_name: inv.patient_name || "Counter Customer",
                            medicine_name: it.name || med.name || "",
                            generic: med.generic || "",
                            schedule: sched,
                            batch: it.batch || med.batch || "",
                            qty: parseInt(it.qty || 1, 10) || 1,
                            amount: Number(Number(it.amount !== undefined ? it.amount : (Number(it.rate || 0) * (parseInt(it.qty || 1, 10) || 1))).toFixed(2)),
                            cashier_name: inv.cashier_name || "Staff"
                        });
                    }
                });
            });
            return { total_entries: entries.length, entries };
        },

        run_internal_gst_audit() {
            const check = requireRoles(["Admin", "Store Admin", "Super Admin", "Cashier"], "Access Denied: Internal GST Audit requires Cashier or Admin clearance.");
            if (!check.ok) return { success: false, error: check.err };
            const db = getDb();
            const invs = db.invoices || [];
            const rets = db.sales_returns || [];
            const retByInv = {};
            rets.forEach((r) => {
                retByInv[r.invoice_id] = (retByInv[r.invoice_id] || 0) + (Number(r.refund_amount) || 0);
            });
            const findings = [];
            let passed = 0, warnCnt = 0, errCnt = 0;
            invs.forEach((inv) => {
                const sub = Number(inv.subtotal || 0), gst = Number(inv.gst_amount || 0), tot = Number(inv.total_amount || 0);
                const pat = String(inv.patient_name || "").trim();
                let ok = true;
                if (tot <= 0 || sub < 0 || gst < 0) {
                    errCnt += 1; ok = false;
                    findings.push({ severity: "ERROR", doc_id: inv.invoice_id, category: "Negative / Zero Tax Value", message: `Invoice ${inv.invoice_id} has invalid amounts.` });
                }
                if ((retByInv[inv.invoice_id] || 0) > tot + 0.01) {
                    errCnt += 1; ok = false;
                    findings.push({ severity: "ERROR", doc_id: inv.invoice_id, category: "Excess Credit Note Refund", message: `Refunds on ${inv.invoice_id} exceed invoice total.` });
                }
                if (tot >= 2000 && (!pat || pat.toLowerCase().startsWith("walk-in"))) {
                    warnCnt += 1; ok = false;
                    findings.push({ severity: "WARNING", doc_id: inv.invoice_id, category: "Missing High-Value Recipient Details", message: `High-value invoice ${inv.invoice_id} (₹${tot.toFixed(2)}) uses generic Walk-in label.` });
                }
                if (ok) passed += 1;
            });
            const totalInv = invs.length;
            const scorePct = totalInv > 0 ? Number(((passed / totalInv) * 100).toFixed(1)) : 100.0;
            return {
                success: true,
                total_invoices_checked: totalInv,
                total_returns_checked: rets.length,
                passed_count: passed,
                warning_count: warnCnt,
                error_count: errCnt,
                filing_ready: errCnt === 0,
                readiness_score_pct: scorePct,
                findings
            };
        },

        set_medicine_returnable(medId, isReturnable, policyNote = "") {
            const check = requireRoles(["Inventory Manager", "Admin", "Store Admin", "Super Admin"], "Access Denied: Only Inventory Manager or Store Admin can change returnability policy.");
            if (!check.ok) return { success: false, error: check.err };
            const db = getDb();
            const med = (db.medicines || []).find((m) => m.id === String(medId || "").trim());
            if (!med) return { success: false, error: `Medicine batch '${medId}' not found.` };
            med.returnable_on_expiry = Boolean(isReturnable);
            med.return_policy_note = String(policyNote || "").trim() || (med.returnable_on_expiry ? "Supplier Credit Note Eligible" : "Non-Returnable (Quarantine / Write-Off Only)");
            appendAudit(db, "Medicine Return Policy Updated", `${(check.user && check.user.name) || "Inventory Manager"} marked ${med.name} (${med.batch}) as ${med.returnable_on_expiry ? "Returnable" : "Non-Returnable"}.`, check.user, "INFO");
            writeRawDb(db);
            return { success: true, medicine: deepClone(med) };
        },

        bulk_return_expired_returnable(reason = "Bulk Expired Returnable Batch Credit Note") {
            const check = requireRoles(["Inventory Manager", "Admin", "Store Admin", "Super Admin"], "Access Denied: Only Inventory Manager or Store Admin can execute bulk supplier returns.");
            if (!check.ok) return { success: false, error: check.err };
            const db = getDb();
            const targets = (db.medicines || []).filter((m) => Number(m.days_to_expiry) <= 0 && Number(m.stock) > 0 && m.returnable_on_expiry !== false && Number(m.returnable_on_expiry) !== 0);
            if (targets.length === 0) return { success: false, error: "No expired returnable batches with remaining stock found." };
            const returns = [];
            let totalUnits = 0, totalCredit = 0;
            targets.forEach((t) => {
                const res = Handlers.create_supplier_expiry_return(t.id, Number(t.stock), reason);
                if (res && res.success && res.supplier_return) {
                    returns.push(res.supplier_return);
                    totalUnits += Number(res.supplier_return.qty_returned || 0);
                    totalCredit += Number(res.supplier_return.credit_value || 0);
                }
            });
            return {
                success: true,
                returned_batches: returns.length,
                total_units: totalUnits,
                total_credit_value: Number(totalCredit.toFixed(2)),
                returns
            };
        }
    };

    global.TQMWebLocalBackend = {
        methods: Object.keys(Handlers),
        hasMethod(method) {
            return Object.prototype.hasOwnProperty.call(Handlers, method);
        },
        async invoke(method, args) {
            if (!Handlers[method]) {
                return { success: false, error: `Unknown local backend method: ${method}` };
            }
            return Handlers[method].apply(null, Array.isArray(args) ? args : []);
        },
        resetAll() {
            const seed = createSeedDb();
            writeRawDb(seed);
            setStoredUser(null);
            return seed;
        }
    };
})(typeof window !== "undefined" ? window : globalThis);
