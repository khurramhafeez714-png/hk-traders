"""
HK Traders — Grey Fabrics Trading Management System
Flask Backend API + Portable Windows Desktop Application Launcher.
"""
import os
import sys
import socket
import shutil
import sqlite3
import tempfile
import threading
import subprocess
import webbrowser
from datetime import date, datetime
from flask import Flask, render_template, request, jsonify, send_file, session

import database as db
from excel_export import build_excel_bytes, parse_excel_rows


def resource_path(rel_path):
    """Support both PyInstaller bundled paths and normal script execution."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel_path)


app = Flask(
    __name__,
    template_folder=resource_path("templates"),
    static_folder=resource_path("static"),
)
app.config["JSON_SORT_KEYS"] = False

# Ensure database is initialized even when launched via gunicorn/WSGI in the cloud
db.init_db()
app.secret_key = os.environ.get("HK_SECRET_KEY") or db.get_settings().get("secret_key") or "hk-traders-secret-key"


def _is_password_enabled(settings):
    if os.environ.get("HK_PASSWORD"):
        return True
    return settings.get("password_enabled", "1") == "1"


def _get_active_password(settings):
    return os.environ.get("HK_PASSWORD") or settings.get("app_password", "1234")


@app.before_request
def require_auth_for_api():
    if not request.path.startswith("/api/"):
        return None
    if request.path.startswith("/api/auth/") or request.path == "/api/shutdown":
        return None
    settings = db.get_settings()
    if not _is_password_enabled(settings):
        return None
    if session.get("authenticated") is True:
        return None
    return jsonify({"error": "Authentication required", "locked": True}), 401


@app.after_request
def add_no_cache_headers(resp):
    if request.path.startswith("/api/"):
        resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return resp


@app.route("/api/auth/status")
def api_auth_status():
    settings = db.get_settings()
    enabled = _is_password_enabled(settings)
    return jsonify(
        {
            "password_enabled": enabled,
            "authenticated": (not enabled) or (session.get("authenticated") is True),
            "company_name": settings.get("company_name", "HK Traders"),
        }
    )


@app.route("/api/auth/login", methods=["POST"])
def api_auth_login():
    data = request.get_json(force=True)
    pwd = str(data.get("password") or "")
    settings = db.get_settings()
    if pwd == _get_active_password(settings):
        session["authenticated"] = True
        return jsonify({"authenticated": True})
    return jsonify({"error": "Incorrect password. Please try again."}), 401


@app.route("/api/auth/logout", methods=["POST"])
def api_auth_logout():
    session.pop("authenticated", None)
    return jsonify({"authenticated": False})


@app.route("/api/auth/change-password", methods=["POST"])
def api_auth_change_password():
    data = request.get_json(force=True)
    new_pwd = str(data.get("new_password") or "").strip()
    enabled = "1" if data.get("password_enabled", True) else "0"
    if enabled == "1" and len(new_pwd) < 2:
        return jsonify({"error": "Password must be at least 2 characters."}), 400
    conn = db.get_conn()
    conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('password_enabled', ?)", (enabled,))
    if new_pwd:
        conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('app_password', ?)", (new_pwd,))
    conn.commit()
    conn.close()
    session["authenticated"] = True
    return jsonify({"saved": True, "password_enabled": enabled == "1"})


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/health")
def health():
    return jsonify({"status": "ok", "app": "HK Traders"})


# ---------------------------------------------------------------------------
# DASHBOARD
# ---------------------------------------------------------------------------
@app.route("/api/dashboard")
def api_dashboard():
    conn = db.get_conn()
    settings = db.get_settings(conn)
    pnl = db.compute_profit_and_loss(conn=conn)
    liquid = db.get_cash_and_bank_balances(conn)
    parties = db.get_party_summary_list(conn)
    dasti = db.get_dasti_summary(conn)
    inv_lots = db.get_inventory_lots(conn)

    total_receivable = round(sum(p["receivable"] for p in parties), 2)
    total_payable = round(sum(p["payable"] for p in parties), 2)

    inv_safi_total = round(sum(l["available_ghazana"] for l in inv_lots), 2)
    inv_value_total = round(sum(l["stock_value"] for l in inv_lots), 2)
    inv_mend_safi = round(sum(l["available_ghazana"] for l in inv_lots if l["status"] == "Mend"), 2)
    inv_unmend_safi = round(sum(l["available_ghazana"] for l in inv_lots if l["status"] == "Unmend"), 2)

    deal_stats = conn.execute(
        """
        SELECT
            COUNT(*) AS total_deals,
            SUM(CASE WHEN status='Mend' THEN 1 ELSE 0 END) AS mend_count,
            SUM(CASE WHEN status='Unmend' THEN 1 ELSE 0 END) AS unmend_count,
            COALESCE(SUM(CASE WHEN status='Mend' THEN safi_ghazana ELSE 0 END), 0) AS mend_safi,
            COALESCE(SUM(CASE WHEN status='Unmend' THEN safi_ghazana ELSE 0 END), 0) AS unmend_safi,
            COALESCE(SUM(amad_ghazana), 0) AS total_amad,
            COALESCE(SUM(safi_ghazana), 0) AS total_safi
        FROM deals
        """
    ).fetchone()

    today_str = date.today().isoformat()
    today_expense = float(
        conn.execute(
            "SELECT COALESCE(SUM(amount),0) FROM expenses WHERE expense_date = ?", (today_str,)
        ).fetchone()[0]
    )

    recent_deals = [
        dict(r)
        for r in conn.execute(
            """
            SELECT d.*, s.name AS supplier_name, c.name AS customer_name
            FROM deals d
            JOIN parties s ON s.id = d.supplier_id
            LEFT JOIN parties c ON c.id = d.customer_id
            ORDER BY d.purchase_date DESC, d.id DESC
            LIMIT 8
            """
        ).fetchall()
    ]

    monthly_map = {}
    for r in conn.execute(
        """
        SELECT substr(purchase_date, 1, 7) AS ym,
               COALESCE(SUM(CASE WHEN customer_id IS NOT NULL THEN sale_bill ELSE 0 END), 0) AS sales,
               COALESCE(SUM(purchase_bill), 0) AS purchases
        FROM deals GROUP BY ym
        """
    ):
        m = monthly_map.setdefault(r["ym"], {"month": r["ym"], "sales": 0.0, "purchases": 0.0, "expenses": 0.0})
        m["sales"] += float(r["sales"])
        m["purchases"] += float(r["purchases"])

    for r in conn.execute(
        """
        SELECT substr(tx_date, 1, 7) AS ym,
               COALESCE(SUM(CASE WHEN tx_type='SALE' THEN bill_amount ELSE 0 END), 0) AS sales,
               COALESCE(SUM(CASE WHEN tx_type='PURCHASE' THEN bill_amount ELSE 0 END), 0) AS purchases
        FROM direct_transactions GROUP BY ym
        """
    ):
        m = monthly_map.setdefault(r["ym"], {"month": r["ym"], "sales": 0.0, "purchases": 0.0, "expenses": 0.0})
        m["sales"] += float(r["sales"])
        m["purchases"] += float(r["purchases"])

    for r in conn.execute(
        "SELECT substr(expense_date, 1, 7) AS ym, COALESCE(SUM(amount), 0) AS exp FROM expenses GROUP BY ym"
    ):
        m = monthly_map.setdefault(r["ym"], {"month": r["ym"], "sales": 0.0, "purchases": 0.0, "expenses": 0.0})
        m["expenses"] += float(r["exp"])

    monthly_series = [monthly_map[k] for k in sorted(monthly_map.keys())[-6:]]

    has_any_data = (
        conn.execute("SELECT COUNT(*) FROM deals").fetchone()[0] > 0
        or conn.execute("SELECT COUNT(*) FROM parties").fetchone()[0] > 0
        or conn.execute("SELECT COUNT(*) FROM capital_transactions").fetchone()[0] > 0
    )

    conn.close()
    return jsonify(
        {
            "settings": settings,
            "has_any_data": has_any_data,
            "kpis": {
                "total_sales": pnl["total_sales"],
                "total_purchases": pnl["total_purchases"],
                "gross_profit": pnl["gross_profit"],
                "net_profit": pnl["net_profit"],
                "total_expenses": pnl["total_expenses"],
                "today_expense": round(today_expense, 2),
                "cash_in_hand": liquid["cash"],
                "bank_balance": liquid["bank"],
                "total_liquid": liquid["total_liquid"],
                "accounts_receivable": total_receivable,
                "accounts_payable": total_payable,
                "dasti_receivable": dasti["total_receivable"],
                "dasti_payable": dasti["total_payable"],
                "inventory_safi": inv_safi_total,
                "inventory_value": inv_value_total,
                "inventory_mend_safi": inv_mend_safi,
                "inventory_unmend_safi": inv_unmend_safi,
            },
            "deal_stats": {
                "total_deals": int(deal_stats["total_deals"] or 0),
                "mend_count": int(deal_stats["mend_count"] or 0),
                "unmend_count": int(deal_stats["unmend_count"] or 0),
                "mend_safi": round(float(deal_stats["mend_safi"] or 0), 2),
                "unmend_safi": round(float(deal_stats["unmend_safi"] or 0), 2),
                "total_amad": round(float(deal_stats["total_amad"] or 0), 2),
                "total_safi": round(float(deal_stats["total_safi"] or 0), 2),
            },
            "expense_breakdown": pnl["expense_breakdown"],
            "monthly_series": monthly_series,
            "recent_deals": recent_deals,
        }
    )


# ---------------------------------------------------------------------------
# SALE & PURCHASE DEALS (All 13 Grey Fabrics Deal Columns + Mend/Unmend)
# ---------------------------------------------------------------------------
@app.route("/api/deals", methods=["GET", "POST"])
def api_deals():
    conn = db.get_conn()
    if request.method == "GET":
        status_filter = request.args.get("status", "").strip()
        search = request.args.get("search", "").strip().lower()
        start_date = request.args.get("start_date", "").strip()
        end_date = request.args.get("end_date", "").strip()

        sql = """
            SELECT d.*, s.name AS supplier_name, c.name AS customer_name, chk.name AS checker_name
            FROM deals d
            JOIN parties s ON s.id = d.supplier_id
            LEFT JOIN parties c ON c.id = d.customer_id
            LEFT JOIN parties chk ON chk.id = d.checker_id
            WHERE 1=1
        """
        params = []
        if status_filter in ("Mend", "Unmend"):
            sql += " AND d.status = ?"
            params.append(status_filter)
        if start_date:
            sql += " AND d.purchase_date >= ?"
            params.append(start_date)
        if end_date:
            sql += " AND d.purchase_date <= ?"
            params.append(end_date)
        sql += " ORDER BY d.purchase_date DESC, d.id DESC"

        rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
        if search:
            rows = [
                r
                for r in rows
                if search in (r["deal_no"] or "").lower()
                or search in (r["supplier_name"] or "").lower()
                or search in (r["customer_name"] or "").lower()
                or search in (r["checker_name"] or "").lower()
                or search in (r["send_to"] or "").lower()
                or search in (r["quality"] or "").lower()
                or search in (r["width"] or "").lower()
            ]

        summary = {
            "count": len(rows),
            "mend_count": sum(1 for r in rows if r["status"] == "Mend"),
            "unmend_count": sum(1 for r in rows if r["status"] == "Unmend"),
            "total_amad": round(sum(r["amad_ghazana"] for r in rows), 2),
            "total_than": sum(int(r.get("number_of_than") or 0) for r in rows),
            "total_el_kami": round(sum(r["el_kami"] for r in rows), 2),
            "total_ghazana_kami": round(sum(r["ghazana_kami"] for r in rows), 2),
            "total_rejection": round(sum(r["rejection"] for r in rows), 2),
            "total_safi": round(sum(r["safi_ghazana"] for r in rows), 2),
            "mend_safi": round(sum(r["safi_ghazana"] for r in rows if r["status"] == "Mend"), 2),
            "unmend_safi": round(sum(r["safi_ghazana"] for r in rows if r["status"] == "Unmend"), 2),
            "total_purchase_bill": round(sum(r["purchase_bill"] for r in rows), 2),
            "total_checker_bill": round(sum(float(r.get("checker_bill") or 0) for r in rows), 2),
            "total_purchase_cost": round(sum(r["purchase_bill"] - float(r.get("checker_bill") or 0) for r in rows), 2),
            "total_sale_bill": round(sum(r["sale_bill"] for r in rows), 2),
            "total_profit": round(
                sum((r["sale_bill"] - r["purchase_bill"]) for r in rows if r["customer_id"]), 2
            ),
        }
        conn.close()
        return jsonify({"deals": rows, "summary": summary})

    data = request.get_json(force=True)
    if not data.get("supplier_id") or not data.get("quality"):
        conn.close()
        return jsonify({"error": "Supplier and Quality are required."}), 400

    purchase_date = data.get("purchase_date") or date.today().isoformat()
    supplier_id = int(data["supplier_id"])
    customer_id = int(data["customer_id"]) if data.get("customer_id") else None
    checker_id = int(data["checker_id"]) if data.get("checker_id") else None
    send_to = (data.get("send_to") or "").strip()
    quality = (data.get("quality") or "").strip()
    width = (data.get("width") or "").strip()

    amad, el, gk, rej, safi, auto_status = db.compute_fabric_lot(
        data.get("amad_ghazana", 0),
        data.get("el_kami", 0),
        data.get("ghazana_kami", 0),
        data.get("rejection", 0),
    )
    manual_status = data.get("status")
    status = manual_status if manual_status in ("Mend", "Unmend") else auto_status
    number_of_than = max(0, int(float(data.get("number_of_than") or 0)))
    purchase_rate = max(0.0, float(data.get("purchase_rate") or 0))
    sale_rate = max(0.0, float(data.get("sale_rate") or 0)) if customer_id else 0.0
    checker_rate = max(0.0, float(data.get("checker_rate") or 0)) if checker_id else 0.0
    purchase_bill = round(safi * purchase_rate, 2)
    sale_bill = round(safi * sale_rate, 2) if customer_id else 0.0
    checker_bill = round(amad * checker_rate, 2) if checker_id else 0.0
    deal_no = db.next_code(conn, "deals", "deal_no", "DL")

    cur = conn.execute(
        """
        INSERT INTO deals (deal_no, purchase_date, supplier_id, customer_id, checker_id, send_to, quality, width,
            amad_ghazana, number_of_than, el_kami, ghazana_kami, rejection, safi_ghazana,
            purchase_rate, sale_rate, checker_rate, purchase_bill, sale_bill, checker_bill, status, notes)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            deal_no, purchase_date, supplier_id, customer_id, checker_id, send_to, quality, width,
            amad, number_of_than, el, gk, rej, safi,
            purchase_rate, sale_rate, checker_rate, purchase_bill, sale_bill, checker_bill, status,
            (data.get("notes") or "").strip(),
        ),
    )
    new_id = cur.lastrowid
    conn.commit()
    conn.close()
    return jsonify({"id": new_id, "deal_no": deal_no, "status": status, "safi_ghazana": safi}), 201


@app.route("/api/deals/<int:deal_id>", methods=["PUT", "DELETE"])
def api_deal_item(deal_id):
    conn = db.get_conn()
    if request.method == "DELETE":
        ref_count = conn.execute(
            "SELECT COUNT(*) FROM direct_transactions WHERE source_lot_type='DEAL' AND source_lot_id=?",
            (deal_id,),
        ).fetchone()[0]
        if ref_count > 0:
            conn.close()
            return jsonify({"error": "Cannot delete this lot because Direct Sales were made from its stock."}), 400
        conn.execute("DELETE FROM deals WHERE id = ?", (deal_id,))
        conn.commit()
        conn.close()
        return jsonify({"deleted": True})

    data = request.get_json(force=True)
    purchase_date = data.get("purchase_date") or date.today().isoformat()
    supplier_id = int(data["supplier_id"])
    customer_id = int(data["customer_id"]) if data.get("customer_id") else None
    checker_id = int(data["checker_id"]) if data.get("checker_id") else None
    send_to = (data.get("send_to") or "").strip()
    quality = (data.get("quality") or "").strip()
    width = (data.get("width") or "").strip()

    amad, el, gk, rej, safi, auto_status = db.compute_fabric_lot(
        data.get("amad_ghazana", 0),
        data.get("el_kami", 0),
        data.get("ghazana_kami", 0),
        data.get("rejection", 0),
    )
    manual_status = data.get("status")
    status = manual_status if manual_status in ("Mend", "Unmend") else auto_status
    number_of_than = max(0, int(float(data.get("number_of_than") or 0)))
    purchase_rate = max(0.0, float(data.get("purchase_rate") or 0))
    sale_rate = max(0.0, float(data.get("sale_rate") or 0)) if customer_id else 0.0
    checker_rate = max(0.0, float(data.get("checker_rate") or 0)) if checker_id else 0.0
    purchase_bill = round(safi * purchase_rate, 2)
    sale_bill = round(safi * sale_rate, 2) if customer_id else 0.0
    checker_bill = round(amad * checker_rate, 2) if checker_id else 0.0

    conn.execute(
        """
        UPDATE deals SET
            purchase_date=?, supplier_id=?, customer_id=?, checker_id=?, send_to=?, quality=?, width=?,
            amad_ghazana=?, number_of_than=?, el_kami=?, ghazana_kami=?, rejection=?, safi_ghazana=?,
            purchase_rate=?, sale_rate=?, checker_rate=?, purchase_bill=?, sale_bill=?, checker_bill=?, status=?, notes=?
        WHERE id=?
        """,
        (
            purchase_date, supplier_id, customer_id, checker_id, send_to, quality, width,
            amad, number_of_than, el, gk, rej, safi,
            purchase_rate, sale_rate, checker_rate, purchase_bill, sale_bill, checker_bill, status,
            (data.get("notes") or "").strip(), deal_id,
        ),
    )
    conn.commit()
    conn.close()
    return jsonify({"updated": True, "status": status, "safi_ghazana": safi})


@app.route("/api/deals/<int:deal_id>/status", methods=["PATCH"])
def api_deal_toggle_status(deal_id):
    conn = db.get_conn()
    row = conn.execute("SELECT status FROM deals WHERE id = ?", (deal_id,)).fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "Deal not found"}), 404
    data = request.get_json(silent=True) or {}
    new_status = data.get("status")
    if new_status not in ("Mend", "Unmend"):
        new_status = "Unmend" if row["status"] == "Mend" else "Mend"
    conn.execute("UPDATE deals SET status = ? WHERE id = ?", (new_status, deal_id))
    conn.commit()
    conn.close()
    return jsonify({"id": deal_id, "status": new_status})


# ---------------------------------------------------------------------------
# SALE & PURCHASE (Direct Purchases, Direct Sales & Combined Register)
# ---------------------------------------------------------------------------
@app.route("/api/direct", methods=["GET", "POST"])
def api_direct():
    conn = db.get_conn()
    if request.method == "GET":
        tx_type = request.args.get("tx_type", "").strip().upper()
        start_date = request.args.get("start_date", "").strip()
        end_date = request.args.get("end_date", "").strip()

        sql = """
            SELECT t.*, p.name AS party_name
            FROM direct_transactions t
            JOIN parties p ON p.id = t.party_id
            WHERE 1=1
        """
        params = []
        if tx_type in ("PURCHASE", "SALE"):
            sql += " AND t.tx_type = ?"
            params.append(tx_type)
        if start_date:
            sql += " AND t.tx_date >= ?"
            params.append(start_date)
        if end_date:
            sql += " AND t.tx_date <= ?"
            params.append(end_date)
        sql += " ORDER BY t.tx_date DESC, t.id DESC"
        direct_rows = [dict(r) for r in conn.execute(sql, params).fetchall()]

        combined = []
        for r in direct_rows:
            combined.append(
                {
                    "source": "DIRECT",
                    "id": r["id"],
                    "ref_no": r["invoice_no"],
                    "date": r["tx_date"],
                    "tx_type": r["tx_type"],
                    "party_name": r["party_name"],
                    "send_to": r["send_to"] or "-",
                    "quality": r["quality"],
                    "width": r["width"],
                    "safi_ghazana": r["safi_ghazana"],
                    "rate": r["rate"],
                    "bill_amount": r["bill_amount"],
                    "status": r["status"],
                }
            )

        dsql = """
            SELECT d.*, s.name AS supplier_name, c.name AS customer_name
            FROM deals d
            JOIN parties s ON s.id = d.supplier_id
            LEFT JOIN parties c ON c.id = d.customer_id
            WHERE 1=1
        """
        dparams = []
        if start_date:
            dsql += " AND d.purchase_date >= ?"
            dparams.append(start_date)
        if end_date:
            dsql += " AND d.purchase_date <= ?"
            dparams.append(end_date)
        for r in conn.execute(dsql, dparams).fetchall():
            if not tx_type or tx_type == "PURCHASE":
                combined.append(
                    {
                        "source": "DEAL",
                        "id": r["id"],
                        "ref_no": r["deal_no"],
                        "date": r["purchase_date"],
                        "tx_type": "PURCHASE",
                        "party_name": r["supplier_name"],
                        "send_to": r["send_to"] or "-",
                        "quality": r["quality"],
                        "width": r["width"],
                        "safi_ghazana": r["safi_ghazana"],
                        "rate": r["purchase_rate"],
                        "bill_amount": r["purchase_bill"],
                        "status": r["status"],
                    }
                )
            if r["customer_id"] and (not tx_type or tx_type == "SALE"):
                combined.append(
                    {
                        "source": "DEAL",
                        "id": r["id"],
                        "ref_no": r["deal_no"],
                        "date": r["purchase_date"],
                        "tx_type": "SALE",
                        "party_name": r["customer_name"],
                        "send_to": r["send_to"] or "-",
                        "quality": r["quality"],
                        "width": r["width"],
                        "safi_ghazana": r["safi_ghazana"],
                        "rate": r["sale_rate"],
                        "bill_amount": r["sale_bill"],
                        "status": r["status"],
                    }
                )

        combined.sort(key=lambda x: (x["date"], x["ref_no"]), reverse=True)
        tot_sales = round(sum(x["bill_amount"] for x in combined if x["tx_type"] == "SALE"), 2)
        tot_purchases = round(sum(x["bill_amount"] for x in combined if x["tx_type"] == "PURCHASE"), 2)
        conn.close()
        return jsonify(
            {
                "direct_transactions": direct_rows,
                "combined_register": combined,
                "summary": {
                    "total_sales": tot_sales,
                    "total_purchases": tot_purchases,
                    "sale_count": sum(1 for x in combined if x["tx_type"] == "SALE"),
                    "purchase_count": sum(1 for x in combined if x["tx_type"] == "PURCHASE"),
                },
            }
        )

    data = request.get_json(force=True)
    tx_type = (data.get("tx_type") or "").upper()
    if tx_type not in ("PURCHASE", "SALE") or not data.get("party_id") or not data.get("quality"):
        conn.close()
        return jsonify({"error": "Type, Party, and Quality are required."}), 400

    tx_date = data.get("tx_date") or date.today().isoformat()
    party_id = int(data["party_id"])
    send_to = (data.get("send_to") or "").strip()
    quality = (data.get("quality") or "").strip()
    width = (data.get("width") or "").strip()

    amad, el, gk, rej, safi, auto_status = db.compute_fabric_lot(
        data.get("amad_ghazana", 0),
        data.get("el_kami", 0),
        data.get("ghazana_kami", 0),
        data.get("rejection", 0),
    )
    manual_status = data.get("status")
    status = manual_status if manual_status in ("Mend", "Unmend") else auto_status

    source_lot_type = data.get("source_lot_type") or None
    source_lot_id = int(data["source_lot_id"]) if data.get("source_lot_id") else None

    if tx_type == "SALE" and source_lot_type and source_lot_id:
        lots = db.get_inventory_lots(conn)
        match = next((l for l in lots if l["lot_type"] == source_lot_type and l["lot_id"] == source_lot_id), None)
        if not match:
            conn.close()
            return jsonify({"error": "Selected inventory lot not found."}), 400
        if safi > match["available_ghazana"] + 0.01:
            conn.close()
            return jsonify({"error": f"Only {match['available_ghazana']} Ghazana available in selected lot."}), 400
        if match["status"] == "Mend":
            status = "Mend"

    number_of_than = max(0, int(float(data.get("number_of_than") or 0)))
    rate = max(0.0, float(data.get("rate") or 0))
    bill_amount = round(safi * rate, 2)
    prefix = "PUR" if tx_type == "PURCHASE" else "SAL"
    invoice_no = db.next_code(conn, "direct_transactions", "invoice_no", prefix)

    cur = conn.execute(
        """
        INSERT INTO direct_transactions (invoice_no, tx_date, tx_type, party_id, send_to, quality, width,
            amad_ghazana, number_of_than, el_kami, ghazana_kami, rejection, safi_ghazana, rate, bill_amount,
            status, source_lot_type, source_lot_id, notes)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            invoice_no, tx_date, tx_type, party_id, send_to, quality, width,
            amad, number_of_than, el, gk, rej, safi, rate, bill_amount,
            status, source_lot_type if tx_type == "SALE" else None,
            source_lot_id if tx_type == "SALE" else None,
            (data.get("notes") or "").strip(),
        ),
    )
    new_id = cur.lastrowid
    conn.commit()
    conn.close()
    return jsonify({"id": new_id, "invoice_no": invoice_no, "status": status}), 201


@app.route("/api/direct/<int:tx_id>", methods=["DELETE"])
def api_direct_item(tx_id):
    conn = db.get_conn()
    ref_count = conn.execute(
        "SELECT COUNT(*) FROM direct_transactions WHERE source_lot_type='PURCHASE' AND source_lot_id=?",
        (tx_id,),
    ).fetchone()[0]
    if ref_count > 0:
        conn.close()
        return jsonify({"error": "Cannot delete this Purchase because Sales were already dispatched from it."}), 400
    conn.execute("DELETE FROM direct_transactions WHERE id = ?", (tx_id,))
    conn.commit()
    conn.close()
    return jsonify({"deleted": True})


# ---------------------------------------------------------------------------
# INVENTORY & OPENING STOCK
# ---------------------------------------------------------------------------
@app.route("/api/inventory", methods=["GET"])
def api_inventory():
    status_filter = request.args.get("status", "").strip()
    only_available = request.args.get("only_available", "0") == "1"
    lots = db.get_inventory_lots()
    if status_filter in ("Mend", "Unmend"):
        lots = [l for l in lots if l["status"] == status_filter]
    if only_available:
        lots = [l for l in lots if l["available_ghazana"] > 0]

    summary = {
        "total_lots": len([l for l in lots if l["available_ghazana"] > 0]),
        "total_available_ghazana": round(sum(l["available_ghazana"] for l in lots), 2),
        "mend_available_ghazana": round(sum(l["available_ghazana"] for l in lots if l["status"] == "Mend"), 2),
        "unmend_available_ghazana": round(sum(l["available_ghazana"] for l in lots if l["status"] == "Unmend"), 2),
        "total_stock_value": round(sum(l["stock_value"] for l in lots), 2),
        "mend_stock_value": round(sum(l["stock_value"] for l in lots if l["status"] == "Mend"), 2),
        "unmend_stock_value": round(sum(l["stock_value"] for l in lots if l["status"] == "Unmend"), 2),
    }
    return jsonify({"lots": lots, "summary": summary})


@app.route("/api/opening-stock", methods=["POST"])
def api_opening_stock():
    conn = db.get_conn()
    data = request.get_json(force=True)
    if not data.get("quality"):
        conn.close()
        return jsonify({"error": "Quality is required."}), 400
    stock_date = data.get("stock_date") or date.today().isoformat()
    godown_name = (data.get("godown_name") or "HK Main Godown").strip()
    quality = (data.get("quality") or "").strip()
    width = (data.get("width") or "").strip()
    amad, el, gk, rej, safi, auto_status = db.compute_fabric_lot(
        data.get("amad_ghazana", 0),
        data.get("el_kami", 0),
        data.get("ghazana_kami", 0),
        data.get("rejection", 0),
    )
    manual_status = data.get("status")
    status = manual_status if manual_status in ("Mend", "Unmend") else auto_status
    number_of_than = max(0, int(float(data.get("number_of_than") or 0)))
    rate = max(0.0, float(data.get("rate") or 0))
    total_value = round(safi * rate, 2)
    lot_no = db.next_code(conn, "opening_stock", "lot_no", "OP")
    cur = conn.execute(
        """
        INSERT INTO opening_stock (lot_no, stock_date, godown_name, quality, width,
            amad_ghazana, number_of_than, el_kami, ghazana_kami, rejection, safi_ghazana, rate, total_value, status, notes)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (lot_no, stock_date, godown_name, quality, width, amad, number_of_than, el, gk, rej, safi, rate, total_value, status, (data.get("notes") or "").strip()),
    )
    new_id = cur.lastrowid
    conn.commit()
    conn.close()
    return jsonify({"id": new_id, "lot_no": lot_no, "status": status}), 201


@app.route("/api/opening-stock/<int:lot_id>", methods=["DELETE"])
def api_opening_stock_delete(lot_id):
    conn = db.get_conn()
    ref = conn.execute(
        "SELECT COUNT(*) FROM direct_transactions WHERE source_lot_type='OPENING' AND source_lot_id=?",
        (lot_id,),
    ).fetchone()[0]
    if ref > 0:
        conn.close()
        return jsonify({"error": "Cannot delete Opening Stock lot because sales were made from it."}), 400
    conn.execute("DELETE FROM opening_stock WHERE id = ?", (lot_id,))
    conn.commit()
    conn.close()
    return jsonify({"deleted": True})


# ---------------------------------------------------------------------------
# SUPPLIERS & BUYERS + LEDGERS + PAYMENTS
# ---------------------------------------------------------------------------
@app.route("/api/parties", methods=["GET", "POST"])
def api_parties():
    if request.method == "GET":
        ptype = request.args.get("type", "").strip().upper() or None
        items = db.get_party_summary_list(party_type_filter=ptype)
        return jsonify(
            {
                "parties": items,
                "totals": {
                    "total_receivable": round(sum(p["receivable"] for p in items), 2),
                    "total_payable": round(sum(p["payable"] for p in items), 2),
                },
            }
        )

    conn = db.get_conn()
    data = request.get_json(force=True)
    name = (data.get("name") or "").strip()
    party_type = (data.get("party_type") or "SUPPLIER").upper()
    if not name or party_type not in ("SUPPLIER", "BUYER", "BOTH", "CONTRACTOR"):
        conn.close()
        return jsonify({"error": "Valid party name and type are required."}), 400
    opening_balance = max(0.0, float(data.get("opening_balance") or 0))
    opening_type = (data.get("opening_type") or ("PAYABLE" if party_type == "SUPPLIER" else "RECEIVABLE")).upper()
    try:
        cur = conn.execute(
            """
            INSERT INTO parties (name, party_type, phone, city, address, opening_balance, opening_type, notes)
            VALUES (?,?,?,?,?,?,?,?)
            """,
            (
                name,
                party_type,
                (data.get("phone") or "").strip(),
                (data.get("city") or "").strip(),
                (data.get("address") or "").strip(),
                opening_balance,
                opening_type,
                (data.get("notes") or "").strip(),
            ),
        )
        new_id = cur.lastrowid
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({"error": f"Party '{name}' already exists."}), 400
    conn.close()
    return jsonify({"id": new_id}), 201


@app.route("/api/parties/<int:party_id>", methods=["PUT", "DELETE"])
def api_party_item(party_id):
    conn = db.get_conn()
    if request.method == "DELETE":
        try:
            conn.execute("DELETE FROM parties WHERE id = ?", (party_id,))
            conn.commit()
        except sqlite3.IntegrityError:
            conn.close()
            return jsonify({"error": "Cannot delete party with existing deals, invoices, or payments."}), 400
        conn.close()
        return jsonify({"deleted": True})

    data = request.get_json(force=True)
    try:
        conn.execute(
            """
            UPDATE parties SET name=?, party_type=?, phone=?, city=?, address=?, opening_balance=?, opening_type=?, notes=?
            WHERE id=?
            """,
            (
                (data.get("name") or "").strip(),
                (data.get("party_type") or "SUPPLIER").upper(),
                (data.get("phone") or "").strip(),
                (data.get("city") or "").strip(),
                (data.get("address") or "").strip(),
                max(0.0, float(data.get("opening_balance") or 0)),
                (data.get("opening_type") or "PAYABLE").upper(),
                (data.get("notes") or "").strip(),
                party_id,
            ),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({"error": "Party name already exists."}), 400
    conn.close()
    return jsonify({"updated": True})


@app.route("/api/parties/<int:party_id>/ledger")
def api_party_ledger(party_id):
    start_date = request.args.get("start_date", "").strip() or None
    end_date = request.args.get("end_date", "").strip() or None
    ledger = db.get_party_ledger(party_id, start_date=start_date, end_date=end_date)
    if not ledger:
        return jsonify({"error": "Party not found."}), 404
    return jsonify(ledger)


@app.route("/api/payments", methods=["GET", "POST"])
def api_payments():
    conn = db.get_conn()
    if request.method == "GET":
        party_id = request.args.get("party_id")
        sql = """
            SELECT pp.*, p.name AS party_name, p.party_type
            FROM party_payments pp
            JOIN parties p ON p.id = pp.party_id
            WHERE 1=1
        """
        params = []
        if party_id:
            sql += " AND pp.party_id = ?"
            params.append(int(party_id))
        sql += " ORDER BY pp.payment_date DESC, pp.id DESC"
        rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
        conn.close()
        return jsonify({"payments": rows})

    data = request.get_json(force=True)
    party_id = int(data.get("party_id") or 0)
    direction = (data.get("direction") or "").upper()
    amount = max(0.0, float(data.get("amount") or 0))
    if not party_id or direction not in ("PAID_TO_SUPPLIER", "RECEIVED_FROM_BUYER") or amount <= 0:
        conn.close()
        return jsonify({"error": "Party, direction, and positive amount are required."}), 400

    vno = db.next_code(conn, "party_payments", "voucher_no", "VCH")
    bank_acc_id = int(data["bank_account_id"]) if data.get("bank_account_id") else None
    cur = conn.execute(
        """
        INSERT INTO party_payments (voucher_no, payment_date, party_id, direction, amount, payment_mode, bank_account_id, reference, notes)
        VALUES (?,?,?,?,?,?,?,?,?)
        """,
        (
            vno,
            data.get("payment_date") or date.today().isoformat(),
            party_id,
            direction,
            round(amount, 2),
            data.get("payment_mode") or "Cash",
            bank_acc_id,
            (data.get("reference") or "").strip(),
            (data.get("notes") or "").strip(),
        ),
    )
    new_id = cur.lastrowid
    conn.commit()
    conn.close()
    return jsonify({"id": new_id, "voucher_no": vno}), 201


@app.route("/api/payments/<int:pay_id>", methods=["DELETE"])
def api_payment_delete(pay_id):
    conn = db.get_conn()
    conn.execute("DELETE FROM party_payments WHERE id = ?", (pay_id,))
    conn.commit()
    conn.close()
    return jsonify({"deleted": True})


# ---------------------------------------------------------------------------
# DAILY EXPENSE SHEET
# ---------------------------------------------------------------------------
@app.route("/api/expenses", methods=["GET", "POST"])
def api_expenses():
    conn = db.get_conn()
    if request.method == "GET":
        start_date = request.args.get("start_date", "").strip()
        end_date = request.args.get("end_date", "").strip()
        category = request.args.get("category", "").strip()

        sql = "SELECT * FROM expenses WHERE 1=1"
        params = []
        if start_date:
            sql += " AND expense_date >= ?"
            params.append(start_date)
        if end_date:
            sql += " AND expense_date <= ?"
            params.append(end_date)
        if category:
            sql += " AND category = ?"
            params.append(category)
        sql += " ORDER BY expense_date DESC, id DESC"
        rows = [dict(r) for r in conn.execute(sql, params).fetchall()]

        today_str = date.today().isoformat()
        month_prefix = today_str[:7]
        today_tot = round(sum(r["amount"] for r in rows if r["expense_date"] == today_str), 2)
        month_tot = round(sum(r["amount"] for r in rows if r["expense_date"].startswith(month_prefix)), 2)
        grand_tot = round(sum(r["amount"] for r in rows), 2)

        by_cat = {}
        for r in rows:
            by_cat[r["category"]] = round(by_cat.get(r["category"], 0.0) + r["amount"], 2)

        conn.close()
        return jsonify(
            {
                "expenses": rows,
                "summary": {
                    "today": today_tot,
                    "this_month": month_tot,
                    "filtered_total": grand_tot,
                    "by_category": [{"category": k, "amount": v} for k, v in sorted(by_cat.items(), key=lambda x: -x[1])],
                },
            }
        )

    data = request.get_json(force=True)
    amount = max(0.0, float(data.get("amount") or 0))
    category = (data.get("category") or "General").strip()
    if amount <= 0:
        conn.close()
        return jsonify({"error": "Amount must be greater than zero."}), 400
    bank_acc_id = int(data["bank_account_id"]) if data.get("bank_account_id") else None
    cur = conn.execute(
        """
        INSERT INTO expenses (expense_date, category, description, paid_to, payment_mode, bank_account_id, amount, notes)
        VALUES (?,?,?,?,?,?,?,?)
        """,
        (
            data.get("expense_date") or date.today().isoformat(),
            category,
            (data.get("description") or "").strip(),
            (data.get("paid_to") or "").strip(),
            data.get("payment_mode") or "Cash",
            bank_acc_id,
            round(amount, 2),
            (data.get("notes") or "").strip(),
        ),
    )
    new_id = cur.lastrowid
    conn.commit()
    conn.close()
    return jsonify({"id": new_id}), 201


@app.route("/api/expenses/<int:exp_id>", methods=["DELETE"])
def api_expense_delete(exp_id):
    conn = db.get_conn()
    conn.execute("DELETE FROM expenses WHERE id = ?", (exp_id,))
    conn.commit()
    conn.close()
    return jsonify({"deleted": True})


# ---------------------------------------------------------------------------
# DASTI ACCOUNT
# ---------------------------------------------------------------------------
@app.route("/api/dasti", methods=["GET"])
def api_dasti():
    conn = db.get_conn()
    summary = db.get_dasti_summary(conn)
    party_id = request.args.get("party_id")
    sql = """
        SELECT dt.*, dp.name AS party_name
        FROM dasti_transactions dt
        JOIN dasti_parties dp ON dp.id = dt.dasti_party_id
        WHERE 1=1
    """
    params = []
    if party_id:
        sql += " AND dt.dasti_party_id = ?"
        params.append(int(party_id))
    sql += " ORDER BY dt.tx_date DESC, dt.id DESC"
    txs = [dict(r) for r in conn.execute(sql, params).fetchall()]
    conn.close()
    return jsonify({**summary, "transactions": txs})


@app.route("/api/dasti/parties", methods=["POST"])
def api_dasti_party_create():
    conn = db.get_conn()
    data = request.get_json(force=True)
    name = (data.get("name") or "").strip()
    if not name:
        conn.close()
        return jsonify({"error": "Name is required."}), 400
    try:
        cur = conn.execute(
            "INSERT INTO dasti_parties (name, phone, notes) VALUES (?,?,?)",
            (name, (data.get("phone") or "").strip(), (data.get("notes") or "").strip()),
        )
        new_id = cur.lastrowid
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({"error": f"Dasti party '{name}' already exists."}), 400
    conn.close()
    return jsonify({"id": new_id}), 201


@app.route("/api/dasti/parties/<int:dp_id>", methods=["DELETE"])
def api_dasti_party_delete(dp_id):
    conn = db.get_conn()
    try:
        conn.execute("DELETE FROM dasti_parties WHERE id = ?", (dp_id,))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({"error": "Cannot delete Dasti party that has transactions."}), 400
    conn.close()
    return jsonify({"deleted": True})


@app.route("/api/dasti/transactions", methods=["POST"])
def api_dasti_tx_create():
    conn = db.get_conn()
    data = request.get_json(force=True)
    dp_id = int(data.get("dasti_party_id") or 0)
    tx_type = (data.get("tx_type") or "").upper()
    amount = max(0.0, float(data.get("amount") or 0))
    if not dp_id or tx_type not in ("GIVEN", "TAKEN", "RETURNED_FROM_PARTY", "REPAID_TO_PARTY") or amount <= 0:
        conn.close()
        return jsonify({"error": "Dasti party, valid type, and positive amount are required."}), 400
    cur = conn.execute(
        """
        INSERT INTO dasti_transactions (tx_date, dasti_party_id, tx_type, amount, payment_mode, notes)
        VALUES (?,?,?,?,?,?)
        """,
        (
            data.get("tx_date") or date.today().isoformat(),
            dp_id,
            tx_type,
            round(amount, 2),
            data.get("payment_mode") or "Cash",
            (data.get("notes") or "").strip(),
        ),
    )
    new_id = cur.lastrowid
    conn.commit()
    conn.close()
    return jsonify({"id": new_id}), 201


@app.route("/api/dasti/transactions/<int:tx_id>", methods=["DELETE"])
def api_dasti_tx_delete(tx_id):
    conn = db.get_conn()
    conn.execute("DELETE FROM dasti_transactions WHERE id = ?", (tx_id,))
    conn.commit()
    conn.close()
    return jsonify({"deleted": True})


# ---------------------------------------------------------------------------
# CAPITAL ACCOUNT
# ---------------------------------------------------------------------------
@app.route("/api/capital", methods=["GET", "POST"])
def api_capital():
    conn = db.get_conn()
    if request.method == "GET":
        rows = [
            dict(r)
            for r in conn.execute("SELECT * FROM capital_transactions ORDER BY tx_date DESC, id DESC").fetchall()
        ]
        bs = db.compute_balance_sheet()
        conn.close()
        return jsonify(
            {
                "transactions": rows,
                "summary": bs["equity"],
            }
        )

    data = request.get_json(force=True)
    tx_type = (data.get("tx_type") or "INVESTMENT").upper()
    amount = max(0.0, float(data.get("amount") or 0))
    if tx_type not in ("INVESTMENT", "DRAWING") or amount <= 0:
        conn.close()
        return jsonify({"error": "Valid type and positive amount are required."}), 400
    cur = conn.execute(
        """
        INSERT INTO capital_transactions (tx_date, tx_type, partner_name, amount, payment_mode, notes)
        VALUES (?,?,?,?,?,?)
        """,
        (
            data.get("tx_date") or date.today().isoformat(),
            tx_type,
            (data.get("partner_name") or "HK Traders Proprietor").strip(),
            round(amount, 2),
            data.get("payment_mode") or "Cash",
            (data.get("notes") or "").strip(),
        ),
    )
    new_id = cur.lastrowid
    conn.commit()
    conn.close()
    return jsonify({"id": new_id}), 201


@app.route("/api/capital/<int:cap_id>", methods=["DELETE"])
def api_capital_delete(cap_id):
    conn = db.get_conn()
    conn.execute("DELETE FROM capital_transactions WHERE id = ?", (cap_id,))
    conn.commit()
    conn.close()
    return jsonify({"deleted": True})


# ---------------------------------------------------------------------------
# CASH IN HAND & BANK ACCOUNTS
# ---------------------------------------------------------------------------
@app.route("/api/cash-bank", methods=["GET", "POST"])
def api_cash_bank():
    if request.method == "GET":
        return jsonify(db.get_cash_bank_accounts_summary())

    conn = db.get_conn()
    data = request.get_json(force=True)
    name = (data.get("name") or "").strip()
    if not name:
        conn.close()
        return jsonify({"error": "Account name is required."}), 400
    acc_type = (data.get("account_type") or "BANK").upper()
    if acc_type not in ("CASH", "BANK"):
        acc_type = "BANK"
    opening_balance = float(data.get("opening_balance") or 0)
    try:
        cur = conn.execute(
            """
            INSERT INTO cash_bank_accounts (name, account_type, account_no, branch, opening_balance, notes)
            VALUES (?,?,?,?,?,?)
            """,
            (
                name,
                acc_type,
                (data.get("account_no") or "").strip(),
                (data.get("branch") or "").strip(),
                round(opening_balance, 2),
                (data.get("notes") or "").strip(),
            ),
        )
        new_id = cur.lastrowid
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({"error": f"Account '{name}' already exists."}), 400
    conn.close()
    return jsonify({"id": new_id}), 201


@app.route("/api/cash-bank/<int:acc_id>", methods=["PUT", "DELETE"])
def api_cash_bank_item(acc_id):
    conn = db.get_conn()
    acc = conn.execute("SELECT * FROM cash_bank_accounts WHERE id = ?", (acc_id,)).fetchone()
    if not acc:
        conn.close()
        return jsonify({"error": "Account not found."}), 404

    if request.method == "DELETE":
        if acc["account_type"] == "CASH":
            conn.close()
            return jsonify({"error": "Default Cash in Hand account cannot be deleted."}), 400
        conn.execute("DELETE FROM cash_bank_accounts WHERE id = ?", (acc_id,))
        conn.commit()
        conn.close()
        return jsonify({"deleted": True})

    data = request.get_json(force=True)
    name = (data.get("name") or acc["name"]).strip()
    opening_balance = float(data.get("opening_balance") if data.get("opening_balance") is not None else acc["opening_balance"])
    try:
        conn.execute(
            """
            UPDATE cash_bank_accounts SET name=?, account_no=?, branch=?, opening_balance=?, notes=?
            WHERE id=?
            """,
            (
                name,
                (data.get("account_no") or "").strip(),
                (data.get("branch") or "").strip(),
                round(opening_balance, 2),
                (data.get("notes") or "").strip(),
                acc_id,
            ),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({"error": f"Account '{name}' already exists."}), 400
    conn.close()
    return jsonify({"updated": True})


@app.route("/api/cash-bank/<int:acc_id>/ledger")
def api_cash_bank_ledger(acc_id):
    start_date = request.args.get("start_date", "").strip() or None
    end_date = request.args.get("end_date", "").strip() or None
    res = db.get_cash_bank_ledger(acc_id, start_date=start_date, end_date=end_date)
    if not res:
        return jsonify({"error": "Account not found."}), 404
    return jsonify(res)


@app.route("/api/cash-bank/transfer", methods=["POST"])
def api_cash_bank_transfer():
    conn = db.get_conn()
    data = request.get_json(force=True)
    from_id = int(data.get("from_account_id") or 0)
    to_id = int(data.get("to_account_id") or 0)
    amount = round(max(0.0, float(data.get("amount") or 0)), 2)
    tx_date = data.get("tx_date") or date.today().isoformat()
    notes = (data.get("notes") or "").strip()

    if not from_id or not to_id or from_id == to_id or amount <= 0:
        conn.close()
        return jsonify({"error": "Select two different accounts and a positive amount."}), 400

    from_acc = conn.execute("SELECT * FROM cash_bank_accounts WHERE id = ?", (from_id,)).fetchone()
    to_acc = conn.execute("SELECT * FROM cash_bank_accounts WHERE id = ?", (to_id,)).fetchone()
    if not from_acc or not to_acc:
        conn.close()
        return jsonify({"error": "Selected account not found."}), 404

    vno = db.next_code(conn, "journal_entries", "voucher_no", "JV")
    narration = notes or f"Transfer from {from_acc['name']} to {to_acc['name']}"
    cur = conn.execute(
        "INSERT INTO journal_entries (voucher_no, entry_date, narration) VALUES (?,?,?)",
        (vno, tx_date, narration),
    )
    eid = cur.lastrowid
    conn.execute(
        "INSERT INTO journal_lines (entry_id, account_category, account_id, account_name, description, debit, credit) VALUES (?,?,?,?,?,?,?)",
        (eid, "CASH_BANK", to_id, to_acc["name"], f"Transfer In from {from_acc['name']}", amount, 0.0),
    )
    conn.execute(
        "INSERT INTO journal_lines (entry_id, account_category, account_id, account_name, description, debit, credit) VALUES (?,?,?,?,?,?,?)",
        (eid, "CASH_BANK", from_id, from_acc["name"], f"Transfer Out to {to_acc['name']}", 0.0, amount),
    )
    conn.commit()
    conn.close()
    return jsonify({"id": eid, "voucher_no": vno}), 201


# ---------------------------------------------------------------------------
# JOURNAL ENTRY (ROZNAMCHA / MANUAL ROKAD)
# ---------------------------------------------------------------------------
@app.route("/api/journal", methods=["GET", "POST"])
def api_journal():
    conn = db.get_conn()
    if request.method == "GET":
        start_date = request.args.get("start_date", "").strip()
        end_date = request.args.get("end_date", "").strip()
        search = request.args.get("search", "").strip().lower()

        sql = "SELECT * FROM journal_entries WHERE 1=1"
        params = []
        if start_date:
            sql += " AND entry_date >= ?"
            params.append(start_date)
        if end_date:
            sql += " AND entry_date <= ?"
            params.append(end_date)
        sql += " ORDER BY entry_date DESC, id DESC"
        entries = [dict(r) for r in conn.execute(sql, params).fetchall()]

        lines_by_entry = {}
        for l in conn.execute("SELECT * FROM journal_lines ORDER BY id ASC").fetchall():
            lines_by_entry.setdefault(l["entry_id"], []).append(dict(l))

        result = []
        total_dr = 0.0
        total_cr = 0.0
        for e in entries:
            lines = lines_by_entry.get(e["id"], [])
            if search:
                match_hdr = search in (e["voucher_no"] or "").lower() or search in (e["narration"] or "").lower()
                match_ln = any(
                    search in (l["account_name"] or "").lower() or search in (l["description"] or "").lower()
                    for l in lines
                )
                if not match_hdr and not match_ln:
                    continue
            e_dr = round(sum(float(l["debit"] or 0) for l in lines), 2)
            e_cr = round(sum(float(l["credit"] or 0) for l in lines), 2)
            total_dr = round(total_dr + e_dr, 2)
            total_cr = round(total_cr + e_cr, 2)
            result.append({**e, "lines": lines, "total_debit": e_dr, "total_credit": e_cr})

        conn.close()
        return jsonify(
            {
                "entries": result,
                "summary": {"count": len(result), "total_debit": total_dr, "total_credit": total_cr},
            }
        )

    data = request.get_json(force=True)
    entry_date = data.get("entry_date") or date.today().isoformat()
    narration = (data.get("narration") or "").strip()
    raw_lines = data.get("lines") or []
    if len(raw_lines) < 2:
        conn.close()
        return jsonify({"error": "At least 2 lines (Debit and Credit) are required."}), 400

    cleaned = []
    tot_dr = 0.0
    tot_cr = 0.0
    for ln in raw_lines:
        cat = (ln.get("account_category") or "").upper()
        if cat not in ("CASH_BANK", "PARTY", "DASTI", "EXPENSE", "CAPITAL"):
            conn.close()
            return jsonify({"error": f"Invalid account category: {cat}"}), 400
        acc_id = int(ln["account_id"]) if ln.get("account_id") else None
        acc_name = (ln.get("account_name") or "").strip()
        if not acc_name:
            conn.close()
            return jsonify({"error": "Every journal line must have an account selected."}), 400
        dr = round(max(0.0, float(ln.get("debit") or 0)), 2)
        cr = round(max(0.0, float(ln.get("credit") or 0)), 2)
        if dr > 0 and cr > 0:
            conn.close()
            return jsonify({"error": f"Line '{acc_name}' cannot have both Debit and Credit."}), 400
        if dr == 0 and cr == 0:
            continue
        tot_dr = round(tot_dr + dr, 2)
        tot_cr = round(tot_cr + cr, 2)
        cleaned.append((cat, acc_id, acc_name, (ln.get("description") or "").strip(), dr, cr))

    if len(cleaned) < 2 or tot_dr <= 0:
        conn.close()
        return jsonify({"error": "Enter valid Debit and Credit amounts."}), 400
    if abs(tot_dr - tot_cr) >= 0.01:
        conn.close()
        return jsonify({"error": f"Journal Entry is not balanced! Debit ({tot_dr:,.2f}) != Credit ({tot_cr:,.2f})."}), 400

    vno = db.next_code(conn, "journal_entries", "voucher_no", "JV")
    cur = conn.execute(
        "INSERT INTO journal_entries (voucher_no, entry_date, narration) VALUES (?,?,?)",
        (vno, entry_date, narration),
    )
    eid = cur.lastrowid
    for cat, acc_id, acc_name, desc, dr, cr in cleaned:
        conn.execute(
            "INSERT INTO journal_lines (entry_id, account_category, account_id, account_name, description, debit, credit) VALUES (?,?,?,?,?,?,?)",
            (eid, cat, acc_id, acc_name, desc, dr, cr),
        )
    conn.commit()
    conn.close()
    return jsonify({"id": eid, "voucher_no": vno}), 201


@app.route("/api/journal/<int:entry_id>", methods=["DELETE"])
def api_journal_delete(entry_id):
    conn = db.get_conn()
    conn.execute("DELETE FROM journal_entries WHERE id = ?", (entry_id,))
    conn.commit()
    conn.close()
    return jsonify({"deleted": True})


# ---------------------------------------------------------------------------
# FINANCIAL STATEMENTS: PROFIT & LOSS + BALANCE SHEET
# ---------------------------------------------------------------------------
@app.route("/api/reports/pnl")
def api_pnl():
    start_date = request.args.get("start_date", "").strip() or None
    end_date = request.args.get("end_date", "").strip() or None
    return jsonify(db.compute_profit_and_loss(start_date=start_date, end_date=end_date))


@app.route("/api/reports/balance-sheet")
def api_balance_sheet():
    as_of_date = request.args.get("as_of_date", "").strip() or None
    return jsonify(db.compute_balance_sheet(as_of_date=as_of_date))


# ---------------------------------------------------------------------------
# SETTINGS, BACKUP & RESTORE, DEMO DATA, EXCEL EXPORT, SHUTDOWN
# ---------------------------------------------------------------------------
@app.route("/api/settings", methods=["GET", "PUT"])
def api_settings():
    if request.method == "GET":
        data = db.get_settings()
        data["db_path"] = db.get_db_path()
        return jsonify(data)
    payload = request.get_json(force=True)
    conn = db.get_conn()
    allowed = ("company_name", "company_subtitle", "company_phone", "company_address", "currency", "owner_name")
    for k in allowed:
        if k in payload:
            conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (k, str(payload[k]).strip()))
    conn.commit()
    conn.close()
    return jsonify({"saved": True})


@app.route("/api/backup/download")
def api_backup_download():
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return send_file(
        db.get_db_path(),
        as_attachment=True,
        download_name=f"HK_Traders_Backup_{stamp}.db",
        mimetype="application/octet-stream",
    )


@app.route("/api/backup/restore", methods=["POST"])
def api_backup_restore():
    f = request.files.get("file")
    if not f:
        return jsonify({"error": "No backup file uploaded."}), 400
    tmp_path = os.path.join(tempfile.gettempdir(), f"hk_restore_{os.getpid()}.db")
    f.save(tmp_path)
    try:
        test_conn = sqlite3.connect(tmp_path)
        tables = {r[0] for r in test_conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        test_conn.close()
        if not {"deals", "parties", "expenses"}.issubset(tables):
            os.remove(tmp_path)
            return jsonify({"error": "Invalid HK Traders database backup file."}), 400
        shutil.copy2(tmp_path, db.get_db_path())
        os.remove(tmp_path)
        db.init_db()
    except Exception as ex:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        return jsonify({"error": f"Restore failed: {ex}"}), 400
    return jsonify({"restored": True})


@app.route("/api/demo/load", methods=["POST"])
def api_demo_load():
    db.load_sample_data()
    return jsonify({"loaded": True})


@app.route("/api/demo/clear", methods=["POST"])
def api_demo_clear():
    db.clear_all_data()
    return jsonify({"cleared": True})


@app.route("/api/export/excel/<report_name>")
def api_export_excel(report_name):
    conn = db.get_conn()
    today_str = date.today().isoformat()

    if report_name == "deals":
        rows = conn.execute(
            """
            SELECT d.*, s.name AS supplier_name, COALESCE(c.name, 'In Godown / Stock') AS customer_name,
                   COALESCE(chk.name, '-') AS checker_name
            FROM deals d
            JOIN parties s ON s.id = d.supplier_id
            LEFT JOIN parties c ON c.id = d.customer_id
            LEFT JOIN parties chk ON chk.id = d.checker_id
            ORDER BY d.purchase_date DESC, d.id DESC
            """
        ).fetchall()
        headers = [
            "Deal #", "Date of Purchase", "Supplier", "Customer", "Checker / Contractor", "Send To (Factory/Godown)",
            "Quality", "Width", "Amad (Meters)", "Number Of Than", "El Kami", "Ghazana Kami (m)", "Rejection (m)",
            "Safi (Meters)", "Purchase Rate/m", "Purchase Bill (Gross)", "Checker Rate/m", "Less: Checker Bill", "Net Supplier Bill",
            "Sale Rate/m", "Sale Bill", "Status"
        ]
        data_rows = [
            [
                r["deal_no"], r["purchase_date"], r["supplier_name"], r["customer_name"], r["checker_name"], r["send_to"],
                r["quality"], r["width"], r["amad_ghazana"], int(r["number_of_than"] or 0), r["el_kami"], r["ghazana_kami"], r["rejection"],
                r["safi_ghazana"], r["purchase_rate"], r["purchase_bill"], float(r["checker_rate"] or 0), float(r["checker_bill"] or 0),
                round(r["purchase_bill"] - float(r["checker_bill"] or 0), 2),
                r["sale_rate"], r["sale_bill"], r["status"]
            ]
            for r in rows
        ]
        totals = [
            "TOTAL", "", "", "", "", "", "", "",
            round(sum(r["amad_ghazana"] for r in rows), 2),
            sum(int(r["number_of_than"] or 0) for r in rows),
            round(sum(r["el_kami"] for r in rows), 2),
            round(sum(r["ghazana_kami"] for r in rows), 2),
            round(sum(r["rejection"] for r in rows), 2),
            round(sum(r["safi_ghazana"] for r in rows), 2),
            "",
            round(sum(r["purchase_bill"] for r in rows), 2),
            "",
            round(sum(float(r["checker_bill"] or 0) for r in rows), 2),
            round(sum(r["purchase_bill"] - float(r["checker_bill"] or 0) for r in rows), 2),
            "",
            round(sum(r["sale_bill"] for r in rows), 2),
            "",
        ]
        buf = build_excel_bytes("Sale & Purchase Deals", f"Generated on {today_str}", headers, data_rows, totals, status_col_idx=22)

    elif report_name == "inventory":
        lots = db.get_inventory_lots(conn)
        headers = ["Ref #", "Source", "Date", "Supplier", "Godown / Send To", "Quality", "Width", "Than", "Safi Ghazana", "Sold", "Available", "Cost Rate", "Stock Value", "Status"]
        data_rows = [
            [l["ref_no"], l["lot_type"], l["date"], l["supplier_name"], l["godown"], l["quality"], l["width"],
             l.get("number_of_than", 0), l["safi_ghazana"], l["sold_ghazana"], l["available_ghazana"], l["cost_rate"], l["stock_value"], l["status"]]
            for l in lots
        ]
        totals = ["TOTAL", "", "", "", "", "", "",
                  sum(l.get("number_of_than", 0) for l in lots),
                  round(sum(l["safi_ghazana"] for l in lots), 2),
                  round(sum(l["sold_ghazana"] for l in lots), 2),
                  round(sum(l["available_ghazana"] for l in lots), 2),
                  "", round(sum(l["stock_value"] for l in lots), 2), ""]
        buf = build_excel_bytes("Grey Fabrics Inventory", f"Stock as of {today_str}", headers, data_rows, totals, status_col_idx=14)

    elif report_name == "expenses":
        rows = conn.execute("SELECT * FROM expenses ORDER BY expense_date DESC, id DESC").fetchall()
        headers = ["Date", "Category", "Description", "Paid To", "Mode", "Amount"]
        data_rows = [[r["expense_date"], r["category"], r["description"], r["paid_to"], r["payment_mode"], r["amount"]] for r in rows]
        totals = ["TOTAL", "", "", "", "", round(sum(r["amount"] for r in rows), 2)]
        buf = build_excel_bytes("Daily Expense Sheet", f"Generated on {today_str}", headers, data_rows, totals)

    elif report_name == "dasti":
        dasti = db.get_dasti_summary(conn)
        headers = ["Party Name", "Phone", "Dasti Given", "Returned", "Dasti Taken", "Repaid", "Receivable (Asset)", "Payable (Liability)"]
        data_rows = [
            [p["name"], p["phone"], p["total_given"], p["total_returned"], p["total_taken"], p["total_repaid"], p["receivable"], p["payable"]]
            for p in dasti["parties"]
        ]
        totals = ["TOTAL", "", "", "", "", "", dasti["total_receivable"], dasti["total_payable"]]
        buf = build_excel_bytes("Dasti Account Summary", f"As of {today_str}", headers, data_rows, totals)

    elif report_name == "pnl":
        pnl = db.compute_profit_and_loss(
            start_date=request.args.get("start_date") or None,
            end_date=request.args.get("end_date") or None,
            conn=conn,
        )
        headers = ["Account / Particulars", "Amount (Rs.)"]
        data_rows = [
            ["Deal Sales", pnl["deal_sales"]],
            ["Direct Sales", pnl["direct_sales"]],
            ["TOTAL SALES REVENUE", pnl["total_sales"]],
            ["Opening Stock", pnl["opening_stock"]],
            ["Total Purchases", pnl["total_purchases"]],
            ["Less: Closing Stock", -pnl["closing_stock"]],
            ["COST OF GOODS SOLD (COGS)", pnl["cogs"]],
            ["GROSS PROFIT", pnl["gross_profit"]],
            ["--- Operating Expenses ---", ""],
        ]
        for e in pnl["expense_breakdown"]:
            data_rows.append([e["category"], e["amount"]])
        data_rows.append(["TOTAL OPERATING EXPENSES", pnl["total_expenses"]])
        totals = ["NET PROFIT / (LOSS)", pnl["net_profit"]]
        buf = build_excel_bytes("Profit & Loss Statement", f"Period: {pnl['start_date']} to {pnl['end_date']}", headers, data_rows, totals)

    elif report_name == "balance_sheet":
        bs = db.compute_balance_sheet(as_of_date=request.args.get("as_of_date") or None)
        det = bs["details"]
        headers = ["Section / Schedule", "Account / Party / Lot", "Details", "Amount (Rs.)"]
        data_rows = [
            ["ASSETS", "Cash in Hand", "", bs["assets"]["cash_in_hand"]],
            ["ASSETS", "Bank Balance", "", bs["assets"]["bank_balance"]],
            ["ASSETS", "Accounts Receivable (Buyers)", f"{len(det['receivables'])} Parties", bs["assets"]["accounts_receivable"]],
            ["ASSETS", "Dasti Receivable", f"{len(det['dasti_receivables'])} Persons", bs["assets"]["dasti_receivable"]],
            ["ASSETS", "Closing Grey Fabrics Inventory", f"{len(det['inventory_lots'])} Lots", bs["assets"]["closing_inventory"]],
            ["ASSETS", "TOTAL ASSETS", "", bs["assets"]["total_assets"]],
            ["LIABILITIES", "Accounts Payable (Suppliers & Contractors)", f"{len(det['payables'])} Parties", bs["liabilities"]["accounts_payable"]],
            ["LIABILITIES", "Dasti Payable", f"{len(det['dasti_payables'])} Persons", bs["liabilities"]["dasti_payable"]],
            ["LIABILITIES", "TOTAL LIABILITIES", "", bs["liabilities"]["total_liabilities"]],
            ["EQUITY", "Capital Invested", "", bs["equity"]["capital_invested"]],
            ["EQUITY", "Less: Drawings", "", -bs["equity"]["drawings"]],
            ["EQUITY", "Opening Balance Equity", "", bs["equity"]["opening_balance_equity"]],
            ["EQUITY", "Net Profit / (Loss)", "", bs["equity"]["retained_net_profit"]],
            ["EQUITY", "TOTAL OWNER'S EQUITY", "", bs["equity"]["total_equity"]],
            ["---", "--- DETAILED SCHEDULES ---", "---", ""],
        ]
        for a in det["cash_bank_accounts"]:
            data_rows.append(["Schedule A: Cash & Banks", a["name"], f"{a['account_type']} {a['account_no'] or ''}".strip(), a["current_balance"]])
        for p in det["receivables"]:
            data_rows.append(["Schedule B: Buyers Receivable", p["name"], f"{p['phone'] or ''} {p['city'] or ''}".strip(), p["receivable"]])
        for d in det["dasti_receivables"]:
            data_rows.append(["Schedule B2: Dasti Receivable", d["name"], d["phone"] or "", d["receivable"]])
        for l in det["inventory_lots"]:
            data_rows.append(["Schedule C: Closing Inventory", f"{l['ref_no']} - {l['quality']} ({l['width']})", f"{l['available_ghazana']} m @ {l['cost_rate']} [{l['status']}]", l["stock_value"]])
        for p in det["payables"]:
            data_rows.append(["Schedule D: Suppliers & Contractors Payable", p["name"], p["party_type"], p["payable"]])
        for d in det["dasti_payables"]:
            data_rows.append(["Schedule D2: Dasti Payable", d["name"], d["phone"] or "", d["payable"]])
        totals = ["CHECK", "TOTAL LIABILITIES + EQUITY", "BALANCED" if bs["is_balanced"] else f"Diff: {bs['difference']}", bs["total_liabilities_and_equity"]]
        buf = build_excel_bytes("Detailed Balance Sheet", f"As of {bs['as_of_date']}", headers, data_rows, totals)

    elif report_name == "journal":
        rows = conn.execute(
            """
            SELECT je.voucher_no, je.entry_date, je.narration, jl.account_category, jl.account_name, jl.description, jl.debit, jl.credit
            FROM journal_lines jl
            JOIN journal_entries je ON je.id = jl.entry_id
            ORDER BY je.entry_date DESC, je.id DESC, jl.id ASC
            """
        ).fetchall()
        headers = ["Voucher #", "Date", "Category", "Account", "Description / Narration", "Debit (Dr)", "Credit (Cr)"]
        data_rows = [
            [r["voucher_no"], r["entry_date"], r["account_category"], r["account_name"], r["description"] or r["narration"], r["debit"], r["credit"]]
            for r in rows
        ]
        totals = [
            "TOTAL", "", "", "", "",
            round(sum(r["debit"] for r in rows), 2),
            round(sum(r["credit"] for r in rows), 2),
        ]
        buf = build_excel_bytes("Journal Entries (Roznamcha)", f"Generated on {today_str}", headers, data_rows, totals)

    elif report_name.startswith("cashbank_"):
        aid = int(report_name.split("_")[1])
        st = db.get_cash_bank_ledger(aid)
        if not st:
            conn.close()
            return jsonify({"error": "Account not found"}), 404
        headers = ["Date", "Ref #", "Type", "Description", "Debit (In)", "Credit (Out)", "Balance"]
        data_rows = [
            [e["date"], e["ref_no"], e["type"], e["description"], e["debit"], e["credit"], e["running_balance"]]
            for e in st["entries"]
        ]
        totals = ["TOTAL", "", "", "", st["total_debit"], st["total_credit"], st["closing_balance"]]
        buf = build_excel_bytes(f"Statement - {st['account']['name']}", f"Generated on {today_str}", headers, data_rows, totals)

    elif report_name == "parties":
        parties = db.get_party_summary_list(conn)
        headers = ["Name", "Type", "Phone", "City", "Opening Balance", "Opening Type", "Total Purchases", "Total Paid", "Total Sales", "Total Received", "Net Balance"]
        data_rows = [
            [p["name"], p["party_type"], p["phone"], p["city"], p["opening_balance"], p["opening_type"],
             p["total_purchases"], p["total_paid"], p["total_sales"], p["total_received"], p["net_balance"]]
            for p in parties
        ]
        totals = ["TOTAL", "", "", "", "", "",
                  round(sum(p["total_purchases"] for p in parties), 2),
                  round(sum(p["total_paid"] for p in parties), 2),
                  round(sum(p["total_sales"] for p in parties), 2),
                  round(sum(p["total_received"] for p in parties), 2),
                  round(sum(p["net_balance"] for p in parties), 2)]
        buf = build_excel_bytes("Supplier, Buyer & Contractor Ledgers", f"Generated on {today_str}", headers, data_rows, totals)

    elif report_name == "cash_bank":
        cb = db.get_cash_bank_accounts_summary(conn)
        accs = cb["accounts"]
        headers = ["Account Name", "Type", "Account No", "Branch", "Opening Balance", "Total In (Dr)", "Total Out (Cr)", "Current Balance"]
        data_rows = [
            [a["name"], a["account_type"], a["account_no"], a["branch"], a["opening_balance"], a["total_in"], a["total_out"], a["current_balance"]]
            for a in accs
        ]
        totals = ["TOTAL", "", "", "",
                  round(sum(a["opening_balance"] for a in accs), 2),
                  round(sum(a["total_in"] for a in accs), 2),
                  round(sum(a["total_out"] for a in accs), 2),
                  cb["total_liquid"]]
        buf = build_excel_bytes("Cash & Bank Accounts", f"Generated on {today_str}", headers, data_rows, totals)

    elif report_name == "capital":
        rows = conn.execute("SELECT * FROM capital_transactions ORDER BY tx_date DESC, id DESC").fetchall()
        headers = ["Date", "Type", "Partner Name", "Mode", "Amount", "Notes"]
        data_rows = [[r["tx_date"], r["tx_type"], r["partner_name"], r["payment_mode"], r["amount"], r["notes"]] for r in rows]
        tot_inv = sum(r["amount"] for r in rows if r["tx_type"] == "INVESTMENT")
        tot_drw = sum(r["amount"] for r in rows if r["tx_type"] == "DRAWING")
        totals = ["NET CAPITAL", "", "", "", round(tot_inv - tot_drw, 2), ""]
        buf = build_excel_bytes("Capital Account", f"Generated on {today_str}", headers, data_rows, totals)

    elif report_name == "sale_purchase":
        rows = conn.execute(
            """
            SELECT t.invoice_no AS ref_no, t.tx_date AS dt, t.tx_type, p.name AS party_name,
                   t.send_to, t.quality, t.width, t.safi_ghazana, t.rate, t.bill_amount, t.status
            FROM direct_transactions t JOIN parties p ON p.id = t.party_id
            ORDER BY t.tx_date DESC, t.id DESC
            """
        ).fetchall()
        headers = ["Invoice #", "Date", "Type", "Party", "Send To", "Quality", "Width", "Safi (Meters)", "Rate/m", "Bill Amount", "Status"]
        data_rows = [[r["ref_no"], r["dt"], r["tx_type"], r["party_name"], r["send_to"], r["quality"], r["width"], r["safi_ghazana"], r["rate"], r["bill_amount"], r["status"]] for r in rows]
        totals = ["TOTAL", "", "", "", "", "", "", round(sum(r["safi_ghazana"] for r in rows), 2), "", round(sum(r["bill_amount"] for r in rows), 2), ""]
        buf = build_excel_bytes("Direct Sale & Purchase", f"Generated on {today_str}", headers, data_rows, totals, status_col_idx=11)

    elif report_name.startswith("template_"):
        head = report_name.replace("template_", "", 1)
        templates_map = {
            "deals": (
                ["Date of Purchase", "Supplier", "Customer", "Checker", "Send To", "Quality", "Width", "Amad (Meters)", "Number Of Than", "El Kami", "Ghazana Kami", "Rejection", "Purchase Rate", "Sale Rate", "Checker Rate", "Status", "Notes"],
                [[today_str, "Madina Sizing & Weaving", "Sitara Dyeing & Prints", "Ustad Rafiq (Checker)", "Sitara Factory", "76x68 / 30x30 Cotton", '63"', 3200, 50, 10, 5, 15, 215, 232, 2.5, "Mend", "Sample Deal Row"]],
            ),
            "inventory": (
                ["Date", "Godown", "Quality", "Width", "Amad (Meters)", "Number Of Than", "El Kami", "Ghazana Kami", "Rejection", "Rate", "Status", "Notes"],
                [[today_str, "HK Main Godown", "76x68 / 30x30 Cotton", '63"', 1500, 25, 0, 0, 0, 210, "Unmend", "Sample Opening Stock"]],
            ),
            "parties": (
                ["Name", "Type", "Phone", "City", "Address", "Opening Balance", "Opening Type", "Notes"],
                [["Al-Noor Weaving Mills", "SUPPLIER", "0300-1234567", "Faisalabad", "Jhang Road", 50000, "PAYABLE", "Sample Supplier"]],
            ),
            "expenses": (
                ["Date", "Category", "Description", "Paid To", "Mode", "Amount"],
                [[today_str, "Transport / Kiraya", "Mazda truck delivery", "Bilal Goods", "Cash", 5000]],
            ),
            "dasti": (
                ["Date", "Person Name", "Type", "Mode", "Amount", "Notes"],
                [[today_str, "Haji Usman", "GIVEN", "Cash", 25000, "Sample Dasti Given"]],
            ),
            "journal": (
                ["Voucher #", "Date", "Category", "Account", "Description", "Debit", "Credit"],
                [
                    ["JV-IMP-1", today_str, "CASH_BANK", "Cash in Hand", "Cash received from buyer", 50000, 0],
                    ["JV-IMP-1", today_str, "PARTY", "Sitara Dyeing & Prints", "Payment received", 0, 50000],
                ],
            ),
            "cash_bank": (
                ["Account Name", "Type", "Account No", "Branch", "Opening Balance", "Notes"],
                [["MCB Bank Limited", "BANK", "0912-445566", "Yarn Market FSD", 250000, "Sample Bank"]],
            ),
            "capital": (
                ["Date", "Type", "Partner Name", "Mode", "Amount", "Notes"],
                [[today_str, "INVESTMENT", "HK Proprietor", "Cash", 500000, "Capital Added"]],
            ),
        }
        if head not in templates_map:
            conn.close()
            return jsonify({"error": "Unknown template"}), 404
        hdrs, sample = templates_map[head]
        buf = build_excel_bytes(f"Import Template - {head.title()}", "Fill your rows below the header and upload via Import Excel", hdrs, sample)

    elif report_name.startswith("ledger_"):
        pid = int(report_name.split("_")[1])
        ledger = db.get_party_ledger(pid)
        if not ledger:
            conn.close()
            return jsonify({"error": "Party not found"}), 404
        headers = ["Date", "Ref #", "Type", "Description", "Debit (Dr)", "Credit (Cr)", "Running Balance"]
        data_rows = [
            [e["date"], e["ref_no"], e["type"], e["description"], e["debit"], e["credit"], e["balance_label"]]
            for e in ledger["entries"]
        ]
        totals = ["TOTAL", "", "", "", ledger["total_debit"], ledger["total_credit"], f"{abs(ledger['closing_balance_signed']):,.2f}"]
        buf = build_excel_bytes(f"Ledger - {ledger['party']['name']}", f"Generated on {today_str}", headers, data_rows, totals)

    else:
        conn.close()
        return jsonify({"error": "Unknown report"}), 404

    conn.close()
    return send_file(
        buf,
        as_attachment=True,
        download_name=f"HK_Traders_{report_name}_{today_str}.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@app.route("/api/import/excel/<head>", methods=["POST"])
def api_import_excel(head):
    f = request.files.get("file")
    if not f:
        return jsonify({"error": "Please select an Excel (.xlsx) file to upload."}), 400
    try:
        rows = parse_excel_rows(f.stream)
    except Exception as ex:
        return jsonify({"error": f"Could not read Excel file: {ex}"}), 400

    if not rows:
        return jsonify({"error": "No data rows found in the Excel sheet."}), 400

    def g(row, *keys, default=""):
        for k in keys:
            for rk, rv in row.items():
                if k == rk or k in rk:
                    if rv is not None and str(rv).strip() != "":
                        return rv
        return default

    def num(row, *keys, default=0.0):
        v = g(row, *keys, default=default)
        try:
            return float(str(v).replace(",", "").strip())
        except Exception:
            return float(default)

    conn = db.get_conn()
    imported = 0
    errors = []

    def get_or_create_party(name, ptype):
        nm = str(name or "").strip()
        if not nm or nm.lower() in ("-", "none", "in godown / stock", "in godown"):
            return None
        row = conn.execute("SELECT id FROM parties WHERE LOWER(name) = LOWER(?)", (nm,)).fetchone()
        if row:
            return row["id"]
        cur = conn.execute(
            "INSERT INTO parties (name, party_type, opening_type) VALUES (?,?,?)",
            (nm, ptype, "RECEIVABLE" if ptype == "BUYER" else "PAYABLE"),
        )
        return cur.lastrowid

    try:
        if head == "parties":
            for idx, r in enumerate(rows, 1):
                name = str(g(r, "name", "party name")).strip()
                if not name:
                    continue
                ptype = str(g(r, "type", "party type", default="SUPPLIER")).strip().upper()
                if ptype not in ("SUPPLIER", "BUYER", "BOTH", "CONTRACTOR"):
                    ptype = "SUPPLIER"
                op_bal = max(0.0, num(r, "opening balance"))
                op_type = str(g(r, "opening type", default="RECEIVABLE" if ptype == "BUYER" else "PAYABLE")).strip().upper()
                if op_type not in ("PAYABLE", "RECEIVABLE"):
                    op_type = "PAYABLE"
                existing = conn.execute("SELECT id FROM parties WHERE LOWER(name)=LOWER(?)", (name,)).fetchone()
                if existing:
                    continue
                conn.execute(
                    "INSERT INTO parties (name, party_type, phone, city, address, opening_balance, opening_type, notes) VALUES (?,?,?,?,?,?,?,?)",
                    (name, ptype, str(g(r, "phone")), str(g(r, "city")), str(g(r, "address")), op_bal, op_type, str(g(r, "notes"))),
                )
                imported += 1

        elif head == "deals":
            for idx, r in enumerate(rows, 1):
                sup_name = str(g(r, "supplier")).strip()
                qual = str(g(r, "quality")).strip()
                if not sup_name or not qual:
                    errors.append(f"Row {idx}: Supplier and Quality required")
                    continue
                sup_id = get_or_create_party(sup_name, "SUPPLIER")
                cust_id = get_or_create_party(g(r, "customer"), "BUYER")
                chk_id = get_or_create_party(g(r, "checker", "contractor"), "CONTRACTOR")
                amad, el, gk, rej, safi, auto_st = db.compute_fabric_lot(
                    num(r, "amad"), num(r, "el kami"), num(r, "ghazana kami"), num(r, "rejection")
                )
                than = max(0, int(num(r, "number of than", "than")))
                pr = max(0.0, num(r, "purchase rate"))
                sr = max(0.0, num(r, "sale rate")) if cust_id else 0.0
                cr = max(0.0, num(r, "checker rate")) if chk_id else 0.0
                st_raw = str(g(r, "status")).strip().capitalize()
                status = st_raw if st_raw in ("Mend", "Unmend") else auto_st
                dno = db.next_code(conn, "deals", "deal_no", "DL")
                conn.execute(
                    """
                    INSERT INTO deals (deal_no, purchase_date, supplier_id, customer_id, checker_id, send_to, quality, width,
                        amad_ghazana, number_of_than, el_kami, ghazana_kami, rejection, safi_ghazana,
                        purchase_rate, sale_rate, checker_rate, purchase_bill, sale_bill, checker_bill, status, notes)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    """,
                    (
                        dno, str(g(r, "date", default=date.today().isoformat()))[:10], sup_id, cust_id, chk_id,
                        str(g(r, "send to")), qual, str(g(r, "width")),
                        amad, than, el, gk, rej, safi, pr, sr, cr,
                        round(safi * pr, 2), round(safi * sr, 2) if cust_id else 0.0, round(amad * cr, 2) if chk_id else 0.0,
                        status, str(g(r, "notes")),
                    ),
                )
                imported += 1

        elif head == "inventory":
            for idx, r in enumerate(rows, 1):
                qual = str(g(r, "quality")).strip()
                if not qual:
                    continue
                amad, el, gk, rej, safi, auto_st = db.compute_fabric_lot(
                    num(r, "amad", "safi"), num(r, "el kami"), num(r, "ghazana kami"), num(r, "rejection")
                )
                than = max(0, int(num(r, "number of than", "than")))
                rate = max(0.0, num(r, "rate", "cost rate"))
                st_raw = str(g(r, "status")).strip().capitalize()
                status = st_raw if st_raw in ("Mend", "Unmend") else auto_st
                lno = db.next_code(conn, "opening_stock", "lot_no", "OP")
                conn.execute(
                    """
                    INSERT INTO opening_stock (lot_no, stock_date, godown_name, quality, width,
                        amad_ghazana, number_of_than, el_kami, ghazana_kami, rejection, safi_ghazana, rate, total_value, status, notes)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    """,
                    (lno, str(g(r, "date", default=date.today().isoformat()))[:10], str(g(r, "godown", default="HK Main Godown")),
                     qual, str(g(r, "width")), amad, than, el, gk, rej, safi, rate, round(safi * rate, 2), status, str(g(r, "notes"))),
                )
                imported += 1

        elif head == "expenses":
            for idx, r in enumerate(rows, 1):
                amt = num(r, "amount")
                if amt <= 0:
                    continue
                mode = str(g(r, "mode", default="Cash")).strip().capitalize()
                if mode not in ("Cash", "Bank"):
                    mode = "Cash"
                conn.execute(
                    "INSERT INTO expenses (expense_date, category, description, paid_to, payment_mode, amount) VALUES (?,?,?,?,?,?)",
                    (str(g(r, "date", default=date.today().isoformat()))[:10], str(g(r, "category", default="Miscellaneous")),
                     str(g(r, "description")), str(g(r, "paid to")), mode, round(amt, 2)),
                )
                imported += 1

        elif head == "dasti":
            for idx, r in enumerate(rows, 1):
                pname = str(g(r, "person", "party")).strip()
                amt = num(r, "amount")
                if not pname or amt <= 0:
                    continue
                row_dp = conn.execute("SELECT id FROM dasti_parties WHERE LOWER(name)=LOWER(?)", (pname,)).fetchone()
                dp_id = row_dp["id"] if row_dp else conn.execute("INSERT INTO dasti_parties (name) VALUES (?)", (pname,)).lastrowid
                tx_type = str(g(r, "type", default="GIVEN")).strip().upper()
                if tx_type not in ("GIVEN", "TAKEN", "RETURNED_FROM_PARTY", "REPAID_TO_PARTY"):
                    tx_type = "GIVEN"
                mode = str(g(r, "mode", default="Cash")).strip().capitalize()
                if mode not in ("Cash", "Bank"):
                    mode = "Cash"
                conn.execute(
                    "INSERT INTO dasti_transactions (tx_date, dasti_party_id, tx_type, amount, payment_mode, notes) VALUES (?,?,?,?,?,?)",
                    (str(g(r, "date", default=date.today().isoformat()))[:10], dp_id, tx_type, round(amt, 2), mode, str(g(r, "notes"))),
                )
                imported += 1

        elif head == "cash_bank":
            for idx, r in enumerate(rows, 1):
                name = str(g(r, "account name", "name")).strip()
                if not name:
                    continue
                atype = str(g(r, "type", default="BANK")).strip().upper()
                if atype not in ("CASH", "BANK"):
                    atype = "BANK"
                if conn.execute("SELECT id FROM cash_bank_accounts WHERE LOWER(name)=LOWER(?)", (name,)).fetchone():
                    continue
                conn.execute(
                    "INSERT INTO cash_bank_accounts (name, account_type, account_no, branch, opening_balance, notes) VALUES (?,?,?,?,?,?)",
                    (name, atype, str(g(r, "account no")), str(g(r, "branch")), round(num(r, "opening balance"), 2), str(g(r, "notes"))),
                )
                imported += 1

        elif head == "capital":
            for idx, r in enumerate(rows, 1):
                amt = num(r, "amount")
                if amt <= 0:
                    continue
                tx_type = str(g(r, "type", default="INVESTMENT")).strip().upper()
                if tx_type not in ("INVESTMENT", "DRAWING"):
                    tx_type = "INVESTMENT"
                mode = str(g(r, "mode", default="Cash")).strip().capitalize()
                if mode not in ("Cash", "Bank"):
                    mode = "Cash"
                conn.execute(
                    "INSERT INTO capital_transactions (tx_date, tx_type, partner_name, amount, payment_mode, notes) VALUES (?,?,?,?,?,?)",
                    (str(g(r, "date", default=date.today().isoformat()))[:10], tx_type, str(g(r, "partner", default="HK Proprietor")), round(amt, 2), mode, str(g(r, "notes"))),
                )
                imported += 1

        elif head == "journal":
            grouped = {}
            for r in rows:
                key = str(g(r, "voucher", default=str(g(r, "date", default=date.today().isoformat())))).strip()
                grouped.setdefault(key, []).append(r)
            for key, grp in grouped.items():
                dr_tot = round(sum(num(x, "debit") for x in grp), 2)
                cr_tot = round(sum(num(x, "credit") for x in grp), 2)
                if dr_tot <= 0 or abs(dr_tot - cr_tot) >= 0.01:
                    errors.append(f"Voucher '{key}': Unbalanced (Dr {dr_tot} != Cr {cr_tot})")
                    continue
                vno = db.next_code(conn, "journal_entries", "voucher_no", "JV")
                edate = str(g(grp[0], "date", default=date.today().isoformat()))[:10]
                eid = conn.execute("INSERT INTO journal_entries (voucher_no, entry_date, narration) VALUES (?,?,?)", (vno, edate, f"Imported ({key})")).lastrowid
                for x in grp:
                    cat = str(g(x, "category", default="EXPENSE")).strip().upper()
                    if cat not in ("CASH_BANK", "PARTY", "DASTI", "EXPENSE", "CAPITAL"):
                        cat = "EXPENSE"
                    aname = str(g(x, "account")).strip() or "Miscellaneous"
                    aid = None
                    if cat == "CASH_BANK":
                        row_cb = conn.execute("SELECT id FROM cash_bank_accounts WHERE LOWER(name)=LOWER(?)", (aname,)).fetchone()
                        aid = row_cb["id"] if row_cb else None
                    elif cat == "PARTY":
                        aid = get_or_create_party(aname, "BOTH")
                    elif cat == "DASTI":
                        row_dp = conn.execute("SELECT id FROM dasti_parties WHERE LOWER(name)=LOWER(?)", (aname,)).fetchone()
                        aid = row_dp["id"] if row_dp else conn.execute("INSERT INTO dasti_parties (name) VALUES (?)", (aname,)).lastrowid
                    conn.execute(
                        "INSERT INTO journal_lines (entry_id, account_category, account_id, account_name, description, debit, credit) VALUES (?,?,?,?,?,?,?)",
                        (eid, cat, aid, aname, str(g(x, "description")), round(num(x, "debit"), 2), round(num(x, "credit"), 2)),
                    )
                imported += 1
        else:
            conn.close()
            return jsonify({"error": f"Excel import not supported for '{head}'"}), 400

        conn.commit()
    except Exception as ex:
        conn.rollback()
        conn.close()
        return jsonify({"error": f"Import failed: {ex}"}), 400

    conn.close()
    return jsonify({"imported": imported, "errors": errors})


@app.route("/api/shutdown", methods=["POST"])
def api_shutdown():
    def _stop():
        os._exit(0)
    threading.Timer(0.4, _stop).start()
    return jsonify({"status": "shutting_down"})


# ---------------------------------------------------------------------------
# DESKTOP APPLICATION LAUNCHER
# ---------------------------------------------------------------------------
def find_free_port(preferred=5175):
    for port in [preferred] + list(range(5176, 5195)) + [0]:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return s.getsockname()[1]
            except OSError:
                continue
    return 5175


def find_app_browser():
    if sys.platform == "darwin":
        candidates = [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
        ]
    else:
        candidates = [
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


def launch_desktop_window(url):
    browser = find_app_browser()
    if browser:
        profile_dir = os.path.join(tempfile.gettempdir(), "HK_Traders_App_Profile")
        os.makedirs(profile_dir, exist_ok=True)
        proc = subprocess.Popen(
            [
                browser,
                f"--app={url}",
                f"--user-data-dir={profile_dir}",
                "--window-size=1420,880",
                "--no-first-run",
                "--no-default-browser-check",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        proc.wait()
        os._exit(0)
    elif sys.platform == "darwin":
        # Fallback to default macOS browser (e.g. Safari)
        subprocess.Popen(["open", url])
    else:
        webbrowser.open(url)


def main():
    db.init_db()
    cloud_mode = bool(os.environ.get("PORT") or os.environ.get("CLOUD_MODE") == "1")
    no_browser = ("--no-browser" in sys.argv) or cloud_mode
    host = os.environ.get("HOST", "0.0.0.0" if cloud_mode else "127.0.0.1")
    port = int(os.environ.get("PORT", find_free_port(5175)))
    url = f"http://127.0.0.1:{port}"

    if not no_browser:
        threading.Timer(0.9, lambda: launch_desktop_window(url)).start()

    print(f"HK Traders Grey Fabrics Trading System running at http://{host}:{port}")
    print(f"Database file: {db.get_db_path()}")
    app.run(host=host, port=port, debug=False, use_reloader=False, threaded=True)


if __name__ == "__main__":
    main()
