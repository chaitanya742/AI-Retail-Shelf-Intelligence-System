import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

# Model Settings
MODEL_DIR = BASE_DIR / "models"
DEFAULT_MODEL_PATH = MODEL_DIR / "best.pt"
FALLBACK_MODEL_NAME = "yolov8n.pt"  # Lightweight fallback

# Storage Directories
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
PROCESSED_DIR = DATA_DIR / "processed"
SAMPLE_DIR = DATA_DIR / "sample"

# Ensure directories exist
for d in [MODEL_DIR, UPLOAD_DIR, PROCESSED_DIR, SAMPLE_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# Default Shelf Zones Configuration
# Coordinates represent normalized coordinates (x_min, y_min, x_max, y_max)
# or pixel coordinates. Let's use normalized coordinates (0.0 to 1.0) for flexibility.
DEFAULT_SHELF_ZONES = {
    "Zone A": {
        "expected_product": "bottle",  # YOLO pre-trained class for demo
        "min_stock": 3,
        "x_min": 0.0,
        "y_min": 0.0,
        "x_max": 1.0,
        "y_max": 0.33
    },
    "Zone B": {
        "expected_product": "cup",
        "min_stock": 3,
        "x_min": 0.0,
        "y_min": 0.33,
        "x_max": 1.0,
        "y_max": 0.66
    },
    "Zone C": {
        "expected_product": "bowl",
        "min_stock": 2,
        "x_min": 0.0,
        "y_min": 0.66,
        "x_max": 1.0,
        "y_max": 1.0
    }
}

# Firebase Configuration
FIREBASE_KEY_PATH = os.getenv("FIREBASE_KEY_PATH", "")
USE_FIREBASE = os.getenv("USE_FIREBASE", "False").lower() in ("true", "1", "yes")
