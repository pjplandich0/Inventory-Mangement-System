#!/usr/bin/env python3
"""
TrackWise - Inventory Management System

A comprehensive inventory management application with:
- Supplier management
- Product tracking
- Sales/Issuance (Our Business → Customer)
- Purchase Orders (Vendor → Our Business)
- Stock movement tracking
- Receipt generation

Run this file to start the application.
"""

from app import InventoryApp

if __name__ == '__main__':
    app = InventoryApp()
    app.mainloop()

