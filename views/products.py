import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from config import COLORS
from database import get_conn, add_stock_movement
from utils import now

class ProductsView:
    """Products management view"""
    
    def __init__(self, app):
        self.app = app
        self.content = app.content
    
    def show(self):
        self.app.clear_content()
        
        # Header
        header = ttk.Frame(self.content, style='Content.TFrame')
        header.pack(fill='x', padx=30, pady=(25, 5))
        ttk.Label(header, text='Products', style='Title.TLabel').pack(anchor='w')
        ttk.Label(header, text='Manage your product inventory', style='Subtitle.TLabel').pack(anchor='w')
        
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
            tree.tag_configure('OK', foreground=COLORS['success'])
            tree.tag_configure('LOW', foreground=COLORS['warning'])
            tree.tag_configure('OUT', foreground=COLORS['danger'])
            conn.close()

        letter_cb.bind('<<ComboboxSelected>>', load_products)
        load_products()

    def add_product_dialog(self):
        win = tk.Toplevel(self.app)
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
                self.show()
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

        win = tk.Toplevel(self.app)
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
                self.show()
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
            self.show()
        except sqlite3.Error as e:
            conn.rollback()
            messagebox.showerror('Error', f'Failed to delete: {e}')
        finally:
            conn.close()

