import streamlit as st
import pandas as pd
import plotly.express as px
from database.repository import InventoryRepository
from analytics.inventory_analytics import InventoryAnalytics
from utils.helpers import format_date

def render_dashboard():
    st.markdown("<h1 style='text-align: center; color: #1E3A8A;'>AI Retail Shelf Intelligence</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #6B7280;'>Real-time computer vision analysis and inventory management</p>", unsafe_allow_html=True)
    st.write("---")

    repo = InventoryRepository()
    products = repo.get_products()
    logs = repo.get_inventory_logs()
    alerts = repo.get_alerts()

    if not products:
        st.info("No product data available. Try resetting to demo data in Settings.")
        return

    # Calculate KPIs
    kpis = InventoryAnalytics.calculate_kpis(products, logs)

    # 1. Metric Cards
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric(label="Total Products", value=kpis["total_products"])
    with col2:
        st.metric(label="Low Stock Items", value=kpis["low_stock"], delta=f"{kpis['low_stock']} warning(s)", delta_color="inverse")
    with col3:
        st.metric(label="Out of Stock", value=kpis["out_of_stock"], delta=f"{kpis['out_of_stock']} critical", delta_color="inverse")
    with col4:
        # Count misplaced items from active alerts or logs
        misplaced_count = len([a for a in alerts if a.get("type") == "MISPLACED PRODUCT" and a.get("status") == "UNRESOLVED"])
        st.metric(label="Active Misplaced Alerts", value=misplaced_count)

    st.write("### Store-Wide Health")
    col_l, col_r = st.columns([2, 1])
    
    with col_l:
        # KPI analytics info
        st.write("#### Analytics Overview")
        st.write(f"- **Total Est. Value of Shelf Stock:** `${kpis['total_valuation']:.2f}`")
        st.write(f"- **Avg. Daily Sales Volume:** `{kpis['average_daily_consumption']:.2f}` units/day")
        st.write(f"- **Monthly Stock Turnover Rate:** `{kpis['stock_turnover']}`x")
        
        # Display fastest/slowest moving
        fastest_names = [products.get(x, {}).get("name", x) for x in kpis["fastest_selling"]]
        slowest_names = [products.get(x, {}).get("name", x) for x in kpis["slowest_selling"]]
        st.write(f"- 🔥 **Fastest Selling:** {', '.join(fastest_names) if fastest_names else 'No demand history'}")
        st.write(f"- ⚠️ **Slowest Selling:** {', '.join(slowest_names) if slowest_names else 'N/A'}")

    with col_r:
        # Mini Pie Chart for Stock Statuses
        status_df = pd.DataFrame({
            "Status": ["In Stock", "Low Stock", "Out of Stock"],
            "Count": [
                kpis["in_stock"] - kpis["low_stock"],
                kpis["low_stock"],
                kpis["out_of_stock"]
            ]
        })
        fig = px.pie(status_df, values="Count", names="Status", 
                     color="Status",
                     color_discrete_map={"In Stock": "#10B981", "Low Stock": "#FBBF24", "Out of Stock": "#EF4444"},
                     hole=0.4,
                     height=200)
        fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    st.write("---")

    # 2. Historical Stock Trends Chart
    st.write("### 📈 Stock Level Trend (Last 30 Days)")
    trend_df = InventoryAnalytics.get_historical_trends(logs)
    if not trend_df.empty:
        fig_trend = px.line(trend_df, x="date", y="total_stock", 
                            labels={"date": "Date", "total_stock": "Total Inventory Stock (Units)"},
                            markers=True,
                            color_discrete_sequence=["#2563EB"])
        fig_trend.update_layout(hovermode="x unified", height=300)
        st.plotly_chart(fig_trend, use_container_width=True)
    else:
        st.info("No historical trend logs found. Complete an image analysis or refill stock to record trends.")

    st.write("---")

    # 3. Critical Alerts List
    st.write("### 🚨 Unresolved Alerts")
    active_alerts = [a for a in alerts if a.get("status") == "UNRESOLVED"][:5]
    if active_alerts:
        for idx, alert in enumerate(active_alerts):
            severity = "error" if alert.get("type") in ("EMPTY SHELF", "OUT OF STOCK") else "warning"
            alert_msg = f"**[{alert.get('type')}]** {alert.get('message')} — *{format_date(alert.get('timestamp'))}*"
            if severity == "error":
                st.error(alert_msg)
            else:
                st.warning(alert_msg)
    else:
        st.success("No active shelf alerts! All zones are stocked correctly.")
