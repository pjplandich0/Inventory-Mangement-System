import sqlite3
from config import DB_NAME
from utils import now

def get_conn():
    """Get database connection with row factory enabled"""
    conn = sqlite3.connect(DB_NAME, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    return conn

def init_db():
    """Create tables if they don't exist. Supplier IDs are TEXT."""
    conn = get_conn()
    cur = conn.cursor()

    # Suppliers - id TEXT primary key
    cur.execute('''
    CREATE TABLE IF NOT EXISTS suppliers (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL UNIQUE,
        contact TEXT,
        address TEXT,
        notes TEXT,
        created_at TEXT
    )''')

    # Products - supplier_id TEXT references suppliers(id)
    cur.execute('''
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sku TEXT UNIQUE,
        name TEXT NOT NULL,
        supplier_id TEXT,
        price REAL DEFAULT 0.0,
        stock INTEGER DEFAULT 0,
        min_stock INTEGER DEFAULT 0,
        notes TEXT,
        created_at TEXT,
        FOREIGN KEY(supplier_id) REFERENCES suppliers(id) ON DELETE SET NULL
    )''')

    # Stock movements - audit trail
    cur.execute('''
    CREATE TABLE IF NOT EXISTS stock_movements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER,
        movement_type TEXT,         -- IN, OUT, ADJUSTMENT
        quantity INTEGER,
        reference_type TEXT,        -- SALE, PO, MANUAL
        reference_id INTEGER,       -- sale id or po id or null
        notes TEXT,
        created_at TEXT,
        FOREIGN KEY(product_id) REFERENCES products(id) ON DELETE CASCADE
    )''')

    # Sales (issuance)
    cur.execute('''
    CREATE TABLE IF NOT EXISTS sales (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER,
        qty INTEGER,
        price REAL,
        total REAL,
        customer_name TEXT,
        created_at TEXT,
        FOREIGN KEY(product_id) REFERENCES products(id) ON DELETE CASCADE
    )''')

    # Purchase Orders
    cur.execute('''
    CREATE TABLE IF NOT EXISTS purchase_orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        supplier_id TEXT,
        status TEXT DEFAULT 'Pending',  -- Pending, Approved, Received
        total_amount REAL DEFAULT 0,
        created_at TEXT,
        approved_at TEXT,
        received_at TEXT,
        notes TEXT,
        FOREIGN KEY(supplier_id) REFERENCES suppliers(id) ON DELETE SET NULL
    )''')

    # PO items
    cur.execute('''
    CREATE TABLE IF NOT EXISTS po_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        po_id INTEGER,
        product_id INTEGER,
        qty INTEGER,
        price REAL,
        FOREIGN KEY(po_id) REFERENCES purchase_orders(id) ON DELETE CASCADE,
        FOREIGN KEY(product_id) REFERENCES products(id) ON DELETE CASCADE
    )''')

    conn.commit()
    conn.close()

def add_stock_movement(cur, product_id, movement_type, quantity, reference_type=None, reference_id=None, notes=None):
    """Record a stock movement in the database"""
    created = now()
    cur.execute('''
        INSERT INTO stock_movements (product_id, movement_type, quantity, reference_type, reference_id, notes, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (product_id, movement_type, quantity, reference_type, reference_id, notes, created))

