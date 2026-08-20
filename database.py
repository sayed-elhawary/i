# database.py
import sqlite3
from datetime import datetime
from config import get_db_path  # استخدام الدالة بدلاً من المتغير الثابت

def db_connect():
    conn = sqlite3.connect(get_db_path())  # استدعاء الدالة للحصول على المسار
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def setup_database():
    conn = db_connect()
    cur = conn.cursor()

    # جدول الأصناف
    cur.execute("""
        CREATE TABLE IF NOT EXISTS items (
            code TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            unit TEXT NOT NULL,
            balance REAL DEFAULT 0,
            price REAL DEFAULT 0,
            purchase_price REAL DEFAULT 0,
            created_at TEXT
        )
    """)

    existing_items = {row[1] for row in cur.execute("PRAGMA table_info(items)").fetchall()}
    if "purchase_price" not in existing_items:
        cur.execute("ALTER TABLE items ADD COLUMN purchase_price REAL DEFAULT 0")

    # جدول الموردين
    cur.execute("""
        CREATE TABLE IF NOT EXISTS suppliers (
            code TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            phone TEXT DEFAULT '',
            address TEXT DEFAULT '',
            balance REAL DEFAULT 0,
            created_at TEXT
        )
    """)

    existing_suppliers = {row[1] for row in cur.execute("PRAGMA table_info(suppliers)").fetchall()}
    for column, definition in [
        ("balance", "REAL DEFAULT 0"),
        ("address", "TEXT DEFAULT ''"),
    ]:
        if column not in existing_suppliers:
            cur.execute(f"ALTER TABLE suppliers ADD COLUMN {column} {definition}")

    # جدول العملاء
    cur.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            code TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            phone TEXT DEFAULT '',
            address TEXT DEFAULT '',
            balance REAL DEFAULT 0,
            created_at TEXT
        )
    """)

    # جدول المعاملات
    cur.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_code TEXT,
            item_name TEXT,
            transaction_type TEXT,
            quantity REAL,
            price REAL,
            purchase_price REAL,
            total REAL,
            date TEXT,
            source TEXT,
            receiver TEXT,
            supplier_code TEXT,
            supplier_name TEXT,
            supplier_phone TEXT,
            supplier_address TEXT,
            customer_code TEXT,
            customer_name TEXT,
            customer_phone TEXT,
            customer_address TEXT,
            sale_type TEXT,
            created_at TEXT,
            FOREIGN KEY (item_code) REFERENCES items(code)
        )
    """)

    existing = {row[1] for row in cur.execute("PRAGMA table_info(transactions)").fetchall()}
    for column, definition in [
        ("supplier_code", "TEXT"),
        ("supplier_name", "TEXT"),
        ("supplier_phone", "TEXT"),
        ("supplier_address", "TEXT"),
        ("customer_code", "TEXT"),
        ("customer_name", "TEXT"),
        ("customer_phone", "TEXT"),
        ("customer_address", "TEXT"),
        ("sale_type", "TEXT"),
        ("purchase_price", "REAL"),
        ("total", "REAL"),
    ]:
        if column not in existing:
            cur.execute(f"ALTER TABLE transactions ADD COLUMN {column} {definition}")

    # جدول تسديدات الموردين
    cur.execute("""
        CREATE TABLE IF NOT EXISTS supplier_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            supplier_code TEXT NOT NULL,
            supplier_name TEXT NOT NULL,
            amount REAL NOT NULL,
            payment_date TEXT NOT NULL,
            note TEXT DEFAULT '',
            created_at TEXT,
            FOREIGN KEY (supplier_code) REFERENCES suppliers(code)
        )
    """)

    # جدول تسديدات العملاء
    cur.execute("""
        CREATE TABLE IF NOT EXISTS customer_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_code TEXT NOT NULL,
            customer_name TEXT NOT NULL,
            amount REAL NOT NULL,
            payment_date TEXT NOT NULL,
            note TEXT DEFAULT '',
            created_at TEXT,
            FOREIGN KEY (customer_code) REFERENCES customers(code)
        )
    """)

    # جدول المصروفات
    cur.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            quantity REAL DEFAULT 1,
            price REAL DEFAULT 0,
            total REAL DEFAULT 0,
            expense_date TEXT NOT NULL,
            note TEXT DEFAULT '',
            created_at TEXT
        )
    """)

    # جدول المرتجعات
    cur.execute("""
        CREATE TABLE IF NOT EXISTS returns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            original_transaction_id INTEGER NOT NULL,
            original_transaction_type TEXT NOT NULL,
            item_code TEXT NOT NULL,
            item_name TEXT NOT NULL,
            quantity REAL NOT NULL,
            price REAL NOT NULL,
            total REAL NOT NULL,
            return_date TEXT NOT NULL,
            reason TEXT DEFAULT '',
            created_at TEXT,
            FOREIGN KEY (original_transaction_id) REFERENCES transactions(id)
        )
    """)

    # الفهارس
    cur.execute("CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(created_at)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_transactions_item ON transactions(item_code)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_transactions_type ON transactions(transaction_type)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_transactions_supplier ON transactions(supplier_code)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_transactions_customer ON transactions(customer_code)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_payments_supplier ON supplier_payments(supplier_code)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_payments_customer ON customer_payments(customer_code)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_expenses_date ON expenses(expense_date)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_returns_transaction ON returns(original_transaction_id)")

    conn.commit()
    conn.close()

def search_items_multi(search_text, limit=8):
    if not search_text:
        return []
    conn = db_connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT code, name, unit, balance, price, purchase_price, created_at
        FROM items
        WHERE code LIKE ? OR name LIKE ?
        ORDER BY CASE WHEN code = ? THEN 0 ELSE 1 END, name
        LIMIT ?
        """,
        (f"%{search_text}%", f"%{search_text}%", search_text, limit)
    )
    rows = cur.fetchall()
    conn.close()
    return rows

def search_suppliers_multi(search_text, limit=8):
    if not search_text:
        return []
    conn = db_connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT code, name, phone, address, balance
        FROM suppliers
        WHERE code LIKE ? OR name LIKE ? OR phone LIKE ? OR address LIKE ?
        ORDER BY CASE WHEN code = ? THEN 0 ELSE 1 END, name
        LIMIT ?
        """,
        (f"%{search_text}%", f"%{search_text}%", f"%{search_text}%", f"%{search_text}%", search_text, limit)
    )
    rows = cur.fetchall()
    conn.close()
    return rows

def search_customers_multi(search_text, limit=8):
    if not search_text:
        return []
    conn = db_connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT code, name, phone, address, balance
        FROM customers
        WHERE code LIKE ? OR name LIKE ? OR phone LIKE ? OR address LIKE ?
        ORDER BY CASE WHEN code = ? THEN 0 ELSE 1 END, name
        LIMIT ?
        """,
        (f"%{search_text}%", f"%{search_text}%", f"%{search_text}%", f"%{search_text}%", search_text, limit)
    )
    rows = cur.fetchall()
    conn.close()
    return rows

# دوال المصروفات
def add_expense(name, quantity, price, total, expense_date, note=""):
    conn = db_connect()
    cur = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cur.execute(
        """
        INSERT INTO expenses (name, quantity, price, total, expense_date, note, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (name, quantity, price, total, expense_date, note, now)
    )
    conn.commit()
    conn.close()

def get_expenses(from_date=None, to_date=None, limit=500):
    conn = db_connect()
    cur = conn.cursor()
    query = """
        SELECT id, name, quantity, price, total, expense_date, note, created_at
        FROM expenses
        WHERE 1=1
    """
    params = []
    if from_date:
        query += " AND expense_date >= ?"
        params.append(from_date)
    if to_date:
        query += " AND expense_date <= ?"
        params.append(to_date)
    query += " ORDER BY expense_date DESC, id DESC LIMIT ?"
    params.append(limit)
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

def delete_expense(expense_id):
    conn = db_connect()
    cur = conn.cursor()
    cur.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    conn.commit()
    conn.close()

def get_expense_total(from_date=None, to_date=None):
    conn = db_connect()
    cur = conn.cursor()
    query = "SELECT COALESCE(SUM(total), 0) FROM expenses WHERE 1=1"
    params = []
    if from_date:
        query += " AND expense_date >= ?"
        params.append(from_date)
    if to_date:
        query += " AND expense_date <= ?"
        params.append(to_date)
    cur.execute(query, params)
    total = cur.fetchone()[0]
    conn.close()
    return total

# دوال المرتجعات
def get_transaction_by_id(transaction_id):
    conn = db_connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, item_code, item_name, transaction_type, quantity, price, 
               purchase_price, total, date, source, receiver,
               supplier_code, supplier_name, customer_code, customer_name
        FROM transactions
        WHERE id = ?
        """,
        (transaction_id,)
    )
    row = cur.fetchone()
    conn.close()
    return row

def search_transactions_by_code(search_text, transaction_type=None, limit=20):
    if not search_text:
        return []
    conn = db_connect()
    cur = conn.cursor()
    query = """
        SELECT id, item_code, item_name, transaction_type, quantity, price, 
               date, source, receiver, supplier_name, customer_name
        FROM transactions
        WHERE (item_code LIKE ? OR item_name LIKE ?)
    """
    params = [f"%{search_text}%", f"%{search_text}%"]
    if transaction_type:
        query += " AND transaction_type = ?"
        params.append(transaction_type)
    query += " ORDER BY date DESC, id DESC LIMIT ?"
    params.append(limit)
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

def add_return(original_transaction_id, original_transaction_type, item_code, 
               item_name, quantity, price, total, return_date, reason=""):
    conn = db_connect()
    cur = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    cur.execute(
        """
        INSERT INTO returns (
            original_transaction_id, original_transaction_type, item_code,
            item_name, quantity, price, total, return_date, reason, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (original_transaction_id, original_transaction_type, item_code,
         item_name, quantity, price, total, return_date, reason, now)
    )
    
    if original_transaction_type == "إضافة":
        cur.execute(
            "UPDATE items SET balance = balance - ? WHERE code = ?",
            (quantity, item_code)
        )
    elif original_transaction_type == "صرف":
        cur.execute(
            "UPDATE items SET balance = balance + ? WHERE code = ?",
            (quantity, item_code)
        )
    
    conn.commit()
    conn.close()

def get_returns(from_date=None, to_date=None, limit=500):
    conn = db_connect()
    cur = conn.cursor()
    query = """
        SELECT id, original_transaction_id, original_transaction_type,
               item_code, item_name, quantity, price, total,
               return_date, reason, created_at
        FROM returns
        WHERE 1=1
    """
    params = []
    if from_date:
        query += " AND return_date >= ?"
        params.append(from_date)
    if to_date:
        query += " AND return_date <= ?"
        params.append(to_date)
    query += " ORDER BY return_date DESC, id DESC LIMIT ?"
    params.append(limit)
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

def delete_return(return_id):
    conn = db_connect()
    cur = conn.cursor()
    
    cur.execute(
        "SELECT original_transaction_type, item_code, quantity FROM returns WHERE id = ?",
        (return_id,)
    )
    row = cur.fetchone()
    if row:
        trans_type, item_code, qty = row
        if trans_type == "إضافة":
            cur.execute(
                "UPDATE items SET balance = balance + ? WHERE code = ?",
                (qty, item_code)
            )
        elif trans_type == "صرف":
            cur.execute(
                "UPDATE items SET balance = balance - ? WHERE code = ?",
                (qty, item_code)
            )
    
    cur.execute("DELETE FROM returns WHERE id = ?", (return_id,))
    conn.commit()
    conn.close()

def get_supplier_returns(supplier_code, from_date=None, to_date=None):
    conn = db_connect()
    cur = conn.cursor()
    query = """
        SELECT 
            r.return_date as date,
            'مرتجع إضافة' as type,
            r.item_name,
            r.quantity,
            r.price,
            r.total as credit,
            0 as debit,
            r.created_at as sort_date,
            r.reason
        FROM returns r
        INNER JOIN transactions t ON r.original_transaction_id = t.id
        WHERE t.supplier_code = ? 
        AND r.original_transaction_type = 'إضافة'
    """
    params = [supplier_code]
    if from_date:
        query += " AND r.return_date >= ?"
        params.append(from_date)
    if to_date:
        query += " AND r.return_date <= ?"
        params.append(to_date)
    query += " ORDER BY r.created_at"
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

def get_customer_returns(customer_code, from_date=None, to_date=None):
    conn = db_connect()
    cur = conn.cursor()
    query = """
        SELECT 
            r.return_date as date,
            'مرتجع صرف' as type,
            r.item_name,
            r.quantity,
            r.price,
            0 as debit,
            r.total as credit,
            r.created_at as sort_date,
            r.reason
        FROM returns r
        INNER JOIN transactions t ON r.original_transaction_id = t.id
        WHERE t.customer_code = ? 
        AND r.original_transaction_type = 'صرف'
    """
    params = [customer_code]
    if from_date:
        query += " AND r.return_date >= ?"
        params.append(from_date)
    if to_date:
        query += " AND r.return_date <= ?"
        params.append(to_date)
    query += " ORDER BY r.created_at"
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows