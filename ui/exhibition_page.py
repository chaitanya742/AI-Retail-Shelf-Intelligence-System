import streamlit as st
import cv2
import numpy as np
import time
from datetime import datetime
from database.repository import InventoryRepository
from detection.detector import RetailDetector
from detection.shelf_analyzer import ShelfAnalyzer
from detection.misplaced_detector import MisplacedDetector
from detection.engine import ExhibitionEngine
from utils.image_utils import cv2_to_pil

def render_exhibition_page():
    repo = InventoryRepository()
    shelf_zones = repo.get_shelf_zones()
    products = repo.get_products()
    alerts = repo.get_alerts()
    events = repo.get_events()

    # Initialize states
    ExhibitionEngine.initialize_state()
    if "is_running" not in st.session_state:
        st.session_state["is_running"] = False
    if "fps" not in st.session_state:
        st.session_state["fps"] = 0.0
    if "confirm_reset" not in st.session_state:
        st.session_state["confirm_reset"] = False

    # Calculate simulated sales today
    today_str = datetime.now().strftime("%Y-%m-%d")
    logs = repo.get_inventory_logs()
    today_sales_count = 0
    today_revenue = 0.0
    for log in logs:
        if log.get("source") == "simulation_purchase" and log.get("timestamp", "").startswith(today_str):
            today_sales_count += 1
            prod_id = log.get("product", "")
            price = products.get(prod_id, {}).get("price", 0.0)
            today_revenue += price

    # --- 1. TOP HEADER ---
    st.markdown(
        """
        <div style="padding-bottom: 10px; display: flex; justify-content: space-between; align-items: center;">
            <div>
                <h1 style="color: #1E3A8A; margin: 0; font-size: 2.2em; font-weight: 800;">LIVE SHELF MONITOR</h1>
                <p style="color: #6B7280; margin: 5px 0 0 0; font-size: 1.05em; font-weight: 500;">AI-powered real-time retail intelligence</p>
            </div>
            <div style="background-color: #10B981; color: white; padding: 6px 12px; border-radius: 6px; font-weight: bold; font-size: 0.9em;">
                🟢 SYSTEM ONLINE
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )
    st.write("---")

    # --- 2. COMPACT KPI ROW ---
    total_inventory = sum(p.get("stock", 0) for p in products.values())
    unresolved_alerts = len([a for a in alerts if a.get("status") == "UNRESOLVED"])
    
    # Calculate stock status
    low_stock_p = len([p for p in products.values() if p.get("stock", 0) < p.get("min_stock", 3)])
    out_of_stock_p = len([p for p in products.values() if p.get("stock", 0) == 0])
    if out_of_stock_p > 0:
        stock_status = "Critical"
        status_color = "#EF4444"
    elif low_stock_p > 0:
        stock_status = "Warning"
        status_color = "#F59E0B"
    else:
        stock_status = "Healthy"
        status_color = "#10B981"
        
    # Calculate health score
    active_misplaced = len([a for a in alerts if a.get("type") == "MISPLACED PRODUCT" and a.get("status") == "UNRESOLVED"])
    compliance_score = max(0, 100 - (active_misplaced * 25))
    availability_score = max(0, 100 - (low_stock_p * 20))
    shelf_health = int((compliance_score + availability_score) / 2)

    st.markdown(
        f"""
        <div style="
            display: flex;
            justify-content: space-between;
            background-color: #F9FAFB;
            border: 1px solid #E5E7EB;
            border-radius: 8px;
            padding: 15px 30px;
            margin-bottom: 25px;
        ">
            <div style="text-align: center; flex: 1;">
                <span style="font-size: 0.8em; font-weight: bold; color: #6B7280; text-transform: uppercase; letter-spacing: 0.05em;">Products</span>
                <h3 style="margin: 5px 0 0 0; color: #1E3A8A; font-weight: 800;">{total_inventory:02d}</h3>
            </div>
            <div style="border-left: 1px solid #E5E7EB; height: 40px; margin: auto 0;"></div>
            <div style="text-align: center; flex: 1;">
                <span style="font-size: 0.8em; font-weight: bold; color: #6B7280; text-transform: uppercase; letter-spacing: 0.05em;">Stock Status</span>
                <h3 style="margin: 5px 0 0 0; color: {status_color}; font-weight: 800;">{stock_status}</h3>
            </div>
            <div style="border-left: 1px solid #E5E7EB; height: 40px; margin: auto 0;"></div>
            <div style="text-align: center; flex: 1;">
                <span style="font-size: 0.8em; font-weight: bold; color: #6B7280; text-transform: uppercase; letter-spacing: 0.05em;">Alerts</span>
                <h3 style="margin: 5px 0 0 0; color: { '#EF4444' if unresolved_alerts > 0 else '#10B981' }; font-weight: 800;">{unresolved_alerts:02d}</h3>
            </div>
            <div style="border-left: 1px solid #E5E7EB; height: 40px; margin: auto 0;"></div>
            <div style="text-align: center; flex: 1;">
                <span style="font-size: 0.8em; font-weight: bold; color: #6B7280; text-transform: uppercase; letter-spacing: 0.05em;">Shelf Health</span>
                <h3 style="margin: 5px 0 0 0; color: #2563EB; font-weight: 800;">{shelf_health}%</h3>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # --- 3. MAIN GRID ---
    col_left, col_right = st.columns([1.1, 0.9])

    with col_left:
        st.markdown(
            """
            <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 8px;">
                <span style="height: 10px; width: 10px; background-color: #EF4444; border-radius: 50%; display: inline-block; animation: blink 1s infinite;"></span>
                <h3 style="margin: 0;">LIVE AI DETECTION</h3>
            </div>
            <style>
            @keyframes blink {
                0% { opacity: 1; }
                50% { opacity: 0.3; }
                100% { opacity: 1; }
            }
            </style>
            """,
            unsafe_allow_html=True
        )
        
        # Camera controls
        btn_col1, btn_col2, btn_col3 = st.columns(3)
        with btn_col1:
            start_det = st.button("▶ START AI DETECTION", use_container_width=True, type="primary")
            if start_det:
                st.session_state["is_running"] = True
                st.rerun()
        with btn_col2:
            pause_det = st.button("⏸ PAUSE DETECTION", use_container_width=True)
            if pause_det:
                st.session_state["is_running"] = False
                st.rerun()
        with btn_col3:
            restart_cam = st.button("⟳ RESTART CAMERA", use_container_width=True)
            if restart_cam:
                st.session_state["is_running"] = True
                st.session_state["fps"] = 0.0
                st.rerun()

        image_placeholder = st.empty()
        detector = RetailDetector()

        # OpenCV Live Loop
        if st.session_state["is_running"]:
            cap = cv2.VideoCapture(0)
            if not cap.isOpened():
                st.markdown(
                    """
                    <div style='padding:20px; border-radius:10px; background-color:rgba(239, 68, 68, 0.15); border:1px solid #EF4444; color:#EF4444; font-weight:bold; margin-bottom: 20px;'>
                        ⚠️ Camera unavailable. Manual Exhibition Mode is available as a fallback below.
                    </div>
                    """, 
                    unsafe_allow_html=True
                )
                st.session_state["is_running"] = False
            else:
                frame_idx = 0
                prev_time = time.time()
                while st.session_state["is_running"]:
                    ret, frame = cap.read()
                    if not ret:
                        break

                    frame_idx += 1
                    if frame_idx % 3 == 0:
                        h, w = frame.shape[:2]
                        # Compute FPS
                        curr_time = time.time()
                        time_diff = curr_time - prev_time
                        st.session_state["fps"] = 1.0 / (time_diff if time_diff > 0 else 1)
                        prev_time = curr_time

                        # Run inference
                        detections = detector.get_detections(frame, conf_threshold=0.25)
                        zone_detections = ExhibitionEngine.process_frame(detections, shelf_zones, repo, w, h)
                        st.session_state["active_detections"] = zone_detections

                        # Draw boundary zones
                        for z_name, z_info in shelf_zones.items():
                            zx1, zy1 = int(z_info["x_min"] * w), int(z_info["y_min"] * h)
                            zx2, zy2 = int(z_info["x_max"] * w), int(z_info["y_max"] * h)
                            cv2.rectangle(frame, (zx1, zy1), (zx2, zy2), (255, 255, 0), 1)
                            cv2.putText(frame, z_name, (zx1 + 10, zy1 + 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 1)

                        # Draw boxes
                        annotated = detector.draw_detections(frame, detections)
                        
                        analyzer = ShelfAnalyzer(shelf_zones)
                        _, misplaced = analyzer.analyze_shelf(detections, w, h)
                        if misplaced:
                            annotated = MisplacedDetector.draw_misplaced(annotated, misplaced)

                        pil_frame = cv2_to_pil(annotated)
                        image_placeholder.image(pil_frame, use_container_width=True)

                    time.sleep(0.03)
                cap.release()
        else:
            image_placeholder.info("Click '▶ START AI DETECTION' to boot up real-time YOLO monitoring stream.")

    with col_right:
        # 1. LIVE DETECTIONS PANEL
        st.markdown("### 🟢 LIVE DETECTIONS")
        active_dets = st.session_state.get("active_detections", [])
        
        det_box = "<div style='background-color:#F9FAFB; border:1px solid #E5E7EB; border-radius:8px; padding:15px; min-height:100px; max-height:220px; overflow-y:scroll;'>"
        if active_dets:
            for idx, det in enumerate(active_dets):
                p_id = det["product"]
                p_name = products.get(p_id, {}).get("name", p_id.capitalize())
                zone = det["zone"] or "N/A"
                conf = det["confidence"]
                
                expected = shelf_zones.get(zone, {}).get("expected_product", "")
                if zone != "N/A" and p_id == expected:
                    det_box += f"<div style='margin-bottom:8px; font-size:0.9em;'>🟢 <b>{p_name}</b> {conf*100:.1f}% &rarr; {zone} <b style='color:#10B981;'>CORRECT</b></div>"
                else:
                    det_box += f"<div style='margin-bottom:8px; font-size:0.9em;'>🔴 <b>{p_name}</b> {conf*100:.1f}% &rarr; {zone} <b style='color:#EF4444;'>MISPLACED</b></div>"
        else:
            det_box += "<p style='color:#6B7280; font-size:0.9em; margin:0;'>No products currently detected on shelf.</p>"
        det_box += "</div>"
        st.markdown(det_box, unsafe_allow_html=True)
        
        st.write("---")

        # 2. LIVE INVENTORY WITH STOCK BARS
        st.markdown("### 📦 LIVE INVENTORY")
        for p_id, info in products.items():
            stock = info.get("stock", 0)
            min_stock = info.get("min_stock", 3)
            
            # Progress bar estimation
            max_bar = max(10, min_stock * 2)
            filled = min(max_bar, stock)
            empty = max(0, max_bar - filled)
            bar_str = "█" * filled + "░" * empty
            
            if stock == 0:
                status_lbl = "OUT OF STOCK"
                status_color = "#EF4444"
                badge = "🔴"
            elif stock < min_stock:
                status_lbl = "LOW STOCK"
                status_color = "#FBBF24"
                badge = "🟡"
            else:
                status_lbl = "IN STOCK"
                status_color = "#10B981"
                badge = "🟢"
                
            st.markdown(
                f"""
                <div style="margin-bottom: 8px;">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 2px; font-size: 0.9em;">
                        <span style="font-weight: bold;">{badge} {info.get('name', p_id)}</span>
                        <span style="color: {status_color}; font-weight: bold;">{status_lbl} ({stock})</span>
                    </div>
                    <span style="font-family: monospace; font-size: 1.1em; color: {status_color};">{bar_str}</span>
                </div>
                """,
                unsafe_allow_html=True
            )

    st.write("---")

    # --- LOWER ROW: Digital Shelf Twin, Timeline, and Fallbacks ---
    low_col1, low_col2 = st.columns([1, 1])

    with low_col1:
        st.markdown("### 🪄 DIGITAL SHELF")
        
        shelf_cols = st.columns(len(shelf_zones) if shelf_zones else 3)
        for idx, (z_name, z_info) in enumerate(shelf_zones.items()):
            expected = z_info.get("expected_product", "")
            p_info = products.get(expected, {})
            p_name = p_info.get("name", expected.capitalize())
            stock = p_info.get("stock", 0)
            min_s = z_info.get("min_stock", 3)
            
            # Misplacement check
            has_misplaced = any(True for d in active_dets if d.get("zone") == z_name and d.get("product") != expected)
            
            if has_misplaced:
                card_bg = "rgba(239, 68, 68, 0.1)"
                border_c = "#EF4444"
                status_icon = "❌ MISPLACED"
            elif stock == 0:
                card_bg = "rgba(239, 68, 68, 0.1)"
                border_c = "#EF4444"
                status_icon = "⚠️ EMPTY"
            elif stock < min_s:
                card_bg = "rgba(245, 158, 11, 0.1)"
                border_c = "#F59E0B"
                status_icon = "⚠️ LOW"
            else:
                card_bg = "rgba(16, 185, 129, 0.1)"
                border_c = "#10B981"
                status_icon = "✓ CORRECT"
                
            with shelf_cols[idx]:
                st.markdown(
                    f"""
                    <div style="
                        border: 2px solid {border_c};
                        border-radius: 8px;
                        padding: 10px;
                        background-color: {card_bg};
                        text-align: center;
                        height: 100%;
                    ">
                        <span style="font-weight: bold; font-size: 1em; color: #1E3A8A;">{z_name}</span><br>
                        <span style="font-size: 0.8em; font-weight: bold; color: #4B5563;">{p_name}</span><br>
                        <hr style="border-top: 1px solid {border_c}; margin: 6px 0;">
                        <span style="font-weight: bold; color: {border_c}; font-size: 0.85em;">{status_icon}</span>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

        # Planogram Compliance Card
        st.write("")
        st.markdown(
            f"""
            <div style="
                border: 1px solid #D1D5DB;
                border-radius: 8px;
                padding: 12px;
                background-color: #F9FAFB;
                margin-top: 10px;
            ">
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <span style="font-weight: bold; color: #1E3A8A; font-size: 0.85em;">PLANOGRAM COMPLIANCE</span>
                    <span style="font-size: 1.3em; font-weight: 900; color: #2563EB;">{compliance_score}%</span>
                </div>
                <p style="font-size: 0.75em; color: #6B7280; margin: 3px 0 0 0;">
                    Expected shelf layout maps Coke to Zone A, Pepsi to Zone B, and Lays to Zone C.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

        # Alerts Panel with Explanations
        st.write("")
        st.markdown("### 🚨 ACTIVE ALERTS")
        active_alerts_unres = [a for a in alerts if a.get("status") == "UNRESOLVED"][:2]
        if active_alerts_unres:
            for alert in active_alerts_unres:
                al_type = alert.get("type", "ALERT")
                msg = alert.get("message", "")
                ts = alert.get("timestamp", "")
                
                border_color = "#EF4444" if al_type in ("EMPTY SHELF", "OUT OF STOCK", "MISPLACED PRODUCT") else "#F59E0B"
                bg_col = "rgba(239, 68, 68, 0.05)" if al_type in ("EMPTY SHELF", "OUT OF STOCK", "MISPLACED PRODUCT") else "rgba(245, 158, 11, 0.05)"
                
                st.markdown(
                    f"""
                    <div style="
                        border-left: 4px solid {border_color};
                        border: 1px solid #E5E7EB;
                        border-left-width: 4px;
                        border-radius: 6px;
                        padding: 10px;
                        background-color: {bg_col};
                        margin-bottom: 6px;
                    ">
                        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom: 2px;">
                            <span style="font-weight: bold; color: {border_color}; font-size: 0.85em; text-transform: uppercase;">{al_type}</span>
                            <span style="font-size: 0.7em; color: #9CA3AF;">{ts[11:19]}</span>
                        </div>
                        <p style="margin: 0; font-size: 0.8em; color: #374151;">{msg}</p>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
                
                with st.expander(f"ℹ️ Why this alert? ({al_type})", expanded=False):
                    st.markdown(
                        f"""
                        **AI DIAGNOSTIC DETAILS**
                        * **Type:** `{al_type}`
                        * **Trigger:** {msg}
                        * **Status:** `MISPLACED PRODUCT`
                        """
                    )
        else:
            st.success("No active shelf alerts! All zones compliant.")

    with low_col2:
        # LIVE ACTIVITY TIMELINE
        st.markdown("### 📜 RECENT EVENTS")
        if events:
            timeline_html = "<div style='height: 180px; overflow-y: scroll; border: 1px solid #E5E7EB; border-radius: 8px; padding: 12px; background-color: #F9FAFB;'>"
            for ev in reversed(events):
                time_s = ev.get("timestamp", "")
                msg = ev.get("message", "")
                
                if "MISPLACED" in msg or "🔴" in msg:
                    color = "#EF4444"
                elif "CORRECTED" in msg or "🟢" in msg:
                    color = "#10B981"
                elif "REMOVED" in msg or "🟠" in msg:
                    color = "#F59E0B"
                else:
                    color = "#374151"
                    
                timeline_html += f"<div style='margin-bottom: 6px; border-bottom: 1px solid #F3F4F6; padding-bottom: 2px; font-family: monospace; font-size: 0.85em; color: {color};'>" \
                                 f"<b>[{time_s}]</b> {msg}</div>"
            timeline_html += "</div>"
            st.markdown(timeline_html, unsafe_allow_html=True)
        else:
            st.info("No activity registered. Events will populate here dynamically.")

        # EXHIBITION FALLBACK / SIMULATOR
        st.write("")
        st.markdown("### 🛠️ MANUAL FALLBACK / SIMULATION")
        st.markdown("<p style='font-size:0.75em; color:#6B7280; margin-top:-5px;'><i>Used when webcam/AI detection is unavailable during exhibition.</i></p>", unsafe_allow_html=True)
        
        fallback_col1, fallback_col2 = st.columns(2)
        with fallback_col1:
            st.markdown("**Simulate Purchase:**")
            sim_prod = st.selectbox("Select product to purchase", list(products.keys()), format_func=lambda x: products[x]["name"], key="sim_purchase_select_ex")
            if st.button("Simulate Customer Purchase", type="primary", use_container_width=True, key="sim_purchase_btn_ex"):
                prod_info = products[sim_prod]
                old_stock = prod_info.get("stock", 0)
                if old_stock <= 0:
                    st.error("Out of stock!")
                else:
                    new_stock = old_stock - 1
                    prod_info["stock"] = new_stock
                    repo.save_product(sim_prod, prod_info)
                    
                    repo.log_inventory({
                        "product": sim_prod,
                        "quantity": new_stock,
                        "timestamp": datetime.now().isoformat(),
                        "source": "simulation_purchase",
                        "shelf": next((k for k, v in shelf_zones.items() if v["expected_product"] == sim_prod), "N/A")
                    })
                    
                    repo.add_event(f"🛒 CUSTOMER PURCHASE: 1 unit of {prod_info['name']} purchased. Stock: {old_stock} &rarr; {new_stock}.")
                    
                    if new_stock <= prod_info.get("min_stock", 3):
                        alert_type = "OUT OF STOCK" if new_stock == 0 else "LOW STOCK"
                        repo.save_alert({
                            "type": alert_type,
                            "message": f"[Simulated] {prod_info['name']} stock levels low ({new_stock}).",
                            "timestamp": datetime.now().isoformat(),
                            "status": "UNRESOLVED"
                        })
                        repo.add_event(f"⚠️ {alert_type}: {prod_info['name']} stock levels low ({new_stock}).")
                    
                    st.success(f"✓ Purchase recorded. {prod_info['name']}: {old_stock} &rarr; {new_stock}")
                    st.rerun()
                    
        with fallback_col2:
            st.markdown("**Simulate Placement:**")
            mis_prod = st.selectbox("Select product to misplace", list(products.keys()), format_func=lambda x: products[x]["name"], key="sim_misplace_select_ex")
            mis_zone = st.selectbox("Select incorrect target zone", [z for z in shelf_zones.keys() if shelf_zones[z]["expected_product"] != mis_prod], key="sim_misplace_zone_ex")
            if st.button("Trigger Misplacement Alert", use_container_width=True, key="sim_misplace_btn_ex"):
                repo.add_event(f"🔴 MISPLACED PRODUCT (Simulated): {products[mis_prod]['name']} detected in {mis_zone}.")
                repo.save_alert({
                    "type": "MISPLACED PRODUCT",
                    "message": f"[Simulated] {products[mis_prod]['name']} detected in incorrect zone: {mis_zone}.",
                    "timestamp": datetime.now().isoformat(),
                    "status": "UNRESOLVED"
                })
                st.success("Misplacement simulated!")
                st.rerun()

        # Reset button with confirmation guard
        st.write("---")
        if not st.session_state["confirm_reset"]:
            if st.button("🔄 Reset Demo State", type="secondary", use_container_width=True, key="reset_demo_btn_ex"):
                st.session_state["confirm_reset"] = True
                st.rerun()
        else:
            st.warning("Reset exhibition demo? This will restore inventory, clear simulated alerts, and reset activity history.")
            c_col1, c_col2 = st.columns(2)
            with c_col1:
                if st.button("Yes, Reset Demo", type="primary", use_container_width=True, key="confirm_reset_yes"):
                    # Reset products
                    products = repo.get_products()
                    if "bottle" in products:
                        products["bottle"]["stock"] = 12
                        repo.save_product("bottle", products["bottle"])
                    if "cup" in products:
                        products["cup"]["stock"] = 10
                        repo.save_product("cup", products["cup"])
                    if "bowl" in products:
                        products["bowl"]["stock"] = 8
                        repo.save_product("bowl", products["bowl"])
                    
                    # Clear alerts
                    repo.clear_alerts()
                    repo.clear_events()
                    st.session_state["stable_counts"] = {}
                    st.session_state["stable_misplacements"] = {}
                    st.session_state["active_detections"] = []
                    
                    repo.add_event("Exhibition Demo initialized. Coca-Cola: 12, Pepsi: 10, Lays: 8.")
                    st.session_state["confirm_reset"] = False
                    st.success("Exhibition demo reset successfully!")
                    st.rerun()
            with c_col2:
                if st.button("Cancel", type="secondary", use_container_width=True, key="confirm_reset_no"):
                    st.session_state["confirm_reset"] = False
                    st.rerun()
