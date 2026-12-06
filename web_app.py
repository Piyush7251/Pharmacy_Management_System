"""
TQM Pharm Enterprise — Modern Web Application Server.
Powered by FastAPI & High-Performance Uvicorn Asynchronous Engine.
Provides complete multi-role web access (Store Admin, Clinical Pharmacist, Cashier POS,
Inventory & FEFO Manager, Delivery Rider) identical to the desktop application experience.
"""

import os
import sys
import secrets
from datetime import datetime
from typing import Dict, Any, List, Optional
import webbrowser

# Ensure application root directory is on Python path
if getattr(sys, 'frozen', False):
    BASE_DIR = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from fastapi import FastAPI, Request, HTTPException, Header, Query, Response, status
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from core.db import init_db
from core.bridge import PharmacyBridge
from core.validators import validate_iso_date
from config.settings import get_settings
from core.logger import log_activity

# Initialize SQLite database on server startup
init_db()

# Load central configuration
cfg = get_settings()

app = FastAPI(
    title=f"{cfg.store.name} — TQM Pharm Enterprise Web",
    description="Next-Generation Enterprise Pharmacy Management Web System & CDSS API.",
    version="2.5",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Enable CORS for local network and mobile terminal access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static directories if present
_assets_dir = os.path.join(BASE_DIR, "assets")
if os.path.isdir(_assets_dir):
    app.mount("/assets", StaticFiles(directory=_assets_dir), name="assets")

_website_dir = os.path.join(BASE_DIR, "website")
if os.path.isdir(_website_dir):
    app.mount("/website", StaticFiles(directory=_website_dir, html=True), name="website")

# In-Memory Active Web Sessions Store: token -> {"user": user, "bridge": PharmacyBridge, "last_active": datetime}
ACTIVE_SESSIONS: Dict[str, Dict[str, Any]] = {}
DEFAULT_BRIDGE = PharmacyBridge()

PUBLIC_RPC_METHODS = {
    "login",
    "logout",
    "get_current_user",
    "get_system_features",
    "get_settings",
    "get_system_settings",
    "init_db",
}


class RPCRequest(BaseModel):
    args: Optional[List[Any]] = []


def resolve_bridge_and_user(session_token: Optional[str]):
    """Resolve the active PharmacyBridge instance and user profile for an incoming web request."""
    if session_token and session_token in ACTIVE_SESSIONS:
        session = ACTIVE_SESSIONS[session_token]
        session["last_active"] = datetime.now()
        return session["bridge"], session["user"]
    return DEFAULT_BRIDGE, None


# =========================================================================
# WEB FRONTEND ROUTES
# =========================================================================

@app.get("/", response_class=FileResponse, tags=["Web Application"])
async def serve_web_app():
    """Serve the complete, reactive TQM Pharm web application interface."""
    web_file = os.path.join(BASE_DIR, "ui", "web", "index.html")
    if not os.path.exists(web_file):
        web_file = os.path.join(BASE_DIR, "ui", "desktop", "index.html")
    if not os.path.exists(web_file):
        raise HTTPException(status_code=404, detail="Web application interface file not found.")
    return FileResponse(web_file, media_type="text/html")


@app.get("/mobile.html", response_class=FileResponse, tags=["Web Application"])
async def serve_mobile_web_app():
    """Serve the dedicated mobile companion web application interface."""
    candidates = [
        os.path.join(BASE_DIR, "ui", "web", "mobile.html"),
        os.path.join(BASE_DIR, "website", "mobile.html"),
    ]
    for path in candidates:
        if os.path.exists(path):
            return FileResponse(path, media_type="text/html")
    raise HTTPException(status_code=404, detail="Mobile web interface file not found.")


@app.get("/manifest.json", tags=["Web Application"])
async def serve_pwa_manifest():
    """Serve PWA Web App Manifest for installable mobile access."""
    manifest_path = os.path.join(BASE_DIR, "website", "manifest.json")
    if os.path.exists(manifest_path):
        return FileResponse(manifest_path, media_type="application/manifest+json")
    raise HTTPException(status_code=404, detail="PWA manifest not found.")


@app.get("/local_backend.js", tags=["Web Application"])
async def serve_local_backend_js():
    """Serve the standalone client-side fallback engine script."""
    candidates = [
        os.path.join(BASE_DIR, "ui", "web", "local_backend.js"),
        os.path.join(BASE_DIR, "ui", "desktop", "local_backend.js"),
        os.path.join(BASE_DIR, "website", "local_backend.js"),
    ]
    for path in candidates:
        if os.path.exists(path):
            return FileResponse(path, media_type="application/javascript")
    raise HTTPException(status_code=404, detail="local_backend.js not found.")


@app.get("/favicon.ico", tags=["Web Application"])
async def favicon():
    """Serve application favicon or a compact SVG fallback so browsers never 404."""
    icon_path = os.path.join(BASE_DIR, "assets", "app_icon.ico")
    if os.path.exists(icon_path):
        return FileResponse(icon_path, media_type="image/x-icon")
    svg_icon = (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'>"
        "<rect width='64' height='64' rx='14' fill='#0D9488'/>"
        "<rect x='27' y='14' width='10' height='36' rx='3' fill='#FFFFFF'/>"
        "<rect x='14' y='27' width='36' height='10' rx='3' fill='#FFFFFF'/>"
        "</svg>"
    )
    return Response(content=svg_icon, media_type="image/svg+xml")


@app.get("/health", tags=["System Health"])
@app.get("/api/health", tags=["System Health"])
async def health_check():
    """Uptime health check and system diagnostic status."""
    return {
        "status": "online",
        "system": "TQM Pharm Enterprise",
        "edition": "Web & Cloud Platform",
        "version": "2.5",
        "store": cfg.store.name,
        "branch": cfg.store.branch,
        "active_web_sessions": len(ACTIVE_SESSIONS),
        "timestamp": datetime.now().isoformat()
    }


# =========================================================================
# UNIVERSAL RPC DISPATCHER (100% PARITY WITH DESKTOP BRIDGE)
# =========================================================================

@app.post("/api/{method}", tags=["Universal RPC Bridge"])
async def dispatch_rpc_method(
    method: str,
    rpc_body: RPCRequest,
    x_session_token: Optional[str] = Header(None)
):
    """
    Universal REST RPC dispatcher matching all 38 methods exposed by the Python desktop bridge.
    Allows the browser interface to run with zero lag, identical to the desktop app.
    """
    args = rpc_body.args or []
    bridge, user = resolve_bridge_and_user(x_session_token)

    # 1. Specialized handling for authentication & session tokens
    if method == "login":
        if len(args) < 2:
            return {"success": False, "error": "Username and password required."}
        username, password = str(args[0]), str(args[1])
        
        # Instantiate dedicated bridge for new session
        new_bridge = PharmacyBridge()
        login_res = new_bridge.login(username, password)
        if login_res.get("success") and "user" in login_res:
            token = secrets.token_hex(24)
            ACTIVE_SESSIONS[token] = {
                "user": login_res["user"],
                "bridge": new_bridge,
                "created_at": datetime.now(),
                "last_active": datetime.now()
            }
            login_res["token"] = token
            log_activity(
                action="Web Session Started",
                details=f"User {login_res['user']['name']} ({login_res['user']['role']}) opened web session.",
                user_name=login_res["user"]["name"],
                role=login_res["user"]["role"],
                level="INFO"
            )
        return login_res

    elif method == "logout":
        if x_session_token and x_session_token in ACTIVE_SESSIONS:
            sess = ACTIVE_SESSIONS.pop(x_session_token)
            sess["bridge"].logout()
        return {"success": True}

    elif method == "get_current_user":
        return user

    # Require authenticated session for non-public RPC calls
    if user is None and method not in PUBLIC_RPC_METHODS:
        return JSONResponse(
            status_code=401,
            content={
                "success": False,
                "auth_required": True,
                "error": "Workstation session expired or not signed in. Please sign in again."
            }
        )

    # 2. Universal method invocation on active bridge
    if not hasattr(bridge, method):
        raise HTTPException(
            status_code=404,
            detail=f"Requested bridge method '{method}' does not exist on TQM Pharm backend."
        )

    target_func = getattr(bridge, method)
    if not callable(target_func) or method.startswith("_"):
        raise HTTPException(
            status_code=403,
            detail=f"Access to private method '{method}' is forbidden."
        )

    try:
        # Execute backend bridge method
        result = target_func(*args)
        return result
    except Exception as exc:
        log_activity(
            action="RPC Error",
            details=f"Exception during /api/{method}: {str(exc)}",
            user_name=user.get("name", "Web Client") if user else "Web Client",
            role=user.get("role", "Guest") if user else "Guest",
            level="WARN"
        )
        return {"success": False, "error": str(exc)}


# =========================================================================
# DEDICATED REST DOCUMENTATION ENDPOINTS
# =========================================================================

@app.get("/api/medicines", tags=["Medicines & Catalog"])
async def list_medicines():
    """Retrieve full medicine catalog with real-time stock levels and batch expiry."""
    return DEFAULT_BRIDGE.get_all_medicines()


@app.get("/api/prescriptions", tags=["Clinical Prescriptions"])
async def list_prescriptions():
    """Retrieve all digital e-prescriptions and clinical review status."""
    return DEFAULT_BRIDGE.get_all_prescriptions()


@app.get("/api/deliveries", tags=["Logistics & Fleet"])
async def list_deliveries():
    """Retrieve active home delivery dispatch orders and e-POD tracking."""
    return DEFAULT_BRIDGE.get_all_deliveries()


@app.get("/api/analytics", tags=["Executive Analytics"])
async def get_analytics():
    """Retrieve gross sales, GST liability, catalog metrics, and financial breakdown."""
    return DEFAULT_BRIDGE.get_dashboard_analytics()


@app.get("/api/settings", tags=["System Configuration"])
async def get_system_settings():
    """Retrieve current pharmacy settings, branch details, and tax parameters."""
    return DEFAULT_BRIDGE.get_settings()


@app.get("/api/zreport", tags=["Financial Z-Report"])
async def get_z_report(target_date: Optional[str] = None):
    """Compile End-of-Day Z-Report financial reconciliation and payment breakdown."""
    if target_date is not None and target_date.strip():
        clean_date = target_date.strip()
        if clean_date.lower() != "all":
            ok, valid_date, err = validate_iso_date(clean_date, "target_date", must_be_future_or_today=False)
            if not ok:
                raise HTTPException(status_code=422, detail=err)
            target_date = valid_date
        else:
            target_date = "all"
    return DEFAULT_BRIDGE.get_daily_z_report(target_date)


@app.get("/api/zreports/history", tags=["Financial Z-Report"])
async def get_z_reports_history(limit: int = Query(default=50, ge=1, le=500)):
    """Retrieve history of closed end-of-day Z-Reports."""
    return DEFAULT_BRIDGE.get_z_reports_history(limit)


# =========================================================================
# APPLICATION SERVER LAUNCHER
# =========================================================================

def run_web_server(host: str = "127.0.0.1", port: int = 8000, auto_open: bool = True):
    """Launch the modern TQM Pharm web application server with Uvicorn."""
    import uvicorn

    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    browser_host = "127.0.0.1" if host in ("0.0.0.0", "::", "") else host
    server_url = f"http://{browser_host}:{port}"
    print("\n" + "=" * 68)
    print("  [TQM Pharm Enterprise] Web Application Server Online")
    print(f"  Listening Interface:  http://{host}:{port}")
    print(f"  Web Browser Access:   {server_url}")
    print(f"  API Documentation:    {server_url}/docs")
    print(f"  Store Location:       {cfg.store.name} ({cfg.store.branch})")
    print("=" * 68 + "\n")

    if auto_open:
        try:
            webbrowser.open(server_url)
        except Exception:
            pass

    uvicorn.run(app, host=host, port=port, log_level="info")


def _parse_cli_args(argv: Optional[List[str]] = None):
    import argparse
    parser = argparse.ArgumentParser(description="TQM Pharm Enterprise Web Application Server")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host address (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Bind port number (default: 8000)")
    parser.add_argument("--no-browser", action="store_true", help="Do not automatically open the browser")
    args, _unknown = parser.parse_known_args(argv)
    return args


if __name__ == "__main__":
    cli_args = _parse_cli_args(sys.argv[1:])
    run_web_server(host=cli_args.host, port=cli_args.port, auto_open=not cli_args.no_browser)
