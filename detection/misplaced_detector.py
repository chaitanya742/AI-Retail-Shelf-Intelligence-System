import cv2

class MisplacedDetector:
    """
    MisplacedDetector identifies products placed in incorrect shelf zones.
    """
    @staticmethod
    def draw_misplaced(image, misplaced_products):
        """
        Draws misplaced items with a distinctive bounding box color (e.g., Red)
        and custom labels.
        """
        annotated_image = image.copy()
        for det in misplaced_products:
            x1, y1, x2, y2 = int(det["x1"]), int(det["y1"]), int(det["x2"]), int(det["y2"])
            label = f"MISPLACED: {det['class_name']} (Expected: {det['expected_product']})"
            
            # Red color for misplaced products
            color = (0, 0, 255)
            cv2.rectangle(annotated_image, (x1, y1), (x2, y2), color, 3)
            
            # Draw label
            font = cv2.FONT_HERSHEY_SIMPLEX
            font_scale = 0.5
            thickness = 2
            (text_w, text_h), baseline = cv2.getTextSize(label, font, font_scale, thickness)
            cv2.rectangle(annotated_image, (x1, y1 - text_h - 6), (x1 + text_w, y1), color, -1)
            cv2.putText(annotated_image, label, (x1, y1 - 3), font, font_scale, (255, 255, 255), thickness, cv2.LINE_AA)
            
        return annotated_image
