# Views package for TrackWise Inventory System
from views.dashboard import DashboardView
from views.suppliers import SuppliersView
from views.products import ProductsView
from views.sales import SalesView
from views.purchase_orders import PurchaseOrdersView
from views.stock_movements import StockMovementsView

__all__ = [
    'DashboardView',
    'SuppliersView', 
    'ProductsView',
    'SalesView',
    'PurchaseOrdersView',
    'StockMovementsView'
]

