import streamlit as st
from datetime import datetime
from database.repository import InventoryRepository

def render_inventory_page():
    st.markdown("<h2 style='color: #1E3A8A;'>Inventory Management</h2>", unsafe_allow_html=True)
    st.write("Monitor and manually manage product stock levels and safety thresholds.")

    repo = InventoryRepository()
    products = repo.get_products()

    # Form to add new product
    with st.expander("➕ Register New Product"):
        with st.form("new_product_form"):
            prod_id = st.text_input("Product ID (YOLO Class Name)", placeholder="e.g. bottle").strip().lower()
            name = st.text_input("Product Display Name", placeholder="e.g. Coca Cola 500ml")
            stock = st.number_input("Initial Stock Quantity", min_value=0, step=1, value=10)
            min_stock = st.number_input("Minimum safety stock threshold", min_value=1, step=1, value=4)
            price = st.number_input("Unit Price ($)", min_value=0.0, step=0.01, value=1.99)
            category = st.selectbox("Category", ["Beverage", "Snacks", "Instant Foods", "Other"])
            
            submitted = st.form_submit_button("Save Product")
            if submitted:
                if not prod_id:
                    st.error("Product ID is required to map with YOLO detections.")
                else:
                    new_prod = {
                        "name": name,
                        "stock": stock,
                        "min_stock": min_stock,
                        "price": price,
                        "category": category,
                        "last_updated": datetime.now().isoformat()
                    }
                    repo.save_product(prod_id, new_prod)
                    repo.log_inventory({
                        "product": prod_id,
                        "quantity": stock,
                        "timestamp": datetime.now().isoformat(),
                        "source": "manual_registration",
                        "shelf": "N/A"
                    })
                    st.success(f"Product '{name}' successfully registered!")
                    st.rerun()

    # Product list table
    if products:
        # Build dataframe
        rows = []
        for p_id, p_info in products.items():
            stock = p_info.get("stock", 0)
            min_stock = p_info.get("min_stock", 0)
            status = "IN STOCK"
            if stock == 0:
                status = "OUT OF STOCK"
            elif stock < min_stock:
                status = "LOW STOCK"
                
            rows.append({
                "ID": p_id,
                "Name": p_info.get("name", ""),
                "Stock": stock,
                "Min Stock": min_stock,
                "Price ($)": p_info.get("price", 0.0),
                "Category": p_info.get("category", ""),
                "Status": status,
                "Last Updated": p_info.get("last_updated", "")
            })
            
        df = pd_df = pd = None
        import pandas as pd
        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True, hide_index=True)

        st.write("### Quick Updates / Modifications")
        
        # Modify/Delete Product section
        selected_id = st.selectbox("Select Product to Modify or Remove", list(products.keys()))
        if selected_id:
            p_data = products[selected_id]
            col1, col2, col3 = st.columns(3)
            with col1:
                new_stock = st.number_input("Update Stock", min_value=0, step=1, value=int(p_data.get("stock", 0)), key="up_stock")
            with col2:
                new_min = st.number_input("Update Min Threshold", min_value=1, step=1, value=int(p_data.get("min_stock", 0)), key="up_min")
            with col3:
                new_price = st.number_input("Update Price ($)", min_value=0.0, step=0.01, value=float(p_data.get("price", 0.0)), key="up_price")

            col_btn1, col_btn2 = st.columns(2)
            with col_btn1:
                if st.button("Apply Changes", type="primary"):
                    p_data["stock"] = new_stock
                    p_data["min_stock"] = new_min
                    p_data["price"] = new_price
                    p_data["last_updated"] = datetime.now().isoformat()
                    
                    repo.save_product(selected_id, p_data)
                    repo.log_inventory({
                        "product": selected_id,
                        "quantity": new_stock,
                        "timestamp": datetime.now().isoformat(),
                        "source": "manual_update",
                        "shelf": "N/A"
                    })
                    st.success("Changes updated successfully!")
                    st.rerun()

            with col_btn2:
                if st.button("Remove Product", type="secondary"):
                    repo.delete_product(selected_id)
                    st.success(f"Product '{selected_id}' successfully removed.")
                    st.rerun()
    else:
        st.info("No products registered. Register your first product above.")
