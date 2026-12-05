"""
HK Traders — Grey Fabrics Trading Management System
SQLite Database Schema, Accounting Engine, Inventory, Ledgers, P&L, and Balance Sheet.
"""
import os
import sys
import sqlite3
from datetime import datetime, date, timedelta


def get_app_data_dir():
    """Return directory right beside the executable (portable/transferable) or script."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def get_db_path():
    env_path = os.environ.get("HK_DB_PATH", "").strip()
    if env_path:
        try:
            parent = os.path.dirname(os.path.abspath(env_path))
            if parent:
                os.makedirs(parent, exist_ok=True)
            # Verify directory is writable before committing to env_path
            test_dir = parent or "."
            if os.access(test_dir, os.W_OK):
                return env_path
        except OSError:
            pass
    app_dir = get_app_data_dir()
    if os.access(app_dir, os.W_OK):
        return os.path.join(app_dir, "HK_Traders_Data.db")
    import tempfile
    return os.path.join(tempfile.gettempdir(), "HK_Traders_Data.db")


def get_conn():
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def compute_fabric_lot(amad_ghazana, el_kami, ghazana_kami, rejection):
    """
    Core Grey Fabrics domain rule:
    Safi Ghazana = Amad Ghazana - El Kami - Ghazana Kami - Rejection
    Status = 'Mend' if El Kami, Ghazana Kami, or Rejection is included (> 0),
             otherwise 'Unmend'.
    """
    amad = max(0.0, float(amad_ghazana or 0))
    el = max(0.0, float(el_kami or 0))
    gk = max(0.0, float(ghazana_kami or 0))
    rej = max(0.0, float(rejection or 0))
    safi = max(0.0, round(amad - el - gk - rej, 2))
    status = "Mend" if (el > 0 or gk > 0 or rej > 0) else "Unmend"
    return round(amad, 2), round(el, 2), round(gk, 2), round(rej, 2), safi, status


def init_db():
    conn = get_conn()
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS parties (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            party_type TEXT NOT NULL CHECK(party_type IN ('SUPPLIER', 'BUYER', 'BOTH', 'CONTRACTOR')),
            phone TEXT DEFAULT '',
            city TEXT DEFAULT '',
            address TEXT DEFAULT '',
            opening_balance REAL DEFAULT 0,
            opening_type TEXT DEFAULT 'PAYABLE' CHECK(opening_type IN ('PAYABLE', 'RECEIVABLE')),
            notes TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS deals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            deal_no TEXT NOT NULL UNIQUE,
            purchase_date TEXT NOT NULL,
            supplier_id INTEGER NOT NULL,
            customer_id INTEGER,
            checker_id INTEGER,
            send_to TEXT NOT NULL DEFAULT '',
            quality TEXT NOT NULL,
            width TEXT NOT NULL DEFAULT '',
            amad_ghazana REAL NOT NULL DEFAULT 0,
            number_of_than INTEGER NOT NULL DEFAULT 0,
            el_kami REAL NOT NULL DEFAULT 0,
            ghazana_kami REAL NOT NULL DEFAULT 0,
            rejection REAL NOT NULL DEFAULT 0,
            safi_ghazana REAL NOT NULL DEFAULT 0,
            purchase_rate REAL NOT NULL DEFAULT 0,
            sale_rate REAL NOT NULL DEFAULT 0,
            checker_rate REAL NOT NULL DEFAULT 0,
            purchase_bill REAL NOT NULL DEFAULT 0,
            sale_bill REAL NOT NULL DEFAULT 0,
            checker_bill REAL NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'Unmend' CHECK(status IN ('Mend', 'Unmend')),
            notes TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (supplier_id) REFERENCES parties(id) ON DELETE RESTRICT,
            FOREIGN KEY (customer_id) REFERENCES parties(id) ON DELETE RESTRICT,
            FOREIGN KEY (checker_id) REFERENCES parties(id) ON DELETE RESTRICT
        );

        CREATE TABLE IF NOT EXISTS direct_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_no TEXT NOT NULL UNIQUE,
            tx_date TEXT NOT NULL,
            tx_type TEXT NOT NULL CHECK(tx_type IN ('PURCHASE', 'SALE')),
            party_id INTEGER NOT NULL,
            send_to TEXT DEFAULT '',
            quality TEXT NOT NULL,
            width TEXT DEFAULT '',
            amad_ghazana REAL NOT NULL DEFAULT 0,
            number_of_than INTEGER NOT NULL DEFAULT 0,
            el_kami REAL NOT NULL DEFAULT 0,
            ghazana_kami REAL NOT NULL DEFAULT 0,
            rejection REAL NOT NULL DEFAULT 0,
            safi_ghazana REAL NOT NULL DEFAULT 0,
            rate REAL NOT NULL DEFAULT 0,
            bill_amount REAL NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'Unmend' CHECK(status IN ('Mend', 'Unmend')),
            source_lot_type TEXT DEFAULT NULL CHECK(source_lot_type IN ('DEAL', 'PURCHASE', 'OPENING') OR source_lot_type IS NULL),
            source_lot_id INTEGER DEFAULT NULL,
            notes TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (party_id) REFERENCES parties(id) ON DELETE RESTRICT
        );

        CREATE TABLE IF NOT EXISTS opening_stock (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lot_no TEXT NOT NULL UNIQUE,
            stock_date TEXT NOT NULL,
            godown_name TEXT DEFAULT 'HK Main Godown',
            quality TEXT NOT NULL,
            width TEXT DEFAULT '',
            amad_ghazana REAL NOT NULL DEFAULT 0,
            number_of_than INTEGER NOT NULL DEFAULT 0,
            el_kami REAL NOT NULL DEFAULT 0,
            ghazana_kami REAL NOT NULL DEFAULT 0,
            rejection REAL NOT NULL DEFAULT 0,
            safi_ghazana REAL NOT NULL DEFAULT 0,
            rate REAL NOT NULL DEFAULT 0,
            total_value REAL NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'Unmend' CHECK(status IN ('Mend', 'Unmend')),
            notes TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS party_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            voucher_no TEXT NOT NULL UNIQUE,
            payment_date TEXT NOT NULL,
            party_id INTEGER NOT NULL,
            direction TEXT NOT NULL CHECK(direction IN ('PAID_TO_SUPPLIER', 'RECEIVED_FROM_BUYER')),
            amount REAL NOT NULL DEFAULT 0,
            payment_mode TEXT NOT NULL DEFAULT 'Cash' CHECK(payment_mode IN ('Cash', 'Bank', 'Cheque', 'Online')),
            reference TEXT DEFAULT '',
            notes TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (party_id) REFERENCES parties(id) ON DELETE RESTRICT
        );

        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            expense_date TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT DEFAULT '',
            paid_to TEXT DEFAULT '',
            payment_mode TEXT NOT NULL DEFAULT 'Cash' CHECK(payment_mode IN ('Cash', 'Bank')),
            amount REAL NOT NULL DEFAULT 0,
            notes TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS dasti_parties (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            phone TEXT DEFAULT '',
            notes TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS dasti_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tx_date TEXT NOT NULL,
            dasti_party_id INTEGER NOT NULL,
            tx_type TEXT NOT NULL CHECK(tx_type IN ('GIVEN', 'TAKEN', 'RETURNED_FROM_PARTY', 'REPAID_TO_PARTY')),
            amount REAL NOT NULL DEFAULT 0,
            payment_mode TEXT NOT NULL DEFAULT 'Cash' CHECK(payment_mode IN ('Cash', 'Bank')),
            notes TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (dasti_party_id) REFERENCES dasti_parties(id) ON DELETE RESTRICT
        );

        CREATE TABLE IF NOT EXISTS capital_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tx_date TEXT NOT NULL,
            tx_type TEXT NOT NULL CHECK(tx_type IN ('INVESTMENT', 'DRAWING')),
            partner_name TEXT NOT NULL DEFAULT 'Owner',
            amount REAL NOT NULL DEFAULT 0,
            payment_mode TEXT NOT NULL DEFAULT 'Cash' CHECK(payment_mode IN ('Cash', 'Bank')),
            notes TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS cash_bank_accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            account_type TEXT NOT NULL CHECK(account_type IN ('CASH', 'BANK')),
            account_no TEXT DEFAULT '',
            branch TEXT DEFAULT '',
            opening_balance REAL NOT NULL DEFAULT 0,
            notes TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS journal_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            voucher_no TEXT NOT NULL UNIQUE,
            entry_date TEXT NOT NULL,
            narration TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS journal_lines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entry_id INTEGER NOT NULL,
            account_category TEXT NOT NULL CHECK(account_category IN ('CASH_BANK', 'PARTY', 'DASTI', 'EXPENSE', 'CAPITAL')),
            account_id INTEGER DEFAULT NULL,
            account_name TEXT NOT NULL,
            description TEXT DEFAULT '',
            debit REAL NOT NULL DEFAULT 0,
            credit REAL NOT NULL DEFAULT 0,
            FOREIGN KEY (entry_id) REFERENCES journal_entries(id) ON DELETE CASCADE
        );
        """
    )

    defaults = {
        "company_name": "HK Traders",
        "company_subtitle": "Grey Fabrics Trading & Commission Agents",
        "company_phone": "",
        "company_address": "Yarn & Grey Cloth Market, Faisalabad",
        "currency": "Rs.",
        "owner_name": "HK Traders Proprietor",
    }
    for k, v in defaults.items():
        cur.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (k, v))

    # Safe schema migrations for existing databases
    for tbl in ("deals", "direct_transactions", "opening_stock"):
        cols = {r[1] for r in cur.execute(f"PRAGMA table_info({tbl})").fetchall()}
        if "number_of_than" not in cols:
            cur.execute(f"ALTER TABLE {tbl} ADD COLUMN number_of_than INTEGER NOT NULL DEFAULT 0")

    for tbl in ("party_payments", "expenses", "dasti_transactions", "capital_transactions"):
        cols = {r[1] for r in cur.execute(f"PRAGMA table_info({tbl})").fetchall()}
        if "bank_account_id" not in cols:
            cur.execute(f"ALTER TABLE {tbl} ADD COLUMN bank_account_id INTEGER DEFAULT NULL")

    # Ensure default Cash in Hand and 10 Pakistani Bank Accounts exist
    cur.execute(
        "INSERT OR IGNORE INTO cash_bank_accounts (name, account_type, opening_balance, notes) VALUES (?, ?, ?, ?)",
        ("Cash in Hand", "CASH", 0.0, "Default Physical Cash Account"),
    )
    default_banks = [
        ("Meezan Bank", "BANK", "", "Main Market Branch", 0.0, "Islamic Business Bank"),
        ("HBL (Habib Bank)", "BANK", "", "Circular Road", 0.0, "Habib Bank Limited"),
        ("MCB Bank", "BANK", "", "Yarn Market", 0.0, "MCB Bank Limited"),
        ("UBL (United Bank)", "BANK", "", "Clock Tower", 0.0, "United Bank Limited"),
        ("Allied Bank (ABL)", "BANK", "", "Jhang Road", 0.0, "Allied Bank Limited"),
        ("Bank Alfalah", "BANK", "", "D-Ground / Market", 0.0, "Bank Alfalah Limited"),
        ("Faysal Bank", "BANK", "", "Sargodha Road", 0.0, "Faysal Bank Limited"),
        ("Askari Bank", "BANK", "", "Main Branch", 0.0, "Askari Bank Limited"),
        ("Bank of Punjab (BOP)", "BANK", "", "City Branch", 0.0, "The Bank of Punjab"),
        ("JazzCash / Easypaisa", "BANK", "", "Mobile Wallet", 0.0, "Mobile Banking"),
    ]
    for b_name, b_type, b_no, b_br, b_op, b_notes in default_banks:
        cur.execute(
            "INSERT OR IGNORE INTO cash_bank_accounts (name, account_type, account_no, branch, opening_balance, notes) VALUES (?,?,?,?,?,?)",
            (b_name, b_type, b_no, b_br, b_op, b_notes),
        )

    # Default opening password ('1234') and persistent Flask session secret
    if not cur.execute("SELECT value FROM settings WHERE key='app_password'").fetchone():
        cur.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('app_password', '1234')")
    if not cur.execute("SELECT value FROM settings WHERE key='password_enabled'").fetchone():
        cur.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('password_enabled', '1')")
    if not cur.execute("SELECT value FROM settings WHERE key='secret_key'").fetchone():
        import secrets
        cur.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('secret_key', ?)", (secrets.token_hex(24),))

    deal_cols = {r[1] for r in cur.execute("PRAGMA table_info(deals)").fetchall()}
    if "checker_id" not in deal_cols:
        cur.execute("ALTER TABLE deals ADD COLUMN checker_id INTEGER DEFAULT NULL")
    if "checker_rate" not in deal_cols:
        cur.execute("ALTER TABLE deals ADD COLUMN checker_rate REAL NOT NULL DEFAULT 0")
    if "checker_bill" not in deal_cols:
        cur.execute("ALTER TABLE deals ADD COLUMN checker_bill REAL NOT NULL DEFAULT 0")

    # Upgrade parties CHECK constraint if an existing DB lacks 'CONTRACTOR'
    parties_sql_row = cur.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='parties'").fetchone()
    if parties_sql_row and "'CONTRACTOR'" not in (parties_sql_row[0] or ""):
        conn.commit()
        conn.execute("PRAGMA foreign_keys = OFF;")
        cur.executescript(
            """
            PRAGMA foreign_keys = OFF;
            DROP TABLE IF EXISTS parties_new;
            CREATE TABLE parties_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                party_type TEXT NOT NULL CHECK(party_type IN ('SUPPLIER', 'BUYER', 'BOTH', 'CONTRACTOR')),
                phone TEXT DEFAULT '',
                city TEXT DEFAULT '',
                address TEXT DEFAULT '',
                opening_balance REAL DEFAULT 0,
                opening_type TEXT DEFAULT 'PAYABLE' CHECK(opening_type IN ('PAYABLE', 'RECEIVABLE')),
                notes TEXT DEFAULT '',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            INSERT INTO parties_new SELECT * FROM parties;
            DROP TABLE parties;
            ALTER TABLE parties_new RENAME TO parties;
            PRAGMA foreign_keys = ON;
            """
        )

    conn.commit()
    conn.close()


def next_code(conn, table, col, prefix):
    row = conn.execute(
        f"SELECT {col} FROM {table} WHERE {col} LIKE ? ORDER BY id DESC LIMIT 1",
        (f"{prefix}-%",),
    ).fetchone()
    if not row:
        return f"{prefix}-0001"
    try:
        num = int(row[0].split("-")[-1]) + 1
    except Exception:
        num = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] + 1
    return f"{prefix}-{num:04d}"


def get_settings(conn=None):
    close = False
    if conn is None:
        conn = get_conn()
        close = True
    rows = conn.execute("SELECT key, value FROM settings").fetchall()
    data = {r["key"]: r["value"] for r in rows}
    if close:
        conn.close()
    return data


def get_inventory_lots(conn=None, as_of_date=None):
    """
    Compute live inventory across:
      1. Opening Stock (opening_stock)
      2. Unsold Deals (deals WHERE customer_id IS NULL)
      3. Direct Purchases (direct_transactions WHERE tx_type = 'PURCHASE')
    Subtracting any Direct Sales linked to those lots (up to as_of_date if given).
    """
    close = False
    if conn is None:
        conn = get_conn()
        close = True

    date_cond_sales = " AND tx_date <= ?" if as_of_date else ""
    sales_params = (as_of_date,) if as_of_date else ()

    sold_map = {}
    rows = conn.execute(
        f"""
        SELECT source_lot_type, source_lot_id, COALESCE(SUM(safi_ghazana), 0) AS sold_qty
        FROM direct_transactions
        WHERE tx_type = 'SALE' AND source_lot_type IS NOT NULL AND source_lot_id IS NOT NULL
        {date_cond_sales}
        GROUP BY source_lot_type, source_lot_id
        """,
        sales_params,
    ).fetchall()
    for r in rows:
        sold_map[(r["source_lot_type"], r["source_lot_id"])] = float(r["sold_qty"] or 0)

    lots = []

    op_sql = "SELECT * FROM opening_stock"
    op_params = ()
    if as_of_date:
        op_sql += " WHERE stock_date <= ?"
        op_params = (as_of_date,)
    op_sql += " ORDER BY stock_date DESC, id DESC"
    for r in conn.execute(op_sql, op_params).fetchall():
        sold = sold_map.get(("OPENING", r["id"]), 0.0)
        rem = max(0.0, round(float(r["safi_ghazana"]) - sold, 2))
        lots.append(
            {
                "lot_type": "OPENING",
                "lot_id": r["id"],
                "ref_no": r["lot_no"],
                "date": r["stock_date"],
                "supplier_name": "Opening Stock",
                "godown": r["godown_name"] or "HK Main Godown",
                "quality": r["quality"],
                "width": r["width"],
                "amad_ghazana": float(r["amad_ghazana"]),
                "number_of_than": int(r["number_of_than"] or 0),
                "el_kami": float(r["el_kami"]),
                "ghazana_kami": float(r["ghazana_kami"]),
                "rejection": float(r["rejection"]),
                "safi_ghazana": float(r["safi_ghazana"]),
                "sold_ghazana": round(sold, 2),
                "available_ghazana": rem,
                "cost_rate": float(r["rate"]),
                "stock_value": round(rem * float(r["rate"]), 2),
                "status": r["status"],
                "notes": r["notes"] or "",
            }
        )

    d_sql = """
        SELECT d.*, s.name AS supplier_name
        FROM deals d
        JOIN parties s ON s.id = d.supplier_id
        WHERE d.customer_id IS NULL
    """
    d_params = ()
    if as_of_date:
        d_sql += " AND d.purchase_date <= ?"
        d_params = (as_of_date,)
    d_sql += " ORDER BY d.purchase_date DESC, d.id DESC"
    for r in conn.execute(d_sql, d_params).fetchall():
        sold = sold_map.get(("DEAL", r["id"]), 0.0)
        rem = max(0.0, round(float(r["safi_ghazana"]) - sold, 2))
        safi_val = float(r["safi_ghazana"] or 0)
        eff_rate = float(r["purchase_rate"] or 0)
        lots.append(
            {
                "lot_type": "DEAL",
                "lot_id": r["id"],
                "ref_no": r["deal_no"],
                "date": r["purchase_date"],
                "supplier_name": r["supplier_name"],
                "godown": r["send_to"] or "HK Main Godown",
                "quality": r["quality"],
                "width": r["width"],
                "amad_ghazana": float(r["amad_ghazana"]),
                "number_of_than": int(r["number_of_than"] or 0),
                "el_kami": float(r["el_kami"]),
                "ghazana_kami": float(r["ghazana_kami"]),
                "rejection": float(r["rejection"]),
                "safi_ghazana": safi_val,
                "sold_ghazana": round(sold, 2),
                "available_ghazana": rem,
                "cost_rate": round(eff_rate, 2),
                "stock_value": round(rem * eff_rate, 2),
                "status": r["status"],
                "notes": r["notes"] or "",
            }
        )

    p_sql = """
        SELECT t.*, p.name AS supplier_name
        FROM direct_transactions t
        JOIN parties p ON p.id = t.party_id
        WHERE t.tx_type = 'PURCHASE'
    """
    p_params = ()
    if as_of_date:
        p_sql += " AND t.tx_date <= ?"
        p_params = (as_of_date,)
    p_sql += " ORDER BY t.tx_date DESC, t.id DESC"
    for r in conn.execute(p_sql, p_params).fetchall():
        sold = sold_map.get(("PURCHASE", r["id"]), 0.0)
        rem = max(0.0, round(float(r["safi_ghazana"]) - sold, 2))
        lots.append(
            {
                "lot_type": "PURCHASE",
                "lot_id": r["id"],
                "ref_no": r["invoice_no"],
                "date": r["tx_date"],
                "supplier_name": r["supplier_name"],
                "godown": r["send_to"] or "HK Main Godown",
                "quality": r["quality"],
                "width": r["width"],
                "amad_ghazana": float(r["amad_ghazana"]),
                "number_of_than": int(r["number_of_than"] or 0),
                "el_kami": float(r["el_kami"]),
                "ghazana_kami": float(r["ghazana_kami"]),
                "rejection": float(r["rejection"]),
                "safi_ghazana": float(r["safi_ghazana"]),
                "sold_ghazana": round(sold, 2),
                "available_ghazana": rem,
                "cost_rate": float(r["rate"]),
                "stock_value": round(rem * float(r["rate"]), 2),
                "status": r["status"],
                "notes": r["notes"] or "",
            }
        )

    if close:
        conn.close()
    return lots


def get_party_summary_list(conn=None, party_type_filter=None, as_of_date=None):
    """Return every party with total purchases, total sales, payments, and net balance."""
    close = False
    if conn is None:
        conn = get_conn()
        close = True

    sql = "SELECT * FROM parties"
    if party_type_filter == "SUPPLIER":
        sql += " WHERE party_type IN ('SUPPLIER', 'BOTH')"
    elif party_type_filter == "BUYER":
        sql += " WHERE party_type IN ('BUYER', 'BOTH')"
    elif party_type_filter == "CONTRACTOR":
        sql += " WHERE party_type = 'CONTRACTOR'"
    sql += " ORDER BY name ASC"
    parties = conn.execute(sql).fetchall()

    dc_deals = " AND purchase_date <= ?" if as_of_date else ""
    dc_direct = " AND tx_date <= ?" if as_of_date else ""
    dc_pay = " AND payment_date <= ?" if as_of_date else ""
    dp = (as_of_date,) if as_of_date else ()

    deal_purch = {
        r["supplier_id"]: float(r["tot"])
        for r in conn.execute(
            f"SELECT supplier_id, COALESCE(SUM(purchase_bill - COALESCE(checker_bill, 0)),0) AS tot FROM deals WHERE 1=1 {dc_deals} GROUP BY supplier_id",
            dp,
        )
    }
    deal_checker = {
        r["checker_id"]: float(r["tot"])
        for r in conn.execute(
            f"SELECT checker_id, COALESCE(SUM(checker_bill),0) AS tot FROM deals WHERE checker_id IS NOT NULL {dc_deals} GROUP BY checker_id",
            dp,
        )
    }
    deal_sale = {
        r["customer_id"]: float(r["tot"])
        for r in conn.execute(
            f"SELECT customer_id, COALESCE(SUM(sale_bill),0) AS tot FROM deals WHERE customer_id IS NOT NULL {dc_deals} GROUP BY customer_id",
            dp,
        )
    }
    dir_purch = {
        r["party_id"]: float(r["tot"])
        for r in conn.execute(
            f"SELECT party_id, COALESCE(SUM(bill_amount),0) AS tot FROM direct_transactions WHERE tx_type='PURCHASE' {dc_direct} GROUP BY party_id",
            dp,
        )
    }
    dir_sale = {
        r["party_id"]: float(r["tot"])
        for r in conn.execute(
            f"SELECT party_id, COALESCE(SUM(bill_amount),0) AS tot FROM direct_transactions WHERE tx_type='SALE' {dc_direct} GROUP BY party_id",
            dp,
        )
    }
    paid_sup = {
        r["party_id"]: float(r["tot"])
        for r in conn.execute(
            f"SELECT party_id, COALESCE(SUM(amount),0) AS tot FROM party_payments WHERE direction='PAID_TO_SUPPLIER' {dc_pay} GROUP BY party_id",
            dp,
        )
    }
    rec_buy = {
        r["party_id"]: float(r["tot"])
        for r in conn.execute(
            f"SELECT party_id, COALESCE(SUM(amount),0) AS tot FROM party_payments WHERE direction='RECEIVED_FROM_BUYER' {dc_pay} GROUP BY party_id",
            dp,
        )
    }
    dc_jv = " AND je.entry_date <= ?" if as_of_date else ""
    jv_party = {}
    for r in conn.execute(
        f"""
        SELECT jl.account_id AS party_id, COALESCE(SUM(jl.debit),0) AS dr, COALESCE(SUM(jl.credit),0) AS cr
        FROM journal_lines jl
        JOIN journal_entries je ON je.id = jl.entry_id
        WHERE jl.account_category = 'PARTY' AND jl.account_id IS NOT NULL {dc_jv}
        GROUP BY jl.account_id
        """,
        dp,
    ):
        jv_party[r["party_id"]] = (float(r["dr"]), float(r["cr"]))

    result = []
    for p in parties:
        pid = p["id"]
        op_bal = float(p["opening_balance"] or 0)
        op_rec = op_bal if p["opening_type"] == "RECEIVABLE" else 0.0
        op_pay = op_bal if p["opening_type"] == "PAYABLE" else 0.0

        jv_dr, jv_cr = jv_party.get(pid, (0.0, 0.0))
        tot_purch = round(deal_purch.get(pid, 0.0) + dir_purch.get(pid, 0.0) + deal_checker.get(pid, 0.0), 2)
        tot_sale = round(deal_sale.get(pid, 0.0) + dir_sale.get(pid, 0.0) + jv_dr, 2)
        tot_paid = round(paid_sup.get(pid, 0.0) + jv_dr, 2)
        tot_rec = round(rec_buy.get(pid, 0.0) + jv_cr, 2)

        # Signed net: +ve = Receivable, -ve = Payable
        net = round((op_rec + deal_sale.get(pid, 0.0) + dir_sale.get(pid, 0.0) - rec_buy.get(pid, 0.0) + jv_dr)
                    - (op_pay + tot_purch - paid_sup.get(pid, 0.0) + jv_cr), 2)
        payable = round(-net, 2) if net < 0 else 0.0
        receivable = round(net, 2) if net > 0 else 0.0

        result.append(
            {
                "id": pid,
                "name": p["name"],
                "party_type": p["party_type"],
                "phone": p["phone"] or "",
                "city": p["city"] or "",
                "address": p["address"] or "",
                "opening_balance": op_bal,
                "opening_type": p["opening_type"],
                "notes": p["notes"] or "",
                "total_purchases": tot_purch,
                "total_sales": tot_sale,
                "total_paid": tot_paid,
                "total_received": tot_rec,
                "net_balance": net,
                "receivable": receivable,
                "payable": payable,
            }
        )

    if close:
        conn.close()
    return result


def get_party_ledger(party_id, start_date=None, end_date=None):
    """Detailed chronological ledger for a single Supplier or Buyer."""
    conn = get_conn()
    party = conn.execute("SELECT * FROM parties WHERE id = ?", (party_id,)).fetchone()
    if not party:
        conn.close()
        return None

    events = []

    for r in conn.execute(
        """
        SELECT d.*, c.name AS customer_name
        FROM deals d
        LEFT JOIN parties c ON c.id = d.customer_id
        WHERE d.supplier_id = ?
        """,
        (party_id,),
    ).fetchall():
        net_sup_bill = round(float(r["purchase_bill"] or 0) - float(r["checker_bill"] or 0), 2)
        chk_note = f" (Less Checker: {float(r['checker_bill']):,.2f})" if float(r["checker_bill"] or 0) > 0 else ""
        events.append(
            {
                "date": r["purchase_date"],
                "sort_order": 1,
                "id": r["id"],
                "ref_no": r["deal_no"],
                "type": "Deal Purchase",
                "description": f"{r['quality']} ({r['width']}) | {r['safi_ghazana']} gz @ {r['purchase_rate']}{chk_note} | To: {r['send_to'] or r['customer_name'] or 'Godown'} [{r['status']}]",
                "debit": 0.0,
                "credit": net_sup_bill,
                "status": r["status"],
            }
        )

    for r in conn.execute(
        """
        SELECT d.*, s.name AS supplier_name
        FROM deals d
        JOIN parties s ON s.id = d.supplier_id
        WHERE d.customer_id = ?
        """,
        (party_id,),
    ).fetchall():
        events.append(
            {
                "date": r["purchase_date"],
                "sort_order": 2,
                "id": r["id"],
                "ref_no": r["deal_no"],
                "type": "Deal Sale",
                "description": f"{r['quality']} ({r['width']}) | {r['safi_ghazana']} gz @ {r['sale_rate']} | Send: {r['send_to'] or '-'} [{r['status']}]",
                "debit": float(r["sale_bill"]),
                "credit": 0.0,
                "status": r["status"],
            }
        )

    for r in conn.execute(
        """
        SELECT d.*, s.name AS supplier_name
        FROM deals d
        JOIN parties s ON s.id = d.supplier_id
        WHERE d.checker_id = ?
        """,
        (party_id,),
    ).fetchall():
        events.append(
            {
                "date": r["purchase_date"],
                "sort_order": 2,
                "id": r["id"],
                "ref_no": r["deal_no"],
                "type": "Checker Bill (Amad)",
                "description": f"{r['quality']} ({r['width']}) | Amad: {r['amad_ghazana']} gz @ {r['checker_rate']}/m | Supplier: {r['supplier_name']} [{r['status']}]",
                "debit": 0.0,
                "credit": float(r["checker_bill"] or 0),
                "status": r["status"],
            }
        )

    for r in conn.execute(
        "SELECT * FROM direct_transactions WHERE party_id = ?", (party_id,)
    ).fetchall():
        if r["tx_type"] == "PURCHASE":
            events.append(
                {
                    "date": r["tx_date"],
                    "sort_order": 3,
                    "id": r["id"],
                    "ref_no": r["invoice_no"],
                    "type": "Direct Purchase",
                    "description": f"{r['quality']} ({r['width']}) | {r['safi_ghazana']} gz @ {r['rate']} | Godown: {r['send_to'] or '-'} [{r['status']}]",
                    "debit": 0.0,
                    "credit": float(r["bill_amount"]),
                    "status": r["status"],
                }
            )
        else:
            events.append(
                {
                    "date": r["tx_date"],
                    "sort_order": 4,
                    "id": r["id"],
                    "ref_no": r["invoice_no"],
                    "type": "Direct Sale",
                    "description": f"{r['quality']} ({r['width']}) | {r['safi_ghazana']} gz @ {r['rate']} | Send: {r['send_to'] or '-'} [{r['status']}]",
                    "debit": float(r["bill_amount"]),
                    "credit": 0.0,
                    "status": r["status"],
                }
            )

    for r in conn.execute(
        "SELECT * FROM party_payments WHERE party_id = ?", (party_id,)
    ).fetchall():
        if r["direction"] == "PAID_TO_SUPPLIER":
            events.append(
                {
                    "date": r["payment_date"],
                    "sort_order": 5,
                    "id": r["id"],
                    "ref_no": r["voucher_no"],
                    "type": f"Payment Paid ({r['payment_mode']})",
                    "description": f"{r['reference'] or ''} {r['notes'] or ''}".strip() or "Payment to Supplier",
                    "debit": float(r["amount"]),
                    "credit": 0.0,
                    "status": "",
                }
            )
        else:
            events.append(
                {
                    "date": r["payment_date"],
                    "sort_order": 6,
                    "id": r["id"],
                    "ref_no": r["voucher_no"],
                    "type": f"Receipt ({r['payment_mode']})",
                    "description": f"{r['reference'] or ''} {r['notes'] or ''}".strip() or "Payment Received from Buyer",
                    "debit": 0.0,
                    "credit": float(r["amount"]),
                    "status": "",
                }
            )

    for r in conn.execute(
        """
        SELECT jl.*, je.entry_date, je.voucher_no, je.narration
        FROM journal_lines jl
        JOIN journal_entries je ON je.id = jl.entry_id
        WHERE jl.account_category = 'PARTY' AND jl.account_id = ?
        """,
        (party_id,),
    ).fetchall():
        events.append(
            {
                "date": r["entry_date"],
                "sort_order": 7,
                "id": r["id"],
                "ref_no": r["voucher_no"],
                "type": "Journal Entry",
                "description": r["description"] or r["narration"] or "Manual Journal Entry",
                "debit": float(r["debit"] or 0),
                "credit": float(r["credit"] or 0),
                "status": "",
            }
        )

    events.sort(key=lambda x: (x["date"], x["sort_order"], x["id"]))

    op_bal = float(party["opening_balance"] or 0)
    running = op_bal if party["opening_type"] == "RECEIVABLE" else -op_bal

    opening_for_range = running
    filtered_rows = []
    tot_debit = 0.0
    tot_credit = 0.0

    for ev in events:
        if start_date and ev["date"] < start_date:
            running = round(running + ev["debit"] - ev["credit"], 2)
            opening_for_range = running
            continue
        if end_date and ev["date"] > end_date:
            continue
        running = round(running + ev["debit"] - ev["credit"], 2)
        tot_debit = round(tot_debit + ev["debit"], 2)
        tot_credit = round(tot_credit + ev["credit"], 2)
        filtered_rows.append(
            {
                **ev,
                "running_balance": running,
                "balance_label": f"{abs(running):,.2f} {'Dr (Rec)' if running > 0 else ('Cr (Pay)' if running < 0 else 'Settled')}",
            }
        )

    conn.close()
    return {
        "party": dict(party),
        "opening_balance_signed": round(opening_for_range, 2),
        "closing_balance_signed": round(running, 2),
        "total_debit": tot_debit,
        "total_credit": tot_credit,
        "entries": filtered_rows,
    }


def get_dasti_summary(conn=None, as_of_date=None):
    close = False
    if conn is None:
        conn = get_conn()
        close = True

    parties = conn.execute("SELECT * FROM dasti_parties ORDER BY name ASC").fetchall()
    dc = " AND tx_date <= ?" if as_of_date else ""
    dp = (as_of_date,) if as_of_date else ()

    agg = {}
    for r in conn.execute(
        f"""
        SELECT dasti_party_id, tx_type, COALESCE(SUM(amount), 0) AS tot
        FROM dasti_transactions
        WHERE 1=1 {dc}
        GROUP BY dasti_party_id, tx_type
        """,
        dp,
    ).fetchall():
        agg[(r["dasti_party_id"], r["tx_type"])] = float(r["tot"])

    dc_jv = " AND je.entry_date <= ?" if as_of_date else ""
    jv_dasti = {}
    for r in conn.execute(
        f"""
        SELECT jl.account_id AS dp_id, COALESCE(SUM(jl.debit), 0) AS dr, COALESCE(SUM(jl.credit), 0) AS cr
        FROM journal_lines jl
        JOIN journal_entries je ON je.id = jl.entry_id
        WHERE jl.account_category = 'DASTI' AND jl.account_id IS NOT NULL {dc_jv}
        GROUP BY jl.account_id
        """,
        dp,
    ).fetchall():
        jv_dasti[r["dp_id"]] = (float(r["dr"]), float(r["cr"]))

    items = []
    tot_receivable = 0.0
    tot_payable = 0.0
    for p in parties:
        pid = p["id"]
        given = agg.get((pid, "GIVEN"), 0.0)
        returned = agg.get((pid, "RETURNED_FROM_PARTY"), 0.0)
        taken = agg.get((pid, "TAKEN"), 0.0)
        repaid = agg.get((pid, "REPAID_TO_PARTY"), 0.0)
        jv_dr, jv_cr = jv_dasti.get(pid, (0.0, 0.0))
        net = round(given - returned - taken + repaid + jv_dr - jv_cr, 2)
        rec = net if net > 0 else 0.0
        pay = -net if net < 0 else 0.0
        tot_receivable = round(tot_receivable + rec, 2)
        tot_payable = round(tot_payable + pay, 2)
        items.append(
            {
                "id": pid,
                "name": p["name"],
                "phone": p["phone"] or "",
                "notes": p["notes"] or "",
                "total_given": round(given, 2),
                "total_returned": round(returned, 2),
                "total_taken": round(taken, 2),
                "total_repaid": round(repaid, 2),
                "net_balance": net,
                "receivable": round(rec, 2),
                "payable": round(pay, 2),
            }
        )

    if close:
        conn.close()
    return {
        "parties": items,
        "total_receivable": tot_receivable,
        "total_payable": tot_payable,
        "net_dasti": round(tot_receivable - tot_payable, 2),
    }


def get_cash_bank_accounts_summary(conn=None, as_of_date=None):
    """Return every Cash in Hand & Bank Account with opening, inflows, outflows, and current balance."""
    close = False
    if conn is None:
        conn = get_conn()
        close = True

    accounts = [dict(r) for r in conn.execute("SELECT * FROM cash_bank_accounts ORDER BY account_type DESC, id ASC").fetchall()]
    cash_acc = next((a for a in accounts if a["account_type"] == "CASH"), None)
    first_bank = next((a for a in accounts if a["account_type"] == "BANK"), None)

    in_map = {a["id"]: 0.0 for a in accounts}
    out_map = {a["id"]: 0.0 for a in accounts}
    unassigned_bank_in = 0.0
    unassigned_bank_out = 0.0

    def route_delta(bank_account_id, mode, delta):
        nonlocal unassigned_bank_in, unassigned_bank_out
        target_id = None
        if bank_account_id and bank_account_id in in_map:
            target_id = bank_account_id
        elif mode in ("Bank", "Cheque", "Online"):
            target_id = first_bank["id"] if first_bank else None
        else:
            target_id = cash_acc["id"] if cash_acc else None

        if target_id is not None:
            if delta >= 0:
                in_map[target_id] += delta
            else:
                out_map[target_id] += -delta
        else:
            if delta >= 0:
                unassigned_bank_in += delta
            else:
                unassigned_bank_out += -delta

    dc = lambda col: f" WHERE {col} <= ?" if as_of_date else ""
    dp = (as_of_date,) if as_of_date else ()

    for r in conn.execute(f"SELECT tx_type, payment_mode, bank_account_id, amount FROM capital_transactions{dc('tx_date')}", dp):
        amt = float(r["amount"] or 0)
        route_delta(r["bank_account_id"], r["payment_mode"], amt if r["tx_type"] == "INVESTMENT" else -amt)

    for r in conn.execute(f"SELECT direction, payment_mode, bank_account_id, amount FROM party_payments{dc('payment_date')}", dp):
        amt = float(r["amount"] or 0)
        route_delta(r["bank_account_id"], r["payment_mode"], amt if r["direction"] == "RECEIVED_FROM_BUYER" else -amt)

    for r in conn.execute(f"SELECT payment_mode, bank_account_id, amount FROM expenses{dc('expense_date')}", dp):
        route_delta(r["bank_account_id"], r["payment_mode"], -float(r["amount"] or 0))

    for r in conn.execute(f"SELECT tx_type, payment_mode, bank_account_id, amount FROM dasti_transactions{dc('tx_date')}", dp):
        amt = float(r["amount"] or 0)
        delta = amt if r["tx_type"] in ("TAKEN", "RETURNED_FROM_PARTY") else -amt
        route_delta(r["bank_account_id"], r["payment_mode"], delta)

    dc_jv = " AND je.entry_date <= ?" if as_of_date else ""
    for r in conn.execute(
        f"""
        SELECT jl.account_id, jl.debit, jl.credit
        FROM journal_lines jl
        JOIN journal_entries je ON je.id = jl.entry_id
        WHERE jl.account_category = 'CASH_BANK' AND jl.account_id IS NOT NULL {dc_jv}
        """,
        dp,
    ):
        delta = float(r["debit"] or 0) - float(r["credit"] or 0)
        if r["account_id"] in in_map:
            if delta >= 0:
                in_map[r["account_id"]] += delta
            else:
                out_map[r["account_id"]] += -delta

    result = []
    total_cash = 0.0
    total_bank = round(unassigned_bank_in - unassigned_bank_out, 2)
    for a in accounts:
        aid = a["id"]
        op = round(float(a["opening_balance"] or 0), 2)
        tot_in = round(in_map[aid], 2)
        tot_out = round(out_map[aid], 2)
        cur_bal = round(op + tot_in - tot_out, 2)
        if a["account_type"] == "CASH":
            total_cash = round(total_cash + cur_bal, 2)
        else:
            total_bank = round(total_bank + cur_bal, 2)
        result.append(
            {
                **a,
                "opening_balance": op,
                "total_in": tot_in,
                "total_out": tot_out,
                "current_balance": cur_bal,
            }
        )

    if close:
        conn.close()
    return {
        "accounts": result,
        "cash": round(total_cash, 2),
        "bank": round(total_bank, 2),
        "total_liquid": round(total_cash + total_bank, 2),
    }


def get_cash_bank_ledger(account_id, start_date=None, end_date=None):
    """Chronological Cash Book / Bank Book statement for a single Cash or Bank account."""
    conn = get_conn()
    acc = conn.execute("SELECT * FROM cash_bank_accounts WHERE id = ?", (account_id,)).fetchone()
    if not acc:
        conn.close()
        return None

    accounts = [dict(r) for r in conn.execute("SELECT * FROM cash_bank_accounts ORDER BY account_type DESC, id ASC").fetchall()]
    cash_acc = next((a for a in accounts if a["account_type"] == "CASH"), None)
    first_bank = next((a for a in accounts if a["account_type"] == "BANK"), None)

    def matches(bank_account_id, mode):
        if bank_account_id:
            return int(bank_account_id) == int(account_id)
        if mode in ("Bank", "Cheque", "Online"):
            return first_bank and int(first_bank["id"]) == int(account_id)
        return cash_acc and int(cash_acc["id"]) == int(account_id)

    events = []
    for r in conn.execute("SELECT * FROM capital_transactions").fetchall():
        if matches(r["bank_account_id"], r["payment_mode"]):
            amt = float(r["amount"] or 0)
            events.append({
                "date": r["tx_date"], "sort_order": 1, "id": r["id"],
                "ref_no": f"CAP-{r['id']}", "type": f"Capital ({r['tx_type']})",
                "description": f"{r['partner_name']} | {r['notes'] or ''}".strip(" |"),
                "debit": amt if r["tx_type"] == "INVESTMENT" else 0.0,
                "credit": amt if r["tx_type"] == "DRAWING" else 0.0,
            })

    for r in conn.execute("SELECT pp.*, p.name AS party_name FROM party_payments pp JOIN parties p ON p.id = pp.party_id").fetchall():
        if matches(r["bank_account_id"], r["payment_mode"]):
            amt = float(r["amount"] or 0)
            events.append({
                "date": r["payment_date"], "sort_order": 2, "id": r["id"],
                "ref_no": r["voucher_no"], "type": "Receipt" if r["direction"] == "RECEIVED_FROM_BUYER" else "Payment",
                "description": f"{r['party_name']} | {r['reference'] or ''} {r['notes'] or ''}".strip(" |"),
                "debit": amt if r["direction"] == "RECEIVED_FROM_BUYER" else 0.0,
                "credit": amt if r["direction"] == "PAID_TO_SUPPLIER" else 0.0,
            })

    for r in conn.execute("SELECT * FROM expenses").fetchall():
        if matches(r["bank_account_id"], r["payment_mode"]):
            events.append({
                "date": r["expense_date"], "sort_order": 3, "id": r["id"],
                "ref_no": f"EXP-{r['id']}", "type": f"Expense ({r['category']})",
                "description": f"{r['description'] or ''} {r['paid_to'] or ''}".strip(),
                "debit": 0.0, "credit": float(r["amount"] or 0),
            })

    for r in conn.execute("SELECT dt.*, dp.name AS party_name FROM dasti_transactions dt JOIN dasti_parties dp ON dp.id = dt.dasti_party_id").fetchall():
        if matches(r["bank_account_id"], r["payment_mode"]):
            amt = float(r["amount"] or 0)
            is_in = r["tx_type"] in ("TAKEN", "RETURNED_FROM_PARTY")
            events.append({
                "date": r["tx_date"], "sort_order": 4, "id": r["id"],
                "ref_no": f"DST-{r['id']}", "type": f"Dasti ({r['tx_type']})",
                "description": f"{r['party_name']} | {r['notes'] or ''}".strip(" |"),
                "debit": amt if is_in else 0.0,
                "credit": 0.0 if is_in else amt,
            })

    for r in conn.execute(
        """
        SELECT jl.*, je.entry_date, je.voucher_no, je.narration
        FROM journal_lines jl
        JOIN journal_entries je ON je.id = jl.entry_id
        WHERE jl.account_category = 'CASH_BANK' AND jl.account_id = ?
        """,
        (account_id,),
    ).fetchall():
        events.append({
            "date": r["entry_date"], "sort_order": 5, "id": r["id"],
            "ref_no": r["voucher_no"], "type": "Journal Entry",
            "description": r["description"] or r["narration"] or "Journal Entry",
            "debit": float(r["debit"] or 0), "credit": float(r["credit"] or 0),
        })

    events.sort(key=lambda x: (x["date"], x["sort_order"], x["id"]))
    running = float(acc["opening_balance"] or 0)
    opening_for_range = running
    entries = []
    tot_dr = 0.0
    tot_cr = 0.0
    for ev in events:
        if start_date and ev["date"] < start_date:
            running = round(running + ev["debit"] - ev["credit"], 2)
            opening_for_range = running
            continue
        if end_date and ev["date"] > end_date:
            continue
        running = round(running + ev["debit"] - ev["credit"], 2)
        tot_dr = round(tot_dr + ev["debit"], 2)
        tot_cr = round(tot_cr + ev["credit"], 2)
        entries.append({**ev, "running_balance": running})

    conn.close()
    return {
        "account": dict(acc),
        "opening_balance": round(opening_for_range, 2),
        "closing_balance": round(running, 2),
        "total_debit": tot_dr,
        "total_credit": tot_cr,
        "entries": entries,
    }


def get_cash_and_bank_balances(conn=None, as_of_date=None):
    """Compute exact Cash in Hand and Bank Balance across all cash-affecting tables."""
    res = get_cash_bank_accounts_summary(conn=conn, as_of_date=as_of_date)
    return {"cash": res["cash"], "bank": res["bank"], "total_liquid": res["total_liquid"]}


def compute_profit_and_loss(start_date=None, end_date=None, conn=None):
    """Compute Trading & Profit and Loss Statement."""
    close = False
    if conn is None:
        conn = get_conn()
        close = True

    def range_clause(col):
        clauses = []
        params = []
        if start_date:
            clauses.append(f"{col} >= ?")
            params.append(start_date)
        if end_date:
            clauses.append(f"{col} <= ?")
            params.append(end_date)
        return (" WHERE " + " AND ".join(clauses) if clauses else ""), tuple(params)

    w, p = range_clause("purchase_date")
    deal_sales = float(
        conn.execute(
            f"SELECT COALESCE(SUM(sale_bill), 0) FROM deals{w + (' AND ' if w else ' WHERE ')}customer_id IS NOT NULL",
            p,
        ).fetchone()[0]
    )
    deal_purchases = float(
        conn.execute(f"SELECT COALESCE(SUM(purchase_bill), 0) FROM deals{w}", p).fetchone()[0]
    )

    w2, p2 = range_clause("tx_date")
    direct_sales = float(
        conn.execute(
            f"SELECT COALESCE(SUM(bill_amount), 0) FROM direct_transactions{w2 + (' AND ' if w2 else ' WHERE ')}tx_type = 'SALE'",
            p2,
        ).fetchone()[0]
    )
    direct_purchases = float(
        conn.execute(
            f"SELECT COALESCE(SUM(bill_amount), 0) FROM direct_transactions{w2 + (' AND ' if w2 else ' WHERE ')}tx_type = 'PURCHASE'",
            p2,
        ).fetchone()[0]
    )

    total_sales = round(deal_sales + direct_sales, 2)
    total_purchases = round(deal_purchases + direct_purchases, 2)

    if start_date:
        prev_day = (datetime.strptime(start_date, "%Y-%m-%d").date() - timedelta(days=1)).isoformat()
        opening_inv_val = round(sum(l["stock_value"] for l in get_inventory_lots(conn, as_of_date=prev_day)), 2)
        w_op, p_op = range_clause("stock_date")
        added_opening = float(
            conn.execute(f"SELECT COALESCE(SUM(total_value), 0) FROM opening_stock{w_op}", p_op).fetchone()[0]
        )
        opening_inv_val = round(opening_inv_val + added_opening, 2)
    else:
        if end_date:
            opening_inv_val = float(
                conn.execute(
                    "SELECT COALESCE(SUM(total_value), 0) FROM opening_stock WHERE stock_date <= ?",
                    (end_date,),
                ).fetchone()[0]
            )
        else:
            opening_inv_val = float(
                conn.execute("SELECT COALESCE(SUM(total_value), 0) FROM opening_stock").fetchone()[0]
            )
        opening_inv_val = round(opening_inv_val, 2)

    closing_inv_val = round(
        sum(l["stock_value"] for l in get_inventory_lots(conn, as_of_date=end_date)), 2
    )

    cogs = round(opening_inv_val + total_purchases - closing_inv_val, 2)
    gross_profit = round(total_sales - cogs, 2)

    we, pe = range_clause("expense_date")
    exp_map = {}
    for r in conn.execute(
        f"SELECT category, COALESCE(SUM(amount), 0) AS total FROM expenses{we} GROUP BY category",
        pe,
    ).fetchall():
        exp_map[r["category"]] = round(exp_map.get(r["category"], 0.0) + float(r["total"]), 2)

    w_jv, p_jv = range_clause("je.entry_date")
    for r in conn.execute(
        f"""
        SELECT jl.account_name AS category, COALESCE(SUM(jl.debit - jl.credit), 0) AS total
        FROM journal_lines jl
        JOIN journal_entries je ON je.id = jl.entry_id
        {w_jv + (' AND ' if w_jv else ' WHERE ')}jl.account_category = 'EXPENSE'
        GROUP BY jl.account_name
        """,
        p_jv,
    ).fetchall():
        exp_map[r["category"]] = round(exp_map.get(r["category"], 0.0) + float(r["total"]), 2)

    expense_breakdown = [
        {"category": k, "amount": v}
        for k, v in sorted(exp_map.items(), key=lambda x: -x[1])
        if abs(v) > 0.001
    ]
    total_expenses = round(sum(e["amount"] for e in expense_breakdown), 2)

    net_profit = round(gross_profit - total_expenses, 2)
    gross_margin = round((gross_profit / total_sales * 100), 2) if total_sales > 0 else 0.0
    net_margin = round((net_profit / total_sales * 100), 2) if total_sales > 0 else 0.0

    if close:
        conn.close()

    return {
        "start_date": start_date or "Beginning",
        "end_date": end_date or date.today().isoformat(),
        "deal_sales": round(deal_sales, 2),
        "direct_sales": round(direct_sales, 2),
        "total_sales": total_sales,
        "deal_purchases": round(deal_purchases, 2),
        "direct_purchases": round(direct_purchases, 2),
        "total_purchases": total_purchases,
        "opening_stock": opening_inv_val,
        "closing_stock": closing_inv_val,
        "cogs": cogs,
        "gross_profit": gross_profit,
        "gross_margin_pct": gross_margin,
        "expense_breakdown": expense_breakdown,
        "total_expenses": total_expenses,
        "net_profit": net_profit,
        "net_margin_pct": net_margin,
    }


def compute_balance_sheet(as_of_date=None):
    """Compute a strictly balanced Double-Entry Balance Sheet with full itemized schedules."""
    conn = get_conn()

    cb_summary = get_cash_bank_accounts_summary(conn, as_of_date=as_of_date)
    liquid = {"cash": cb_summary["cash"], "bank": cb_summary["bank"], "total_liquid": cb_summary["total_liquid"]}
    party_list = get_party_summary_list(conn, as_of_date=as_of_date)
    accounts_receivable = round(sum(p["receivable"] for p in party_list), 2)
    accounts_payable = round(sum(p["payable"] for p in party_list), 2)

    dasti = get_dasti_summary(conn, as_of_date=as_of_date)
    dasti_receivable = dasti["total_receivable"]
    dasti_payable = dasti["total_payable"]

    inv_lots = get_inventory_lots(conn, as_of_date=as_of_date)
    closing_inventory = round(sum(l["stock_value"] for l in inv_lots), 2)
    mend_stock_val = round(sum(l["stock_value"] for l in inv_lots if l["status"] == "Mend"), 2)
    unmend_stock_val = round(sum(l["stock_value"] for l in inv_lots if l["status"] == "Unmend"), 2)

    dc_cap = " WHERE tx_date <= ?" if as_of_date else ""
    dp_cap = (as_of_date,) if as_of_date else ()
    cap_inv = float(
        conn.execute(
            f"SELECT COALESCE(SUM(amount),0) FROM capital_transactions{dc_cap + (' AND ' if dc_cap else ' WHERE ')}tx_type='INVESTMENT'",
            dp_cap,
        ).fetchone()[0]
    )
    cap_draw = float(
        conn.execute(
            f"SELECT COALESCE(SUM(amount),0) FROM capital_transactions{dc_cap + (' AND ' if dc_cap else ' WHERE ')}tx_type='DRAWING'",
            dp_cap,
        ).fetchone()[0]
    )

    dc_op = " WHERE stock_date <= ?" if as_of_date else ""
    dp_op = (as_of_date,) if as_of_date else ()
    op_stock_val = float(
        conn.execute(f"SELECT COALESCE(SUM(total_value),0) FROM opening_stock{dc_op}", dp_op).fetchone()[0]
    )
    op_rec = float(
        conn.execute("SELECT COALESCE(SUM(opening_balance),0) FROM parties WHERE opening_type='RECEIVABLE'").fetchone()[0]
    )
    op_pay = float(
        conn.execute("SELECT COALESCE(SUM(opening_balance),0) FROM parties WHERE opening_type='PAYABLE'").fetchone()[0]
    )
    op_cash_bank = float(
        conn.execute("SELECT COALESCE(SUM(opening_balance),0) FROM cash_bank_accounts").fetchone()[0]
    )
    opening_equity_adj = round(op_stock_val + op_rec - op_pay + op_cash_bank, 2)

    dc_jv = " AND je.entry_date <= ?" if as_of_date else ""
    jv_cap = conn.execute(
        f"""
        SELECT COALESCE(SUM(jl.credit), 0) AS cr, COALESCE(SUM(jl.debit), 0) AS dr
        FROM journal_lines jl
        JOIN journal_entries je ON je.id = jl.entry_id
        WHERE jl.account_category = 'CAPITAL' {dc_jv}
        """,
        dp_cap,
    ).fetchone()
    cap_inv = round(cap_inv + float(jv_cap["cr"] or 0), 2)
    cap_draw = round(cap_draw + float(jv_cap["dr"] or 0), 2)

    pnl = compute_profit_and_loss(start_date=None, end_date=as_of_date, conn=conn)
    net_profit = pnl["net_profit"]

    total_assets = round(
        liquid["cash"] + liquid["bank"] + accounts_receivable + dasti_receivable + closing_inventory,
        2,
    )
    total_liabilities = round(accounts_payable + dasti_payable, 2)
    total_equity = round(cap_inv - cap_draw + opening_equity_adj + net_profit, 2)
    total_liab_and_equity = round(total_liabilities + total_equity, 2)
    difference = round(total_assets - total_liab_and_equity, 2)

    cap_rows = [
        dict(r)
        for r in conn.execute(
            f"SELECT * FROM capital_transactions{dc_cap} ORDER BY tx_date DESC, id DESC", dp_cap
        ).fetchall()
    ]

    conn.close()
    return {
        "as_of_date": as_of_date or date.today().isoformat(),
        "assets": {
            "cash_in_hand": liquid["cash"],
            "bank_balance": liquid["bank"],
            "accounts_receivable": accounts_receivable,
            "dasti_receivable": dasti_receivable,
            "closing_inventory": closing_inventory,
            "mend_stock_value": mend_stock_val,
            "unmend_stock_value": unmend_stock_val,
            "total_assets": total_assets,
        },
        "liabilities": {
            "accounts_payable": accounts_payable,
            "dasti_payable": dasti_payable,
            "total_liabilities": total_liabilities,
        },
        "equity": {
            "capital_invested": round(cap_inv, 2),
            "drawings": round(cap_draw, 2),
            "opening_balance_equity": opening_equity_adj,
            "retained_net_profit": net_profit,
            "total_equity": total_equity,
        },
        "total_liabilities_and_equity": total_liab_and_equity,
        "difference": difference,
        "is_balanced": abs(difference) < 0.05,
        "details": {
            "cash_bank_accounts": cb_summary["accounts"],
            "receivables": sorted([p for p in party_list if p["receivable"] > 0], key=lambda x: -x["receivable"]),
            "payables": sorted([p for p in party_list if p["payable"] > 0], key=lambda x: -x["payable"]),
            "dasti_receivables": sorted([d for d in dasti["parties"] if d["receivable"] > 0], key=lambda x: -x["receivable"]),
            "dasti_payables": sorted([d for d in dasti["parties"] if d["payable"] > 0], key=lambda x: -x["payable"]),
            "inventory_lots": [l for l in inv_lots if l["available_ghazana"] > 0],
            "capital_transactions": cap_rows,
            "opening_breakdown": {
                "opening_stock": round(op_stock_val, 2),
                "opening_receivables": round(op_rec, 2),
                "opening_payables": round(op_pay, 2),
                "opening_cash_bank": round(op_cash_bank, 2),
            },
            "pnl_summary": {
                "total_sales": pnl["total_sales"],
                "cogs": pnl["cogs"],
                "gross_profit": pnl["gross_profit"],
                "total_expenses": pnl["total_expenses"],
                "net_profit": pnl["net_profit"],
            },
        },
    }


def clear_all_data():
    conn = get_conn()
    conn.executescript(
        """
        DELETE FROM journal_lines;
        DELETE FROM journal_entries;
        DELETE FROM direct_transactions;
        DELETE FROM deals;
        DELETE FROM opening_stock;
        DELETE FROM party_payments;
        DELETE FROM expenses;
        DELETE FROM dasti_transactions;
        DELETE FROM dasti_parties;
        DELETE FROM capital_transactions;
        DELETE FROM cash_bank_accounts;
        DELETE FROM parties;
        DELETE FROM sqlite_sequence;
        INSERT INTO cash_bank_accounts (name, account_type, opening_balance, notes)
        VALUES ('Cash in Hand', 'CASH', 0.0, 'Default Physical Cash Account');
        """
    )
    conn.commit()
    conn.close()
    init_db()


def load_sample_data():
    """Populate realistic Grey Fabrics Trading demo data for HK Traders."""
    clear_all_data()
    conn = get_conn()
    cur = conn.cursor()

    today = date.today()
    d = lambda days_ago: (today - timedelta(days=days_ago)).isoformat()

    cur.execute(
        "INSERT INTO cash_bank_accounts (name, account_type, account_no, branch, opening_balance, notes) VALUES (?,?,?,?,?,?)",
        ("Meezan Bank - Main", "BANK", "0412-0105582910", "Yarn Market Branch, FSD", 0.0, "Primary Business Bank"),
    )
    cur.execute(
        "INSERT INTO cash_bank_accounts (name, account_type, account_no, branch, opening_balance, notes) VALUES (?,?,?,?,?,?)",
        ("HBL Current Account", "BANK", "1122-7900441103", "Circular Road, FSD", 0.0, "Secondary Bank"),
    )

    cur.execute(
        "INSERT INTO capital_transactions (tx_date, tx_type, partner_name, amount, payment_mode, notes) VALUES (?,?,?,?,?,?)",
        (d(45), "INVESTMENT", "Khuram / HK Proprietor", 2500000, "Bank", "Initial Business Capital"),
    )
    cur.execute(
        "INSERT INTO capital_transactions (tx_date, tx_type, partner_name, amount, payment_mode, notes) VALUES (?,?,?,?,?,?)",
        (d(44), "INVESTMENT", "Khuram / HK Proprietor", 800000, "Cash", "Cash Working Capital"),
    )
    cur.execute(
        "INSERT INTO capital_transactions (tx_date, tx_type, partner_name, amount, payment_mode, notes) VALUES (?,?,?,?,?,?)",
        (d(8), "DRAWING", "Khuram / HK Proprietor", 75000, "Cash", "Monthly Personal Drawing"),
    )

    parties_data = [
        ("Madina Sizing & Weaving", "SUPPLIER", "0300-8661234", "Faisalabad", "Jhang Road Industrial Area", 0, "PAYABLE"),
        ("Bismillah Powerlooms", "SUPPLIER", "0321-7788990", "Faisalabad", "Sargodha Road", 120000, "PAYABLE"),
        ("Al-Rehman Textile Mills", "SUPPLIER", "0301-4455667", "Faisalabad", "Khurrianwala", 0, "PAYABLE"),
        ("Sitara Dyeing & Prints", "BUYER", "0300-9911223", "Faisalabad", "Chak Jhumra Road", 85000, "RECEIVABLE"),
        ("Crescent Export House", "BUYER", "0333-5544332", "Lahore", "Sundar Industrial Estate", 0, "RECEIVABLE"),
        ("Sadaqat Fabrics Trader", "BOTH", "0322-6677889", "Faisalabad", "Montgomery Bazar", 0, "RECEIVABLE"),
        ("Ustad Rafiq (Checker)", "CONTRACTOR", "0302-1122445", "Faisalabad", "Factory Area Mending Adda", 0, "PAYABLE"),
        ("Aslam Mending Contractor", "CONTRACTOR", "0323-9988776", "Faisalabad", "Jhang Road", 0, "PAYABLE"),
    ]
    party_ids = {}
    for name, ptype, phone, city, addr, opb, opt in parties_data:
        cur.execute(
            "INSERT INTO parties (name, party_type, phone, city, address, opening_balance, opening_type) VALUES (?,?,?,?,?,?,?)",
            (name, ptype, phone, city, addr, opb, opt),
        )
        party_ids[name] = cur.lastrowid

    amad, el, gk, rej, safi, st = compute_fabric_lot(1500, 12, 8, 15)
    cur.execute(
        """INSERT INTO opening_stock (lot_no, stock_date, godown_name, quality, width,
           amad_ghazana, number_of_than, el_kami, ghazana_kami, rejection, safi_ghazana, rate, total_value, status, notes)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        ("OP-0001", d(40), "HK Main Godown", "76x68 / 30x30 Cotton", '63"', amad, 25, el, gk, rej, safi, 210, round(safi * 210, 2), st, "Opening mended stock"),
    )

    deals_data = [
        (28, "Madina Sizing & Weaving", "Sitara Dyeing & Prints", "Ustad Rafiq (Checker)", "Sitara Dyeing Factory", "76x68 / 30x30 Cotton", '63"', 3200, 52, 15, 10, 25, 215, 232, 2.5, "Checked & Mended at Sitara"),
        (22, "Bismillah Powerlooms", "Crescent Export House", None, "Crescent Finishing Mill", "52x52 / 20x20 PC", '98"', 4500, 75, 0, 0, 0, 185, 198, 0, "Fresh lot - Inspection pending"),
        (16, "Al-Rehman Textile Mills", "Sadaqat Fabrics Trader", "Aslam Mending Contractor", "Al-Karam Godown #2", "60x60 / 30x30 Lawn", '58"', 2800, 44, 10, 12, 18, 240, 260, 3.0, "Mended with rejection deducted"),
        (10, "Madina Sizing & Weaving", None, None, "HK Main Godown", "80x80 / 40x40 Percale", '105"', 2400, 38, 0, 0, 0, 290, 0, 0, "Stored in HK Godown (Unmend)"),
        (5, "Bismillah Powerlooms", "Sitara Dyeing & Prints", "Ustad Rafiq (Checker)", "Sitara Dyeing Factory", "52x52 / 20x20 Sheeting", '110"', 3600, 60, 20, 15, 30, 265, 284, 2.5, "Mended lot delivered"),
        (2, "Al-Rehman Textile Mills", None, "Aslam Mending Contractor", "HK Godown #2", "68x68 / 30x30 Grey", '63"', 1900, 30, 8, 5, 12, 205, 0, 2.0, "Mended stock in godown"),
    ]
    for idx, (ago, sup, cust, chk, send_to, qual, width, amad_in, than_in, el_in, gk_in, rej_in, pr, sr, cr, notes) in enumerate(deals_data, start=1):
        amad, el, gk, rej, safi, st = compute_fabric_lot(amad_in, el_in, gk_in, rej_in)
        pb = round(safi * pr, 2)
        sb = round(safi * sr, 2) if cust else 0.0
        cb = round(amad * cr, 2) if chk else 0.0
        cur.execute(
            """INSERT INTO deals (deal_no, purchase_date, supplier_id, customer_id, checker_id, send_to, quality, width,
               amad_ghazana, number_of_than, el_kami, ghazana_kami, rejection, safi_ghazana, purchase_rate, sale_rate, checker_rate,
               purchase_bill, sale_bill, checker_bill, status, notes)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (f"DL-{idx:04d}", d(ago), party_ids[sup], party_ids[cust] if cust else None, party_ids[chk] if chk else None, send_to, qual, width,
             amad, than_in, el, gk, rej, safi, pr, sr if cust else 0.0, cr if chk else 0.0, pb, sb, cb, st, notes),
        )

    amad, el, gk, rej, safi, st = compute_fabric_lot(1200, 0, 0, 0)
    cur.execute(
        """INSERT INTO direct_transactions (invoice_no, tx_date, tx_type, party_id, send_to, quality, width,
           amad_ghazana, number_of_than, el_kami, ghazana_kami, rejection, safi_ghazana, rate, bill_amount, status, notes)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        ("PUR-0001", d(14), "PURCHASE", party_ids["Madina Sizing & Weaving"], "HK Main Godown", "52x52 / 20x20 PC", '63"',
         amad, 20, el, gk, rej, safi, 175, round(safi * 175, 2), st, "Direct godown purchase"),
    )
    cur.execute(
        """INSERT INTO direct_transactions (invoice_no, tx_date, tx_type, party_id, send_to, quality, width,
           amad_ghazana, number_of_than, el_kami, ghazana_kami, rejection, safi_ghazana, rate, bill_amount, status, source_lot_type, source_lot_id, notes)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        ("SAL-0001", d(7), "SALE", party_ids["Crescent Export House"], "Crescent Factory", "76x68 / 30x30 Cotton", '63"',
         800, 14, 0, 0, 0, 800, 235, 188000, "Mend", "OPENING", 1, "Sold from Opening Mended Lot OP-0001"),
    )

    payments_data = [
        ("VCH-0001", d(20), "Madina Sizing & Weaving", "PAID_TO_SUPPLIER", 500000, "Bank", "CHQ-88412", "Partial payment against DL-0001"),
        ("VCH-0002", d(18), "Sitara Dyeing & Prints", "RECEIVED_FROM_BUYER", 600000, "Bank", "IBFT-4421", "Received against DL-0001"),
        ("VCH-0003", d(12), "Bismillah Powerlooms", "PAID_TO_SUPPLIER", 650000, "Bank", "CHQ-88425", "Payment to Bismillah"),
        ("VCH-0004", d(9), "Crescent Export House", "RECEIVED_FROM_BUYER", 700000, "Bank", "IBFT-9921", "Received against DL-0002"),
        ("VCH-0005", d(4), "Sadaqat Fabrics Trader", "RECEIVED_FROM_BUYER", 350000, "Cash", "CASH-01", "Cash received"),
    ]
    for vno, pdate, pname, pdir, amt, mode, ref, notes in payments_data:
        cur.execute(
            """INSERT INTO party_payments (voucher_no, payment_date, party_id, direction, amount, payment_mode, reference, notes)
               VALUES (?,?,?,?,?,?,?,?)""",
            (vno, pdate, party_ids[pname], pdir, amt, mode, ref, notes),
        )

    expenses_data = [
        (d(25), "Office Rent", "Monthly office & godown rent", "Landlord Haji Akram", "Bank", 45000),
        (d(19), "Transport / Kiraya", "Mazda truck delivery to Sitara Dyeing", "Bilal Goods", "Cash", 8500),
        (d(14), "Loading / Mazdoori", "Unloading grey cloth thans at godown", "Labour Team", "Cash", 4200),
        (d(9), "Electricity / Utilities", "Office & Godown WAPDA Bill", "FESCO", "Cash", 14500),
        (d(4), "Chai / Refreshment", "Market clients hospitality & tea", "Tea Stall", "Cash", 2800),
        (d(1), "Staff Salary", "Munshi & Godown Keeper advance", "Imran Munshi", "Cash", 25000),
        (d(0), "Transport / Kiraya", "Rickshaw & sample dispatch", "Local Loader", "Cash", 1800),
    ]
    for edate, cat, desc, paid_to, mode, amt in expenses_data:
        cur.execute(
            "INSERT INTO expenses (expense_date, category, description, paid_to, payment_mode, amount) VALUES (?,?,?,?,?,?)",
            (edate, cat, desc, paid_to, mode, amt),
        )

    cur.execute("INSERT INTO dasti_parties (name, phone, notes) VALUES (?,?,?)", ("Haji Usman (Market Friend)", "0300-1122334", "Frequent Dasti dealings"))
    dp1 = cur.lastrowid
    cur.execute("INSERT INTO dasti_parties (name, phone, notes) VALUES (?,?,?)", ("Tariq Mehmood (Broker)", "0321-4455661", "Short-term advance"))
    dp2 = cur.lastrowid

    cur.execute(
        "INSERT INTO dasti_transactions (tx_date, dasti_party_id, tx_type, amount, payment_mode, notes) VALUES (?,?,?,?,?,?)",
        (d(15), dp1, "TAKEN", 200000, "Cash", "Short-term Dasti cash taken for urgent payment"),
    )
    cur.execute(
        "INSERT INTO dasti_transactions (tx_date, dasti_party_id, tx_type, amount, payment_mode, notes) VALUES (?,?,?,?,?,?)",
        (d(6), dp1, "REPAID_TO_PARTY", 120000, "Cash", "Partial Dasti returned"),
    )
    cur.execute(
        "INSERT INTO dasti_transactions (tx_date, dasti_party_id, tx_type, amount, payment_mode, notes) VALUES (?,?,?,?,?,?)",
        (d(11), dp2, "GIVEN", 60000, "Cash", "Dasti cash given for 1 week"),
    )
    cur.execute(
        "INSERT INTO dasti_transactions (tx_date, dasti_party_id, tx_type, amount, payment_mode, notes) VALUES (?,?,?,?,?,?)",
        (d(3), dp2, "RETURNED_FROM_PARTY", 25000, "Cash", "Returned partial Dasti"),
    )

    conn.commit()
    conn.close()
