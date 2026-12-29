import cv2
from PIL import Image

def cv2_to_pil(cv_img):
    """
    Converts OpenCV BGR image to PIL RGB image.
    """
    rgb_img = cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB)
    return Image.fromarray(rgb_img)

def draw_shelf_boundaries(image, shelf_zones):
    """
    Draws custom colored rectangles on the image indicating configured shelf zones.
    """
    annotated = image.copy()
    h, w = annotated.shape[:2]
    
    for zone_name, info in shelf_zones.items():
        x1 = int(info["x_min"] * w)
        y1 = int(info["y_min"] * h)
        x2 = int(info["x_max"] * w)
        y2 = int(info["y_max"] * h)
        
        # Draw translucent rectangle boundary
        cv2.rectangle(annotated, (x1, y1), (x2, y2), (255, 165, 0), 2)
        # Put label
        cv2.putText(annotated, zone_name, (x1 + 10, y1 + 25),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 165, 0), 2, cv2.LINE_AA)
        
    return annotated
