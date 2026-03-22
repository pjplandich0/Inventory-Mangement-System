import tkinter as tk
from tkinter import ttk
from config import COLORS
from database import get_conn

class StockMovementsView:
    """Stock Movements tracking view"""
    
    def __init__(self, app):
        self.app = app
        self.content = app.content
    
    def show(self):
        self.app.clear_content()
        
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
        ttk.Button(toolbar, text='🔄 Refresh', command=self.show).pack(side='left', padx=10)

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

