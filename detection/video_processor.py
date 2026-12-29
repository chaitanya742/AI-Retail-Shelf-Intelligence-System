import cv2
import time
from pathlib import Path

class VideoProcessor:
    """
    VideoProcessor handles frame-by-frame loading, detection, and analysis on video files.
    """
    def __init__(self, detector, shelf_analyzer):
        self.detector = detector
        self.shelf_analyzer = shelf_analyzer

    def process_video(self, video_path, conf_threshold=0.25, iou_threshold=0.45, skip_frames=2):
        """
        Generates processed frames and detection stats from a video file.
        Yields:
            frame_idx (int)
            annotated_frame (ndarray)
            stats (dict)
        """
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            raise ValueError(f"Could not open video file: {video_path}")

        frame_idx = 0
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            # Skip frames to speed up processing in Streamlit
            if frame_idx % skip_frames != 0:
                frame_idx += 1
                continue

            h, w = frame.shape[:2]
            
            # Detect
            detections = self.detector.get_detections(
                frame, conf_threshold=conf_threshold, iou_threshold=iou_threshold
            )
            
            # Count
            from detection.counter import ProductCounter
            total_count, counts_by_class = ProductCounter.count_products(detections)

            # Analyze shelves
            zone_results, misplaced_products = self.shelf_analyzer.analyze_shelf(detections, w, h)

            # Annotate
            annotated_frame = self.detector.draw_detections(frame, detections)
            
            from detection.misplaced_detector import MisplacedDetector
            if misplaced_products:
                annotated_frame = MisplacedDetector.draw_misplaced(annotated_frame, misplaced_products)

            # Draw zone boundaries on video for visual support
            for zone_name, zone_info in self.shelf_analyzer.shelf_zones.items():
                x1 = int(zone_info["x_min"] * w)
                y1 = int(zone_info["y_min"] * h)
                x2 = int(zone_info["x_max"] * w)
                y2 = int(zone_info["y_max"] * h)
                
                # Draw boundary lines
                cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), (255, 255, 0), 1)
                cv2.putText(annotated_frame, zone_name, (x1 + 10, y1 + 20),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 1)

            stats = {
                "total_count": total_count,
                "counts_by_class": counts_by_class,
                "zone_results": zone_results,
                "misplaced_products": misplaced_products
            }

            yield frame_idx, annotated_frame, stats
            frame_idx += 1

        cap.release()
