import pytest
from datetime import datetime
from analytics.inventory_analytics import InventoryAnalytics

def test_inventory_analytics():
    products = {
        "bottle": {"name": "Coke", "stock": 10, "min_stock": 4, "price": 2.0, "category": "Beverage"},
        "cup": {"name": "Pepsi", "stock": 2, "min_stock": 4, "price": 1.5, "category": "Beverage"},
        "bowl": {"name": "Lays", "stock": 0, "min_stock": 3, "price": 3.0, "category": "Snacks"}
    }
    
    logs = [
        {"product": "bottle", "quantity": 10, "timestamp": datetime.now().isoformat()},
        {"product": "cup", "quantity": 2, "timestamp": datetime.now().isoformat()},
        {"product": "bowl", "quantity": 0, "timestamp": datetime.now().isoformat()}
    ]

    kpis = InventoryAnalytics.calculate_kpis(products, logs)
    
    # 3 total, 1 low stock (cup: 2 < 4), 1 out of stock (bowl: 0)
    assert kpis["total_products"] == 3
    assert kpis["in_stock"] == 2  # bottle (10) and cup (2)
    assert kpis["low_stock"] == 1
    assert kpis["out_of_stock"] == 1
    # 10*2.0 + 2*1.5 + 0*3.0 = 23.0
    assert kpis["total_valuation"] == 23.0
