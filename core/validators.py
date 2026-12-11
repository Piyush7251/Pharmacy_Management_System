"""
Centralized Input Validation & Sanitization Engine for TQM Pharm Enterprise.
Provides stdlib-only primitive validators and domain payload validators shared across
the SQLite data layer, RPC bridge, FastAPI endpoints, and desktop views.
"""

import json
import math
import re
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

_CTRL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")
_MARKUP_RE = re.compile(r"<\s*/?\s*[a-zA-Z!]|javascript\s*:|on[a-zA-Z]+\s*=", re.IGNORECASE)
_IDENTIFIER_RE = re.compile(r"^[A-Za-z0-9._/-]+$")
_USERNAME_RE = re.compile(r"^[A-Za-z0-9._-]{3,50}$")
_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
_GSTIN_RE = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$")
_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_INDIAN_MOBILE_RE = re.compile(r"^[6-9]\d{9}$")
_OTP_RE = re.compile(r"^\d{4}$")

ALLOWED_STAFF_ROLES = {
    "Super Admin",
    "Admin",
    "Store Admin",
    "Pharmacist",
    "Cashier",
    "Inventory Manager",
    "Delivery Agent",
}
ALLOWED_STAFF_STATUSES = {"Active", "Suspended", "Inactive"}
ALLOWED_GENDERS = {"Male", "Female", "Other", "Unknown"}
ALLOWED_ADR_SEVERITIES = {"Mild", "Moderate", "Severe", "Life-Threatening"}
ALLOWED_ADR_CAUSALITIES = {"Certain", "Probable", "Possible", "Unlikely"}
ALLOWED_PRESCRIBE_MODES = {"OTC / Minor Ailment", "Collaborative Practice (CPA)"}
ALLOWED_REFUND_METHODS = {"Cash Refund", "UPI Reversal", "Card Reversal", "Store Credit Note"}
ALLOWED_DISCOUNT_SCOPES = {"ALL", "CATEGORY", "MEDICINE", "NEAR_EXPIRY"}
ALLOWED_TENANT_PLANS = {"Starter", "Pro Clinical", "Enterprise Chain"}
ALLOWED_TENANT_STATUSES = {"Active", "Trial", "Suspended", "Expired"}
ALLOWED_PAYROLL_MODES = {"Bank Transfer", "UPI", "Cash", "Cheque"}
ALLOWED_PAYROLL_STATUSES = {"Paid", "Unpaid"}


def contains_unsafe_markup(val: Any) -> bool:
    """Return True if val contains HTML angle brackets or script/javascript vectors."""
    if not isinstance(val, str):
        return False
    return bool(_MARKUP_RE.search(val))


def sanitize_text(val: Any, max_len: int = 200) -> str:
    """Strip ASCII control characters and outer whitespace, capping at max_len."""
    if val is None:
        return ""
    cleaned = _CTRL_CHARS_RE.sub("", str(val)).strip()
    return cleaned[:max_len]


def _validate_optional_text(
    val: Any,
    field_name: str,
    max_len: int = 200,
    default: str = "",
) -> Tuple[bool, str, str]:
    """Validate an optional text field, enforcing string type, length, and no markup."""
    if val is None:
        return True, default, ""
    if not isinstance(val, str):
        return False, "", f"{field_name} must be text."
    cleaned = _CTRL_CHARS_RE.sub("", val).strip()
    if not cleaned:
        return True, default, ""
    if contains_unsafe_markup(cleaned):
        return False, "", f"{field_name} contains disallowed characters (< or >)."
    if len(cleaned) > max_len:
        return False, "", f"{field_name} must be at most {max_len} characters."
    return True, cleaned, ""


def validate_required_text(
    val: Any,
    field_name: str,
    min_len: int = 2,
    max_len: int = 150,
) -> Tuple[bool, str, str]:
    """Validate a required string field for type, safe markup, and length bounds."""
    if not isinstance(val, str):
        return False, "", f"{field_name} is required and must be text."
    cleaned = _CTRL_CHARS_RE.sub("", val).strip()
    if contains_unsafe_markup(cleaned):
        return False, "", f"{field_name} contains disallowed characters (< or >)."
    if len(cleaned) < min_len:
        return False, "", f"{field_name} must be at least {min_len} characters."
    if len(cleaned) > max_len:
        return False, "", f"{field_name} must be at most {max_len} characters."
    return True, cleaned, ""


def validate_identifier(
    val: Any,
    field_name: str = "ID",
    min_len: int = 2,
    max_len: int = 40,
) -> Tuple[bool, str, str]:
    """Validate a system identifier (alphanumerics, ., _, /, -)."""
    if not isinstance(val, str):
        return False, "", f"{field_name} is required and must be text."
    cleaned = _CTRL_CHARS_RE.sub("", val).strip()
    if len(cleaned) < min_len or len(cleaned) > max_len:
        return False, "", f"{field_name} must be between {min_len} and {max_len} characters."
    if not _IDENTIFIER_RE.match(cleaned):
        return False, "", f"{field_name} may only contain letters, numbers, '.', '_', '-', or '/'."
    return True, cleaned, ""


def validate_indian_phone(
    raw: Any,
    required: bool = False,
    field_name: str = "Phone number",
) -> Tuple[bool, str, str]:
    """Validate a 10-digit Indian mobile number (with optional +91 or 0 prefix)."""
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        if required:
            return False, "", f"{field_name} is required."
        return True, "", ""

    if isinstance(raw, bool) or not isinstance(raw, (str, int)):
        return False, "", f"{field_name} must be a valid phone number."

    raw_str = _CTRL_CHARS_RE.sub("", str(raw)).strip()
    if contains_unsafe_markup(raw_str):
        return False, "", f"{field_name} contains disallowed characters."
    if re.search(r"[A-Za-z]", raw_str):
        return False, "", f"{field_name} cannot contain alphabetic characters."

    digits = re.sub(r"[\s\-()+]", "", raw_str)
    if not digits.isdigit():
        return False, "", f"{field_name} contains invalid characters."

    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]

    if len(digits) != 10:
        return False, "", f"{field_name} must be exactly 10 digits."
    if not _INDIAN_MOBILE_RE.match(digits):
        return False, "", f"{field_name} must start with 6, 7, 8, or 9."
    return True, raw_str, ""


def validate_email(raw: Any, required: bool = False) -> Tuple[bool, str, str]:
    """Validate an email address format and max length."""
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        if required:
            return False, "", "Email address is required."
        return True, "", ""

    if not isinstance(raw, str):
        return False, "", "Email address must be text."
    cleaned = _CTRL_CHARS_RE.sub("", raw).strip()
    if contains_unsafe_markup(cleaned):
        return False, "", "Email address contains disallowed characters."
    if len(cleaned) > 120 or not _EMAIL_RE.match(cleaned):
        return False, "", "Please enter a valid email address."
    return True, cleaned, ""


def validate_gstin(raw: Any, required: bool = False) -> Tuple[bool, str, str]:
    """Validate a 15-character Indian GSTIN format."""
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        if required:
            return False, "", "GSTIN is required."
        return True, "", ""

    if not isinstance(raw, str):
        return False, "", "GSTIN must be text."
    cleaned = _CTRL_CHARS_RE.sub("", raw).strip().upper()
    if not _GSTIN_RE.match(cleaned):
        return False, "", "GSTIN must be a valid 15-character alphanumeric tax ID (e.g. 27AABCS1429B1Z2)."
    return True, cleaned, ""


def validate_iso_date(
    raw: Any,
    field_name: str = "Date",
    must_be_future_or_today: bool = False,
) -> Tuple[bool, str, str]:
    """Validate a strict YYYY-MM-DD calendar date string."""
    if not isinstance(raw, str) or not raw.strip():
        return False, "", f"{field_name} is required in YYYY-MM-DD format."
    cleaned = _CTRL_CHARS_RE.sub("", raw).strip()
    if not _ISO_DATE_RE.match(cleaned):
        return False, "", f"{field_name} must follow YYYY-MM-DD format."
    try:
        parsed = datetime.strptime(cleaned, "%Y-%m-%d").date()
    except ValueError:
        return False, "", f"{field_name} is not a valid calendar date."

    if must_be_future_or_today and parsed < datetime.now().date():
        return False, "", f"{field_name} cannot be in the past."
    return True, parsed.strftime("%Y-%m-%d"), ""


def parse_bounded_int(
    val: Any,
    field_name: str,
    min_val: Optional[int] = None,
    max_val: Optional[int] = None,
) -> Tuple[bool, int, str]:
    """Parse an integer value and enforce optional inclusive min/max bounds."""
    if isinstance(val, bool) or val is None:
        return False, 0, f"{field_name} must be a whole number."

    if isinstance(val, int):
        num = val
    elif isinstance(val, float):
        if math.isnan(val) or math.isinf(val) or not val.is_integer():
            return False, 0, f"{field_name} must be a whole number."
        num = int(val)
    elif isinstance(val, str):
        s = val.strip()
        if not s:
            return False, 0, f"{field_name} is required."
        try:
            num = int(s)
        except ValueError:
            return False, 0, f"{field_name} must be a whole number."
    else:
        return False, 0, f"{field_name} must be a whole number."

    if min_val is not None and num < min_val:
        return False, 0, f"{field_name} must be at least {min_val}."
    if max_val is not None and num > max_val:
        return False, 0, f"{field_name} cannot exceed {max_val}."
    return True, num, ""


def parse_bounded_float(
    val: Any,
    field_name: str,
    min_val: Optional[float] = None,
    max_val: Optional[float] = None,
    strictly_positive: bool = False,
) -> Tuple[bool, float, str]:
    """Parse a finite floating-point value and enforce range constraints."""
    if isinstance(val, bool) or val is None:
        return False, 0.0, f"{field_name} must be a valid number."

    if isinstance(val, (int, float)):
        num = float(val)
    elif isinstance(val, str):
        s = val.strip()
        if not s:
            return False, 0.0, f"{field_name} is required."
        try:
            num = float(s)
        except ValueError:
            return False, 0.0, f"{field_name} must be a valid number."
    else:
        return False, 0.0, f"{field_name} must be a valid number."

    if math.isnan(num) or math.isinf(num):
        return False, 0.0, f"{field_name} must be a finite number."
    if strictly_positive and num <= 0:
        return False, 0.0, f"{field_name} must be greater than 0."
    if min_val is not None and num < min_val:
        return False, 0.0, f"{field_name} must be at least {min_val}."
    if max_val is not None and num > max_val:
        return False, 0.0, f"{field_name} cannot exceed {max_val}."
    return True, num, ""


# =========================================================================
# DOMAIN PAYLOAD VALIDATORS
# =========================================================================


def validate_login_input(username: Any, password: Any) -> Tuple[bool, Dict[str, Any], str]:
    """Validate login username and password credentials."""
    if not isinstance(username, str) or not isinstance(password, str):
        return False, {}, "Username and password must be text."
    u = _CTRL_CHARS_RE.sub("", username).strip()
    p = _CTRL_CHARS_RE.sub("", password).strip()
    if not u or len(u) > 100 or contains_unsafe_markup(u):
        return False, {}, "Please enter a valid username (1-100 characters)."
    if not p or len(p) > 100:
        return False, {}, "Please enter your password (1-100 characters)."
    return True, {"username": u, "password": p}, ""


def validate_staff_input(
    staff_id: Any,
    name: Any,
    role: Any,
    username: Any,
    password: Any,
    email: Any,
    phone: Any,
    branch: Any,
    status: Any = "Active",
) -> Tuple[bool, Dict[str, Any], str]:
    """Validate staff creation and update fields."""
    ok, sid, err = validate_identifier(staff_id, "Staff ID", 2, 30)
    if not ok:
        return False, {}, err

    ok, clean_name, err = validate_required_text(name, "Full name", 2, 100)
    if not ok:
        return False, {}, err

    if not isinstance(role, str) or role.strip() not in ALLOWED_STAFF_ROLES:
        return False, {}, f"Role must be one of: {', '.join(sorted(ALLOWED_STAFF_ROLES))}."
    clean_role = role.strip()

    if not isinstance(username, str) or not _USERNAME_RE.match(username.strip()):
        return False, {}, "Username must be 3-50 characters (letters, numbers, '.', '_', or '-')."
    clean_username = username.strip()

    if not isinstance(password, str) or _CTRL_CHARS_RE.search(password):
        return False, {}, "Password must be valid text without control characters."
    clean_password = password.strip()
    if len(clean_password) < 6 or len(clean_password) > 128:
        return False, {}, "Password must be between 6 and 128 characters."

    ok, clean_email, err = validate_email(email, required=False)
    if not ok:
        return False, {}, err

    ok, clean_phone, err = validate_indian_phone(phone, required=False, field_name="Staff phone")
    if not ok:
        return False, {}, err

    if branch is None or (isinstance(branch, str) and not branch.strip()):
        clean_branch = "Apex Central - Branch #01"
    else:
        ok, clean_branch, err = validate_required_text(branch, "Branch", 2, 120)
        if not ok:
            return False, {}, err

    clean_status = status.strip() if isinstance(status, str) else ""
    if clean_status not in ALLOWED_STAFF_STATUSES:
        return False, {}, f"Status must be one of: {', '.join(sorted(ALLOWED_STAFF_STATUSES))}."

    return True, {
        "staff_id": sid,
        "name": clean_name,
        "role": clean_role,
        "username": clean_username,
        "password": clean_password,
        "email": clean_email,
        "phone": clean_phone,
        "branch": clean_branch,
        "status": clean_status,
    }, ""


def validate_medicine_data(med_data: Any) -> Tuple[bool, Dict[str, Any], str]:
    """Validate medicine SKU payload before insertion."""
    if not isinstance(med_data, dict):
        return False, {}, "Medicine payload must be an object."

    med_id = None
    raw_id = med_data.get("id")
    if raw_id is not None and str(raw_id).strip():
        ok, med_id, err = validate_identifier(raw_id, "Medicine ID", 2, 40)
        if not ok:
            return False, {}, err

    ok, name, err = validate_required_text(med_data.get("name"), "Medicine name", 2, 150)
    if not ok:
        return False, {}, err

    ok, generic, err = _validate_optional_text(med_data.get("generic"), "Generic formula", 200, default=name)
    if not ok:
        return False, {}, err

    ok, category, err = _validate_optional_text(med_data.get("category"), "Category", 100, default="General Medicine")
    if not ok:
        return False, {}, err

    raw_schedule = med_data.get("schedule") if med_data.get("schedule") is not None else med_data.get("schedule_type")
    ok, schedule, err = _validate_optional_text(raw_schedule, "Schedule", 60, default="Schedule H")
    if not ok:
        return False, {}, err

    ok, manufacturer, err = _validate_optional_text(med_data.get("manufacturer"), "Manufacturer", 120, default="Pharma Labs Ltd.")
    if not ok:
        return False, {}, err

    ok, batch, err = validate_required_text(med_data.get("batch"), "Batch number", 2, 50)
    if not ok:
        return False, {}, err

    ok, expiry, err = validate_iso_date(med_data.get("expiry"), "Expiry date", must_be_future_or_today=True)
    if not ok:
        return False, {}, err

    if "stock" in med_data:
        ok, stock, err = parse_bounded_int(med_data.get("stock"), "Stock quantity", 0, 1_000_000)
        if not ok:
            return False, {}, err
    else:
        stock = 0

    ok, mrp, err = parse_bounded_float(med_data.get("mrp"), "MRP", max_val=1_000_000.0, strictly_positive=True)
    if not ok:
        return False, {}, err

    raw_cost = med_data.get("cost_price")
    if raw_cost is None and "cost" in med_data:
        raw_cost = med_data.get("cost")
    if raw_cost is None or (isinstance(raw_cost, str) and not raw_cost.strip()):
        cost_price = round(mrp * 0.7, 2)
    else:
        ok, cost_price, err = parse_bounded_float(raw_cost, "Cost price", 0.0, mrp)
        if not ok:
            return False, {}, "Cost price must be between 0 and MRP."

    raw_gst = med_data.get("gst_pct")
    if raw_gst is None or (isinstance(raw_gst, str) and not raw_gst.strip()):
        gst_pct = 12.0
    else:
        ok, gst_pct, err = parse_bounded_float(raw_gst, "GST percentage", 0.0, 28.0)
        if not ok:
            return False, {}, err

    raw_unit = med_data.get("unit") if med_data.get("unit") is not None else med_data.get("dosage_form")
    ok, unit, err = _validate_optional_text(raw_unit, "Unit", 60, default="Strips")
    if not ok:
        return False, {}, err

    ok, rack, err = _validate_optional_text(med_data.get("rack"), "Storage rack", 60, default="Rack A-01")
    if not ok:
        return False, {}, err

    exp_date = datetime.strptime(expiry, "%Y-%m-%d").date()
    computed_days = max(0, (exp_date - datetime.now().date()).days)
    raw_days = med_data.get("days_to_expiry")
    if raw_days is not None and raw_days != "":
        ok, parsed_days, err = parse_bounded_int(raw_days, "Days to expiry", -36500, 36500)
        if not ok:
            return False, {}, err
        days_to_expiry = parsed_days if parsed_days > 0 else computed_days
    else:
        days_to_expiry = computed_days

    raw_interactions = med_data.get("interactions", [])
    if raw_interactions is None:
        interactions: List[str] = []
    elif isinstance(raw_interactions, list):
        interactions = []
        for item in raw_interactions:
            ok, clean_item, err = validate_required_text(str(item), "Interaction molecule", 1, 80)
            if not ok:
                return False, {}, err
            interactions.append(clean_item)
    else:
        return False, {}, "Interactions must be a list of drug molecules."

    return True, {
        "id": med_id,
        "name": name,
        "generic": generic,
        "category": category,
        "schedule": schedule,
        "manufacturer": manufacturer,
        "batch": batch,
        "expiry": expiry,
        "days_to_expiry": days_to_expiry,
        "stock": stock,
        "unit": unit,
        "mrp": mrp,
        "cost_price": cost_price,
        "gst_pct": gst_pct,
        "rack": rack,
        "cold_chain": bool(med_data.get("cold_chain")),
        "interactions": interactions,
    }, ""


def validate_stock_delta(med_id: Any, delta: Any) -> Tuple[bool, Dict[str, Any], str]:
    """Validate medicine ID and non-zero bounded stock adjustment delta."""
    ok, clean_id, err = validate_identifier(med_id, "Medicine ID", 2, 40)
    if not ok:
        return False, {}, err

    ok, parsed_delta, err = parse_bounded_int(delta, "Stock adjustment", -100_000, 100_000)
    if not ok:
        return False, {}, err
    if parsed_delta == 0:
        return False, {}, "Stock adjustment cannot be zero."
    return True, {"med_id": clean_id, "delta": parsed_delta}, ""


def validate_patient_data(p_data: Any) -> Tuple[bool, Dict[str, Any], str]:
    """Validate patient EHR registration payload."""
    if not isinstance(p_data, dict):
        return False, {}, "Patient payload must be an object."

    p_id = None
    if p_data.get("id") is not None and str(p_data.get("id")).strip():
        ok, p_id, err = validate_identifier(p_data.get("id"), "Patient ID", 2, 40)
        if not ok:
            return False, {}, err

    ok, name, err = validate_required_text(p_data.get("name"), "Patient name", 2, 100)
    if not ok:
        return False, {}, err

    raw_age = p_data.get("age")
    if raw_age is None or (isinstance(raw_age, str) and not raw_age.strip()):
        age = 30
    else:
        ok, age, err = parse_bounded_int(raw_age, "Patient age", 0, 130)
        if not ok:
            return False, {}, err

    raw_gender = p_data.get("gender")
    gender = raw_gender.strip() if isinstance(raw_gender, str) and raw_gender.strip() else "Unknown"
    if gender not in ALLOWED_GENDERS:
        return False, {}, f"Gender must be one of: {', '.join(sorted(ALLOWED_GENDERS))}."

    ok, phone, err = validate_indian_phone(p_data.get("phone"), required=True, field_name="Patient phone")
    if not ok:
        return False, {}, err

    raw_loyalty = p_data.get("loyalty_points", 0)
    if raw_loyalty is None or raw_loyalty == "":
        loyalty_points = 0
    else:
        ok, loyalty_points, err = parse_bounded_int(raw_loyalty, "Loyalty points", 0, 1_000_000)
        if not ok:
            return False, {}, err

    ok, recent_doctor, err = _validate_optional_text(p_data.get("recent_doctor"), "Consulting doctor", 100, default="")
    if not ok:
        return False, {}, err

    allergies = p_data.get("allergies", [])
    conditions = p_data.get("chronic_conditions", [])
    if not isinstance(allergies, list) or not isinstance(conditions, list):
        return False, {}, "Allergies and chronic conditions must be lists."

    clean_allergies = []
    for a in allergies:
        ok, ca, err = validate_required_text(str(a), "Allergy", 1, 80)
        if not ok:
            return False, {}, err
        clean_allergies.append(ca)

    clean_conditions = []
    for c in conditions:
        ok, cc, err = validate_required_text(str(c), "Chronic condition", 1, 80)
        if not ok:
            return False, {}, err
        clean_conditions.append(cc)

    return True, {
        "id": p_id,
        "name": name,
        "age": age,
        "gender": gender,
        "phone": phone,
        "allergies": clean_allergies,
        "chronic_conditions": clean_conditions,
        "loyalty_points": loyalty_points,
        "recent_doctor": recent_doctor,
    }, ""


def validate_prescription_data(rx_data: Any) -> Tuple[bool, Dict[str, Any], str]:
    """Validate prescription intake payload."""
    if not isinstance(rx_data, dict):
        return False, {}, "Prescription payload must be an object."

    rx_id = None
    if rx_data.get("rx_id") is not None and str(rx_data.get("rx_id")).strip():
        ok, rx_id, err = validate_identifier(rx_data.get("rx_id"), "Prescription ID", 2, 40)
        if not ok:
            return False, {}, err

    ok, patient_name, err = validate_required_text(rx_data.get("patient_name"), "Patient name", 2, 100)
    if not ok:
        return False, {}, err

    patient_id = None
    if rx_data.get("patient_id") is not None and str(rx_data.get("patient_id")).strip():
        ok, patient_id, err = validate_identifier(rx_data.get("patient_id"), "Patient ID", 2, 40)
        if not ok:
            return False, {}, err

    ok, doctor_name, err = validate_required_text(rx_data.get("doctor_name"), "Doctor name", 2, 100)
    if not ok:
        return False, {}, err

    ok, hospital, err = _validate_optional_text(rx_data.get("hospital"), "Hospital / Clinic", 150, default="Apex Multispecialty Hospital")
    if not ok:
        return False, {}, err

    raw_date = rx_data.get("date")
    if raw_date is not None and str(raw_date).strip():
        ok, rx_date, err = validate_iso_date(raw_date, "Prescription date", must_be_future_or_today=False)
        if not ok:
            return False, {}, err
    else:
        rx_date = datetime.now().strftime("%Y-%m-%d")

    ok, status, err = _validate_optional_text(rx_data.get("status"), "Prescription status", 80, default="Pending Clinical Verification")
    if not ok:
        return False, {}, err

    raw_notes = rx_data.get("notes") if rx_data.get("notes") is not None else rx_data.get("diagnosis")
    ok, notes, err = _validate_optional_text(raw_notes, "Clinical notes", 400, default="")
    if not ok:
        return False, {}, err

    items = rx_data.get("items")
    if not isinstance(items, list) or len(items) == 0 or len(items) > 30:
        return False, {}, "Prescription must contain between 1 and 30 prescribed items."

    clean_items: List[Any] = []
    for idx, it in enumerate(items, start=1):
        if isinstance(it, str):
            ok, med_str, err = validate_required_text(it, f"Prescribed medicine #{idx}", 2, 150)
            if not ok:
                return False, {}, err
            clean_items.append(med_str)
        elif isinstance(it, dict):
            med_label = it.get("medicine") if it.get("medicine") is not None else it.get("name")
            ok, clean_med, err = validate_required_text(med_label, f"Prescribed medicine #{idx}", 2, 150)
            if not ok:
                return False, {}, err
            norm_item = dict(it)
            norm_item["medicine"] = clean_med
            if "qty" in it and it["qty"] is not None:
                ok, qty, err = parse_bounded_int(it["qty"], f"Prescribed quantity #{idx}", 1, 1000)
                if not ok:
                    return False, {}, err
                norm_item["qty"] = qty
            clean_items.append(norm_item)
        else:
            return False, {}, f"Prescribed item #{idx} format is invalid."

    return True, {
        "rx_id": rx_id,
        "patient_name": patient_name,
        "patient_id": patient_id,
        "doctor_name": doctor_name,
        "hospital": hospital,
        "date": rx_date,
        "status": status,
        "items": clean_items,
        "notes": notes,
        "verified_by": rx_data.get("verified_by"),
        "verified_at": rx_data.get("verified_at"),
    }, ""


def validate_narcotic_data(rec_data: Any, require_doctor_reg: bool = True) -> Tuple[bool, Dict[str, Any], str]:
    """Validate Schedule X NDPS controlled substance dispensation entry."""
    if not isinstance(rec_data, dict):
        return False, {}, "Narcotic register payload must be an object."

    ok, rx_id, err = validate_identifier(rec_data.get("rx_id"), "Prescription ID", 2, 40)
    if not ok:
        return False, {}, err

    ok, patient_name, err = validate_required_text(rec_data.get("patient_name"), "Patient name", 2, 100)
    if not ok:
        return False, {}, err

    ok, patient_phone, err = validate_indian_phone(rec_data.get("patient_phone"), required=False, field_name="Patient phone")
    if not ok:
        return False, {}, err

    ok, doctor_name, err = validate_required_text(rec_data.get("doctor_name"), "Prescribing doctor", 2, 100)
    if not ok:
        return False, {}, err

    raw_doc_reg = rec_data.get("doctor_reg_no")
    if require_doctor_reg:
        ok, doctor_reg_no, err = validate_required_text(raw_doc_reg, "Doctor registration number", 3, 50)
        if not ok:
            return False, {}, err
    else:
        ok, doctor_reg_no, err = _validate_optional_text(raw_doc_reg, "Doctor registration number", 50, default="")
        if not ok:
            return False, {}, err

    ok, medicine_name, err = validate_required_text(rec_data.get("medicine_name"), "Controlled medicine name", 2, 150)
    if not ok:
        return False, {}, err

    ok, batch_no, err = validate_required_text(rec_data.get("batch_no"), "Batch number", 2, 50)
    if not ok:
        return False, {}, err

    ok, quantity, err = parse_bounded_int(rec_data.get("quantity"), "Dispensed quantity", 1, 500)
    if not ok:
        return False, {}, err

    ok, pharmacist_name, err = validate_required_text(rec_data.get("pharmacist_name"), "Dispensing pharmacist", 2, 100)
    if not ok:
        return False, {}, err

    ok, pharmacist_reg_no, err = validate_required_text(rec_data.get("pharmacist_reg_no"), "Pharmacist registration number", 3, 50)
    if not ok:
        return False, {}, err

    return True, {
        "rx_id": rx_id,
        "patient_name": patient_name,
        "patient_phone": patient_phone or "+91 98200 00000",
        "doctor_name": doctor_name,
        "doctor_reg_no": doctor_reg_no,
        "medicine_name": medicine_name,
        "batch_no": batch_no,
        "quantity": quantity,
        "pharmacist_name": pharmacist_name,
        "pharmacist_reg_no": pharmacist_reg_no,
    }, ""


def validate_invoice_data(invoice_data: Any, strict_phone: bool = True) -> Tuple[bool, Dict[str, Any], str]:
    """Validate POS invoice line items, totals, payment method, and optional phone."""
    if not isinstance(invoice_data, dict):
        return False, {}, "Invoice payload must be an object."

    items = invoice_data.get("items")
    if not isinstance(items, list) or len(items) == 0 or len(items) > 100:
        return False, {}, "Invoice must contain between 1 and 100 line items."

    clean_items: List[Dict[str, Any]] = []
    for idx, it in enumerate(items, start=1):
        if not isinstance(it, dict):
            return False, {}, f"Invoice line item #{idx} must be an object."
        med_id = it.get("med_id") or it.get("id")
        med_name = it.get("name") or it.get("medicine")
        if not (med_id and str(med_id).strip()) and not (med_name and str(med_name).strip()):
            return False, {}, f"Invoice line item #{idx} must include a medicine ID or name."
        if med_id and contains_unsafe_markup(str(med_id)):
            return False, {}, f"Invoice line item #{idx} medicine ID contains disallowed characters."
        if med_name and contains_unsafe_markup(str(med_name)):
            return False, {}, f"Invoice line item #{idx} medicine name contains disallowed characters."

        raw_qty = it["qty"] if "qty" in it else 1
        ok, qty, err = parse_bounded_int(raw_qty, f"Item #{idx} quantity", 1, 10_000)
        if not ok:
            return False, {}, err

        ok, rate, err = parse_bounded_float(it.get("rate", 0.0), f"Item #{idx} rate", 0.0, 1_000_000.0)
        if not ok:
            return False, {}, err

        ok, amount, err = parse_bounded_float(it.get("amount", rate * qty), f"Item #{idx} amount", 0.0, 10_000_000.0)
        if not ok:
            return False, {}, err

        norm_it = dict(it)
        norm_it["qty"] = qty
        norm_it["rate"] = rate
        norm_it["amount"] = amount
        clean_items.append(norm_it)

    ok, subtotal, err = parse_bounded_float(invoice_data.get("subtotal", 0.0), "Subtotal", 0.0, 10_000_000.0)
    if not ok:
        return False, {}, err

    ok, gst_amount, err = parse_bounded_float(invoice_data.get("gst_amount", 0.0), "GST amount", 0.0, 10_000_000.0)
    if not ok:
        return False, {}, err

    raw_total = invoice_data.get("total_amount")
    if raw_total is None and "total_amount" not in invoice_data:
        raw_total = subtotal + gst_amount
    ok, total_amount, err = parse_bounded_float(raw_total, "Total amount", max_val=10_000_000.0, strictly_positive=True)
    if not ok:
        return False, {}, err

    raw_discount = invoice_data.get("discount_amount", 0.0)
    ok, discount_amount, err = parse_bounded_float(
        0.0 if raw_discount is None or raw_discount == "" else raw_discount,
        "Discount amount",
        0.0,
        10_000_000.0,
    )
    if not ok:
        return False, {}, err

    raw_redeemed = invoice_data.get("loyalty_points_redeemed", 0)
    ok, loyalty_points_redeemed, err = parse_bounded_int(
        0 if raw_redeemed is None or raw_redeemed == "" else raw_redeemed,
        "Loyalty points redeemed",
        0,
        1_000_000,
    )
    if not ok:
        return False, {}, err

    raw_method = invoice_data.get("payment_method") if invoice_data.get("payment_method") is not None else "Cash"
    ok, payment_method, err = validate_required_text(raw_method, "Payment method", 2, 50)
    if not ok:
        return False, {}, err

    raw_patient = invoice_data.get("patient_name")
    if raw_patient is None or (isinstance(raw_patient, str) and not raw_patient.strip()):
        patient_name = "Walk-in Customer"
    else:
        ok, patient_name, err = validate_required_text(raw_patient, "Customer name", 1, 100)
        if not ok:
            return False, {}, err

    ok, cashier_name, err = _validate_optional_text(invoice_data.get("cashier_name"), "Cashier name", 100, default="Cashier")
    if not ok:
        return False, {}, err

    raw_phone = invoice_data.get("patient_phone")
    clean_phone = ""
    if raw_phone is not None and str(raw_phone).strip():
        if strict_phone:
            ok, clean_phone, err = validate_indian_phone(raw_phone, required=True, field_name="Customer phone")
            if not ok:
                return False, {}, err
        else:
            ok, clean_phone, err = _validate_optional_text(raw_phone, "Customer phone", 40, default="")
            if not ok:
                return False, {}, err

    inv_id = None
    if invoice_data.get("invoice_id") is not None and str(invoice_data.get("invoice_id")).strip():
        ok, inv_id, err = validate_identifier(invoice_data.get("invoice_id"), "Invoice ID", 2, 40)
        if not ok:
            return False, {}, err

    return True, {
        "invoice_id": inv_id,
        "timestamp": invoice_data.get("timestamp"),
        "patient_name": patient_name,
        "patient_phone": clean_phone,
        "cashier_name": cashier_name,
        "payment_method": payment_method,
        "subtotal": subtotal,
        "gst_amount": gst_amount,
        "total_amount": total_amount,
        "discount_amount": discount_amount,
        "loyalty_points_redeemed": loyalty_points_redeemed,
        "items": clean_items,
    }, ""


def validate_delivery_data(deliv_data: Any) -> Tuple[bool, Dict[str, Any], str]:
    """Validate home delivery dispatch payload."""
    if not isinstance(deliv_data, dict):
        return False, {}, "Delivery payload must be an object."

    order_id = None
    if deliv_data.get("order_id") is not None and str(deliv_data.get("order_id")).strip():
        ok, order_id, err = validate_identifier(deliv_data.get("order_id"), "Order ID", 2, 40)
        if not ok:
            return False, {}, err

    ok, patient_name, err = validate_required_text(deliv_data.get("patient_name"), "Patient / Customer name", 2, 100)
    if not ok:
        return False, {}, err

    ok, address, err = validate_required_text(deliv_data.get("address"), "Delivery address", 5, 300)
    if not ok:
        return False, {}, err

    raw_phone = deliv_data.get("phone") if deliv_data.get("phone") is not None else deliv_data.get("patient_phone")
    ok, phone, err = validate_indian_phone(raw_phone, required=True, field_name="Customer phone")
    if not ok:
        return False, {}, err

    raw_items = deliv_data["items_count"] if "items_count" in deliv_data else 1
    ok, items_count, err = parse_bounded_int(raw_items, "Items count", 1, 500)
    if not ok:
        return False, {}, err

    raw_amt = deliv_data["amount"] if "amount" in deliv_data else 0.0
    ok, amount, err = parse_bounded_float(raw_amt, "Delivery amount", 0.0, 1_000_000.0)
    if not ok:
        return False, {}, err

    raw_otp = deliv_data["otp"] if "otp" in deliv_data else "4821"
    otp_str = str(raw_otp).strip() if raw_otp is not None and not isinstance(raw_otp, bool) else ""
    if not _OTP_RE.match(otp_str):
        return False, {}, "Delivery OTP must be a 4-digit numeric code."

    ok, agent_name, err = _validate_optional_text(deliv_data.get("agent_name"), "Delivery agent", 100, default="Unassigned Rider")
    if not ok:
        return False, {}, err

    ok, status, err = _validate_optional_text(deliv_data.get("status"), "Delivery status", 80, default="Packaging & Verification")
    if not ok:
        return False, {}, err

    ok, time_slot, err = _validate_optional_text(deliv_data.get("time_slot"), "Time slot", 60, default="15:00 - 16:30")
    if not ok:
        return False, {}, err

    default_pay = f"Cash on Delivery (₹{amount:.2f})" if amount > 0 else "Prepaid"
    ok, payment_status, err = _validate_optional_text(deliv_data.get("payment_status"), "Payment status", 80, default=default_pay)
    if not ok:
        return False, {}, err

    return True, {
        "order_id": order_id,
        "patient_name": patient_name,
        "address": address,
        "phone": phone,
        "agent_name": agent_name,
        "status": status,
        "time_slot": time_slot,
        "items_count": items_count,
        "cold_chain_pack": bool(deliv_data.get("cold_chain_pack")),
        "amount": amount,
        "payment_status": payment_status,
        "otp": otp_str,
    }, ""


def validate_purchase_order_data(po_data: Any) -> Tuple[bool, Dict[str, Any], str]:
    """Validate supplier purchase order / inward GRN payload."""
    if not isinstance(po_data, dict):
        return False, {}, "Purchase order payload must be an object."

    po_id = None
    if po_data.get("po_id") is not None and str(po_data.get("po_id")).strip():
        ok, po_id, err = validate_identifier(po_data.get("po_id"), "Purchase Order ID", 2, 40)
        if not ok:
            return False, {}, err

    ok, supplier_name, err = validate_required_text(po_data.get("supplier_name"), "Supplier name", 2, 120)
    if not ok:
        return False, {}, err

    raw_date = po_data.get("date") or po_data.get("order_date")
    if raw_date is not None and str(raw_date).strip():
        ok, po_date, err = validate_iso_date(raw_date, "Order date", must_be_future_or_today=False)
        if not ok:
            return False, {}, err
    else:
        po_date = datetime.now().strftime("%Y-%m-%d")

    raw_items = po_data.get("items") if "items" in po_data else po_data.get("items_json")
    if isinstance(raw_items, str):
        try:
            raw_items = json.loads(raw_items)
        except Exception:
            return False, {}, "Purchase order items JSON is malformed."
    if not isinstance(raw_items, list) or len(raw_items) == 0 or len(raw_items) > 200:
        return False, {}, "Purchase order must include at least 1 medicine item."

    clean_items: List[Any] = []
    for idx, it in enumerate(raw_items, start=1):
        if isinstance(it, str):
            ok, label, err = validate_required_text(it, f"PO item #{idx}", 2, 150)
            if not ok:
                return False, {}, err
            clean_items.append(label)
        elif isinstance(it, dict):
            label = it.get("medicine") or it.get("name") or it.get("med_name") or it.get("med_id") or it.get("id")
            ok, clean_label, err = validate_required_text(str(label or ""), f"PO item #{idx} medicine", 2, 150)
            if not ok:
                return False, {}, err
            raw_qty = it["qty"] if "qty" in it else None
            ok, qty, err = parse_bounded_int(raw_qty, f"PO item #{idx} quantity", 1, 100_000)
            if not ok:
                return False, {}, err
            raw_rate = it.get("rate")
            if raw_rate is None:
                raw_rate = it.get("cost_price")
            if raw_rate is None:
                raw_rate = it.get("cost", 0.0)
            ok, rate, err = parse_bounded_float(raw_rate, f"PO item #{idx} rate", 0.0, 1_000_000.0)
            if not ok:
                return False, {}, err
            norm_it = dict(it)
            norm_it["qty"] = qty
            norm_it["rate"] = rate
            clean_items.append(norm_it)
        else:
            return False, {}, f"PO item #{idx} format is invalid."

    raw_total = po_data["total_amount"] if "total_amount" in po_data else 0.0
    ok, total_amount, err = parse_bounded_float(raw_total, "Total amount", 0.0, 100_000_000.0)
    if not ok:
        return False, {}, err

    ok, status, err = _validate_optional_text(po_data.get("status"), "PO status", 80, default="Pending Delivery")
    if not ok:
        return False, {}, err

    ok, created_by, err = _validate_optional_text(po_data.get("created_by"), "Created by", 100, default="Inventory Manager")
    if not ok:
        return False, {}, err

    return True, {
        "po_id": po_id,
        "date": po_date,
        "supplier_name": supplier_name,
        "status": status,
        "items": clean_items,
        "total_amount": total_amount,
        "received_date": po_data.get("received_date"),
        "created_by": created_by,
        "auto_increment_stock": bool(po_data.get("auto_increment_stock", False)),
    }, ""


def validate_supplier_payout_data(payout_data: Any) -> Tuple[bool, Dict[str, Any], str]:
    """Validate pay-on-sale supplier settlement payload."""
    if not isinstance(payout_data, dict):
        return False, {}, "Supplier payout payload must be an object."

    ok, supplier_name, err = validate_required_text(payout_data.get("supplier_name"), "Supplier name", 2, 120)
    if not ok:
        return False, {}, err

    ok, amount_paid, err = parse_bounded_float(
        payout_data.get("amount_paid"),
        "Settlement amount",
        max_val=10_000_000.0,
        strictly_positive=True,
    )
    if not ok:
        return False, {}, err

    raw_units = payout_data.get("units_settled", 0)
    if raw_units is None or raw_units == "":
        units_settled = 0
    else:
        ok, units_settled, err = parse_bounded_int(raw_units, "Units settled", 0, 1_000_000)
        if not ok:
            return False, {}, err

    raw_rate = payout_data.get("rate", 0.0)
    if raw_rate is None or raw_rate == "":
        rate = 0.0
    else:
        ok, rate, err = parse_bounded_float(raw_rate, "Unit rate", 0.0, 1_000_000.0)
        if not ok:
            return False, {}, err

    ok, payment_mode, err = _validate_optional_text(payout_data.get("payment_mode"), "Payment mode", 60, default="NEFT Bank Transfer")
    if not ok:
        return False, {}, err

    ok, reference_no, err = _validate_optional_text(payout_data.get("reference_no"), "Reference number", 80, default="")
    if not ok:
        return False, {}, err

    ok, notes, err = _validate_optional_text(payout_data.get("notes"), "Notes", 250, default="")
    if not ok:
        return False, {}, err

    ok, paid_by, err = _validate_optional_text(payout_data.get("paid_by"), "Paid by", 100, default="Admin")
    if not ok:
        return False, {}, err

    batch_id = payout_data.get("batch_id")
    if batch_id is not None and str(batch_id).strip():
        ok, batch_id, err = parse_bounded_int(batch_id, "Consignment batch ID", 1, 10_000_000)
        if not ok:
            return False, {}, err
    else:
        batch_id = None

    return True, {
        "supplier_name": supplier_name,
        "batch_id": batch_id,
        "po_id": sanitize_text(payout_data.get("po_id"), 40),
        "medicine_name": sanitize_text(payout_data.get("medicine_name"), 150),
        "units_settled": units_settled,
        "rate": rate,
        "amount_paid": amount_paid,
        "payment_mode": payment_mode,
        "reference_no": reference_no,
        "notes": notes,
        "paid_by": paid_by,
    }, ""


def validate_supplier_data(sup_data: Any) -> Tuple[bool, Dict[str, Any], str]:
    """Validate supplier directory registration payload."""
    if not isinstance(sup_data, dict):
        return False, {}, "Supplier payload must be an object."

    ok, name, err = validate_required_text(sup_data.get("name"), "Supplier name", 2, 120)
    if not ok:
        return False, {}, err

    ok, contact_person, err = _validate_optional_text(sup_data.get("contact_person"), "Contact person", 100, default="")
    if not ok:
        return False, {}, err

    ok, phone, err = validate_indian_phone(sup_data.get("phone"), required=False, field_name="Supplier phone")
    if not ok:
        return False, {}, err

    ok, email, err = validate_email(sup_data.get("email"), required=False)
    if not ok:
        return False, {}, err

    ok, gstin, err = validate_gstin(sup_data.get("gstin"), required=False)
    if not ok:
        return False, {}, err

    ok, address, err = _validate_optional_text(sup_data.get("address"), "Supplier address", 250, default="")
    if not ok:
        return False, {}, err

    ok, payment_terms, err = _validate_optional_text(sup_data.get("payment_terms"), "Payment terms", 80, default="30 Days Net")
    if not ok:
        return False, {}, err

    return True, {
        "id": sup_data.get("id"),
        "name": name,
        "contact_person": contact_person,
        "phone": phone,
        "email": email,
        "gstin": gstin,
        "address": address,
        "payment_terms": payment_terms,
    }, ""


def validate_temperature_reading(sensor_id: Any, temp: Any) -> Tuple[bool, Dict[str, Any], str]:
    """Validate cold-chain IoT temperature probe measurement."""
    ok, clean_sensor, err = validate_required_text(sensor_id, "Sensor ID", 2, 60)
    if not ok:
        return False, {}, err

    ok, parsed_temp, err = parse_bounded_float(temp, "Temperature", -50.0, 60.0)
    if not ok:
        return False, {}, err

    return True, {"sensor_id": clean_sensor, "temperature": parsed_temp}, ""


def validate_z_report_data(z_data: Any) -> Tuple[bool, Dict[str, Any], str]:
    """Validate end-of-day Z-Report reconciliation payload."""
    if not isinstance(z_data, dict):
        return False, {}, "Z-Report payload must be an object."

    raw_date = z_data.get("report_date")
    if raw_date is None or (isinstance(raw_date, str) and not raw_date.strip()):
        report_date = datetime.now().strftime("%Y-%m-%d")
    elif isinstance(raw_date, str) and raw_date.strip().lower() == "all":
        report_date = "all"
    else:
        ok, report_date, err = validate_iso_date(raw_date, "Report date", must_be_future_or_today=False)
        if not ok:
            return False, {}, err

    ok, opening_float, err = parse_bounded_float(z_data.get("opening_float", 2000.0), "Opening float", 0.0, 10_000_000.0)
    if not ok:
        return False, {}, err

    ok, cash_sales, err = parse_bounded_float(z_data.get("cash_sales", 0.0), "Cash sales", 0.0, 100_000_000.0)
    if not ok:
        return False, {}, err

    ok, cash_payouts, err = parse_bounded_float(z_data.get("cash_payouts", 0.0), "Cash payouts", 0.0, 100_000_000.0)
    if not ok:
        return False, {}, err

    expected_default = opening_float + cash_sales - cash_payouts
    ok, expected_cash, err = parse_bounded_float(z_data.get("expected_cash", expected_default), "Expected cash", -10_000_000.0, 100_000_000.0)
    if not ok:
        return False, {}, err

    ok, actual_cash, err = parse_bounded_float(z_data.get("actual_cash", expected_cash), "Actual cash", 0.0, 100_000_000.0)
    if not ok:
        return False, {}, err

    ok, total_sales, err = parse_bounded_float(z_data.get("total_sales", 0.0), "Total sales", 0.0, 100_000_000.0)
    if not ok:
        return False, {}, err

    ok, upi_sales, err = parse_bounded_float(z_data.get("upi_sales", 0.0), "UPI sales", 0.0, 100_000_000.0)
    if not ok:
        return False, {}, err

    ok, card_sales, err = parse_bounded_float(z_data.get("card_sales", 0.0), "Card sales", 0.0, 100_000_000.0)
    if not ok:
        return False, {}, err

    ok, total_gst, err = parse_bounded_float(z_data.get("total_gst", 0.0), "Total GST", 0.0, 100_000_000.0)
    if not ok:
        return False, {}, err

    ok, total_bills, err = parse_bounded_int(z_data.get("total_bills", 0), "Total bills", 0, 1_000_000)
    if not ok:
        return False, {}, err

    ok, notes, err = _validate_optional_text(z_data.get("notes"), "Closing notes", 300, default="Clean End-of-Day Close")
    if not ok:
        return False, {}, err

    return True, {
        "report_date": report_date,
        "opening_float": opening_float,
        "cash_sales": cash_sales,
        "cash_payouts": cash_payouts,
        "expected_cash": expected_cash,
        "actual_cash": actual_cash,
        "variance": float(z_data.get("variance", actual_cash - expected_cash)),
        "upi_sales": upi_sales,
        "card_sales": card_sales,
        "total_sales": total_sales,
        "total_gst": total_gst,
        "total_bills": total_bills,
        "notes": notes,
    }, ""


def validate_settings_dict(cfg_dict: Any) -> Tuple[bool, Dict[str, Any], str]:
    """Validate merged centralized AppConfig dictionary."""
    if not isinstance(cfg_dict, dict):
        return False, {}, "Settings payload must be an object."

    store = cfg_dict.get("store", {})
    inv = cfg_dict.get("inventory", {})
    rec = cfg_dict.get("receipt", {})
    sys_cfg = cfg_dict.get("system", {})
    if not all(isinstance(s, dict) for s in (store, inv, rec, sys_cfg)):
        return False, {}, "Configuration sections must be objects."

    ok, store_name, err = validate_required_text(store.get("name"), "Store name", 2, 120)
    if not ok:
        return False, {}, err

    ok, branch, err = _validate_optional_text(store.get("branch"), "Branch name", 120, default="")
    if not ok:
        return False, {}, err

    ok, phone, err = validate_indian_phone(store.get("phone"), required=False, field_name="Store phone")
    if not ok:
        return False, {}, err

    ok, email, err = validate_email(store.get("email"), required=False)
    if not ok:
        return False, {}, err

    ok, gstin, err = validate_gstin(store.get("gstin"), required=False)
    if not ok:
        return False, {}, err

    ok, dl_number, err = _validate_optional_text(store.get("dl_number"), "Drug license number", 60, default="")
    if not ok:
        return False, {}, err

    ok, low_stock, err = parse_bounded_int(inv.get("low_stock_threshold", 20), "Low stock threshold", 0, 100_000)
    if not ok:
        return False, {}, err

    ok, exp_days, err = parse_bounded_int(inv.get("expiring_days_threshold", 180), "Expiring days threshold", 1, 3650)
    if not ok:
        return False, {}, err

    ok, gst_pct, err = parse_bounded_float(inv.get("default_gst_percent", 12.0), "Default GST percent", 0.0, 28.0)
    if not ok:
        return False, {}, err

    ok, min_temp, err = parse_bounded_float(inv.get("cold_chain_min_temp", 2.0), "Cold-chain min temperature", -30.0, 30.0)
    if not ok:
        return False, {}, err

    ok, max_temp, err = parse_bounded_float(inv.get("cold_chain_max_temp", 8.0), "Cold-chain max temperature", -30.0, 30.0)
    if not ok:
        return False, {}, err

    if min_temp >= max_temp:
        return False, {}, "Cold-chain min temperature must be strictly less than max temperature."

    ok, loyalty_rate, err = parse_bounded_float(rec.get("loyalty_rate", 1.0), "Loyalty rate", 0.0, 100.0)
    if not ok:
        return False, {}, err

    ok, refresh_ms, err = parse_bounded_int(sys_cfg.get("auto_refresh_interval_ms", 4000), "Auto refresh interval", 500, 300_000)
    if not ok:
        return False, {}, err

    ok, timeout_mins, err = parse_bounded_int(sys_cfg.get("session_timeout_minutes", 60), "Session timeout", 1, 1440)
    if not ok:
        return False, {}, err

    return True, cfg_dict, ""


def validate_adr_report_data(adr_data: Any) -> Tuple[bool, Dict[str, Any], str]:
    """Validate Adverse Drug Reaction (ADR) pharmacovigilance report payload."""
    if not isinstance(adr_data, dict):
        return False, {}, "ADR report payload must be an object."

    adr_id = None
    if adr_data.get("adr_id") is not None and str(adr_data.get("adr_id")).strip():
        ok, adr_id, err = validate_identifier(adr_data.get("adr_id"), "ADR ID", 2, 40)
        if not ok:
            return False, {}, err

    ok, patient_name, err = validate_required_text(adr_data.get("patient_name"), "Patient name", 2, 100)
    if not ok:
        return False, {}, err

    patient_id = ""
    if adr_data.get("patient_id") is not None and str(adr_data.get("patient_id")).strip():
        ok, patient_id, err = validate_identifier(adr_data.get("patient_id"), "Patient ID", 2, 40)
        if not ok:
            return False, {}, err

    ok, medicine_name, err = validate_required_text(adr_data.get("medicine_name"), "Suspected medicine", 2, 150)
    if not ok:
        return False, {}, err

    ok, batch_no, err = _validate_optional_text(adr_data.get("batch_no"), "Batch number", 50, default="")
    if not ok:
        return False, {}, err

    severity = adr_data.get("severity")
    if not isinstance(severity, str) or severity.strip() not in ALLOWED_ADR_SEVERITIES:
        return False, {}, f"Severity must be one of: {', '.join(sorted(ALLOWED_ADR_SEVERITIES))}."
    clean_severity = severity.strip()

    causality = adr_data.get("causality")
    if not isinstance(causality, str) or causality.strip() not in ALLOWED_ADR_CAUSALITIES:
        return False, {}, f"WHO-UMC causality must be one of: {', '.join(sorted(ALLOWED_ADR_CAUSALITIES))}."
    clean_causality = causality.strip()

    ok, reaction_desc, err = validate_required_text(adr_data.get("reaction_desc"), "Adverse reaction description", 5, 500)
    if not ok:
        return False, {}, err

    ok, action_taken, err = validate_required_text(adr_data.get("action_taken"), "Clinical action taken", 3, 150)
    if not ok:
        return False, {}, err

    ok, outcome, err = _validate_optional_text(adr_data.get("outcome"), "Patient outcome", 80, default="Recovering")
    if not ok:
        return False, {}, err

    raw_reporter = adr_data.get("reported_by")
    if raw_reporter is None:
        raw_reporter = "Clinical Pharmacist"
    ok, reported_by, err = validate_required_text(raw_reporter, "Reported by", 2, 100)
    if not ok:
        return False, {}, err

    ok, status, err = _validate_optional_text(adr_data.get("status"), "ADR status", 80, default="Logged & Reported to PvPI")
    if not ok:
        return False, {}, err

    return True, {
        "adr_id": adr_id,
        "patient_name": patient_name,
        "patient_id": patient_id,
        "medicine_name": medicine_name,
        "batch_no": batch_no,
        "severity": clean_severity,
        "causality": clean_causality,
        "reaction_desc": reaction_desc,
        "action_taken": action_taken,
        "outcome": outcome,
        "reported_by": reported_by,
        "status": status,
    }, ""


def validate_clinical_intervention_data(int_data: Any) -> Tuple[bool, Dict[str, Any], str]:
    """Validate MTM, PPR 2015 patient counseling, or renal dose intervention record."""
    if not isinstance(int_data, dict):
        return False, {}, "Clinical intervention payload must be an object."

    intervention_id = None
    if int_data.get("intervention_id") is not None and str(int_data.get("intervention_id")).strip():
        ok, intervention_id, err = validate_identifier(int_data.get("intervention_id"), "Intervention ID", 2, 40)
        if not ok:
            return False, {}, err

    ok, patient_name, err = validate_required_text(int_data.get("patient_name"), "Patient name", 2, 100)
    if not ok:
        return False, {}, err

    ok, patient_phone, err = validate_indian_phone(int_data.get("patient_phone"), required=False, field_name="Patient phone")
    if not ok:
        return False, {}, err

    ok, intervention_type, err = validate_required_text(int_data.get("intervention_type"), "Intervention type", 3, 80)
    if not ok:
        return False, {}, err

    rx_id = ""
    if int_data.get("rx_id") is not None and str(int_data.get("rx_id")).strip():
        ok, rx_id, err = validate_identifier(int_data.get("rx_id"), "Prescription ID", 2, 40)
        if not ok:
            return False, {}, err

    ok, medicine_involved, err = validate_required_text(int_data.get("medicine_involved"), "Medicine involved", 2, 150)
    if not ok:
        return False, {}, err

    ok, clinical_finding, err = validate_required_text(int_data.get("clinical_finding"), "Clinical finding", 5, 500)
    if not ok:
        return False, {}, err

    ok, recommendation_action, err = validate_required_text(int_data.get("recommendation_action"), "Recommendation / action", 5, 500)
    if not ok:
        return False, {}, err

    ok, physician_notified, err = _validate_optional_text(int_data.get("physician_notified"), "Physician notified", 120, default="")
    if not ok:
        return False, {}, err

    ok, outcome_status, err = _validate_optional_text(int_data.get("outcome_status"), "Outcome status", 80, default="Accepted & Implemented")
    if not ok:
        return False, {}, err

    raw_pharma = int_data.get("pharmacist_name")
    if raw_pharma is None:
        raw_pharma = "Clinical Pharmacist"
    ok, pharmacist_name, err = validate_required_text(raw_pharma, "Pharmacist name", 2, 100)
    if not ok:
        return False, {}, err

    return True, {
        "intervention_id": intervention_id,
        "patient_name": patient_name,
        "patient_phone": patient_phone,
        "intervention_type": intervention_type,
        "rx_id": rx_id,
        "medicine_involved": medicine_involved,
        "clinical_finding": clinical_finding,
        "recommendation_action": recommendation_action,
        "physician_notified": physician_notified,
        "outcome_status": outcome_status,
        "pharmacist_name": pharmacist_name,
    }, ""


def validate_pharmacist_rx_data(rx_payload: Any) -> Tuple[bool, Dict[str, Any], str]:
    """Validate Clinical Pharmacist OTC or Collaborative Practice (CPA) prescription payload."""
    if not isinstance(rx_payload, dict):
        return False, {}, "Pharmacist prescription payload must be an object."

    mode = rx_payload.get("prescribe_mode")
    if not isinstance(mode, str) or mode.strip() not in ALLOWED_PRESCRIBE_MODES:
        return False, {}, f"Prescribe mode must be one of: {', '.join(sorted(ALLOWED_PRESCRIBE_MODES))}."
    clean_mode = mode.strip()

    ok, patient_name, err = validate_required_text(rx_payload.get("patient_name"), "Patient name", 2, 100)
    if not ok:
        return False, {}, err

    ok, patient_phone, err = validate_indian_phone(rx_payload.get("patient_phone"), required=False, field_name="Patient phone")
    if not ok:
        return False, {}, err

    raw_pharma = rx_payload.get("pharmacist_name")
    if raw_pharma is None:
        raw_pharma = "Clinical Pharmacist"
    ok, pharmacist_name, err = validate_required_text(raw_pharma, "Pharmacist name", 2, 100)
    if not ok:
        return False, {}, err

    ok, indication, err = validate_required_text(rx_payload.get("indication"), "Clinical indication / symptoms", 3, 200)
    if not ok:
        return False, {}, err

    ok, counseling_notes, err = _validate_optional_text(rx_payload.get("counseling_notes"), "Counseling notes", 400, default="")
    if not ok:
        return False, {}, err

    if clean_mode == "Collaborative Practice (CPA)":
        ok, collaborating_doctor, err = validate_required_text(
            rx_payload.get("collaborating_doctor"),
            "Collaborating RMP physician",
            3,
            120,
        )
        if not ok:
            return False, {}, err
    else:
        collaborating_doctor = ""

    items = rx_payload.get("items")
    if not isinstance(items, list) or len(items) == 0 or len(items) > 20:
        return False, {}, "Prescription must contain between 1 and 20 medicine items."

    clean_items: List[Dict[str, Any]] = []
    for idx, it in enumerate(items, start=1):
        if not isinstance(it, dict):
            return False, {}, f"Prescribed item #{idx} must be an object."
        ok, medicine, err = validate_required_text(it.get("medicine") or it.get("name"), f"Item #{idx} medicine", 2, 150)
        if not ok:
            return False, {}, err
        ok, dosage, err = validate_required_text(it.get("dosage"), f"Item #{idx} dosage", 2, 120)
        if not ok:
            return False, {}, err
        ok, qty, err = parse_bounded_int(it.get("qty"), f"Item #{idx} quantity", 1, 500)
        if not ok:
            return False, {}, err
        ok, duration, err = validate_required_text(it.get("duration"), f"Item #{idx} duration", 2, 80)
        if not ok:
            return False, {}, err
        clean_it = dict(it)
        clean_it["medicine"] = medicine
        clean_it["dosage"] = dosage
        clean_it["qty"] = qty
        clean_it["duration"] = duration
        clean_items.append(clean_it)

    return True, {
        "prescribe_mode": clean_mode,
        "patient_name": patient_name,
        "patient_phone": patient_phone,
        "pharmacist_name": pharmacist_name,
        "indication": indication,
        "counseling_notes": counseling_notes,
        "collaborating_doctor": collaborating_doctor,
        "items": clean_items,
    }, ""


def validate_sales_return_data(return_data: Any) -> Tuple[bool, Dict[str, Any], str]:
    """Validate POS sales return / refund / credit note payload."""
    if not isinstance(return_data, dict):
        return False, {}, "Sales return payload must be an object."

    return_id = None
    if return_data.get("return_id") is not None and str(return_data.get("return_id")).strip():
        ok, return_id, err = validate_identifier(return_data.get("return_id"), "Return ID", 2, 40)
        if not ok:
            return False, {}, err

    ok, invoice_id, err = validate_identifier(return_data.get("invoice_id"), "Invoice ID", 2, 40)
    if not ok:
        return False, {}, err

    raw_patient = return_data.get("patient_name")
    if raw_patient is None or (isinstance(raw_patient, str) and not raw_patient.strip()):
        patient_name = "Counter Customer"
    else:
        ok, patient_name, err = validate_required_text(raw_patient, "Customer name", 1, 100)
        if not ok:
            return False, {}, err

    ok, reason, err = validate_required_text(return_data.get("reason"), "Return reason", 3, 200)
    if not ok:
        return False, {}, err

    raw_method = return_data.get("refund_method") or "Cash Refund"
    if not isinstance(raw_method, str) or raw_method.strip() not in ALLOWED_REFUND_METHODS:
        return False, {}, f"Refund method must be one of: {', '.join(sorted(ALLOWED_REFUND_METHODS))}."
    refund_method = raw_method.strip()

    ok, refund_amount, err = parse_bounded_float(
        return_data.get("refund_amount"),
        "Refund amount",
        max_val=1_000_000.0,
        strictly_positive=True,
    )
    if not ok:
        return False, {}, err

    raw_restock = return_data.get("restocked", True)
    restocked = bool(raw_restock)

    ok, processed_by, err = _validate_optional_text(return_data.get("processed_by"), "Processed by", 100, default="Staff")
    if not ok:
        return False, {}, err

    items = return_data.get("items")
    if not isinstance(items, list) or len(items) == 0 or len(items) > 50:
        return False, {}, "Return must include between 1 and 50 items."

    clean_items: List[Dict[str, Any]] = []
    for idx, it in enumerate(items, start=1):
        if not isinstance(it, dict):
            return False, {}, f"Return item #{idx} must be an object."
        item_name = it.get("name") or it.get("medicine")
        ok, clean_name, err = validate_required_text(item_name, f"Return item #{idx} name", 1, 150)
        if not ok:
            return False, {}, err
        med_id = None
        if it.get("med_id") is not None and str(it.get("med_id")).strip():
            ok, med_id, err = validate_identifier(it.get("med_id"), f"Return item #{idx} medicine ID", 2, 40)
            if not ok:
                return False, {}, err
        ok, qty, err = parse_bounded_int(it.get("qty", 1), f"Return item #{idx} quantity", 1, 10_000)
        if not ok:
            return False, {}, err
        ok, rate, err = parse_bounded_float(it.get("rate", 0.0), f"Return item #{idx} rate", 0.0, 1_000_000.0)
        if not ok:
            return False, {}, err
        ok, amount, err = parse_bounded_float(it.get("amount", rate * qty), f"Return item #{idx} amount", 0.0, 1_000_000.0)
        if not ok:
            return False, {}, err
        clean_items.append({
            "med_id": med_id,
            "name": clean_name,
            "qty": qty,
            "rate": rate,
            "amount": amount,
        })

    return True, {
        "return_id": return_id,
        "invoice_id": invoice_id,
        "patient_name": patient_name,
        "reason": reason,
        "refund_method": refund_method,
        "refund_amount": round(refund_amount, 2),
        "restocked": restocked,
        "processed_by": processed_by,
        "items": clean_items,
    }, ""


def validate_discount_campaign_data(d_data: Dict[str, Any]) -> Tuple[bool, Dict[str, Any], str]:
    """Validate an Admin-governed pharmacy discount campaign payload."""
    if not isinstance(d_data, dict):
        return False, {}, "Discount campaign payload must be an object."

    raw_id = d_data.get("discount_id") or f"DSC-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    ok, discount_id, err = validate_identifier(raw_id, "Discount ID", 3, 40)
    if not ok:
        return False, {}, err

    ok, title, err = validate_required_text(d_data.get("title"), "Campaign title", 3, 120)
    if not ok:
        return False, {}, err

    raw_scope = str(d_data.get("scope") or "MEDICINE").strip().upper()
    if raw_scope not in ALLOWED_DISCOUNT_SCOPES:
        return False, {}, f"Discount scope must be one of: {', '.join(sorted(ALLOWED_DISCOUNT_SCOPES))}."

    raw_target = d_data.get("target_value")
    if raw_scope == "ALL":
        target_value = "Store-Wide (Non-Schedule X)"
        target_name = str(d_data.get("target_name") or "All OTC & Eligible Medicines").strip()[:150]
    elif raw_scope == "NEAR_EXPIRY":
        ok_days, days_val, err_days = parse_bounded_int(
            raw_target if raw_target not in (None, "") else 120,
            "Near-expiry threshold (days)",
            1,
            365,
        )
        if not ok_days:
            return False, {}, err_days
        target_value = str(days_val)
        target_name = str(d_data.get("target_name") or f"Batches expiring within {days_val} days").strip()[:150]
    elif raw_scope == "MEDICINE":
        ok_t, target_value, err_t = validate_identifier(raw_target, "Target medicine ID", 2, 40)
        if not ok_t:
            return False, {}, err_t
        ok_tn, target_name, err_tn = _validate_optional_text(d_data.get("target_name"), "Target medicine name", 150, default=target_value)
        if not ok_tn:
            return False, {}, err_tn
    else:  # CATEGORY
        ok_t, target_value, err_t = validate_required_text(raw_target, "Target category", 2, 80)
        if not ok_t:
            return False, {}, err_t
        target_name = str(d_data.get("target_name") or target_value).strip()[:150]

    ok, discount_pct, err = parse_bounded_float(
        d_data.get("discount_pct"),
        "Discount percentage",
        max_val=50.0,
        strictly_positive=True,
    )
    if not ok:
        return False, {}, err
    if discount_pct < 0.5:
        return False, {}, "Discount percentage must be at least 0.5%."

    raw_valid = d_data.get("valid_until")
    if raw_valid is None or not str(raw_valid).strip():
        valid_until = (datetime.now() + timedelta(days=90)).strftime("%Y-%m-%d")
    else:
        ok, valid_until, err = validate_iso_date(str(raw_valid), "Valid until date", must_be_future_or_today=True)
        if not ok:
            return False, {}, err

    ok, reason, err = _validate_optional_text(
        d_data.get("reason") or d_data.get("governance_note"),
        "Governance note",
        240,
        default="Store Admin Authorized Offer",
    )
    if not ok:
        return False, {}, err

    ok, approved_by, err = _validate_optional_text(
        d_data.get("approved_by"),
        "Approved by",
        100,
        default="Store Admin",
    )
    if not ok:
        return False, {}, err

    ok, approver_role, err = _validate_optional_text(
        d_data.get("approver_role"),
        "Approver role",
        60,
        default="Admin",
    )
    if not ok:
        return False, {}, err

    is_active = bool(d_data.get("is_active", True))

    return True, {
        "discount_id": discount_id,
        "title": title,
        "scope": raw_scope,
        "target_value": target_value,
        "target_name": target_name,
        "discount_pct": round(discount_pct, 2),
        "valid_until": valid_until,
        "reason": reason,
        "approved_by": approved_by,
        "approver_role": approver_role,
        "is_active": is_active,
    }, ""


def validate_tenant_data(t_data: Dict[str, Any]) -> Tuple[bool, Dict[str, Any], str]:
    """Validate a SaaS client pharmacy tenant payload for Super Admin licensing & onboarding."""
    if not isinstance(t_data, dict):
        return False, {}, "Client pharmacy payload must be an object."

    ok, pharmacy_name, err = validate_required_text(t_data.get("pharmacy_name"), "Pharmacy name", 3, 120)
    if not ok:
        return False, {}, err

    ok, owner_name, err = validate_required_text(t_data.get("owner_name"), "Owner / Director name", 2, 100)
    if not ok:
        return False, {}, err

    ok, owner_phone, err = validate_required_text(t_data.get("owner_phone"), "Owner contact phone", 7, 20)
    if not ok:
        return False, {}, err

    ok, owner_email, err = _validate_optional_text(t_data.get("owner_email"), "Owner email", 120, default="")
    if not ok:
        return False, {}, err

    ok, city, err = validate_required_text(t_data.get("city"), "City / Region", 2, 80)
    if not ok:
        return False, {}, err

    ok, drug_license, err = validate_required_text(t_data.get("drug_license"), "Drug License No.", 3, 60)
    if not ok:
        return False, {}, err

    ok, gstin, err = _validate_optional_text(t_data.get("gstin"), "GSTIN", 20, default="")
    if not ok:
        return False, {}, err

    raw_plan = str(t_data.get("plan") or "Pro Clinical").strip()
    if raw_plan not in ALLOWED_TENANT_PLANS:
        return False, {}, f"Subscription plan must be one of: {', '.join(sorted(ALLOWED_TENANT_PLANS))}."

    default_fee = {"Starter": 1999.0, "Pro Clinical": 4999.0, "Enterprise Chain": 9999.0}[raw_plan]
    ok, monthly_fee, err = parse_bounded_float(
        t_data.get("monthly_fee", default_fee),
        "Monthly license fee",
        0.0,
        500_000.0,
    )
    if not ok:
        return False, {}, err

    raw_status = str(t_data.get("status") or "Active").strip()
    if raw_status not in ALLOWED_TENANT_STATUSES:
        return False, {}, f"License status must be one of: {', '.join(sorted(ALLOWED_TENANT_STATUSES))}."

    raw_expiry = t_data.get("license_expiry")
    if raw_expiry is None or not str(raw_expiry).strip():
        license_expiry = (datetime.now() + timedelta(days=365)).strftime("%Y-%m-%d")
    else:
        ok, license_expiry, err = validate_iso_date(str(raw_expiry), "License expiry date", must_be_future_or_today=False)
        if not ok:
            return False, {}, err

    ok, max_terminals, err = parse_bounded_int(t_data.get("max_terminals", 5), "Max terminals", 1, 200)
    if not ok:
        return False, {}, err

    raw_modules = t_data.get("modules")
    if raw_modules is None:
        modules = ["pos", "inventory", "admin"]
    elif isinstance(raw_modules, list):
        modules = [str(m).strip() for m in raw_modules if isinstance(m, str) and str(m).strip() and not contains_unsafe_markup(str(m))]
        if not modules:
            modules = ["pos"]
    else:
        return False, {}, "Enabled modules must be a list."

    raw_admin_user = t_data.get("admin_username")
    if raw_admin_user is None or not str(raw_admin_user).strip():
        slug = re.sub(r"[^a-z0-9]", "", pharmacy_name.lower())[:10] or "client"
        admin_username = f"admin_{slug}"
    else:
        ok, admin_username, err = validate_required_text(raw_admin_user, "Store Admin username", 3, 50)
        if not ok:
            return False, {}, err

    ok, support_notes, err = _validate_optional_text(t_data.get("support_notes"), "Support notes", 300, default="")
    if not ok:
        return False, {}, err

    tenant_id = None
    if t_data.get("tenant_id") is not None and str(t_data.get("tenant_id")).strip():
        ok, tenant_id, err = validate_identifier(t_data.get("tenant_id"), "Tenant ID", 3, 40)
        if not ok:
            return False, {}, err

    license_key = None
    if t_data.get("license_key") is not None and str(t_data.get("license_key")).strip():
        ok, license_key, err = validate_required_text(t_data.get("license_key"), "License key", 8, 40)
        if not ok:
            return False, {}, err

    clean_out: Dict[str, Any] = {
        "pharmacy_name": pharmacy_name,
        "owner_name": owner_name,
        "owner_phone": owner_phone,
        "owner_email": owner_email,
        "city": city,
        "drug_license": drug_license,
        "gstin": gstin,
        "plan": raw_plan,
        "monthly_fee": round(monthly_fee, 2),
        "status": raw_status,
        "license_expiry": license_expiry,
        "max_terminals": max_terminals,
        "modules": modules,
        "admin_username": admin_username,
        "support_notes": support_notes,
    }
    if tenant_id:
        clean_out["tenant_id"] = tenant_id
    if license_key:
        clean_out["license_key"] = license_key
    return True, clean_out, ""


def validate_bank_config_data(data: Dict[str, Any]) -> Tuple[bool, Dict[str, Any], str]:
    """Validate Store Admin receiving bank account and UPI ID configuration."""
    if not isinstance(data, dict):
        return False, {}, "Bank configuration payload must be an object."

    ok, account_holder, err = validate_required_text(data.get("account_holder"), "Account holder name", 2, 120)
    if not ok:
        return False, {}, err

    ok, bank_name, err = validate_required_text(data.get("bank_name"), "Bank name", 2, 100)
    if not ok:
        return False, {}, err

    raw_acc = str(data.get("account_number") or "").replace(" ", "").strip()
    if len(raw_acc) < 6 or len(raw_acc) > 24 or not re.match(r"^[A-Za-z0-9]+$", raw_acc):
        return False, {}, "Account number must be 6-24 alphanumeric characters."

    raw_ifsc = str(data.get("ifsc_code") or "").strip().upper()
    if len(raw_ifsc) < 4 or len(raw_ifsc) > 20 or not re.match(r"^[A-Z0-9]+$", raw_ifsc):
        return False, {}, "IFSC code must be 4-20 alphanumeric characters."

    raw_upi = str(data.get("upi_id") or "").strip()
    if len(raw_upi) < 5 or len(raw_upi) > 80 or "@" not in raw_upi or contains_unsafe_markup(raw_upi) or " " in raw_upi:
        return False, {}, "UPI ID must be valid (e.g. apexpharmacy@hdfcbank)."

    ok, merchant_name, err = validate_required_text(data.get("merchant_name") or account_holder, "Merchant display name", 2, 100)
    if not ok:
        return False, {}, err

    ok, branch_name, err = _validate_optional_text(data.get("branch_name"), "Bank branch", 100, default="")
    if not ok:
        return False, {}, err

    return True, {
        "account_holder": account_holder,
        "bank_name": bank_name,
        "account_number": raw_acc,
        "ifsc_code": raw_ifsc,
        "upi_id": raw_upi,
        "merchant_name": merchant_name,
        "branch_name": branch_name,
    }, ""


def validate_payroll_update_data(data: Dict[str, Any]) -> Tuple[bool, Dict[str, Any], str]:
    """Validate employee salary, bonus, joining date, and payment mode update."""
    if not isinstance(data, dict):
        return False, {}, "Payroll payload must be an object."

    ok, base_salary, err = parse_bounded_float(data.get("base_salary", 0.0), "Base salary", 0.0, 1_000_000.0)
    if not ok:
        return False, {}, err

    ok, bonus_amount, err = parse_bounded_float(data.get("bonus_amount", 0.0), "Bonus / extra pay", 0.0, 500_000.0)
    if not ok:
        return False, {}, err

    ok, bonus_note, err = _validate_optional_text(data.get("bonus_note"), "Bonus note", 160, default="")
    if not ok:
        return False, {}, err

    raw_join = data.get("joining_date")
    if raw_join is None or not str(raw_join).strip():
        joining_date = datetime.now().strftime("%Y-%m-%d")
    else:
        ok, joining_date, err = validate_iso_date(str(raw_join), "Joining date", must_be_future_or_today=False)
        if not ok:
            return False, {}, err

    raw_mode = str(data.get("payment_mode") or "Bank Transfer").strip()
    if raw_mode not in ALLOWED_PAYROLL_MODES:
        return False, {}, f"Payment mode must be one of: {', '.join(sorted(ALLOWED_PAYROLL_MODES))}."

    return True, {
        "base_salary": round(base_salary, 2),
        "bonus_amount": round(bonus_amount, 2),
        "bonus_note": bonus_note,
        "joining_date": joining_date,
        "payment_mode": raw_mode,
    }, ""
