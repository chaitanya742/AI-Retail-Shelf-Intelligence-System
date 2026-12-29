import streamlit as st

# Configure page setup
st.set_page_config(
    page_title="AI Retail Shelf Intelligence System",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded"
)

from ui.dashboard import render_dashboard
from ui.detection_page import render_detection_page
from ui.inventory_page import render_inventory_page
from ui.forecasting_page import render_forecasting_page
from ui.alerts_page import render_alerts_page
from ui.settings_page import render_settings_page
from ui.virtual_shelf import render_virtual_shelf
from ui.exhibition_page import render_exhibition_page
from database.repository import InventoryRepository
from data.sample.generate_sample import populate_demo_data

def init_app():
    """
    Seeding database with demo data on startup if empty.
    """
    repo = InventoryRepository()
    if not repo.get_products():
        populate_demo_data(repo)

def main():
    # Initialise dataset if completely empty
    init_app()

    # Sidebar Navigation Menu
    st.sidebar.markdown(
        """
        <div style="padding-bottom: 20px;">
            <h1 style="font-size: 1.8em; margin: 0; color: #1E3A8A;">🛒 RETAIL<br>SHELF AI</h1>
            <p style="font-size: 0.85em; color: #6B7280; margin-top: 5px; font-weight: 500;">AI-Powered Retail Intelligence</p>
        </div>
        """,
        unsafe_allow_html=True
    )
    
    # Navigation items map to pages
    nav_map = {
        "📊 Overview": "Dashboard",
        "🎪 Exhibition": "Exhibition Mode",
        "🪄 Virtual Shelf": "Virtual Smart Shelf",
        "📷 AI Detection": "Detection & Scanning",
        "📦 Inventory": "Inventory Management",
        "📈 Forecasting": "Stock Forecasting",
        "🚨 Alerts": "Alerts History",
        "⚙ Settings": "Settings"
    }

    selected_nav = st.sidebar.radio(
        "Navigation",
        list(nav_map.keys()),
        label_visibility="collapsed"
    )
    page = nav_map[selected_nav]

    st.sidebar.write("---")
    
    # System Status Widget
    repo = InventoryRepository()
    db_status = "Synced" if repo.db is not None else "Local Mode"
    db_color = "#10B981" if repo.db is not None else "#3B82F6"
    
    st.sidebar.markdown(
        f"""
        <div style="
            border: 1px solid #E5E7EB;
            border-radius: 8px;
            padding: 12px;
            background-color: #F9FAFB;
        ">
            <p style="font-size: 0.8em; font-weight: bold; color: #4B5563; margin: 0 0 8px 0; text-transform: uppercase; letter-spacing: 0.05em;">System Status</p>
            <div style="display: flex; align-items: center; margin-bottom: 6px;">
                <span style="height: 8px; width: 8px; background-color: #10B981; border-radius: 50%; display: inline-block; margin-right: 8px;"></span>
                <span style="font-size: 0.85em; font-weight: bold; color: #111827;">AI SYSTEM ONLINE</span>
            </div>
            <table style="width: 100%; font-size: 0.8em; border-collapse: collapse; margin-top: 4px;">
                <tr style="border-bottom: 1px solid #F3F4F6;">
                    <td style="color: #6B7280; padding: 2px 0;">Camera</td>
                    <td style="text-align: right; font-weight: bold; color: #10B981;">Ready</td>
                </tr>
                <tr style="border-bottom: 1px solid #F3F4F6;">
                    <td style="color: #6B7280; padding: 2px 0;">AI Engine</td>
                    <td style="text-align: right; font-weight: bold; color: #10B981;">Ready</td>
                </tr>
                <tr>
                    <td style="color: #6B7280; padding: 2px 0;">Database</td>
                    <td style="text-align: right; font-weight: bold; color: {db_color};">{db_status}</td>
                </tr>
            </table>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Render Pages
    if page == "Dashboard":
        render_dashboard()
    elif page == "Exhibition Mode":
        render_exhibition_page()
    elif page == "Virtual Smart Shelf":
        render_virtual_shelf()
    elif page == "Detection & Scanning":
        render_detection_page()
    elif page == "Inventory Management":
        render_inventory_page()
    elif page == "Stock Forecasting":
        render_forecasting_page()
    elif page == "Alerts History":
        render_alerts_page()
    elif page == "Settings":
        render_settings_page()

if __name__ == "__main__":
    main()
