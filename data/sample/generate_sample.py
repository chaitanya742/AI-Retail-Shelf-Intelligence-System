import random
from datetime import datetime, timedelta
from database.repository import InventoryRepository

def populate_demo_data(repo=None):
    """
    Populates local/Firebase database with 30 days of realistic retail shelf historical records.
    """
    if repo is None:
        repo = InventoryRepository()

    # Define 5 products matching common YOLO pretrained class names or target labels
    products_to_add = {
        "bottle": {
            "name": "Coca Cola 500ml",
            "stock": 12,
            "min_stock": 4,
            "price": 1.99,
            "category": "Beverage",
            "last_updated": datetime.now().isoformat()
        },
        "cup": {
            "name": "Pepsi Can 330ml",
            "stock": 10,
            "min_stock": 4,
            "price": 1.49,
            "category": "Beverage",
            "last_updated": datetime.now().isoformat()
        },
        "bowl": {
            "name": "Lays Classic Family Pack",
            "stock": 8,
            "min_stock": 3,
            "price": 3.49,
            "category": "Snacks",
            "last_updated": datetime.now().isoformat()
        },
        "sandwich": {
            "name": "Maggi 2-Minute Noodles",
            "stock": 15,
            "min_stock": 5,
            "price": 0.99,
            "category": "Instant Foods",
            "last_updated": datetime.now().isoformat()
        },
        "apple": {
            "name": "Kurkure Masala Munch",
            "stock": 9,
            "min_stock": 3,
            "price": 1.25,
            "category": "Snacks",
            "last_updated": datetime.now().isoformat()
        }
    }

    # Save products
    current_products = repo.get_products()
    for prod_id, prod_data in products_to_add.items():
        if prod_id not in current_products:
            repo.save_product(prod_id, prod_data)

    # Check if inventory logs are empty
    current_logs = repo.get_inventory_logs()
    if len(current_logs) > 10:
        # Logs already populated
        return

    # Generate 30 days of historical sales and refill logs
    now = datetime.now()
    start_date = now - timedelta(days=30)
    
    # Track rolling stocks
    rolling_stocks = {k: v["stock"] for k, v in products_to_add.items()}

    for day in range(30):
        current_date = start_date + timedelta(days=day)
        
        for prod_id in products_to_add.keys():
            # Standard daily sales/consumption (random between 1 to 4)
            sales = random.randint(1, 3)
            
            # Stock decrease log
            rolling_stocks[prod_id] = max(0, rolling_stocks[prod_id] - sales)
            repo.log_inventory({
                "product": prod_id,
                "quantity": rolling_stocks[prod_id],
                "timestamp": (current_date + timedelta(hours=18)).isoformat(),
                "source": "detection",
                "shelf": "Zone A" if prod_id == "bottle" else "Zone B"
            })
            
            # Auto-refill simulation when stock falls below min stock
            min_s = products_to_add[prod_id]["min_stock"]
            if rolling_stocks[prod_id] <= min_s:
                refill_amt = random.randint(10, 15)
                rolling_stocks[prod_id] += refill_amt
                repo.log_inventory({
                    "product": prod_id,
                    "quantity": rolling_stocks[prod_id],
                    "timestamp": (current_date + timedelta(hours=22)).isoformat(),
                    "source": "manual_refill",
                    "shelf": "Zone A" if prod_id == "bottle" else "Zone B"
                })

    # Save initial alerts for demo
    alerts = [
        {
            "type": "LOW STOCK",
            "message": "Pepsi Can 330ml stock is running low (Current: 2, Threshold: 4).",
            "timestamp": (now - timedelta(hours=2)).isoformat(),
            "status": "UNRESOLVED"
        },
        {
            "type": "MISPLACED PRODUCT",
            "message": "Coca Cola 500ml detected in Zone B (Expected: Pepsi).",
            "timestamp": (now - timedelta(hours=4)).isoformat(),
            "status": "UNRESOLVED"
        }
    ]
    
    # Save alerts if alert list is empty
    current_alerts = repo.get_alerts()
    if not current_alerts:
        for alert in alerts:
            repo.save_alert(alert)

    print("Demo/Sample data successfully generated.")

if __name__ == "__main__":
    populate_demo_data()
