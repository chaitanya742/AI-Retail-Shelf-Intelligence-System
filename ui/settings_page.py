import streamlit as st
import os
from database.repository import InventoryRepository
from data.sample.generate_sample import populate_demo_data
from config.config import DEFAULT_SHELF_ZONES

def render_settings_page():
    st.markdown("<h2 style='color: #1E3A8A;'>System Settings</h2>", unsafe_allow_html=True)
    st.write("Configure YOLO model loading, shelf zone boundaries, and Firebase integrations.")

    repo = InventoryRepository()

    # 1. Exhibition / Demo Reset
    st.write("### 🎪 Live Exhibition & Demo Controls")
    col_reset1, col_reset2 = st.columns(2)
    with col_reset1:
        if st.button("🔄 Reset Exhibition Demo", type="primary", use_container_width=True):
            with st.spinner("Resetting exhibition demo..."):
                # Reset products
                products = repo.get_products()
                if "bottle" in products:
                    products["bottle"]["stock"] = 12
                    repo.save_product("bottle", products["bottle"])
                if "cup" in products:
                    products["cup"]["stock"] = 10
                    repo.save_product("cup", products["cup"])
                
                # Clear alerts & events
                repo.clear_alerts()
                repo.clear_events()
                
                # Add default start event
                repo.add_event("Exhibition Demo initialized. Coca-Cola: 12, Pepsi: 10.")
            st.success("Exhibition demo reset successfully! Starting state restored.")
            st.rerun()
            
    with col_reset2:
        if st.button("Reset & Populate Demo Data (30-day History)", type="secondary", use_container_width=True):
            with st.spinner("Populating data..."):
                populate_demo_data(repo)
            st.success("Demo dataset generated successfully! Please refresh or visit the Dashboard.")
            st.rerun()

    st.write("---")
    
    # YOLO class to display name mapping editor
    st.write("### 🏷️ YOLO Product Mapping Settings")
    st.write("Map standard YOLO class labels to display products for the exhibition smart shelf.")
    
    products = repo.get_products()
    if products:
        with st.form("yolo_mapping_form"):
            updated_mappings = {}
            for class_id, info in products.items():
                col_m1, col_m2 = st.columns(2)
                with col_m1:
                    st.text_input(f"YOLO Class ID: '{class_id}'", value=class_id, disabled=True)
                with col_m2:
                    updated_name = st.text_input(f"Display Name for '{class_id}'", value=info.get("name", ""), key=f"map_name_{class_id}")
                updated_mappings[class_id] = updated_name
            
            submitted_mapping = st.form_submit_button("Save Product Mappings")
            if submitted_mapping:
                for cid, new_name in updated_mappings.items():
                    if cid in products and new_name:
                        products[cid]["name"] = new_name
                        repo.save_product(cid, products[cid])
                st.success("YOLO product mappings updated successfully!")
                st.rerun()
                
    st.write("---")

    # 2. Shelf Zones configuration
    st.write("### 🗂️ Shelf Zones Configuration")
    st.write("Map coordinates (normalized 0.0 to 1.0) and expected products for each shelf zone.")

    current_zones = repo.get_shelf_zones()
    
    with st.expander("Update / Add Shelf Zone"):
        with st.form("shelf_zone_form"):
            zone_id = st.text_input("Zone Name (e.g. Zone A)", placeholder="Zone A").strip()
            expected_p = st.text_input("Expected Product ID (maps to YOLO class name, e.g., 'bottle')", placeholder="bottle").strip()
            min_s = st.number_input("Minimum Safety Threshold", min_value=1, value=3)
            
            st.write("Bounding Box Coordinates (Normalized 0.0 to 1.0)")
            col_x1, col_x2 = st.columns(2)
            with col_x1:
                x_min = st.number_input("X Min", min_value=0.0, max_value=1.0, value=0.0, step=0.05)
                y_min = st.number_input("Y Min", min_value=0.0, max_value=1.0, value=0.0, step=0.05)
            with col_x2:
                x_max = st.number_input("X Max", min_value=0.0, max_value=1.0, value=1.0, step=0.05)
                y_max = st.number_input("Y Max", min_value=0.0, max_value=1.0, value=1.0, step=0.05)
            
            submitted_zone = st.form_submit_button("Save Zone Config")
            if submitted_zone:
                if not zone_id or not expected_p:
                    st.error("Zone name and expected product details are required.")
                else:
                    current_zones[zone_id] = {
                        "expected_product": expected_p,
                        "min_stock": min_s,
                        "x_min": x_min,
                        "y_min": y_min,
                        "x_max": x_max,
                        "y_max": y_max
                    }
                    repo.save_shelf_zones(current_zones)
                    st.success(f"Shelf zone '{zone_id}' successfully updated!")
                    st.rerun()

    # List current zones
    if current_zones:
        st.write("**Current Shelf Zones Map:**")
        for zone_name, info in current_zones.items():
            st.write(f"- **{zone_name}**: expects `{info['expected_product']}` | min stock: `{info['min_stock']}` | coords: `[{info['x_min']}, {info['y_min']}, {info['x_max']}, {info['y_max']}]`")
        
        if st.button("Reset Zones to Default"):
            repo.save_shelf_zones(DEFAULT_SHELF_ZONES)
            st.success("Shelf zones reset to default boundaries.")
            st.rerun()

    st.write("---")

    # 3. Firebase integration status
    st.write("### 🔑 Database Connection Status")
    db_conn = repo.db
    if db_conn is not None:
        st.success("🟢 Firebase Firestore is Connected!")
    else:
        st.warning("🟡 Operating in Local Database Mode (Fallback persistent JSON).")
        st.info("To connect to Google Firebase, define `USE_FIREBASE=True` and `FIREBASE_KEY_PATH` in a `.env` file or environment variables.")
