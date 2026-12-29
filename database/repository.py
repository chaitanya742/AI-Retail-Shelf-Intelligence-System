import json
from datetime import datetime
from pathlib import Path
from database.firebase import FirebaseClient
from config.config import BASE_DIR

class InventoryRepository:
    """
    InventoryRepository handles CRUD operations for the application.
    Supports Firebase Firestore and falls back to a persistent local JSON file.
    """
    def __init__(self, local_db_path=None):
        self.db = FirebaseClient.get_db()
        self.local_db_path = local_db_path or (BASE_DIR / "data" / "local_db.json")
        
        # Ensure data folder exists
        self.local_db_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize default structures if local file doesn't exist
        if not self.local_db_path.exists():
            self._write_local({
                "products": {},
                "inventory_logs": [],
                "detections": [],
                "alerts": [],
                "shelf_zones": {},
                "forecast_results": {}
            })

    def _read_local(self):
        try:
            with open(self.local_db_path, "r") as f:
                return json.load(f)
        except Exception:
            return {
                "products": {},
                "inventory_logs": [],
                "detections": [],
                "alerts": [],
                "shelf_zones": {},
                "forecast_results": {}
            }

    def _write_local(self, data):
        try:
            with open(self.local_db_path, "w") as f:
                json.dump(data, f, indent=4, default=str)
        except Exception as e:
            print(f"Error writing to local database: {e}")

    # --- PRODUCTS CRUD ---
    def get_products(self):
        if self.db:
            try:
                docs = self.db.collection("products").stream()
                products = {}
                for doc in docs:
                    products[doc.id] = doc.to_dict()
                return products
            except Exception as e:
                print(f"Firebase error getting products: {e}")
        
        return self._read_local()["products"]

    def save_product(self, product_id, product_data):
        if self.db:
            try:
                self.db.collection("products").document(product_id).set(product_data)
                return True
            except Exception as e:
                print(f"Firebase error saving product: {e}")
        
        data = self._read_local()
        data["products"][product_id] = product_data
        self._write_local(data)
        return True

    def delete_product(self, product_id):
        if self.db:
            try:
                self.db.collection("products").document(product_id).delete()
                return True
            except Exception as e:
                print(f"Firebase error deleting product: {e}")

        data = self._read_local()
        if product_id in data["products"]:
            del data["products"][product_id]
            self._write_local(data)
        return True

    # --- INVENTORY LOGS CRUD ---
    def log_inventory(self, log_record):
        """
        log_record should include: product, quantity, timestamp, source, shelf
        """
        log_record["timestamp"] = log_record.get("timestamp", datetime.now().isoformat())
        
        if self.db:
            try:
                self.db.collection("inventory_logs").add(log_record)
                return True
            except Exception as e:
                print(f"Firebase error logging inventory: {e}")

        data = self._read_local()
        data["inventory_logs"].append(log_record)
        self._write_local(data)
        return True

    def get_inventory_logs(self):
        if self.db:
            try:
                docs = self.db.collection("inventory_logs").order_by("timestamp", direction="DESCENDING").stream()
                logs = []
                for doc in docs:
                    log = doc.to_dict()
                    logs.append(log)
                return logs
            except Exception as e:
                print(f"Firebase error getting inventory logs: {e}")

        logs = self._read_local()["inventory_logs"]
        # Sort logs by timestamp descending
        logs.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
        return logs

    # --- DETECTIONS CRUD ---
    def save_detection(self, detection_record):
        detection_record["timestamp"] = detection_record.get("timestamp", datetime.now().isoformat())
        if self.db:
            try:
                self.db.collection("detections").add(detection_record)
                return True
            except Exception as e:
                print(f"Firebase error saving detection: {e}")
        
        data = self._read_local()
        data["detections"].append(detection_record)
        self._write_local(data)
        return True

    # --- ALERTS CRUD ---
    def save_alert(self, alert_record):
        alert_record["timestamp"] = alert_record.get("timestamp", datetime.now().isoformat())
        if self.db:
            try:
                self.db.collection("alerts").add(alert_record)
                return True
            except Exception as e:
                print(f"Firebase error saving alert: {e}")

        data = self._read_local()
        data["alerts"].append(alert_record)
        self._write_local(data)
        return True

    def get_alerts(self):
        if self.db:
            try:
                docs = self.db.collection("alerts").order_by("timestamp", direction="DESCENDING").stream()
                alerts = []
                for doc in docs:
                    alerts.append(doc.to_dict())
                return alerts
            except Exception as e:
                print(f"Firebase error getting alerts: {e}")

        alerts = self._read_local()["alerts"]
        alerts.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
        return alerts

    def clear_alerts(self):
        if self.db:
            try:
                docs = self.db.collection("alerts").stream()
                for doc in docs:
                    doc.reference.delete()
                return True
            except Exception as e:
                print(f"Firebase error clearing alerts: {e}")

        data = self._read_local()
        data["alerts"] = []
        self._write_local(data)
        return True

    # --- SHELF ZONES CRUD ---
    def save_shelf_zones(self, zones):
        if self.db:
            try:
                self.db.collection("shelf_zones").document("config").set(zones)
                return True
            except Exception as e:
                print(f"Firebase error saving shelf zones: {e}")

        data = self._read_local()
        data["shelf_zones"] = zones
        self._write_local(data)
        return True

    def get_shelf_zones(self):
        if self.db:
            try:
                doc = self.db.collection("shelf_zones").document("config").get()
                if doc.exists:
                    return doc.to_dict()
            except Exception as e:
                print(f"Firebase error getting shelf zones: {e}")

        zones = self._read_local()["shelf_zones"]
        # Return default if not configured locally
        if not zones:
            from config.config import DEFAULT_SHELF_ZONES
            return DEFAULT_SHELF_ZONES
        return zones

    # --- EVENTS CRUD ---
    def get_events(self):
        data = self._read_local()
        return data.get("events", [])

    def add_event(self, message):
        data = self._read_local()
        if "events" not in data:
            data["events"] = []
        event = {
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "message": message
        }
        data["events"].append(event)
        # Limit to last 50 events
        data["events"] = data["events"][-50:]
        self._write_local(data)
        return event

    def clear_events(self):
        data = self._read_local()
        data["events"] = []
        self._write_local(data)
        return True
