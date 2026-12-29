import os
import cv2
import numpy as np
from pathlib import Path
from ultralytics import YOLO
from config.config import DEFAULT_MODEL_PATH, FALLBACK_MODEL_NAME

class RetailDetector:
    """
    RetailDetector handles loading YOLO models and performing detection on images and video frames.
    """
    def __init__(self, model_path=None):
        self.model_path = model_path or DEFAULT_MODEL_PATH
        self.model = None
        self.is_demo_mode = True
        self.load_model()

    def load_model(self):
        """
        Attempts to load the custom model. If not found, falls back to pre-trained YOLO.
        """
        try:
            if Path(self.model_path).exists() and Path(self.model_path).is_file():
                self.model = YOLO(str(self.model_path))
                self.is_demo_mode = False
            else:
                # Load fallback model
                self.model = YOLO(FALLBACK_MODEL_NAME)
                self.is_demo_mode = True
        except Exception as e:
            # Fallback to loading standard model if anything fails
            try:
                self.model = YOLO(FALLBACK_MODEL_NAME)
                self.is_demo_mode = True
            except Exception as e_inner:
                print(f"Failed to load fallback model: {e_inner}")
                self.model = None

    def get_detections(self, image, conf_threshold=0.25, iou_threshold=0.45):
        """
        Runs inference and returns a list of standardized detection dictionaries.
        """
        if self.model is None:
            return []

        # Convert image to RGB if it's a filepath or numpy array
        if isinstance(image, (str, Path)):
            img = cv2.imread(str(image))
            if img is None:
                raise ValueError(f"Could not read image from path: {image}")
        else:
            img = image.copy()

        # Run inference
        results = self.model.predict(img, conf=conf_threshold, iou=iou_threshold, verbose=False)
        
        detections = []
        if len(results) == 0:
            return detections

        result = results[0]
        boxes = result.boxes
        if boxes is None:
            return detections

        h_img, w_img = img.shape[:2]

        for box in boxes:
            # Get coordinates
            xyxy = box.xyxy[0].cpu().numpy()
            x1, y1, x2, y2 = float(xyxy[0]), float(xyxy[1]), float(xyxy[2]), float(xyxy[3])
            
            # Calculate centers and dimensions
            width = x2 - x1
            height = y2 - y1
            center_x = x1 + (width / 2.0)
            center_y = y1 + (height / 2.0)
            
            conf = float(box.conf[0].cpu().numpy())
            cls_id = int(box.cls[0].cpu().numpy())
            class_name = self.model.names[cls_id]

            detections.append({
                "class_name": class_name,
                "confidence": conf,
                "x1": x1,
                "y1": y1,
                "x2": x2,
                "y2": y2,
                "center_x": center_x,
                "center_y": center_y,
                "width": width,
                "height": height
            })
            
        return detections

    def draw_detections(self, image, detections, draw_labels=True):
        """
        Draws bounding boxes and labels onto the image.
        """
        annotated_image = image.copy()
        for det in detections:
            x1, y1, x2, y2 = int(det["x1"]), int(det["y1"]), int(det["x2"]), int(det["y2"])
            label = f"{det['class_name']} ({det['confidence']:.2f})"
            
            # Draw rectangle
            cv2.rectangle(annotated_image, (x1, y1), (x2, y2), (0, 255, 0), 2)
            
            if draw_labels:
                # Text setup
                font = cv2.FONT_HERSHEY_SIMPLEX
                font_scale = 0.5
                thickness = 1
                (text_w, text_h), baseline = cv2.getTextSize(label, font, font_scale, thickness)
                cv2.rectangle(annotated_image, (x1, y1 - text_h - 4), (x1 + text_w, y1), (0, 255, 0), -1)
                cv2.putText(annotated_image, label, (x1, y1 - 2), font, font_scale, (0, 0, 0), thickness, cv2.LINE_AA)
                
        return annotated_image
