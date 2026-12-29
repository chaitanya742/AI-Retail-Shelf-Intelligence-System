import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from database.repository import InventoryRepository
from forecasting.forecaster import StockForecaster
from forecasting.preprocessing import prepare_time_series

def render_forecasting_page():
    st.markdown("<h2 style='color: #1E3A8A;'>Stockout Forecasting & Predictive Demand</h2>", unsafe_allow_html=True)
    st.write("Leverage time-series historical consumption logs to forecast replenishment needs and predict stockout dates.")

    repo = InventoryRepository()
    products = repo.get_products()
    logs = repo.get_inventory_logs()

    if not products:
        st.info("Register products first before forecasting stockouts.")
        return

    # Select product to run forecast on
    selected_prod = st.selectbox("Select Product to Forecast", list(products.keys()), format_func=lambda x: f"{products[x]['name']} ({x})")
    
    if selected_prod:
        prod_info = products[selected_prod]
        current_stock = prod_info.get("stock", 0)
        min_stock = prod_info.get("min_stock", 3)

        # Run stock forecast
        forecast = StockForecaster.forecast_product(logs, selected_prod, current_stock, forecast_days=14)

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Current Stock Level", f"{current_stock} units")
        with col2:
            st.metric("Est. Daily Demand", f"{forecast['daily_consumption']} units/day")
        with col3:
            st.metric("Days Until Stockout", f"{forecast['days_remaining']} days")
        with col4:
            st.metric("Confidence Score", f"{forecast['confidence']}%")

        st.markdown(f"#### Estimated Replenishment Date: **`{forecast['predicted_stockout_date']}`**")
        st.info(f"Method used for prediction: **{forecast['method_used']}**")

        st.write("### 📈 Projected Stock Levels")
        
        # Build historic dataframe
        hist_df = prepare_time_series(logs, selected_prod)
        
        # Prepare Plotly Chart
        fig = go.Figure()
        
        # 1. Historical Stock levels
        if not hist_df.empty:
            hist_df = hist_df.sort_values("date")
            fig.add_trace(go.Scatter(
                x=hist_df["date"], 
                y=hist_df["stock"],
                mode='lines+markers',
                name='Historical Stock',
                line=dict(color='#2563EB', width=3)
            ))

        # 2. Predicted stock levels
        pred_series = forecast["predicted_series"]
        if pred_series:
            pred_df = pd.DataFrame(pred_series)
            fig.add_trace(go.Scatter(
                x=pd.to_datetime(pred_df["date"]),
                y=pred_df["stock"],
                mode='lines+markers',
                name='Projected Stock',
                line=dict(color='#EF4444', width=3, dash='dash')
            ))

        # 3. Minimum stock threshold line
        all_dates = []
        if not hist_df.empty:
            all_dates.extend(hist_df["date"].tolist())
        if pred_series:
            all_dates.extend(pd.to_datetime(pred_df["date"]).tolist())
        
        if all_dates:
            min_date = min(all_dates)
            max_date = max(all_dates)
            fig.add_trace(go.Scatter(
                x=[min_date, max_date],
                y=[min_stock, min_stock],
                mode='lines',
                name='Safety Stock Threshold',
                line=dict(color='#FBBF24', width=2, dash='dot')
            ))

        fig.update_layout(
            title="Product Stock Trend & Future Projection",
            xaxis_title="Date",
            yaxis_title="Stock Level",
            hovermode="x unified",
            height=400
        )
        st.plotly_chart(fig, use_container_width=True)
