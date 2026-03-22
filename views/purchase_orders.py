import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import sqlite3
from config import COLORS
from database import get_conn, add_stock_movement
from utils import now

class PurchaseOrdersView:
    """Purchase Orders management view (Vendor → Ours)"""
    
    def __init__(self, app):
        self.app = app
        self.content = app.content
    
    def show(self):
        self.app.clear_content()
        
        # Header
        header = ttk.Frame(self.content, style='Content.TFrame')
        header.pack(fill='x', padx=30, pady=(25, 5))
        ttk.Label(header, text='Purchase Orders', style='Title.TLabel').pack(anchor='w')
        ttk.Label(header, text='Manage orders from Vendor/Supplier → Our Business', style='Subtitle.TLabel').pack(anchor='w')
        
        toolbar = ttk.Frame(self.content, style='Content.TFrame')
        toolbar.pack(fill='x', pady=15, padx=30)
        ttk.Button(toolbar, text='📝 Create P.O', command=self.create_po_dialog).pack(side='left', padx=(0, 10))
        ttk.Button(toolbar, text='✅ Approve', command=lambda: self.approve_po(tree)).pack(side='left', padx=(0, 10))
        ttk.Button(toolbar, text='📦 Mark Received', command=lambda: self.receive_po(tree)).pack(side='left', padx=(0, 10))
        ttk.Button(toolbar, text='🧾 View Receipt', command=lambda: self.view_po_receipt(tree)).pack(side='left', padx=(0, 10))
        ttk.Button(toolbar, text='🔄 Refresh', command=self.show).pack(side='left')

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
        
        cur.execute('''
            SELECT pi.*, p.name product_name, p.sku
            FROM po_items pi JOIN products p ON pi.product_id = p.id
            WHERE pi.po_id = ?
        ''', (po_id,))
        items = cur.fetchall()
        conn.close()

        win = tk.Toplevel(self.app)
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

        btn_frame = tk.Frame(win, bg=COLORS['text_white'])
        btn_frame.pack(pady=10)
        tk.Button(btn_frame, text='🖨️ Print Receipt', command=lambda: self.print_receipt(win),
                  bg=COLORS['highlight'], fg=COLORS['text_white'],
                  font=('Segoe UI', 10, 'bold'), padx=15, pady=5).pack()

    def print_receipt(self, window):
        """Simple print function"""
        messagebox.showinfo('Print', 'To print, use your system\'s screenshot or print screen function.\n\nFuture version will support direct printing.')

    def create_po_dialog(self):
        win = tk.Toplevel(self.app)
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
                self.show()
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
            self.show()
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
            self.show()
        except sqlite3.Error as e:
            conn.rollback()
            messagebox.showerror('Error', f'Failed to receive P.O: {e}')
        finally:
            conn.close()

