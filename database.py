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

    # ===== جدول المخازن الفرعية =====
    cur.execute("""
        CREATE TABLE IF NOT EXISTS stores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            description TEXT DEFAULT '',
            created_at TEXT
        )
    """)

    # ===== جدول الهالك =====
    cur.execute("""
        CREATE TABLE IF NOT EXISTS wastage (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_code TEXT NOT NULL,
            item_name TEXT NOT NULL,
            quantity REAL NOT NULL,
            date TEXT NOT NULL,
            reason TEXT DEFAULT '',
            created_at TEXT,
            FOREIGN KEY (item_code) REFERENCES items(code)
        )
    """)

    # ===== جدول تسوية الكميات =====
    cur.execute("""
        CREATE TABLE IF NOT EXISTS adjustments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_code TEXT NOT NULL,
            item_name TEXT NOT NULL,
            old_balance REAL NOT NULL,
            new_balance REAL NOT NULL,
            adjustment REAL NOT NULL,
            reason TEXT NOT NULL,
            date TEXT NOT NULL,
            created_at TEXT,
            FOREIGN KEY (item_code) REFERENCES items(code)
        )
    """)

    # ===== جدول تحويلات المخازن الفرعية (معدل) =====
    # نتحقق أولاً من وجود الجدول القديم (to_store) ونقوم بترقيته إذا لزم الأمر
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='transfers'")
    if cur.fetchone():
        # الجدول موجود، نتحقق من الأعمدة
        existing_transfers = {row[1] for row in cur.execute("PRAGMA table_info(transfers)").fetchall()}
        if "to_store" in existing_transfers and "store_id" not in existing_transfers:
            # إضافة عمود store_id
            cur.execute("ALTER TABLE transfers ADD COLUMN store_id INTEGER REFERENCES stores(id)")
            # نسخ البيانات من to_store إلى store_id (نبحث عن اسم المخزن)
            # لكننا سنقوم بإنشاء المخازن من الأسماء الموجودة
            cur.execute("SELECT DISTINCT to_store FROM transfers WHERE to_store IS NOT NULL AND to_store != ''")
            store_names = [row[0] for row in cur.fetchall()]
            for name in store_names:
                cur.execute("INSERT OR IGNORE INTO stores (name, created_at) VALUES (?, ?)", (name, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
                cur.execute("SELECT id FROM stores WHERE name = ?", (name,))
                store_id = cur.fetchone()[0]
                cur.execute("UPDATE transfers SET store_id = ? WHERE to_store = ?", (store_id, name))
            # إزالة عمود to_store
            cur.execute("CREATE TABLE transfers_new AS SELECT id, item_code, item_name, quantity, store_id, date, note, created_at FROM transfers")
            cur.execute("DROP TABLE transfers")
            cur.execute("ALTER TABLE transfers_new RENAME TO transfers")
            # إضافة المفتاح الخارجي
            cur.execute("CREATE INDEX IF NOT EXISTS idx_transfers_store ON transfers(store_id)")
    else:
        # إنشاء الجدول من البداية
        cur.execute("""
            CREATE TABLE IF NOT EXISTS transfers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_code TEXT NOT NULL,
                item_name TEXT NOT NULL,
                quantity REAL NOT NULL,
                store_id INTEGER NOT NULL,
                date TEXT NOT NULL,
                note TEXT DEFAULT '',
                created_at TEXT,
                FOREIGN KEY (item_code) REFERENCES items(code),
                FOREIGN KEY (store_id) REFERENCES stores(id)
            )
        """)
        cur.execute("CREATE INDEX IF NOT EXISTS idx_transfers_store ON transfers(store_id)")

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
    cur.execute("CREATE INDEX IF NOT EXISTS idx_wastage_date ON wastage(date)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_adjustments_date ON adjustments(date)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_transfers_date ON transfers(date)")
    # فهارس المخازن
    cur.execute("CREATE INDEX IF NOT EXISTS idx_stores_name ON stores(name)")

    conn.commit()
    conn.close()

# =====================================================================
# دوال المخازن الفرعية
# =====================================================================

def add_store(name, description=""):
    conn = db_connect()
    cur = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        cur.execute(
            "INSERT INTO stores (name, description, created_at) VALUES (?, ?, ?)",
            (name, description, now)
        )
        conn.commit()
        store_id = cur.lastrowid
        conn.close()
        return store_id
    except sqlite3.IntegrityError:
        conn.close()
        return None  # الاسم مكرر

def get_stores():
    conn = db_connect()
    cur = conn.cursor()
    cur.execute("SELECT id, name, description FROM stores ORDER BY name")
    rows = cur.fetchall()
    conn.close()
    return rows

def delete_store(store_id):
    conn = db_connect()
    cur = conn.cursor()
    # التحقق من وجود تحويلات مرتبطة
    cur.execute("SELECT COUNT(*) FROM transfers WHERE store_id = ?", (store_id,))
    count = cur.fetchone()[0]
    if count > 0:
        conn.close()
        return False  # لا يمكن الحذف لوجود تحويلات
    cur.execute("DELETE FROM stores WHERE id = ?", (store_id,))
    conn.commit()
    conn.close()
    return True

# =====================================================================
# دوال التحويل (معدلة)
# =====================================================================

def add_transfer(item_code, item_name, quantity, store_id, date, note=""):
    """
    تحويل كمية من صنف معين إلى مخزن فرعي (باستخدام store_id) مع خصم الرصيد.
    """
    conn = db_connect()
    cur = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    cur.execute(
        """
        INSERT INTO transfers (item_code, item_name, quantity, store_id, date, note, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (item_code, item_name, quantity, store_id, date, note, now)
    )
    
    # تحديث الرصيد (نقصان من المخزن الرئيسي)
    cur.execute(
        "UPDATE items SET balance = balance - ? WHERE code = ?",
        (quantity, item_code)
    )
    
    conn.commit()
    conn.close()

def get_transfers(from_date=None, to_date=None, limit=500):
    """
    استرجاع سجل التحويلات مع عرض اسم المخزن بدلاً من المعرف.
    """
    conn = db_connect()
    cur = conn.cursor()
    query = """
        SELECT 
            t.id, 
            t.item_code, 
            t.item_name, 
            t.quantity, 
            s.name AS store_name, 
            t.date, 
            t.note, 
            t.created_at
        FROM transfers t
        INNER JOIN stores s ON t.store_id = s.id
        WHERE 1=1
    """
    params = []
    if from_date:
        query += " AND t.date >= ?"
        params.append(from_date)
    if to_date:
        query += " AND t.date <= ?"
        params.append(to_date)
    query += " ORDER BY t.date DESC, t.id DESC LIMIT ?"
    params.append(limit)
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

def delete_transfer(transfer_id):
    """
    حذف تحويل وإعادة الكمية إلى المخزن الرئيسي.
    """
    conn = db_connect()
    cur = conn.cursor()
    
    # استرجاع الكمية والصنف لإعادة الرصيد
    cur.execute(
        "SELECT item_code, quantity FROM transfers WHERE id = ?",
        (transfer_id,)
    )
    row = cur.fetchone()
    if row:
        item_code, qty = row
        # إعادة الرصيد (زيادة)
        cur.execute(
            "UPDATE items SET balance = balance + ? WHERE code = ?",
            (qty, item_code)
        )
    
    cur.execute("DELETE FROM transfers WHERE id = ?", (transfer_id,))
    conn.commit()
    conn.close()

# =====================================================================
# الدوال الأساسية (البحث، المصروفات، المرتجعات، الهالك، التسوية)
# =====================================================================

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

# =====================================================================
# دوال المصروفات
# =====================================================================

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

# =====================================================================
# دوال المرتجعات
# =====================================================================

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

# =====================================================================
# دوال الهالك (Wastage)
# =====================================================================

def add_wastage(item_code, item_name, quantity, date, reason=""):
    """
    إضافة هالك لصنف معين مع خصم الكمية من الرصيد.
    """
    conn = db_connect()
    cur = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # إدراج سجل الهالك
    cur.execute(
        """
        INSERT INTO wastage (item_code, item_name, quantity, date, reason, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (item_code, item_name, quantity, date, reason, now)
    )
    
    # تحديث الرصيد (نقصان)
    cur.execute(
        "UPDATE items SET balance = balance - ? WHERE code = ?",
        (quantity, item_code)
    )
    
    conn.commit()
    conn.close()

def get_wastage(from_date=None, to_date=None, limit=500):
    """
    استرجاع سجل الهالك مع إمكانية التصفية بالتاريخ.
    """
    conn = db_connect()
    cur = conn.cursor()
    query = """
        SELECT id, item_code, item_name, quantity, date, reason, created_at
        FROM wastage
        WHERE 1=1
    """
    params = []
    if from_date:
        query += " AND date >= ?"
        params.append(from_date)
    if to_date:
        query += " AND date <= ?"
        params.append(to_date)
    query += " ORDER BY date DESC, id DESC LIMIT ?"
    params.append(limit)
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

def delete_wastage(wastage_id):
    """
    حذف سجل هالك وإعادة الكمية إلى الرصيد.
    """
    conn = db_connect()
    cur = conn.cursor()
    
    # استرجاع الكمية والصنف لتحديث الرصيد
    cur.execute(
        "SELECT item_code, quantity FROM wastage WHERE id = ?",
        (wastage_id,)
    )
    row = cur.fetchone()
    if row:
        item_code, qty = row
        # إعادة الرصيد (زيادة)
        cur.execute(
            "UPDATE items SET balance = balance + ? WHERE code = ?",
            (qty, item_code)
        )
    
    cur.execute("DELETE FROM wastage WHERE id = ?", (wastage_id,))
    conn.commit()
    conn.close()

# =====================================================================
# دوال تسوية الكميات (Adjustments)
# =====================================================================

def add_adjustment(item_code, item_name, old_balance, new_balance, reason, date):
    """
    تسوية رصيد صنف معين إلى قيمة جديدة.
    """
    conn = db_connect()
    cur = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    adjustment = new_balance - old_balance  # الفرق (موجب للزيادة، سالب للنقصان)
    
    cur.execute(
        """
        INSERT INTO adjustments (item_code, item_name, old_balance, new_balance, adjustment, reason, date, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (item_code, item_name, old_balance, new_balance, adjustment, reason, date, now)
    )
    
    # تحديث الرصيد في جدول items
    cur.execute(
        "UPDATE items SET balance = ? WHERE code = ?",
        (new_balance, item_code)
    )
    
    conn.commit()
    conn.close()

def get_adjustments(from_date=None, to_date=None, limit=500):
    """
    استرجاع سجل التسويات مع إمكانية التصفية بالتاريخ.
    """
    conn = db_connect()
    cur = conn.cursor()
    query = """
        SELECT id, item_code, item_name, old_balance, new_balance, adjustment, reason, date, created_at
        FROM adjustments
        WHERE 1=1
    """
    params = []
    if from_date:
        query += " AND date >= ?"
        params.append(from_date)
    if to_date:
        query += " AND date <= ?"
        params.append(to_date)
    query += " ORDER BY date DESC, id DESC LIMIT ?"
    params.append(limit)
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

def delete_adjustment(adjustment_id):
    """
    حذف تسوية وإعادة الرصيد إلى القيمة القديمة.
    """
    conn = db_connect()
    cur = conn.cursor()
    
    # استرجاع بيانات التسوية لعكس التأثير
    cur.execute(
        "SELECT item_code, old_balance FROM adjustments WHERE id = ?",
        (adjustment_id,)
    )
    row = cur.fetchone()
    if row:
        item_code, old_balance = row
        # إعادة الرصيد إلى القيمة القديمة
        cur.execute(
            "UPDATE items SET balance = ? WHERE code = ?",
            (old_balance, item_code)
        )
    
    cur.execute("DELETE FROM adjustments WHERE id = ?", (adjustment_id,))
    conn.commit()
    conn.close()


# =====================================================================
# دوال استعلام للهالك والتسوية والتحويل (للاستخدام في الجرد وحركة الأصناف)
# =====================================================================

def get_wastage_summary(item_code=None):
    """
    استرجاع إجمالي الهالك لكل صنف (أو لصنف محدد).
    """
    conn = db_connect()
    cur = conn.cursor()
    if item_code:
        cur.execute(
            "SELECT COALESCE(SUM(quantity), 0) FROM wastage WHERE item_code = ?",
            (item_code,)
        )
    else:
        cur.execute("SELECT item_code, COALESCE(SUM(quantity), 0) FROM wastage GROUP BY item_code")
    rows = cur.fetchall()
    conn.close()
    return rows

def get_adjustments_summary(item_code=None):
    """
    استرجاع صافي التسويات لكل صنف (أو لصنف محدد) - مجموع التعديلات (الفرق).
    """
    conn = db_connect()
    cur = conn.cursor()
    if item_code:
        cur.execute(
            "SELECT COALESCE(SUM(adjustment), 0) FROM adjustments WHERE item_code = ?",
            (item_code,)
        )
    else:
        cur.execute("SELECT item_code, COALESCE(SUM(adjustment), 0) FROM adjustments GROUP BY item_code")
    rows = cur.fetchall()
    conn.close()
    return rows

def get_transfers_summary(item_code=None):
    """
    استرجاع إجمالي الكميات المحولة لكل صنف (أو لصنف محدد) - كلها نقص من المخزون.
    """
    conn = db_connect()
    cur = conn.cursor()
    if item_code:
        cur.execute(
            "SELECT COALESCE(SUM(quantity), 0) FROM transfers WHERE item_code = ?",
            (item_code,)
        )
    else:
        cur.execute("SELECT item_code, COALESCE(SUM(quantity), 0) FROM transfers GROUP BY item_code")
    rows = cur.fetchall()
    conn.close()
    return rows

def get_item_movement_all(item_code, from_date=None, to_date=None, limit=500):
    """
    استرجاع جميع حركات صنف معين من جميع الجداول (المعاملات، المرتجعات، الهالك، التسوية، التحويل).
    """
    conn = db_connect()
    cur = conn.cursor()
    params = [item_code]
    date_condition = ""
    if from_date:
        date_condition = " AND date >= ?"
        params.append(from_date)
    if to_date:
        date_condition += " AND date <= ?"
        params.append(to_date)

    # تجميع الحركات
    movements = []

    # 1. المعاملات (إضافة وصرف)
    query_trans = f"""
        SELECT date, transaction_type, quantity, price, 
               COALESCE(supplier_name, receiver, source, '') as party,
               'transaction' as src
        FROM transactions 
        WHERE item_code = ? {date_condition}
        ORDER BY date DESC LIMIT {limit}
    """
    cur.execute(query_trans, params[:1 + (2 if from_date and to_date else 0)])
    for row in cur.fetchall():
        movements.append(row)

    # 2. المرتجعات
    query_ret = f"""
        SELECT return_date as date, 
               CASE WHEN original_transaction_type = 'إضافة' THEN 'مرتجع إضافة' ELSE 'مرتجع صرف' END as type,
               quantity, price, reason as party,
               'return' as src
        FROM returns 
        WHERE item_code = ? {date_condition}
        ORDER BY return_date DESC LIMIT {limit}
    """
    cur.execute(query_ret, params[:1 + (2 if from_date and to_date else 0)])
    for row in cur.fetchall():
        movements.append(row)

    # 3. الهالك
    query_wast = f"""
        SELECT date, 'هالك' as type, quantity, 0 as price, reason as party, 'wastage' as src
        FROM wastage 
        WHERE item_code = ? {date_condition}
        ORDER BY date DESC LIMIT {limit}
    """
    cur.execute(query_wast, params[:1 + (2 if from_date and to_date else 0)])
    for row in cur.fetchall():
        movements.append(row)

    # 4. التسوية
    query_adj = f"""
        SELECT date, 'تسوية' as type, adjustment as quantity, 0 as price, reason as party, 'adjustment' as src
        FROM adjustments 
        WHERE item_code = ? {date_condition}
        ORDER BY date DESC LIMIT {limit}
    """
    cur.execute(query_adj, params[:1 + (2 if from_date and to_date else 0)])
    for row in cur.fetchall():
        movements.append(row)

    # 5. التحويل
    query_transf = f"""
        SELECT t.date, 'تحويل لمخزن' as type, t.quantity, 0 as price, 
               COALESCE(s.name, '') || ' (' || t.note || ')' as party, 
               'transfer' as src
        FROM transfers t
        LEFT JOIN stores s ON t.store_id = s.id
        WHERE t.item_code = ? {date_condition}
        ORDER BY t.date DESC LIMIT {limit}
    """
    cur.execute(query_transf, params[:1 + (2 if from_date and to_date else 0)])
    for row in cur.fetchall():
        movements.append(row)

    conn.close()

    # ترتيب حسب التاريخ تنازلياً
    movements.sort(key=lambda x: x[0] or '', reverse=True)
    return movements[:limit]