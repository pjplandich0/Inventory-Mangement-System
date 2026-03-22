import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, scrolledtext
import sqlite3
import datetime
import random
import string
import os
from functools import partial

DB_NAME = 'inventory_improved.db'

# ---------- Color Theme (Shades of Blue) ----------
COLORS = {
    'bg_dark': '#0D1B2A',        # Dark navy background
    'bg_medium': '#1B263B',      # Medium blue background
    'bg_light': '#415A77',       # Lighter blue for cards
    'accent': '#778DA9',         # Accent blue
    'highlight': '#4A90D9',      # Bright blue for buttons
    'text_light': '#E0E1DD',     # Light text
    'text_white': '#FFFFFF',     # White text
    'success': '#48BB78',        # Green
    'warning': '#F6AD55',        # Orange
    'danger': '#FC8181',         # Red
    'border': '#2D3E50',         # Border color
}

# ---------- Database helpers ----------
def get_conn():
    conn = sqlite3.connect(DB_NAME, timeout=30)
    conn.row_factory = sqlite3.Row
    # Enforce foreign keys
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

# ---------- Utility helpers ----------
def now():
    return datetime.datetime.now().isoformat(sep=' ', timespec='seconds')

def gen_supplier_id():
    # e.g. SUP-20251123-7G4J
    ts = datetime.datetime.now().strftime('%Y%m%d%H%M%S')
    suffix = ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))
    return f"SUP-{ts}-{suffix}"

def gen_receipt_number():
    ts = datetime.datetime.now().strftime('%Y%m%d%H%M%S')
    suffix = ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))
    return f"RCP-{ts}-{suffix}"

def add_stock_movement(cur, product_id, movement_type, quantity, reference_type=None, reference_id=None, notes=None):
    created = now()
    cur.execute('''
        INSERT INTO stock_movements (product_id, movement_type, quantity, reference_type, reference_id, notes, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (product_id, movement_type, quantity, reference_type, reference_id, notes, created))

# ---------- Main App ----------
class InventoryApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("TrackWise - Inventory")
        self.geometry("1200x750")
        self.resizable(True, True)
        self.configure(bg=COLORS['bg_dark'])
        
        # Configure ttk style with blue theme
        self.style = ttk.Style(self)
        self.style.theme_use('clam')
        self.configure_styles()
        
        init_db()
        self.create_widgets()
        self.show_dashboard()

    def configure_styles(self):
        """Configure all ttk styles with blue color scheme"""
        s = self.style
        
        # Main frame style
        s.configure('Main.TFrame', background=COLORS['bg_dark'])
        s.configure('Content.TFrame', background=COLORS['bg_medium'])
        s.configure('Card.TFrame', background=COLORS['bg_light'], relief='flat')
        s.configure('Toolbar.TFrame', background=COLORS['bg_medium'])
        
        # Navigation panel
        s.configure('Nav.TFrame', background=COLORS['bg_dark'])
        
        # Labels
        s.configure('TLabel', background=COLORS['bg_medium'], foreground=COLORS['text_light'], font=('Segoe UI', 10))
        s.configure('Title.TLabel', background=COLORS['bg_medium'], foreground=COLORS['text_white'], font=('Segoe UI', 22, 'bold'))
        s.configure('Subtitle.TLabel', background=COLORS['bg_medium'], foreground=COLORS['accent'], font=('Segoe UI', 12))
        s.configure('Card.TLabel', background=COLORS['bg_light'], foreground=COLORS['text_light'], font=('Segoe UI', 10))
        s.configure('CardTitle.TLabel', background=COLORS['bg_light'], foreground=COLORS['accent'], font=('Segoe UI', 10))
        s.configure('CardValue.TLabel', background=COLORS['bg_light'], foreground=COLORS['text_white'], font=('Segoe UI', 20, 'bold'))
        s.configure('Nav.TLabel', background=COLORS['bg_dark'], foreground=COLORS['text_light'], font=('Segoe UI', 11))
        
        # Buttons
        s.configure('TButton', 
                    background=COLORS['highlight'], 
                    foreground=COLORS['text_white'],
                    font=('Segoe UI', 10, 'bold'),
                    padding=(12, 8))
        s.map('TButton',
              background=[('active', COLORS['accent']), ('pressed', COLORS['bg_light'])],
              foreground=[('active', COLORS['text_white'])])
        
        # Navigation buttons
        s.configure('Nav.TButton',
                    background=COLORS['bg_medium'],
                    foreground=COLORS['text_light'],
                    font=('Segoe UI', 10),
                    padding=(16, 10),
                    anchor='w')
        s.map('Nav.TButton',
              background=[('active', COLORS['highlight']), ('pressed', COLORS['accent'])],
              foreground=[('active', COLORS['text_white'])])
        
        # Entry
        s.configure('TEntry',
                    fieldbackground=COLORS['bg_light'],
                    foreground=COLORS['text_white'],
                    insertcolor=COLORS['text_white'],
                    padding=6)
        
        # Combobox
        s.configure('TCombobox',
                    fieldbackground=COLORS['bg_light'],
                    background=COLORS['bg_light'],
                    foreground=COLORS['text_white'],
                    arrowcolor=COLORS['text_light'],
                    padding=6)
        s.map('TCombobox',
              fieldbackground=[('readonly', COLORS['bg_light'])],
              selectbackground=[('readonly', COLORS['highlight'])])
        
        # Treeview
        s.configure('Treeview',
                    background=COLORS['bg_light'],
                    foreground=COLORS['text_light'],
                    fieldbackground=COLORS['bg_light'],
                    borderwidth=0,
                    font=('Segoe UI', 9))
        s.configure('Treeview.Heading',
                    background=COLORS['bg_medium'],
                    foreground=COLORS['text_white'],
                    font=('Segoe UI', 10, 'bold'),
                    padding=6)
        s.map('Treeview',
              background=[('selected', COLORS['highlight'])],
              foreground=[('selected', COLORS['text_white'])])
        s.map('Treeview.Heading',
              background=[('active', COLORS['accent'])])
        
        # Scrollbar
        s.configure('TScrollbar',
                    background=COLORS['bg_medium'],
                    troughcolor=COLORS['bg_dark'],
                    arrowcolor=COLORS['text_light'])
        
        # Separator
        s.configure('TSeparator', background=COLORS['border'])

    # ----- Layout -----
    def create_widgets(self):
        main = ttk.Frame(self, style='Main.TFrame')
        main.pack(fill='both', expand=True)

        # Left navigation panel
        left = ttk.Frame(main, style='Nav.TFrame', width=240)
        left.pack(side='left', fill='y', padx=0, pady=0)
        left.pack_propagate(False)
        
        # App title in nav
        title_frame = ttk.Frame(left, style='Nav.TFrame')
        title_frame.pack(fill='x', pady=(20, 30), padx=15)
        
        tk.Label(title_frame, text="📦 TrackWise", 
                 bg=COLORS['bg_dark'], fg=COLORS['highlight'],
                 font=('Segoe UI', 16, 'bold')).pack(anchor='w')
        tk.Label(title_frame, text="Inventory Management",
                 bg=COLORS['bg_dark'], fg=COLORS['accent'],
                 font=('Segoe UI', 9)).pack(anchor='w')

        # Navigation
        nav_items = [
            ("📊  Dashboard", self.show_dashboard),
            ("👥  Suppliers", self.show_suppliers),
            ("➕  Add Supplier", self.add_supplier_dialog),
            ("📦  Products", self.show_products),
            ("📤  Sales (Issuance)", self.show_issuance),
            ("📥  Purchase Orders", self.show_purchase_orders),
            ("⚙️  Stock Movements", self.show_stock_movements),
        ]
        
        for (txt, cmd) in nav_items:
            b = ttk.Button(left, text=txt, command=cmd, style='Nav.TButton', width=22)
            b.pack(fill='x', padx=10, pady=3)

        # Right content area
        self.content = ttk.Frame(main, style='Content.TFrame')
        self.content.pack(side='left', fill='both', expand=True, padx=0, pady=0)

    def clear_content(self):
        for w in self.content.winfo_children():
            w.destroy()

    # ----- Dashboard -----
    def show_dashboard(self):
        self.clear_content()
        
        # Header
        header = ttk.Frame(self.content, style='Content.TFrame')
        header.pack(fill='x', padx=30, pady=(25, 5))
        ttk.Label(header, text='Dashboard', style='Title.TLabel').pack(anchor='w')
        ttk.Label(header, text='Overview of inventory status', style='Subtitle.TLabel').pack(anchor='w')

        frame = ttk.Frame(self.content, style='Content.TFrame')
        frame.pack(fill='both', expand=True, pady=20, padx=30)

        conn = get_conn()
        cur = conn.cursor()
        cur.execute('SELECT COUNT(*) cnt FROM suppliers'); suppliers = cur.fetchone()['cnt']
        cur.execute('SELECT COUNT(*) cnt FROM products'); products = cur.fetchone()['cnt']
        cur.execute('SELECT COUNT(*) cnt FROM sales'); sales = cur.fetchone()['cnt']
        cur.execute('SELECT COUNT(*) cnt FROM purchase_orders'); pos = cur.fetchone()['cnt']
        # inventory valuation
        cur.execute('SELECT SUM(price * stock) val FROM products'); inv_val = cur.fetchone()['val'] or 0.0
        conn.close()

        stats = [
            ('Suppliers', suppliers, '👥'),
            ('Products', products, '📦'),
            ('Sales', sales, '📤'),
            ('Purchase Orders', pos, '📥'),
            ('Inventory Value', f"₱{inv_val:,.2f}", '💰')
        ]

        cards_frame = ttk.Frame(frame, style='Content.TFrame')
        cards_frame.pack(fill='x', pady=15)

        for i, (label, value, icon) in enumerate(stats):
            card = tk.Frame(cards_frame, bg=COLORS['bg_light'], padx=25, pady=20)
            card.grid(row=0, column=i, padx=10, sticky='nsew')
            
            tk.Label(card, text=icon, bg=COLORS['bg_light'], fg=COLORS['highlight'],
                     font=('Segoe UI', 24)).pack(anchor='w')
            tk.Label(card, text=label, bg=COLORS['bg_light'], fg=COLORS['accent'],
                     font=('Segoe UI', 10)).pack(anchor='w', pady=(8, 2))
            tk.Label(card, text=str(value), bg=COLORS['bg_light'], fg=COLORS['text_white'],
                     font=('Segoe UI', 20, 'bold')).pack(anchor='w')

    # ----- Suppliers -----
    def show_suppliers(self):
        self.clear_content()
        
        # Header
        header = ttk.Frame(self.content, style='Content.TFrame')
        header.pack(fill='x', padx=30, pady=(25, 5))
        ttk.Label(header, text='Suppliers', style='Title.TLabel').pack(anchor='w')
        ttk.Label(header, text='Manage vendor/supplier list', style='Subtitle.TLabel').pack(anchor='w')
        
        toolbar = ttk.Frame(self.content, style='Content.TFrame')
        toolbar.pack(fill='x', pady=15, padx=30)
        ttk.Button(toolbar, text='➕ Add Supplier', command=self.add_supplier_dialog).pack(side='left', padx=(0, 10))
        ttk.Button(toolbar, text='🔄 Refresh', command=self.show_suppliers).pack(side='left')

        # Tree container
        tree_frame = ttk.Frame(self.content, style='Content.TFrame')
        tree_frame.pack(fill='both', expand=True, padx=30, pady=(0, 20))
        
        columns = ('id', 'name', 'contact', 'address', 'created_at')
        tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=18)
        for c in columns:
            tree.heading(c, text=c.replace('_', ' ').title())
            tree.column(c, width=150 if c != 'created_at' else 140)
        tree.pack(fill='both', expand=True, side='left')

        scrollbar = ttk.Scrollbar(tree_frame, orient='vertical', command=tree.yview)
        scrollbar.pack(side='left', fill='y')
        tree.configure(yscrollcommand=scrollbar.set)

        conn = get_conn()
        cur = conn.cursor()
        cur.execute('SELECT id, name, contact, address, created_at FROM suppliers ORDER BY name COLLATE NOCASE')
        for r in cur.fetchall():
            tree.insert('', 'end', values=(r['id'], r['name'], r['contact'] or '', r['address'] or '', r['created_at'] or ''))
        conn.close()

        def on_double(e):
            sel = tree.selection()
            if not sel: return
            sid = tree.item(sel[0])['values'][0]
            self.show_supplier_info(sid)
        tree.bind('<Double-1>', on_double)

    def add_supplier_dialog(self):
        win = tk.Toplevel(self)
        win.title('Add Supplier')
        win.geometry('500x400')
        win.configure(bg=COLORS['bg_medium'])
        win.grab_set()

        # Title
        tk.Label(win, text='Add New Supplier', bg=COLORS['bg_medium'], fg=COLORS['text_white'],
                 font=('Segoe UI', 16, 'bold')).grid(row=0, column=0, columnspan=2, pady=(20, 15), padx=20, sticky='w')

        row_idx = 1
        fields = [
            ('Supplier ID (auto)', 'id'),
            ('Name *', 'name'),
            ('Contact', 'contact'),
            ('Address', 'address'),
        ]
        entries = {}
        
        for label, key in fields:
            tk.Label(win, text=label, bg=COLORS['bg_medium'], fg=COLORS['text_light'],
                     font=('Segoe UI', 10)).grid(row=row_idx, column=0, sticky='w', padx=20, pady=8)
            e = tk.Entry(win, width=36, bg=COLORS['bg_light'], fg=COLORS['text_white'],
                        insertbackground=COLORS['text_white'], font=('Segoe UI', 10))
            e.grid(row=row_idx, column=1, padx=20, pady=8)
            entries[key] = e
            row_idx += 1
        
        sid = gen_supplier_id()
        entries['id'].insert(0, sid)
        
        tk.Label(win, text='Notes', bg=COLORS['bg_medium'], fg=COLORS['text_light'],
                 font=('Segoe UI', 10)).grid(row=row_idx, column=0, sticky='nw', padx=20, pady=8)
        notes_text = tk.Text(win, width=36, height=5, bg=COLORS['bg_light'], fg=COLORS['text_white'],
                            insertbackground=COLORS['text_white'], font=('Segoe UI', 10))
        notes_text.grid(row=row_idx, column=1, padx=20, pady=8)

        def save():
            name = entries['name'].get().strip()
            if not name:
                messagebox.showerror('Validation', 'Name is required')
                return
            sup_id = entries['id'].get().strip()
            contact = entries['contact'].get().strip()
            address = entries['address'].get().strip()
            notes = notes_text.get('1.0', 'end').strip()
            created = now()
            conn = get_conn()
            cur = conn.cursor()
            try:
                cur.execute('INSERT INTO suppliers (id, name, contact, address, notes, created_at) VALUES (?, ?, ?, ?, ?, ?)',
                            (sup_id, name, contact, address, notes, created))
                conn.commit()
                messagebox.showinfo('Saved', 'Supplier added')
                win.destroy()
                self.show_suppliers()
            except sqlite3.IntegrityError as e:
                messagebox.showerror('Error', f'Failed to add supplier: {e}')
                conn.rollback()
            finally:
                conn.close()

        btn_frame = tk.Frame(win, bg=COLORS['bg_medium'])
        btn_frame.grid(row=row_idx+1, column=0, columnspan=2, pady=20)
        tk.Button(btn_frame, text='💾 Save Supplier', command=save,
                  bg=COLORS['highlight'], fg=COLORS['text_white'],
                  font=('Segoe UI', 11, 'bold'), padx=20, pady=8,
                  activebackground=COLORS['accent']).pack()

    def show_supplier_info(self, sid):
        conn = get_conn()
        cur = conn.cursor()
        cur.execute('SELECT * FROM suppliers WHERE id=?', (sid,))
        row = cur.fetchone()
        conn.close()
        if not row:
            messagebox.showerror('Not found', 'Supplier not found')
            return

        win = tk.Toplevel(self)
        win.title(f"Supplier - {row['name']}")
        win.geometry('500x350')
        win.configure(bg=COLORS['bg_medium'])

        tk.Label(win, text=f"📋 {row['name']}", bg=COLORS['bg_medium'], fg=COLORS['text_white'],
                 font=('Segoe UI', 16, 'bold')).pack(anchor='w', padx=20, pady=(20, 10))

        info_frame = tk.Frame(win, bg=COLORS['bg_light'], padx=15, pady=15)
        info_frame.pack(fill='x', padx=20, pady=10)
        
        tk.Label(info_frame, text='Supplier ID:', bg=COLORS['bg_light'], fg=COLORS['accent'],
                 font=('Segoe UI', 10)).pack(anchor='w')
        id_entry = tk.Entry(info_frame, width=40, bg=COLORS['bg_medium'], fg=COLORS['text_white'],
                           font=('Segoe UI', 10))
        id_entry.pack(anchor='w', pady=(2, 10))
        id_entry.insert(0, row['id'])
        id_entry.config(state='readonly')

        tk.Label(info_frame, text=f"📞 Contact: {row['contact'] or 'N/A'}",
                 bg=COLORS['bg_light'], fg=COLORS['text_light'], font=('Segoe UI', 10)).pack(anchor='w', pady=2)
        tk.Label(info_frame, text=f"📍 Address: {row['address'] or 'N/A'}",
                 bg=COLORS['bg_light'], fg=COLORS['text_light'], font=('Segoe UI', 10)).pack(anchor='w', pady=2)

        if row['notes']:
            tk.Label(win, text='📝 Notes:', bg=COLORS['bg_medium'], fg=COLORS['accent'],
                     font=('Segoe UI', 10, 'bold')).pack(anchor='w', padx=20, pady=(15, 5))
            notes_text = tk.Text(win, width=50, height=5, bg=COLORS['bg_light'], fg=COLORS['text_light'],
                                font=('Segoe UI', 10))
            notes_text.pack(padx=20, pady=5)
            notes_text.insert('1.0', row['notes'])
            notes_text.config(state='disabled')

    # ----- Products -----
    def show_products(self):
        self.clear_content()
        
        # Header
        header = ttk.Frame(self.content, style='Content.TFrame')
        header.pack(fill='x', padx=30, pady=(25, 5))
        ttk.Label(header, text='Products', style='Title.TLabel').pack(anchor='w')
        ttk.Label(header, text='Manage product inventory', style='Subtitle.TLabel').pack(anchor='w')
        
        toolbar = ttk.Frame(self.content, style='Content.TFrame')
        toolbar.pack(fill='x', pady=15, padx=30)
        ttk.Button(toolbar, text='➕ Add Product', command=self.add_product_dialog).pack(side='left', padx=(0, 10))
        ttk.Button(toolbar, text='✏️ Edit Selected', command=lambda: self.edit_selected_product(tree)).pack(side='left', padx=(0, 10))
        ttk.Button(toolbar, text='🗑️ Delete Selected', command=lambda: self.delete_selected_product(tree)).pack(side='left', padx=(0, 20))

        ttk.Label(toolbar, text='Filter A-Z:').pack(side='left', padx=(12, 4))
        letters = ['All'] + [chr(i) for i in range(65, 91)]
        letter_var = tk.StringVar(value='All')
        letter_cb = ttk.Combobox(toolbar, values=letters, width=6, textvariable=letter_var, state='readonly')
        letter_cb.pack(side='left')

        # Tree container
        tree_frame = ttk.Frame(self.content, style='Content.TFrame')
        tree_frame.pack(fill='both', expand=True, padx=30, pady=(0, 20))

        columns = ('id', 'sku', 'name', 'supplier', 'price', 'stock', 'min_stock', 'status')
        tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=20)
        for c in columns:
            tree.heading(c, text=c.replace('_', ' ').title())
        col_widths = {'id':60, 'sku':100, 'name':240, 'supplier':150, 'price':100, 'stock':80, 'min_stock':90, 'status':90}
        for c in columns:
            tree.column(c, width=col_widths.get(c, 100))
        tree.pack(fill='both', expand=True, side='left')

        scrollbar = ttk.Scrollbar(tree_frame, orient='vertical', command=tree.yview)
        scrollbar.pack(side='left', fill='y')
        tree.configure(yscrollcommand=scrollbar.set)

        def load_products(*args):
            tree.delete(*tree.get_children())
            conn = get_conn()
            cur = conn.cursor()
            sel = letter_var.get()
            if sel == 'All':
                cur.execute('''
                    SELECT p.id, p.sku, p.name, s.name supplier, p.price, p.stock, p.min_stock
                    FROM products p LEFT JOIN suppliers s ON p.supplier_id = s.id
                    ORDER BY p.name COLLATE NOCASE
                ''')
            else:
                cur.execute('''
                    SELECT p.id, p.sku, p.name, s.name supplier, p.price, p.stock, p.min_stock
                    FROM products p LEFT JOIN suppliers s ON p.supplier_id = s.id
                    WHERE substr(upper(p.name),1,1) = ?
                    ORDER BY p.name COLLATE NOCASE
                ''', (sel,))
            for r in cur.fetchall():
                stock = r['stock'] or 0
                min_s = r['min_stock'] or 0
                if stock <= 0:
                    status = 'OUT'
                elif stock <= min_s:
                    status = 'LOW'
                else:
                    status = 'OK'
                tree.insert('', 'end', values=(
                    r['id'], r['sku'] or '', r['name'], r['supplier'] or '', f"₱{(r['price'] or 0):.2f}", stock, min_s, status
                ), tags=(status,))
            # color code
            tree.tag_configure('OK', foreground=COLORS['success'])
            tree.tag_configure('LOW', foreground=COLORS['warning'])
            tree.tag_configure('OUT', foreground=COLORS['danger'])
            conn.close()

        letter_cb.bind('<<ComboboxSelected>>', load_products)
        load_products()

    def add_product_dialog(self):
        win = tk.Toplevel(self)
        win.title('Add Product')
        win.geometry('540x480')
        win.configure(bg=COLORS['bg_medium'])
        win.grab_set()

        tk.Label(win, text='Add New Product', bg=COLORS['bg_medium'], fg=COLORS['text_white'],
                 font=('Segoe UI', 16, 'bold')).grid(row=0, column=0, columnspan=2, pady=(20, 15), padx=20, sticky='w')

        labels = ['SKU (optional)', 'Name *', 'Supplier ID (optional)', 'Price', 'Initial Stock', 'Min Stock']
        entries = {}

        for i, lab in enumerate(labels):
            tk.Label(win, text=lab, bg=COLORS['bg_medium'], fg=COLORS['text_light'],
                     font=('Segoe UI', 10)).grid(row=i+1, column=0, sticky='w', padx=20, pady=6)
            w = tk.Entry(win, width=40, bg=COLORS['bg_light'], fg=COLORS['text_white'],
                        insertbackground=COLORS['text_white'], font=('Segoe UI', 10))
            w.grid(row=i+1, column=1, padx=20, pady=6)
            if lab == 'Price':
                w.insert(0, "0.00")
            if lab == 'Initial Stock':
                w.insert(0, "0")
            if lab == 'Min Stock':
                w.insert(0, "0")
            entries[lab] = w

        row_idx = len(labels) + 1
        tk.Label(win, text='Notes', bg=COLORS['bg_medium'], fg=COLORS['text_light'],
                 font=('Segoe UI', 10)).grid(row=row_idx, column=0, sticky='nw', padx=20, pady=6)
        notes_widget = tk.Text(win, width=40, height=5, bg=COLORS['bg_light'], fg=COLORS['text_white'],
                              insertbackground=COLORS['text_white'], font=('Segoe UI', 10))
        notes_widget.grid(row=row_idx, column=1, padx=20, pady=6)
        entries['Notes'] = notes_widget

        def save():
            name = entries['Name *'].get().strip()
            if not name:
                messagebox.showerror('Validation', 'Name is required')
                return
            sku = entries['SKU (optional)'].get().strip() or None
            supplier_id = entries['Supplier ID (optional)'].get().strip() or None
            try:
                price = float(entries['Price'].get().strip() or 0.0)
            except ValueError:
                messagebox.showerror('Validation', 'Price must be a number')
                return
            try:
                stock = int(entries['Initial Stock'].get().strip() or 0)
                min_stock = int(entries['Min Stock'].get().strip() or 0)
            except ValueError:
                messagebox.showerror('Validation', 'Stock/min_stock must be integers')
                return
            notes = entries['Notes'].get('1.0', 'end').strip()
            created = now()
            conn = get_conn()
            cur = conn.cursor()
            try:
                cur.execute('''
                    INSERT INTO products (sku, name, supplier_id, price, stock, min_stock, notes, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (sku, name, supplier_id, price, stock, min_stock, notes, created))
                pid = cur.lastrowid
                if stock > 0:
                    add_stock_movement(cur, pid, 'IN', stock, 'MANUAL', None, 'Initial stock')
                conn.commit()
                messagebox.showinfo('Saved', 'Product added')
                win.destroy()
                self.show_products()
            except sqlite3.IntegrityError as e:
                conn.rollback()
                messagebox.showerror('Error', f'Failed to add product: {e}')
            finally:
                conn.close()

        btn_frame = tk.Frame(win, bg=COLORS['bg_medium'])
        btn_frame.grid(row=row_idx+1, column=0, columnspan=2, pady=20)
        tk.Button(btn_frame, text='💾 Save Product', command=save,
                  bg=COLORS['highlight'], fg=COLORS['text_white'],
                  font=('Segoe UI', 11, 'bold'), padx=20, pady=8,
                  activebackground=COLORS['accent']).pack()

    def edit_selected_product(self, tree):
        sel = tree.selection()
        if not sel:
            messagebox.showwarning('Select', 'Select a product to edit')
            return
        pid = tree.item(sel[0])['values'][0]
        conn = get_conn()
        cur = conn.cursor()
        cur.execute('SELECT * FROM products WHERE id=?', (pid,))
        row = cur.fetchone()
        conn.close()
        if not row:
            messagebox.showerror('Not found', 'Product not found')
            return

        win = tk.Toplevel(self)
        win.title('Edit Product')
        win.geometry('540x480')
        win.configure(bg=COLORS['bg_medium'])
        win.grab_set()

        tk.Label(win, text='Edit Product', bg=COLORS['bg_medium'], fg=COLORS['text_white'],
                 font=('Segoe UI', 16, 'bold')).grid(row=0, column=0, columnspan=2, pady=(20, 15), padx=20, sticky='w')

        labels = ['SKU', 'Name *', 'Supplier ID', 'Price', 'Stock', 'Min Stock']
        entries = {}
        vals = [row['sku'] or '', row['name'], row['supplier_id'] or '', (row['price'] or 0.0), (row['stock'] or 0), (row['min_stock'] or 0)]

        for i, lab in enumerate(labels):
            tk.Label(win, text=lab, bg=COLORS['bg_medium'], fg=COLORS['text_light'],
                     font=('Segoe UI', 10)).grid(row=i+1, column=0, sticky='w', padx=20, pady=6)
            w = tk.Entry(win, width=40, bg=COLORS['bg_light'], fg=COLORS['text_white'],
                        insertbackground=COLORS['text_white'], font=('Segoe UI', 10))
            w.grid(row=i+1, column=1, padx=20, pady=6)
            w.insert(0, str(vals[i]))
            entries[lab] = w

        row_idx = len(labels) + 1
        tk.Label(win, text='Notes', bg=COLORS['bg_medium'], fg=COLORS['text_light'],
                 font=('Segoe UI', 10)).grid(row=row_idx, column=0, sticky='nw', padx=20, pady=6)
        notes_widget = tk.Text(win, width=40, height=5, bg=COLORS['bg_light'], fg=COLORS['text_white'],
                              insertbackground=COLORS['text_white'], font=('Segoe UI', 10))
        notes_widget.grid(row=row_idx, column=1, padx=20, pady=6)
        notes_widget.insert('1.0', row['notes'] or '')
        entries['Notes'] = notes_widget

        def save():
            name = entries['Name *'].get().strip()
            if not name:
                messagebox.showerror('Validation', 'Name is required')
                return
            sku = entries['SKU'].get().strip() or None
            supplier_id = entries['Supplier ID'].get().strip() or None
            try:
                price = float(entries['Price'].get().strip() or 0.0)
            except ValueError:
                messagebox.showerror('Validation', 'Invalid price')
                return
            try:
                stock_new = int(entries['Stock'].get().strip() or 0)
                min_stock_new = int(entries['Min Stock'].get().strip() or 0)
            except ValueError:
                messagebox.showerror('Validation', 'Stock/min_stock must be integers')
                return
            notes = entries['Notes'].get('1.0', 'end').strip()

            conn = get_conn()
            cur = conn.cursor()
            old_stock = row['stock'] or 0
            stock_diff = stock_new - old_stock
            try:
                cur.execute('''
                    UPDATE products SET sku=?, name=?, supplier_id=?, price=?, stock=?, min_stock=?, notes=? WHERE id=?
                ''', (sku, name, supplier_id, price, stock_new, min_stock_new, notes, pid))
                if stock_diff != 0:
                    movement_type = 'IN' if stock_diff > 0 else 'OUT'
                    add_stock_movement(cur, pid, movement_type, abs(stock_diff), 'MANUAL', None, 'Stock adjustment via edit')
                conn.commit()
                messagebox.showinfo('Saved', 'Product updated')
                win.destroy()
                self.show_products()
            except sqlite3.IntegrityError as e:
                conn.rollback()
                messagebox.showerror('Error', f'Failed to update product: {e}')
            finally:
                conn.close()

        btn_frame = tk.Frame(win, bg=COLORS['bg_medium'])
        btn_frame.grid(row=row_idx+1, column=0, columnspan=2, pady=20)
        tk.Button(btn_frame, text='💾 Save Changes', command=save,
                  bg=COLORS['highlight'], fg=COLORS['text_white'],
                  font=('Segoe UI', 11, 'bold'), padx=20, pady=8,
                  activebackground=COLORS['accent']).pack()

    def delete_selected_product(self, tree):
        sel = tree.selection()
        if not sel:
            messagebox.showwarning('Select', 'Select a product to delete')
            return
        pid = tree.item(sel[0])['values'][0]
        pname = tree.item(sel[0])['values'][2]
        if not messagebox.askyesno('Confirm', f'Delete "{pname}"? This will remove stock movement history for this product.'):
            return
        conn = get_conn()
        cur = conn.cursor()
        try:
            cur.execute('DELETE FROM products WHERE id=?', (pid,))
            conn.commit()
            messagebox.showinfo('Deleted', 'Product deleted')
            self.show_products()
        except sqlite3.Error as e:
            conn.rollback()
            messagebox.showerror('Error', f'Failed to delete: {e}')
        finally:
            conn.close()

    # ----- Issuance / Sales -----
    def show_issuance(self):
        self.clear_content()
        
        # Header
        header = ttk.Frame(self.content, style='Content.TFrame')
        header.pack(fill='x', padx=30, pady=(25, 5))
        ttk.Label(header, text='Sales / Issuance', style='Title.TLabel').pack(anchor='w')
        ttk.Label(header, text='Record sales from the Business → Customer', style='Subtitle.TLabel').pack(anchor='w')
        
        toolbar = ttk.Frame(self.content, style='Content.TFrame')
        toolbar.pack(fill='x', pady=15, padx=30)
        ttk.Button(toolbar, text='📝 Record Sale', command=self.record_sale_dialog).pack(side='left', padx=(0, 10))
        ttk.Button(toolbar, text='🧾 View Receipt', command=lambda: self.view_sale_receipt(tree)).pack(side='left', padx=(0, 10))
        ttk.Button(toolbar, text='🔄 Refresh', command=self.show_issuance).pack(side='left')

        # Tree container
        tree_frame = ttk.Frame(self.content, style='Content.TFrame')
        tree_frame.pack(fill='both', expand=True, padx=30, pady=(0, 20))

        columns = ('id', 'product', 'qty', 'price', 'total', 'customer', 'created_at')
        tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=20)
        for c in columns:
            tree.heading(c, text=c.replace('_', ' ').title())
            tree.column(c, width=120 if c != 'product' else 240)
        tree.pack(fill='both', expand=True, side='left')

        scrollbar = ttk.Scrollbar(tree_frame, orient='vertical', command=tree.yview)
        scrollbar.pack(side='left', fill='y')
        tree.configure(yscrollcommand=scrollbar.set)

        conn = get_conn()
        cur = conn.cursor()
        cur.execute('''
            SELECT s.id, p.name product, s.qty, s.price, s.total, s.customer_name, s.created_at
            FROM sales s JOIN products p ON s.product_id = p.id
            ORDER BY s.created_at DESC
        ''')
        for r in cur.fetchall():
            tree.insert('', 'end', values=(r['id'], r['product'], r['qty'], f"₱{r['price']:.2f}", f"₱{r['total']:.2f}", r['customer_name'] or '', r['created_at']))
        conn.close()

    def view_sale_receipt(self, tree):
        """View receipt for a selected sale"""
        sel = tree.selection()
        if not sel:
            messagebox.showwarning('Select', 'Select a sale to view receipt')
            return
        sale_id = tree.item(sel[0])['values'][0]
        self.show_sale_receipt_window(sale_id)

    def show_sale_receipt_window(self, sale_id):
        """Display sale receipt window (Ours → Customer)"""
        conn = get_conn()
        cur = conn.cursor()
        cur.execute('''
            SELECT s.*, p.name product_name, p.sku
            FROM sales s JOIN products p ON s.product_id = p.id
            WHERE s.id = ?
        ''', (sale_id,))
        sale = cur.fetchone()
        conn.close()
        
        if not sale:
            messagebox.showerror('Error', 'Sale not found')
            return

        win = tk.Toplevel(self)
        win.title(f'Sales Receipt #{sale_id}')
        win.geometry('450x600')
        win.configure(bg=COLORS['text_white'])
        win.resizable(False, False)

        # Receipt content frame
        receipt = tk.Frame(win, bg=COLORS['text_white'], padx=30, pady=20)
        receipt.pack(fill='both', expand=True)

        # Header
        tk.Label(receipt, text='═' * 40, bg=COLORS['text_white'], fg=COLORS['bg_dark'],
                 font=('Courier New', 10)).pack()
        tk.Label(receipt, text='SALES RECEIPT', bg=COLORS['text_white'], fg=COLORS['bg_dark'],
                 font=('Courier New', 16, 'bold')).pack(pady=5)
        tk.Label(receipt, text='TrackWise Inventory System', bg=COLORS['text_white'], fg=COLORS['accent'],
                 font=('Courier New', 10)).pack()
        tk.Label(receipt, text='═' * 40, bg=COLORS['text_white'], fg=COLORS['bg_dark'],
                 font=('Courier New', 10)).pack()

        # Transaction info
        tk.Label(receipt, text=f'Receipt #: RCP-SALE-{sale_id:05d}', bg=COLORS['text_white'], fg=COLORS['bg_dark'],
                 font=('Courier New', 10), anchor='w').pack(fill='x', pady=(15, 2))
        tk.Label(receipt, text=f'Date: {sale["created_at"]}', bg=COLORS['text_white'], fg=COLORS['bg_dark'],
                 font=('Courier New', 10), anchor='w').pack(fill='x', pady=2)

        # From/To section
        tk.Label(receipt, text='─' * 40, bg=COLORS['text_white'], fg=COLORS['accent'],
                 font=('Courier New', 10)).pack(pady=10)
        
        tk.Label(receipt, text='FROM:', bg=COLORS['text_white'], fg=COLORS['highlight'],
                 font=('Courier New', 10, 'bold'), anchor='w').pack(fill='x')
        tk.Label(receipt, text='  Our Business (TrackWise)', bg=COLORS['text_white'], fg=COLORS['bg_dark'],
                 font=('Courier New', 10), anchor='w').pack(fill='x')
        
        tk.Label(receipt, text='TO:', bg=COLORS['text_white'], fg=COLORS['highlight'],
                 font=('Courier New', 10, 'bold'), anchor='w').pack(fill='x', pady=(10, 0))
        customer = sale['customer_name'] or 'Walk-in Customer'
        tk.Label(receipt, text=f'  {customer}', bg=COLORS['text_white'], fg=COLORS['bg_dark'],
                 font=('Courier New', 10), anchor='w').pack(fill='x')
        tk.Label(receipt, text='  (Small Business Customer)', bg=COLORS['text_white'], fg=COLORS['accent'],
                 font=('Courier New', 9, 'italic'), anchor='w').pack(fill='x')

        # Items section
        tk.Label(receipt, text='─' * 40, bg=COLORS['text_white'], fg=COLORS['accent'],
                 font=('Courier New', 10)).pack(pady=10)
        tk.Label(receipt, text='ITEMS:', bg=COLORS['text_white'], fg=COLORS['highlight'],
                 font=('Courier New', 10, 'bold'), anchor='w').pack(fill='x')

        # Item details
        item_frame = tk.Frame(receipt, bg=COLORS['text_white'])
        item_frame.pack(fill='x', pady=5)
        
        tk.Label(item_frame, text=f'  {sale["product_name"]}', bg=COLORS['text_white'], fg=COLORS['bg_dark'],
                 font=('Courier New', 10), anchor='w').pack(fill='x')
        if sale['sku']:
            tk.Label(item_frame, text=f'  SKU: {sale["sku"]}', bg=COLORS['text_white'], fg=COLORS['accent'],
                     font=('Courier New', 9), anchor='w').pack(fill='x')
        tk.Label(item_frame, text=f'  Qty: {sale["qty"]} x ₱{sale["price"]:.2f}', bg=COLORS['text_white'], fg=COLORS['bg_dark'],
                 font=('Courier New', 10), anchor='w').pack(fill='x')

        # Total section
        tk.Label(receipt, text='═' * 40, bg=COLORS['text_white'], fg=COLORS['bg_dark'],
                 font=('Courier New', 10)).pack(pady=10)
        
        total_frame = tk.Frame(receipt, bg=COLORS['bg_light'], padx=10, pady=10)
        total_frame.pack(fill='x')
        tk.Label(total_frame, text='TOTAL:', bg=COLORS['bg_light'], fg=COLORS['text_white'],
                 font=('Courier New', 12, 'bold'), anchor='w').pack(side='left')
        tk.Label(total_frame, text=f'₱{sale["total"]:.2f}', bg=COLORS['bg_light'], fg=COLORS['text_white'],
                 font=('Courier New', 14, 'bold'), anchor='e').pack(side='right')

        tk.Label(receipt, text='═' * 40, bg=COLORS['text_white'], fg=COLORS['bg_dark'],
                 font=('Courier New', 10)).pack(pady=10)
        
        tk.Label(receipt, text='Thank you for your purchase!', bg=COLORS['text_white'], fg=COLORS['accent'],
                 font=('Courier New', 10, 'italic')).pack()
        tk.Label(receipt, text='TrackWise - Smart Inventory', bg=COLORS['text_white'], fg=COLORS['accent'],
                 font=('Courier New', 9)).pack(pady=5)

        # Print button
        btn_frame = tk.Frame(win, bg=COLORS['text_white'])
        btn_frame.pack(pady=10)
        tk.Button(btn_frame, text='🖨️ Print Receipt', command=lambda: self.print_receipt(win),
                  bg=COLORS['highlight'], fg=COLORS['text_white'],
                  font=('Segoe UI', 10, 'bold'), padx=15, pady=5).pack()

    def record_sale_dialog(self):
        win = tk.Toplevel(self)
        win.title('Record Sale')
        win.geometry('500x380')
        win.configure(bg=COLORS['bg_medium'])
        win.grab_set()

        tk.Label(win, text='Record New Sale', bg=COLORS['bg_medium'], fg=COLORS['text_white'],
                 font=('Segoe UI', 16, 'bold')).grid(row=0, column=0, columnspan=2, pady=(20, 5), padx=20, sticky='w')
        tk.Label(win, text='Our Business → Customer', bg=COLORS['bg_medium'], fg=COLORS['accent'],
                 font=('Segoe UI', 10)).grid(row=1, column=0, columnspan=2, padx=20, sticky='w', pady=(0, 15))

        fields = [('Product ID *', 'pid'), ('Qty *', 'qty'), ('Price (per unit) *', 'price'), ('Customer Name', 'customer')]
        entries = {}
        
        for i, (label, key) in enumerate(fields):
            tk.Label(win, text=label, bg=COLORS['bg_medium'], fg=COLORS['text_light'],
                     font=('Segoe UI', 10)).grid(row=i+2, column=0, sticky='w', padx=20, pady=8)
            e = tk.Entry(win, width=30, bg=COLORS['bg_light'], fg=COLORS['text_white'],
                        insertbackground=COLORS['text_white'], font=('Segoe UI', 10))
            e.grid(row=i+2, column=1, padx=20, pady=8)
            entries[key] = e

        info_label = tk.Label(win, text='', bg=COLORS['bg_medium'], fg=COLORS['highlight'],
                             font=('Segoe UI', 10))
        info_label.grid(row=len(fields)+2, column=0, columnspan=2, pady=5)

        def lookup_product(event=None):
            try:
                pid = int(entries['pid'].get().strip())
            except Exception:
                info_label.config(text='')
                return
            conn = get_conn(); cur = conn.cursor()
            cur.execute('SELECT name, price, stock FROM products WHERE id=?', (pid,))
            r = cur.fetchone()
            conn.close()
            if r:
                entries['price'].delete(0, 'end'); entries['price'].insert(0, str(r['price']))
                info_label.config(text=f"✓ {r['name']} | Stock: {r['stock']}", fg=COLORS['success'])
            else:
                info_label.config(text='✗ Product not found', fg=COLORS['danger'])

        entries['pid'].bind('<KeyRelease>', lookup_product)

        def save():
            try:
                pid = int(entries['pid'].get().strip())
                qty = int(entries['qty'].get().strip())
                price = float(entries['price'].get().strip())
            except Exception:
                messagebox.showerror('Validation', 'Check Product ID, Qty and Price')
                return
            customer = entries['customer'].get().strip() or None
            total = qty * price

            conn = get_conn()
            cur = conn.cursor()
            try:
                cur.execute('SELECT stock FROM products WHERE id=?', (pid,))
                prod = cur.fetchone()
                if not prod:
                    messagebox.showerror('Not found', 'Product not found')
                    return

                current_stock = prod['stock'] or 0
                if current_stock < qty:
                    if not messagebox.askyesno('Insufficient stock',
                                               f"Stock ({current_stock}) is less than sale qty ({qty}).\nAllow sale and permit negative stock?"):
                        return

                created = now()
                try:
                    cur.execute('BEGIN')
                    cur.execute('''
                        INSERT INTO sales (product_id, qty, price, total, customer_name, created_at)
                        VALUES (?, ?, ?, ?, ?, ?)
                    ''', (pid, qty, price, total, customer, created))
                    sale_id = cur.lastrowid
                    cur.execute('UPDATE products SET stock = stock - ? WHERE id=?', (qty, pid))
                    add_stock_movement(cur, pid, 'OUT', qty, 'SALE', sale_id, f"Sale to {customer or 'customer'}")
                    conn.commit()
                except Exception as ex_tx:
                    conn.rollback()
                    raise ex_tx

                win.destroy()
                # Show receipt after sale
                if messagebox.askyesno('Sale Recorded', f'Sale recorded!\nTotal: ₱{total:.2f}\n\nView receipt?'):
                    self.show_sale_receipt_window(sale_id)
                self.show_issuance()
            except sqlite3.Error as e:
                messagebox.showerror('Error', f'Failed to record sale: {e}')
            finally:
                conn.close()

        btn_frame = tk.Frame(win, bg=COLORS['bg_medium'])
        btn_frame.grid(row=len(fields)+3, column=0, columnspan=2, pady=20)
        tk.Button(btn_frame, text='💾 Record Sale', command=save,
                  bg=COLORS['highlight'], fg=COLORS['text_white'],
                  font=('Segoe UI', 11, 'bold'), padx=20, pady=8,
                  activebackground=COLORS['accent']).pack()

    # ----- Purchase Orders -----
    def show_purchase_orders(self):
        self.clear_content()
        
        # Header
        header = ttk.Frame(self.content, style='Content.TFrame')
        header.pack(fill='x', padx=30, pady=(25, 5))
        ttk.Label(header, text='Purchase Orders', style='Title.TLabel').pack(anchor='w')
        ttk.Label(header, text='Manage orders from Vendor/Supplier → Business', style='Subtitle.TLabel').pack(anchor='w')
        
        toolbar = ttk.Frame(self.content, style='Content.TFrame')
        toolbar.pack(fill='x', pady=15, padx=30)
        ttk.Button(toolbar, text='📝 Create P.O', command=self.create_po_dialog).pack(side='left', padx=(0, 10))
        ttk.Button(toolbar, text='✅ Approve', command=lambda: self.approve_po(tree)).pack(side='left', padx=(0, 10))
        ttk.Button(toolbar, text='📦 Mark Received', command=lambda: self.receive_po(tree)).pack(side='left', padx=(0, 10))
        ttk.Button(toolbar, text='🧾 View Receipt', command=lambda: self.view_po_receipt(tree)).pack(side='left', padx=(0, 10))
        ttk.Button(toolbar, text='🔄 Refresh', command=self.show_purchase_orders).pack(side='left')

        # Tree container
        tree_frame = ttk.Frame(self.content, style='Content.TFrame')
        tree_frame.pack(fill='both', expand=True, padx=30, pady=(0, 20))

        columns = ('id', 'supplier', 'status', 'total', 'created_at', 'approved_at', 'received_at')
        tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=18)
        for c in columns:
            tree.heading(c, text=c.replace('_', ' ').title())
            tree.column(c, width=120 if c not in ('supplier','total') else 160)
        tree.pack(fill='both', expand=True, side='left')

        scrollbar = ttk.Scrollbar(tree_frame, orient='vertical', command=tree.yview)
        scrollbar.pack(side='left', fill='y')
        tree.configure(yscrollcommand=scrollbar.set)

        conn = get_conn(); cur = conn.cursor()
        cur.execute('''
            SELECT po.id, s.name supplier, po.status, po.total_amount, po.created_at, po.approved_at, po.received_at
            FROM purchase_orders po LEFT JOIN suppliers s ON po.supplier_id = s.id
            ORDER BY po.created_at DESC
        ''')
        for r in cur.fetchall():
            status = r['status']
            tree.insert('', 'end', values=(r['id'], r['supplier'] or '', status, f"₱{(r['total_amount'] or 0):.2f}", r['created_at'] or '', r['approved_at'] or '', r['received_at'] or ''), tags=(status,))
        
        tree.tag_configure('Pending', foreground=COLORS['warning'])
        tree.tag_configure('Approved', foreground=COLORS['highlight'])
        tree.tag_configure('Received', foreground=COLORS['success'])
        conn.close()

    def view_po_receipt(self, tree):
        """View receipt for a selected purchase order"""
        sel = tree.selection()
        if not sel:
            messagebox.showwarning('Select', 'Select a P.O to view receipt')
            return
        po_id = tree.item(sel[0])['values'][0]
        self.show_po_receipt_window(po_id)

    def show_po_receipt_window(self, po_id):
        """Display purchase order receipt window (Vendor → Ours)"""
        conn = get_conn()
        cur = conn.cursor()
        cur.execute('''
            SELECT po.*, s.name supplier_name, s.contact supplier_contact, s.address supplier_address
            FROM purchase_orders po LEFT JOIN suppliers s ON po.supplier_id = s.id
            WHERE po.id = ?
        ''', (po_id,))
        po = cur.fetchone()
        
        if not po:
            conn.close()
            messagebox.showerror('Error', 'Purchase order not found')
            return
        
        # Get PO items
        cur.execute('''
            SELECT pi.*, p.name product_name, p.sku
            FROM po_items pi JOIN products p ON pi.product_id = p.id
            WHERE pi.po_id = ?
        ''', (po_id,))
        items = cur.fetchall()
        conn.close()

        win = tk.Toplevel(self)
        win.title(f'Purchase Order Receipt #{po_id}')
        win.geometry('500x700')
        win.configure(bg=COLORS['text_white'])
        win.resizable(False, False)

        # Scrollable canvas
        canvas = tk.Canvas(win, bg=COLORS['text_white'], highlightthickness=0)
        scrollbar = ttk.Scrollbar(win, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg=COLORS['text_white'])

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        # Receipt content
        receipt = tk.Frame(scrollable_frame, bg=COLORS['text_white'], padx=30, pady=20)
        receipt.pack(fill='both', expand=True)

        # Header
        tk.Label(receipt, text='═' * 45, bg=COLORS['text_white'], fg=COLORS['bg_dark'],
                 font=('Courier New', 10)).pack()
        tk.Label(receipt, text='PURCHASE ORDER RECEIPT', bg=COLORS['text_white'], fg=COLORS['bg_dark'],
                 font=('Courier New', 16, 'bold')).pack(pady=5)
        tk.Label(receipt, text='TrackWise Inventory System', bg=COLORS['text_white'], fg=COLORS['accent'],
                 font=('Courier New', 10)).pack()
        tk.Label(receipt, text='═' * 45, bg=COLORS['text_white'], fg=COLORS['bg_dark'],
                 font=('Courier New', 10)).pack()

        # PO info
        tk.Label(receipt, text=f'P.O #: {po_id:05d}', bg=COLORS['text_white'], fg=COLORS['bg_dark'],
                 font=('Courier New', 10), anchor='w').pack(fill='x', pady=(15, 2))
        tk.Label(receipt, text=f'Status: {po["status"]}', bg=COLORS['text_white'], 
                 fg=COLORS['success'] if po['status']=='Received' else COLORS['warning'],
                 font=('Courier New', 10, 'bold'), anchor='w').pack(fill='x', pady=2)
        tk.Label(receipt, text=f'Created: {po["created_at"]}', bg=COLORS['text_white'], fg=COLORS['bg_dark'],
                 font=('Courier New', 10), anchor='w').pack(fill='x', pady=2)
        if po['approved_at']:
            tk.Label(receipt, text=f'Approved: {po["approved_at"]}', bg=COLORS['text_white'], fg=COLORS['bg_dark'],
                     font=('Courier New', 10), anchor='w').pack(fill='x', pady=2)
        if po['received_at']:
            tk.Label(receipt, text=f'Received: {po["received_at"]}', bg=COLORS['text_white'], fg=COLORS['bg_dark'],
                     font=('Courier New', 10), anchor='w').pack(fill='x', pady=2)

        # From/To section
        tk.Label(receipt, text='─' * 45, bg=COLORS['text_white'], fg=COLORS['accent'],
                 font=('Courier New', 10)).pack(pady=10)
        
        tk.Label(receipt, text='FROM (VENDOR/SUPPLIER):', bg=COLORS['text_white'], fg=COLORS['highlight'],
                 font=('Courier New', 10, 'bold'), anchor='w').pack(fill='x')
        supplier_name = po['supplier_name'] or 'Unknown Supplier'
        tk.Label(receipt, text=f'  {supplier_name}', bg=COLORS['text_white'], fg=COLORS['bg_dark'],
                 font=('Courier New', 10), anchor='w').pack(fill='x')
        if po['supplier_contact']:
            tk.Label(receipt, text=f'  📞 {po["supplier_contact"]}', bg=COLORS['text_white'], fg=COLORS['accent'],
                     font=('Courier New', 9), anchor='w').pack(fill='x')
        if po['supplier_address']:
            tk.Label(receipt, text=f'  📍 {po["supplier_address"]}', bg=COLORS['text_white'], fg=COLORS['accent'],
                     font=('Courier New', 9), anchor='w').pack(fill='x')
        
        tk.Label(receipt, text='TO (OUR BUSINESS):', bg=COLORS['text_white'], fg=COLORS['highlight'],
                 font=('Courier New', 10, 'bold'), anchor='w').pack(fill='x', pady=(10, 0))
        tk.Label(receipt, text='  TrackWise Inventory', bg=COLORS['text_white'], fg=COLORS['bg_dark'],
                 font=('Courier New', 10), anchor='w').pack(fill='x')
        tk.Label(receipt, text='  (Receiving Department)', bg=COLORS['text_white'], fg=COLORS['accent'],
                 font=('Courier New', 9, 'italic'), anchor='w').pack(fill='x')

        # Items section
        tk.Label(receipt, text='─' * 45, bg=COLORS['text_white'], fg=COLORS['accent'],
                 font=('Courier New', 10)).pack(pady=10)
        tk.Label(receipt, text='ORDER ITEMS:', bg=COLORS['text_white'], fg=COLORS['highlight'],
                 font=('Courier New', 10, 'bold'), anchor='w').pack(fill='x')

        # Items list
        for item in items:
            item_frame = tk.Frame(receipt, bg=COLORS['text_white'])
            item_frame.pack(fill='x', pady=5, padx=10)
            
            tk.Label(item_frame, text=f'• {item["product_name"]}', bg=COLORS['text_white'], fg=COLORS['bg_dark'],
                     font=('Courier New', 10), anchor='w').pack(fill='x')
            if item['sku']:
                tk.Label(item_frame, text=f'  SKU: {item["sku"]}', bg=COLORS['text_white'], fg=COLORS['accent'],
                         font=('Courier New', 9), anchor='w').pack(fill='x')
            subtotal = item['qty'] * item['price']
            tk.Label(item_frame, text=f'  {item["qty"]} x ₱{item["price"]:.2f} = ₱{subtotal:.2f}', 
                     bg=COLORS['text_white'], fg=COLORS['bg_dark'],
                     font=('Courier New', 10), anchor='w').pack(fill='x')

        # Total section
        tk.Label(receipt, text='═' * 45, bg=COLORS['text_white'], fg=COLORS['bg_dark'],
                 font=('Courier New', 10)).pack(pady=10)
        
        total_frame = tk.Frame(receipt, bg=COLORS['bg_light'], padx=10, pady=10)
        total_frame.pack(fill='x')
        tk.Label(total_frame, text='TOTAL:', bg=COLORS['bg_light'], fg=COLORS['text_white'],
                 font=('Courier New', 12, 'bold'), anchor='w').pack(side='left')
        tk.Label(total_frame, text=f'₱{po["total_amount"]:.2f}', bg=COLORS['bg_light'], fg=COLORS['text_white'],
                 font=('Courier New', 14, 'bold'), anchor='e').pack(side='right')

        tk.Label(receipt, text='═' * 45, bg=COLORS['text_white'], fg=COLORS['bg_dark'],
                 font=('Courier New', 10)).pack(pady=10)

        if po['notes']:
            tk.Label(receipt, text='Notes:', bg=COLORS['text_white'], fg=COLORS['accent'],
                     font=('Courier New', 10, 'bold'), anchor='w').pack(fill='x')
            tk.Label(receipt, text=po['notes'], bg=COLORS['text_white'], fg=COLORS['bg_dark'],
                     font=('Courier New', 9), anchor='w', wraplength=400, justify='left').pack(fill='x', pady=5)
        
        tk.Label(receipt, text='TrackWise - Smart Inventory', bg=COLORS['text_white'], fg=COLORS['accent'],
                 font=('Courier New', 9)).pack(pady=10)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Print button at bottom
        btn_frame = tk.Frame(win, bg=COLORS['text_white'])
        btn_frame.pack(pady=10)
        tk.Button(btn_frame, text='🖨️ Print Receipt', command=lambda: self.print_receipt(win),
                  bg=COLORS['highlight'], fg=COLORS['text_white'],
                  font=('Segoe UI', 10, 'bold'), padx=15, pady=5).pack()

    def print_receipt(self, window):
        """Simple print function - just shows a message for now"""
        messagebox.showinfo('Print', 'To print, use your system\'s screenshot or print screen function.\n\nFuture version will support direct printing.')

    def create_po_dialog(self):
        win = tk.Toplevel(self)
        win.title('Create Purchase Order')
        win.geometry('750x580')
        win.configure(bg=COLORS['bg_medium'])
        win.grab_set()

        tk.Label(win, text='Create Purchase Order', bg=COLORS['bg_medium'], fg=COLORS['text_white'],
                 font=('Segoe UI', 16, 'bold')).grid(row=0, column=0, columnspan=3, pady=(20, 5), padx=20, sticky='w')
        tk.Label(win, text='Vendor/Supplier → Our Business', bg=COLORS['bg_medium'], fg=COLORS['accent'],
                 font=('Segoe UI', 10)).grid(row=1, column=0, columnspan=3, padx=20, sticky='w', pady=(0, 15))

        tk.Label(win, text='Supplier ID *', bg=COLORS['bg_medium'], fg=COLORS['text_light'],
                 font=('Segoe UI', 10)).grid(row=2, column=0, sticky='w', padx=20, pady=6)
        sup_entry = tk.Entry(win, width=30, bg=COLORS['bg_light'], fg=COLORS['text_white'],
                            insertbackground=COLORS['text_white'], font=('Segoe UI', 10))
        sup_entry.grid(row=2, column=1, padx=8, pady=6)
        supplier_info = tk.Label(win, text='', bg=COLORS['bg_medium'], fg=COLORS['highlight'],
                                font=('Segoe UI', 10))
        supplier_info.grid(row=2, column=2, padx=8, pady=6)

        def check_supplier(event=None):
            sid = sup_entry.get().strip()
            if not sid:
                supplier_info.config(text='')
                return
            conn = get_conn(); cur = conn.cursor()
            cur.execute('SELECT name FROM suppliers WHERE id=?', (sid,))
            r = cur.fetchone(); conn.close()
            if r:
                supplier_info.config(text=f"✓ {r['name']}", fg=COLORS['success'])
            else:
                supplier_info.config(text='✗ Not found', fg=COLORS['danger'])
        sup_entry.bind('<KeyRelease>', check_supplier)

        tk.Label(win, text='Notes', bg=COLORS['bg_medium'], fg=COLORS['text_light'],
                 font=('Segoe UI', 10)).grid(row=3, column=0, sticky='nw', padx=20, pady=6)
        notes_text = tk.Text(win, width=55, height=3, bg=COLORS['bg_light'], fg=COLORS['text_white'],
                            insertbackground=COLORS['text_white'], font=('Segoe UI', 10))
        notes_text.grid(row=3, column=1, columnspan=2, padx=8, pady=6)

        # Items tree
        columns = ('product_id', 'name', 'qty', 'price', 'subtotal')
        items_tree = ttk.Treeview(win, columns=columns, show='headings', height=10)
        for c in columns:
            items_tree.heading(c, text=c.replace('_',' ').title())
            items_tree.column(c, width=100 if c not in ('name','subtotal') else 200)
        items_tree.grid(row=5, column=0, columnspan=3, padx=20, pady=6, sticky='nsew')

        def add_item():
            pid = simpledialog.askinteger('Product ID', 'Enter Product ID')
            if not pid: return
            qty = simpledialog.askinteger('Qty', 'Enter quantity', minvalue=1, initialvalue=1)
            if not qty: return
            conn = get_conn(); cur = conn.cursor()
            cur.execute('SELECT name, price FROM products WHERE id=?', (pid,))
            r = cur.fetchone(); conn.close()
            if not r:
                messagebox.showerror('Not found', 'Product not found')
                return
            subtotal = (r['price'] or 0) * qty
            items_tree.insert('', 'end', values=(pid, r['name'], qty, f"{r['price']:.2f}", f"₱{subtotal:.2f}"))
            update_total_label()

        def remove_item():
            sel = items_tree.selection()
            if not sel: return
            items_tree.delete(sel[0])
            update_total_label()

        btnf = tk.Frame(win, bg=COLORS['bg_medium']); btnf.grid(row=4, column=0, columnspan=3, sticky='w', padx=20, pady=8)
        tk.Button(btnf, text='➕ Add Item', command=add_item, bg=COLORS['highlight'], fg=COLORS['text_white'],
                  font=('Segoe UI', 10), padx=10, pady=3).pack(side='left')
        tk.Button(btnf, text='➖ Remove', command=remove_item, bg=COLORS['danger'], fg=COLORS['text_white'],
                  font=('Segoe UI', 10), padx=10, pady=3).pack(side='left', padx=10)

        total_label = tk.Label(win, text='Total: ₱0.00', bg=COLORS['bg_medium'], fg=COLORS['text_white'],
                              font=('Segoe UI', 14, 'bold'))
        total_label.grid(row=6, column=0, columnspan=3, sticky='e', padx=20, pady=10)

        def update_total_label():
            total = 0.0
            for iid in items_tree.get_children():
                vals = items_tree.item(iid)['values']
                subtotal = vals[4]
                if isinstance(subtotal, str):
                    subtotal = subtotal.replace('₱','').replace(',','')
                try:
                    total += float(subtotal)
                except Exception:
                    pass
            total_label.config(text=f"Total: ₱{total:,.2f}")

        def save_po():
            sid = sup_entry.get().strip()
            if not sid:
                messagebox.showerror('Validation', 'Supplier ID required')
                return
            items = [items_tree.item(i)['values'] for i in items_tree.get_children()]
            if not items:
                messagebox.showerror('Validation', 'Add at least one item')
                return
            notes = notes_text.get('1.0','end').strip()
            created = now()
            total_amount = 0.0
            for it in items:
                qty = int(it[2])
                price = float(str(it[3]).replace(',',''))
                total_amount += qty * price
            conn = get_conn(); cur = conn.cursor()
            try:
                cur.execute('BEGIN')
                cur.execute('INSERT INTO purchase_orders (supplier_id, status, total_amount, created_at, notes) VALUES (?, ?, ?, ?, ?)',
                            (sid, 'Pending', total_amount, created, notes))
                po_id = cur.lastrowid
                for pid, name, qty, price_str, _ in items:
                    price = float(str(price_str).replace(',',''))
                    cur.execute('INSERT INTO po_items (po_id, product_id, qty, price) VALUES (?, ?, ?, ?)', (po_id, pid, qty, price))
                conn.commit()
                win.destroy()
                if messagebox.askyesno('P.O Created', f'P.O #{po_id} created!\n\nView receipt?'):
                    self.show_po_receipt_window(po_id)
                self.show_purchase_orders()
            except sqlite3.Error as e:
                conn.rollback()
                messagebox.showerror('Error', f'Failed to create P.O: {e}')
            finally:
                conn.close()

        btn_frame = tk.Frame(win, bg=COLORS['bg_medium'])
        btn_frame.grid(row=7, column=0, columnspan=3, pady=15)
        tk.Button(btn_frame, text='💾 Save P.O', command=save_po,
                  bg=COLORS['highlight'], fg=COLORS['text_white'],
                  font=('Segoe UI', 11, 'bold'), padx=20, pady=8,
                  activebackground=COLORS['accent']).pack()

    def approve_po(self, tree_ref):
        sel = tree_ref.selection()
        if not sel:
            messagebox.showwarning('Select', 'Select a P.O to approve')
            return
        po_id = tree_ref.item(sel[0])['values'][0]
        conn = get_conn(); cur = conn.cursor()
        cur.execute('SELECT status FROM purchase_orders WHERE id=?', (po_id,))
        r = cur.fetchone()
        if not r:
            messagebox.showerror('Not found', 'P.O not found'); conn.close(); return
        if r['status'] != 'Pending':
            messagebox.showinfo('Info', 'P.O not pending'); conn.close(); return
        approved = now()
        try:
            cur.execute('UPDATE purchase_orders SET status=?, approved_at=? WHERE id=?', ('Approved', approved, po_id))
            conn.commit()
            messagebox.showinfo('Approved', f'P.O #{po_id} approved')
            self.show_purchase_orders()
        except sqlite3.Error as e:
            conn.rollback()
            messagebox.showerror('Error', f'Failed to approve: {e}')
        finally:
            conn.close()

    def receive_po(self, tree_ref):
        sel = tree_ref.selection()
        if not sel:
            messagebox.showwarning('Select', 'Select a P.O to mark received')
            return
        po_id = tree_ref.item(sel[0])['values'][0]
        conn = get_conn(); cur = conn.cursor()
        cur.execute('SELECT status FROM purchase_orders WHERE id=?', (po_id,))
        r = cur.fetchone()
        if not r:
            messagebox.showerror('Not found', 'P.O not found'); conn.close(); return
        if r['status'] == 'Received':
            messagebox.showinfo('Info', 'P.O already received'); conn.close(); return

        # confirm
        if not messagebox.askyesno('Confirm', f'Receive P.O #{po_id}? This will add items to inventory.'):
            conn.close(); return

        try:
            cur.execute('BEGIN')
            cur.execute('SELECT product_id, qty FROM po_items WHERE po_id=?', (po_id,))
            items = cur.fetchall()
            for it in items:
                cur.execute('UPDATE products SET stock = stock + ? WHERE id=?', (it['qty'], it['product_id']))
                add_stock_movement(cur, it['product_id'], 'IN', it['qty'], 'PO', po_id, f'From P.O #{po_id}')
            received = now()
            cur.execute('UPDATE purchase_orders SET status=?, received_at=? WHERE id=?', ('Received', received, po_id))
            conn.commit()
            
            if messagebox.askyesno('Received', f'P.O #{po_id} received and inventory updated!\n\nView receipt?'):
                self.show_po_receipt_window(po_id)
            self.show_purchase_orders()
        except sqlite3.Error as e:
            conn.rollback()
            messagebox.showerror('Error', f'Failed to receive P.O: {e}')
        finally:
            conn.close()

    # ----- Stock Movements / Reports -----
    def show_stock_movements(self):
        self.clear_content()
        
        # Header
        header = ttk.Frame(self.content, style='Content.TFrame')
        header.pack(fill='x', padx=30, pady=(25, 5))
        ttk.Label(header, text='Stock Movements', style='Title.TLabel').pack(anchor='w')
        ttk.Label(header, text='Track all inventory changes', style='Subtitle.TLabel').pack(anchor='w')
        
        toolbar = ttk.Frame(self.content, style='Content.TFrame')
        toolbar.pack(fill='x', pady=15, padx=30)
        ttk.Label(toolbar, text='Filter:').pack(side='left', padx=4)
        filter_var = tk.StringVar(value='All')
        cb = ttk.Combobox(toolbar, values=['All','IN','OUT','ADJUSTMENT'], width=12, textvariable=filter_var, state='readonly')
        cb.pack(side='left')
        ttk.Button(toolbar, text='🔄 Refresh', command=self.show_stock_movements).pack(side='left', padx=10)

        # Tree container
        tree_frame = ttk.Frame(self.content, style='Content.TFrame')
        tree_frame.pack(fill='both', expand=True, padx=30, pady=(0, 20))

        cols = ('id', 'product', 'type', 'qty', 'ref', 'notes', 'date')
        tree = ttk.Treeview(tree_frame, columns=cols, show='headings', height=20)
        for c in cols:
            tree.heading(c, text=c.title())
            tree.column(c, width=100 if c!='notes' else 280)
        tree.pack(fill='both', expand=True, side='left')

        sb = ttk.Scrollbar(tree_frame, orient='vertical', command=tree.yview)
        sb.pack(side='left', fill='y')
        tree.configure(yscrollcommand=sb.set)

        def load_movements(*args):
            tree.delete(*tree.get_children())
            conn = get_conn(); cur = conn.cursor()
            where = ''
            params = ()
            if filter_var.get() != 'All':
                where = 'WHERE movement_type = ?'
                params = (filter_var.get(),)
            cur.execute(f'''
                SELECT sm.id, p.name product, sm.movement_type, sm.quantity, sm.reference_type || ' #' || COALESCE(sm.reference_id, '') ref, sm.notes, sm.created_at
                FROM stock_movements sm JOIN products p ON sm.product_id = p.id
                {where}
                ORDER BY sm.created_at DESC
            ''', params)
            for r in cur.fetchall():
                move_type = r['movement_type']
                tree.insert('', 'end', values=(r['id'], r['product'], move_type, r['quantity'], r['ref'], r['notes'] or '', r['created_at']), tags=(move_type,))
            
            tree.tag_configure('IN', foreground=COLORS['success'])
            tree.tag_configure('OUT', foreground=COLORS['danger'])
            tree.tag_configure('ADJUSTMENT', foreground=COLORS['warning'])
            conn.close()
        
        cb.bind('<<ComboboxSelected>>', load_movements)
        load_movements()

# ---------- Run ----------
if __name__ == '__main__':
    app = InventoryApp()
    app.mainloop()
