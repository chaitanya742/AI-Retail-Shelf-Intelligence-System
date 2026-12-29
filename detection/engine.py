import streamlit as st
from datetime import datetime
from database.repository import InventoryRepository

class ExhibitionEngine:
    """
    ExhibitionEngine handles temporal validation (debouncing) of YOLO detections,
    zone calculations, misplacement alerts, and inventory removal logs.
    """
    
    @staticmethod
    def initialize_state():
        if "detection_history" not in st.session_state:
            st.session_state["detection_history"] = []
        if "stable_counts" not in st.session_state:
            st.session_state["stable_counts"] = {} # product_id -> count
        if "stable_misplacements" not in st.session_state:
            st.session_state["stable_misplacements"] = {} # product_id -> current_zone
        if "consecutive_frames" not in st.session_state:
            st.session_state["consecutive_frames"] = {} # key -> count of matches

    @staticmethod
    def process_frame(detections, shelf_zones, repo, img_width, img_height):
        """
        Processes a single frame's detections and updates database/session state with temporal confirmation.
        """
        ExhibitionEngine.initialize_state()
        products = repo.get_products()
        
        # Calculate current raw detections and their zones
        raw_zone_detections = []
        raw_counts = {p_id: 0 for p_id in products.keys()}
        
        for det in detections:
            cls_name = det["class_name"]
            if cls_name not in products:
                continue
                
            raw_counts[cls_name] = raw_counts.get(cls_name, 0) + 1
            
            # Find zone by center point
            cx = det["center_x"] / img_width
            cy = det["center_y"] / img_height
            
            assigned_zone = None
            for zone_name, zone_info in shelf_zones.items():
                if (zone_info["x_min"] <= cx <= zone_info["x_max"] and
                        zone_info["y_min"] <= cy <= zone_info["y_max"]):
                    assigned_zone = zone_name
                    break
            
            raw_zone_detections.append({
                "product": cls_name,
                "zone": assigned_zone,
                "confidence": det["confidence"]
            })

        # --- DEBOUNCE LOGIC (Temporal confirmation) ---
        # 1. Product Placement/Misplacement
        # For each raw zone detection, we check if it is correct or misplaced
        for item in raw_zone_detections:
            p_id = item["product"]
            zone = item["zone"]
            if not zone:
                continue
                
            expected = shelf_zones[zone]["expected_product"]
            key = f"misplace_{p_id}_{zone}"
            
            if p_id != expected:
                # Potential misplacement. Count consecutive frames
                st.session_state["consecutive_frames"][key] = st.session_state["consecutive_frames"].get(key, 0) + 1
                if st.session_state["consecutive_frames"][key] >= 5: # 5 frames stable
                    # Trigger alert if not already in stable misplaced state for this zone
                    if st.session_state["stable_misplacements"].get(p_id) != zone:
                        st.session_state["stable_misplacements"][p_id] = zone
                        p_name = products[p_id]["name"]
                        repo.add_event(f"🔴 MISPLACED PRODUCT: {p_name} detected in {zone} (Expected in: {shelf_zones[expected]['expected_product'].capitalize() if expected in products else expected})")
                        repo.save_alert({
                            "type": "MISPLACED PRODUCT",
                            "message": f"{p_name} detected in incorrect zone: {zone}.",
                            "timestamp": datetime.now().isoformat(),
                            "status": "UNRESOLVED"
                        })
            else:
                # Correct placement! Clear consecutive count for key and check if corrected
                st.session_state["consecutive_frames"][key] = 0
                # Check if it was previously misplaced elsewhere
                if p_id in st.session_state["stable_misplacements"]:
                    old_zone = st.session_state["stable_misplacements"][p_id]
                    st.session_state["consecutive_frames"][f"correct_{p_id}_{zone}"] = st.session_state["consecutive_frames"].get(f"correct_{p_id}_{zone}", 0) + 1
                    if st.session_state["consecutive_frames"][f"correct_{p_id}_{zone}"] >= 5:
                        del st.session_state["stable_misplacements"][p_id]
                        st.session_state["consecutive_frames"][f"correct_{p_id}_{zone}"] = 0
                        repo.add_event(f"🟢 PLACEMENT CORRECTED: {products[p_id]['name']} returned to expected zone ({zone}).")
                        
                        # Resolve alerts for this product
                        alerts = repo.get_alerts()
                        for alert in alerts:
                            if alert.get("type") == "MISPLACED PRODUCT" and p_id in alert.get("message", ""):
                                alert["status"] = "RESOLVED"
                        repo.save_shelf_zones(shelf_zones) # Force write back to DB/Local json

        # 2. Inventory removal logic
        # For each product, compare stable count in memory with raw count in camera view
        for p_id, info in products.items():
            raw_c = raw_counts.get(p_id, 0)
            stable_c = st.session_state["stable_counts"].get(p_id, None)
            
            if stable_c is None:
                # Initialize stable count on first run
                st.session_state["stable_counts"][p_id] = raw_c
                continue
                
            if raw_c < stable_c:
                # Potential item removal
                key_rem = f"remove_{p_id}"
                st.session_state["consecutive_frames"][key_rem] = st.session_state["consecutive_frames"].get(key_rem, 0) + 1
                if st.session_state["consecutive_frames"][key_rem] >= 10: # Absent for 10 frames
                    diff = stable_c - raw_c
                    old_stock = info.get("stock", 0)
                    new_stock = max(0, old_stock - diff)
                    info["stock"] = new_stock
                    repo.save_product(p_id, info)
                    
                    st.session_state["stable_counts"][p_id] = raw_c
                    st.session_state["consecutive_frames"][key_rem] = 0
                    
                    repo.add_event(f"🟠 PRODUCT REMOVED: {info['name']} (Quantity: {diff}) removed. Stock: {new_stock}.")
                    
                    # Low Stock Alert
                    if new_stock <= info.get("min_stock", 3):
                        alert_type = "OUT OF STOCK" if new_stock == 0 else "LOW STOCK"
                        repo.save_alert({
                            "type": alert_type,
                            "message": f"{info['name']} stock levels low ({new_stock}/{info.get('min_stock', 3)}).",
                            "timestamp": datetime.now().isoformat(),
                            "status": "UNRESOLVED"
                        })
                        repo.add_event(f"⚠️ {alert_type}: {info['name']} stock level critical ({new_stock}).")
            elif raw_c > stable_c:
                # Potential item replenishment or refill seen in camera
                key_add = f"add_{p_id}"
                st.session_state["consecutive_frames"][key_add] = st.session_state["consecutive_frames"].get(key_add, 0) + 1
                if st.session_state["consecutive_frames"][key_add] >= 10:
                    diff = raw_c - stable_c
                    st.session_state["stable_counts"][p_id] = raw_c
                    st.session_state["consecutive_frames"][key_add] = 0
                    # For exhibition we just log that items were placed on shelf
                    repo.add_event(f"🟢 PRODUCT DETECTED: {info['name']} (Quantity: {diff}) added to shelf view.")
            else:
                # Stable
                st.session_state["consecutive_frames"][f"remove_{p_id}"] = 0
                st.session_state["consecutive_frames"][f"add_{p_id}"] = 0

        return raw_zone_detections
