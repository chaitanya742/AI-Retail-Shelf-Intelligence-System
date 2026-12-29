import streamlit as st
from database.repository import InventoryRepository
from utils.helpers import format_date

def render_alerts_page():
    st.markdown("<h2 style='color: #1E3A8A;'>Alert Notifications</h2>", unsafe_allow_html=True)
    st.write("Track shelf issues, misplaced items, and prediction warnings.")

    repo = InventoryRepository()
    alerts = repo.get_alerts()

    col_a1, col_a2 = st.columns([3, 1])
    with col_a1:
        st.write(f"Total alerts captured: **{len(alerts)}**")
    with col_a2:
        if st.button("Clear All Alerts", type="secondary"):
            repo.clear_alerts()
            st.success("Alert history cleared.")
            st.rerun()

    st.write("---")

    if alerts:
        for idx, alert in enumerate(alerts):
            al_type = alert.get("type", "UNKNOWN")
            msg = alert.get("message", "")
            ts = alert.get("timestamp", "")
            status = alert.get("status", "UNRESOLVED")

            # Style depending on alert severity
            if al_type in ("EMPTY SHELF", "OUT OF STOCK"):
                st.error(f"🔴 **[CRITICAL] {al_type}** — {msg}  \n*Captured: {format_date(ts)}*")
            elif al_type == "MISPLACED PRODUCT":
                st.warning(f"⚠️ **[WARNING] MISPLACED ITEM** — {msg}  \n*Captured: {format_date(ts)}*")
            else:
                st.info(f"ℹ️ **[INFO] {al_type}** — {msg}  \n*Captured: {format_date(ts)}*")
    else:
        st.success("No active shelf alerts! Everything looks good.")
