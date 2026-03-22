import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from config import COLORS
from database import get_conn
from utils import gen_supplier_id, now

class SuppliersView:
    """Suppliers management view"""
    
    def __init__(self, app):
        self.app = app
        self.content = app.content
    
    def show(self):
        self.app.clear_content()
        
        # Header
        header = ttk.Frame(self.content, style='Content.TFrame')
        header.pack(fill='x', padx=30, pady=(25, 5))
        ttk.Label(header, text='Suppliers', style='Title.TLabel').pack(anchor='w')
        ttk.Label(header, text='Manage your vendor/supplier list', style='Subtitle.TLabel').pack(anchor='w')
        
        toolbar = ttk.Frame(self.content, style='Content.TFrame')
        toolbar.pack(fill='x', pady=15, padx=30)
        ttk.Button(toolbar, text='➕ Add Supplier', command=self.add_supplier_dialog).pack(side='left', padx=(0, 10))
        ttk.Button(toolbar, text='🔄 Refresh', command=self.show).pack(side='left')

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
        win = tk.Toplevel(self.app)
        win.title('Add Supplier')
        win.geometry('500x400')
        win.configure(bg=COLORS['bg_medium'])
        win.grab_set()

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
                self.show()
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

        win = tk.Toplevel(self.app)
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

