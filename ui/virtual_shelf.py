import streamlit as st
from database.repository import InventoryRepository

def render_virtual_shelf():
    st.markdown("<h2 style='color: #1E3A8A;'>📱 Virtual Smart Shelf Monitor</h2>", unsafe_allow_html=True)
    st.write("Real-time digital twin representation of the retail shelf zones. This page updates automatically to reflect current stock levels, safety thresholds, and placement status.")
    st.write("---")

    repo = InventoryRepository()
    shelf_zones = repo.get_shelf_zones()
    products = repo.get_products()

    # Renders the zones in a beautiful card grid
    cols = st.columns(len(shelf_zones) if shelf_zones else 3)

    for idx, (zone_name, zone_info) in enumerate(shelf_zones.items()):
        expected_id = zone_info.get("expected_product", "")
        min_stock = zone_info.get("min_stock", 3)
        
        # Resolve product information from mapping
        product_info = products.get(expected_id, {})
        display_name = product_info.get("name", expected_id.capitalize())
        current_stock = product_info.get("stock", 0)
        price = product_info.get("price", 0.0)

        # Determine status
        if current_stock == 0:
            status = "EMPTY"
            status_color = "#EF4444" # Red
            bg_color = "rgba(239, 68, 68, 0.1)"
        elif current_stock < min_stock:
            status = "LOW STOCK"
            status_color = "#F59E0B" # Orange
            bg_color = "rgba(245, 158, 11, 0.1)"
        else:
            status = "AVAILABLE"
            status_color = "#10B981" # Green
            bg_color = "rgba(16, 185, 129, 0.1)"

        with cols[idx]:
            st.markdown(
                f"""
                <div style="
                    border: 2px solid {status_color};
                    border-radius: 12px;
                    padding: 20px;
                    background-color: {bg_color};
                    margin-bottom: 20px;
                    box-shadow: 0 4px 6px rgba(0, 0, 0, 0.05);
                ">
                    <h3 style="margin-top: 0; color: #1E3A8A; text-align: center;">{zone_name}</h3>
                    <hr style="border-top: 1px solid {status_color}; margin: 10px 0;">
                    <p style="font-size: 1.1em; font-weight: bold; margin-bottom: 5px;">Product: <span style="color: #2563EB;">{display_name}</span></p>
                    <p style="margin: 5px 0;"><b>Expected YOLO Class:</b> <code>{expected_id}</code></p>
                    <p style="margin: 5px 0;"><b>Unit Price:</b> ${price:.2f}</p>
                    <p style="margin: 5px 0;"><b>Safety Threshold:</b> {min_stock} units</p>
                    <div style="
                        display: flex;
                        justify-content: space-between;
                        align-items: center;
                        margin-top: 15px;
                        margin-bottom: 10px;
                    ">
                        <span style="font-size: 1.2em; font-weight: bold;">Stock Level:</span>
                        <span style="
                            font-size: 1.8em;
                            font-weight: 900;
                            color: {status_color};
                        ">{current_stock}</span>
                    </div>
                    <div style="
                        background-color: #E5E7EB;
                        border-radius: 10px;
                        height: 12px;
                        width: 100%;
                        overflow: hidden;
                        margin-bottom: 15px;
                    ">
                        <div style="
                            background-color: {status_color};
                            height: 100%;
                            width: {min(100, (current_stock / max(1, min_stock * 2)) * 100)}%;
                        "></div>
                    </div>
                    <div style="
                        text-align: center;
                        padding: 6px;
                        border-radius: 6px;
                        font-weight: bold;
                        color: white;
                        background-color: {status_color};
                    ">
                        {status}
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )
            
    # Add status legend at the bottom
    st.write("---")
    st.markdown("### 📊 Shelf Capacity & Health Legend")
    leg1, leg2, leg3 = st.columns(3)
    with leg1:
        st.info("🟢 **AVAILABLE**: Stock level is equal to or above the safety threshold.")
    with leg2:
        st.warning("🟡 **LOW STOCK**: Stock level has dropped below the configured safety threshold.")
    with leg3:
        st.error("🔴 **EMPTY**: Zero items detected. Replenishment critical.")
