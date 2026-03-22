import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from config import COLORS
from database import get_conn, add_stock_movement
from utils import now

class SalesView:
    """Sales/Issuance management view (Ours → Customer)"""
    
    def __init__(self, app):
        self.app = app
        self.content = app.content
    
    def show(self):
        self.app.clear_content()
        
        # Header
        header = ttk.Frame(self.content, style='Content.TFrame')
        header.pack(fill='x', padx=30, pady=(25, 5))
        ttk.Label(header, text='Sales / Issuance', style='Title.TLabel').pack(anchor='w')
        ttk.Label(header, text='Record sales from Our Business → Customer', style='Subtitle.TLabel').pack(anchor='w')
        
        toolbar = ttk.Frame(self.content, style='Content.TFrame')
        toolbar.pack(fill='x', pady=15, padx=30)
        ttk.Button(toolbar, text='📝 Record Sale', command=self.record_sale_dialog).pack(side='left', padx=(0, 10))
        ttk.Button(toolbar, text='🧾 View Receipt', command=lambda: self.view_sale_receipt(tree)).pack(side='left', padx=(0, 10))
        ttk.Button(toolbar, text='🔄 Refresh', command=self.show).pack(side='left')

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

        win = tk.Toplevel(self.app)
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

    def print_receipt(self, window):
        """Simple print function"""
        messagebox.showinfo('Print', 'To print, use your system\'s screenshot or print screen function.\n\nFuture version will support direct printing.')

    def record_sale_dialog(self):
        win = tk.Toplevel(self.app)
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
                if messagebox.askyesno('Sale Recorded', f'Sale recorded!\nTotal: ₱{total:.2f}\n\nView receipt?'):
                    self.show_sale_receipt_window(sale_id)
                self.show()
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

