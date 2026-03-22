import tkinter as tk
from tkinter import ttk
from config import COLORS
from database import get_conn

class DashboardView:
    """Dashboard view showing inventory overview"""
    
    def __init__(self, app):
        self.app = app
        self.content = app.content
    
    def show(self):
        self.app.clear_content()
        
        # Header
        header = ttk.Frame(self.content, style='Content.TFrame')
        header.pack(fill='x', padx=30, pady=(25, 5))
        ttk.Label(header, text='Dashboard', style='Title.TLabel').pack(anchor='w')
        ttk.Label(header, text='Overview of your inventory status', style='Subtitle.TLabel').pack(anchor='w')

        frame = ttk.Frame(self.content, style='Content.TFrame')
        frame.pack(fill='both', expand=True, pady=20, padx=30)

        conn = get_conn()
        cur = conn.cursor()
        cur.execute('SELECT COUNT(*) cnt FROM suppliers'); suppliers = cur.fetchone()['cnt']
        cur.execute('SELECT COUNT(*) cnt FROM products'); products = cur.fetchone()['cnt']
        cur.execute('SELECT COUNT(*) cnt FROM sales'); sales = cur.fetchone()['cnt']
        cur.execute('SELECT COUNT(*) cnt FROM purchase_orders'); pos = cur.fetchone()['cnt']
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

