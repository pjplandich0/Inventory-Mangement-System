import tkinter as tk
from tkinter import ttk
from config import COLORS
from database import init_db
from views.dashboard import DashboardView
from views.suppliers import SuppliersView
from views.products import ProductsView
from views.sales import SalesView
from views.purchase_orders import PurchaseOrdersView
from views.stock_movements import StockMovementsView

class InventoryApp(tk.Tk):
    """Main TrackWise Inventory Application"""
    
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
        
        # Initialize database
        init_db()
        
        # Initialize views
        self.views = {}
        
        # Create UI
        self.create_widgets()
        
        # Show dashboard by default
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

    def create_widgets(self):
        """Create main application layout"""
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

        # Navigation buttons
        nav_items = [
            ("📊  Dashboard", self.show_dashboard),
            ("👥  Suppliers", self.show_suppliers),
            ("➕  Add Supplier", self.show_add_supplier),
            ("📦  Products", self.show_products),
            ("📤  Sales (Issuance)", self.show_sales),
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
        """Clear all widgets from content area"""
        for w in self.content.winfo_children():
            w.destroy()

    def get_view(self, view_class):
        """Get or create a view instance"""
        if view_class not in self.views:
            self.views[view_class] = view_class(self)
        return self.views[view_class]

    # Navigation methods
    def show_dashboard(self):
        self.get_view(DashboardView).show()

    def show_suppliers(self):
        self.get_view(SuppliersView).show()

    def show_add_supplier(self):
        self.get_view(SuppliersView).add_supplier_dialog()

    def show_products(self):
        self.get_view(ProductsView).show()

    def show_sales(self):
        self.get_view(SalesView).show()

    def show_purchase_orders(self):
        self.get_view(PurchaseOrdersView).show()

    def show_stock_movements(self):
        self.get_view(StockMovementsView).show()

