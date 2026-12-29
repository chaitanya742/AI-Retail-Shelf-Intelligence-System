import streamlit as st
import cv2
import tempfile
import numpy as np
from pathlib import Path
from PIL import Image
from datetime import datetime
from detection.detector import RetailDetector
from detection.shelf_analyzer import ShelfAnalyzer
from detection.counter import ProductCounter
from detection.misplaced_detector import MisplacedDetector
from detection.video_processor import VideoProcessor
from database.repository import InventoryRepository
from utils.image_utils import cv2_to_pil

def render_detection_page():
    repo = InventoryRepository()
    shelf_zones = repo.get_shelf_zones()
    products = repo.get_products()
    alerts = repo.get_alerts()

    # Load Detector & Analyzer
    detector = RetailDetector()
    analyzer = ShelfAnalyzer(shelf_zones)

    # --- 1. TOP HEADER & MODEL STATUS BAR ---
    header_col, model_col = st.columns([2, 1])
    with header_col:
        st.markdown(
            """
            <div style="padding-bottom: 10px;">
                <h1 style="color: #1E3A8A; margin: 0; font-size: 2.2em;">AI DETECTION CENTER</h1>
                <p style="color: #6B7280; margin: 5px 0 0 0; font-size: 1.05em; font-weight: 500;">Real-time computer vision-powered retail shelf monitoring</p>
            </div>
            """,
            unsafe_allow_html=True
        )
    with model_col:
        if detector.model is None:
            status_text = "🔴 MODEL ERROR"
            status_desc = "AI Detection Engine is offline."
            bg_color = "rgba(239, 68, 68, 0.1)"
            border_color = "#EF4444"
        elif detector.is_demo_mode:
            status_text = "🟠 DEMO MODEL ACTIVE"
            status_desc = "Standard YOLO pre-trained weights."
            bg_color = "rgba(245, 158, 11, 0.1)"
            border_color = "#F59E0B"
        else:
            status_text = "🟢 CUSTOM MODEL ACTIVE"
            status_desc = "Custom retail product detector loaded."
            bg_color = "rgba(16, 185, 129, 0.1)"
            border_color = "#10B981"
            
        st.markdown(
            f"""
            <div style="
                border: 1px solid {border_color};
                border-radius: 8px;
                padding: 10px 15px;
                background-color: {bg_color};
                text-align: right;
            ">
                <span style="font-weight: bold; color: {border_color}; font-size: 0.9em; text-transform: uppercase;">{status_text}</span><br>
                <span style="font-size: 0.8em; color: #4B5563;">{status_desc}</span>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.write("---")

    # --- 2. DETECTION PAGE HERO & KPI CARDS ---
    # Fetch actual status counts from active alerts/products
    total_detections_count = sum(p.get("stock", 0) for p in products.values())
    active_misplaced = len([a for a in alerts if a.get("type") == "MISPLACED PRODUCT" and a.get("status") == "UNRESOLVED"])
    
    # Calculate occupancy rate (correct stock / safety threshold)
    total_expected = sum(z.get("min_stock", 3) for z in shelf_zones.values())
    total_actual = sum(min(p.get("stock", 0), shelf_zones[z]["min_stock"]) for z, info in shelf_zones.items() for p_id, p in products.items() if p_id == info["expected_product"])
    occupancy_rate = int((total_actual / max(1, total_expected)) * 100)

    hero_col, kpi1, kpi2, kpi3 = st.columns([1.6, 0.8, 0.8, 0.8])
    with hero_col:
        st.markdown(
            """
            <div style="
                border: 1px dashed #D1D5DB;
                border-radius: 10px;
                padding: 18px;
                background-color: #F9FAFB;
                height: 100%;
            ">
                <span style="color: #10B981; font-weight: bold; font-size: 0.85em; text-transform: uppercase;">🟢 AI System Ready</span>
                <h4 style="margin: 5px 0; color: #1E3A8A;">Live Retail Automation Active</h4>
                <p style="margin: 0; font-size: 0.85em; color: #6B7280;">Detect products, evaluate zone alignment, and automatically sync shelf compliance logs.</p>
            </div>
            """,
            unsafe_allow_html=True
        )
    with kpi1:
        st.markdown(
            f"""
            <div style="border: 1px solid #E5E7EB; border-radius: 10px; padding: 15px; text-align: center; height: 100%;">
                <span style="font-size: 0.8em; font-weight: bold; color: #6B7280; text-transform: uppercase;">Detected Items</span>
                <h2 style="margin: 8px 0; color: #1E3A8A;">{total_detections_count:02d}</h2>
            </div>
            """,
            unsafe_allow_html=True
        )
    with kpi2:
        st.markdown(
            f"""
            <div style="border: 1px solid #E5E7EB; border-radius: 10px; padding: 15px; text-align: center; height: 100%;">
                <span style="font-size: 0.8em; font-weight: bold; color: #6B7280; text-transform: uppercase;">Shelf Occupancy</span>
                <h2 style="margin: 8px 0; color: #10B981;">{occupancy_rate}%</h2>
            </div>
            """,
            unsafe_allow_html=True
        )
    with kpi3:
        color = "#EF4444" if active_misplaced > 0 else "#10B981"
        st.markdown(
            f"""
            <div style="border: 1px solid #E5E7EB; border-radius: 10px; padding: 15px; text-align: center; height: 100%;">
                <span style="font-size: 0.8em; font-weight: bold; color: #6B7280; text-transform: uppercase;">Misplacements</span>
                <h2 style="margin: 8px 0; color: {color};">{active_misplaced:02d}</h2>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.write("---")

    # --- 3. DETECTION SETTINGS PANEL ---
    with st.expander("⚙️ AI Detector Threshold Settings", expanded=False):
        st.markdown("**Configure confidence limits and overlapping IoU filters for YOLO inference pipeline.**")
        col_c1, col_c2 = st.columns(2)
        with col_c1:
            conf_threshold = st.slider("Confidence Threshold", 0.05, 1.0, 0.25, 0.05)
            st.markdown("<p style='font-size:0.75em; color:#6B7280; margin-top:-10px;'>Minimum AI confidence score required to draw bounding boxes.</p>", unsafe_allow_html=True)
        with col_c2:
            iou_threshold = st.slider("IoU Threshold", 0.05, 1.0, 0.45, 0.05)
            st.markdown("<p style='font-size:0.75em; color:#6B7280; margin-top:-10px;'>Intersection over Union limit to control overlapping detection filters.</p>", unsafe_allow_html=True)

    # --- 4. SEGMENTED TABS ---
    tab1, tab2, tab3 = st.tabs(["📸 STATIC IMAGE", "🎥 VIDEO SCANNER", "🔴 LIVE CAMERA FEED"])

    # 1. IMAGE TAB
    with tab1:
        st.write("#### 📤 Upload Shelf Snapshot")
        uploaded_image = st.file_uploader("Upload Image File", type=["jpg", "jpeg", "png", "webp"], label_visibility="collapsed")
        
        if uploaded_image:
            image = Image.open(uploaded_image)
            img_np = np.array(image)
            img_bgr = cv2.cvtColor(img_np, cv2.COLOR_RGB2BGR)
            h, w = img_bgr.shape[:2]

            st.image(image, caption="Uploaded Original Image", use_container_width=True)

            if st.button("Run Shelf Analysis", type="primary"):
                with st.spinner("Analyzing image details..."):
                    detections = detector.get_detections(img_bgr, conf_threshold, iou_threshold)
                    total_count, counts_by_class = ProductCounter.count_products(detections)
                    zone_results, misplaced_products = analyzer.analyze_shelf(detections, w, h)
                    
                    annotated_bgr = detector.draw_detections(img_bgr, detections)
                    if misplaced_products:
                        annotated_bgr = MisplacedDetector.draw_misplaced(annotated_bgr, misplaced_products)

                    # Update database stock levels
                    now_str = datetime.now().isoformat()
                    for p_id in products.keys():
                        cls_count = counts_by_class.get(p_id, 0)
                        p_info = products[p_id]
                        p_info["stock"] = cls_count
                        p_info["last_updated"] = now_str
                        repo.save_product(p_id, p_info)
                        
                        repo.log_inventory({
                            "product": p_id,
                            "quantity": cls_count,
                            "timestamp": now_str,
                            "source": "detection_scan",
                            "shelf": next((k for k, v in shelf_zones.items() if v["expected_product"] == p_id), "N/A")
                        })

                    # Handle Alerts
                    for zone_name, res in zone_results.items():
                        if res["status"] == "EMPTY":
                            repo.save_alert({
                                "type": "EMPTY SHELF",
                                "message": f"{zone_name} expecting {res['expected_product']} is empty!",
                                "timestamp": now_str,
                                "status": "UNRESOLVED"
                            })
                        elif res["status"] == "LOW STOCK":
                            repo.save_alert({
                                "type": "LOW STOCK",
                                "message": f"{zone_name} is low on stock ({res['actual_count']}/{res['min_stock']}).",
                                "timestamp": now_str,
                                "status": "UNRESOLVED"
                            })

                    for misplaced in misplaced_products:
                        repo.save_alert({
                            "type": "MISPLACED PRODUCT",
                            "message": f"Detected {misplaced['class_name']} in {misplaced['assigned_zone']}.",
                            "timestamp": now_str,
                            "status": "UNRESOLVED"
                        })

                # Display Results
                st.write("---")
                st.markdown("### 📊 Analysis Output")
                annotated_pil = cv2_to_pil(annotated_bgr)
                st.image(annotated_pil, caption="Processed AI Output", use_container_width=True)

                col_res1, col_res2 = st.columns(2)
                with col_res1:
                    st.metric("Total Products Found", total_count)
                    st.write("**Counts By Product Category:**")
                    if counts_by_class:
                        for name, cnt in counts_by_class.items():
                            st.write(f"- **{products.get(name, {}).get('name', name)}**: {cnt} units")
                    else:
                        st.info("No items identified.")

                with col_res2:
                    st.write("**Shelf Zone Placement Status:**")
                    for name, res in zone_results.items():
                        status = res["status"]
                        color_map = {"AVAILABLE": "green", "LOW STOCK": "orange", "EMPTY": "red"}
                        st.markdown(f"- **{name}**: <span style='color:{color_map.get(status, 'black')}; font-weight:bold;'>{status}</span> (Stock: {res['actual_count']}/{res['min_stock']})", unsafe_allow_html=True)
                    
                    if misplaced_products:
                        st.markdown("⚠️ **Misplaced Products Detected:**")
                        for idx, mis in enumerate(misplaced_products):
                            st.markdown(f"{idx+1}. `{products.get(mis['class_name'], {}).get('name', mis['class_name'])}` found in **{mis['assigned_zone']}** (Expected: `{products.get(mis['expected_product'], {}).get('name', mis['expected_product'])}`)")
                    else:
                        st.success("No misplaced products found in configured zones!")

    # 2. VIDEO TAB
    with tab2:
        st.write("#### 📤 Upload Retail Video Segment")
        uploaded_video = st.file_uploader("Upload Video File", type=["mp4", "avi", "mov"], label_visibility="collapsed")
        
        if uploaded_video:
            tfile = tempfile.NamedTemporaryFile(delete=False)
            tfile.write(uploaded_video.read())
            tfile.close()

            st.write("#### Video Processing Output")
            run_video = st.button("Start Processing Video", type="primary")

            if run_video:
                processor = VideoProcessor(detector, analyzer)
                frame_placeholder = st.empty()
                
                # Fetch generator
                frame_generator = processor.process_video(
                    tfile.name, conf_threshold=conf_threshold, iou_threshold=iou_threshold, skip_frames=4
                )

                # Iterate frame generator
                for idx, annotated_frame, stats in frame_generator:
                    pil_frame = cv2_to_pil(annotated_frame)
                    frame_placeholder.image(pil_frame, caption=f"Processing Frame {idx}", use_container_width=True)
                    st.session_state["last_video_stats"] = stats

                st.success("Video analysis completed successfully!")
                
                # Display final statistics
                if "last_video_stats" in st.session_state:
                    stats = st.session_state["last_video_stats"]
                    st.write("### Video Final Frame Summary")
                    col_v1, col_v2 = st.columns(2)
                    with col_v1:
                        st.metric("Final Total Products", stats["total_count"])
                        st.write("**Counts By Product Category:**")
                        for name, cnt in stats["counts_by_class"].items():
                            st.write(f"- `{products.get(name, {}).get('name', name)}`: {cnt}")
                    with col_v2:
                        st.write("**Zone Status:**")
                        for name, res in stats["zone_results"].items():
                            st.write(f"- **{name}**: `{res['status']}` ({res['actual_count']}/{res['min_stock']})")

    # 3. WEBCAM TAB
    with tab3:
        st.write("#### 🎥 Live Camera Stream Analysis")
        st.info("Run the real-time exhibition mode layout which utilizes webcam feeds and tracks shelf health, misplaced alerts, and live activity streams.")
        
        # Simple navigation link styled like a button
        st.markdown(
            """
            <div style="text-align: center; margin: 20px 0;">
                <a href="?Navigation=Exhibition+Mode" target="_self" style="
                    background-color: #2563EB;
                    color: white;
                    padding: 12px 24px;
                    border-radius: 8px;
                    text-decoration: none;
                    font-weight: bold;
                    display: inline-block;
                    box-shadow: 0 4px 6px rgba(37, 99, 235, 0.2);
                ">
                    🚀 Launch Live Exhibition Dashboard
                </a>
            </div>
            """,
            unsafe_allow_html=True
        )
