import pytest
from detection.counter import ProductCounter
from detection.shelf_analyzer import ShelfAnalyzer
from detection.misplaced_detector import MisplacedDetector

def test_product_counter():
    detections = [
        {"class_name": "bottle", "confidence": 0.9},
        {"class_name": "bottle", "confidence": 0.8},
        {"class_name": "cup", "confidence": 0.85},
    ]
    total_count, counts_by_class = ProductCounter.count_products(detections)
    
    assert total_count == 3
    assert counts_by_class["bottle"] == 2
    assert counts_by_class["cup"] == 1

def test_shelf_analyzer():
    shelf_zones = {
        "Zone A": {
            "expected_product": "bottle",
            "min_stock": 2,
            "x_min": 0.0,
            "y_min": 0.0,
            "x_max": 1.0,
            "y_max": 0.5
        },
        "Zone B": {
            "expected_product": "cup",
            "min_stock": 3,
            "x_min": 0.0,
            "y_min": 0.5,
            "x_max": 1.0,
            "y_max": 1.0
        }
    }
    
    # 1. Test standard detections
    # Bounding box centers: (50, 50) and (50, 150) inside a 100x200 image frame
    # Normalized: (0.5, 0.25) and (0.5, 0.75)
    detections = [
        # In Zone A, correct item
        {
            "class_name": "bottle",
            "confidence": 0.9,
            "center_x": 50.0,
            "center_y": 50.0
        },
        # In Zone A, misplaced item
        {
            "class_name": "cup",
            "confidence": 0.8,
            "center_x": 50.0,
            "center_y": 60.0
        },
        # In Zone B, correct item
        {
            "class_name": "cup",
            "confidence": 0.9,
            "center_x": 50.0,
            "center_y": 150.0
        }
    ]

    analyzer = ShelfAnalyzer(shelf_zones)
    zone_results, misplaced = analyzer.analyze_shelf(detections, 100, 200)

    # Zone A expected "bottle", found 1 bottle and 1 cup (misplaced)
    assert zone_results["Zone A"]["actual_count"] == 1
    # Minimum stock is 2, actual correct is 1 => LOW STOCK
    assert zone_results["Zone A"]["status"] == "LOW STOCK"
    assert len(misplaced) == 1
    assert misplaced[0]["class_name"] == "cup"
    assert misplaced[0]["assigned_zone"] == "Zone A"

    # Zone B expected "cup", found 1 cup. Min stock is 3 => LOW STOCK
    assert zone_results["Zone B"]["actual_count"] == 1
    assert zone_results["Zone B"]["status"] == "LOW STOCK"
