class ShelfAnalyzer:
    """
    ShelfAnalyzer evaluates shelf zone status (Empty, Low Stock, Available, Misplaced).
    """
    def __init__(self, shelf_zones):
        """
        shelf_zones: dict specifying zones and their expected products, min_stock thresholds,
                     and spatial coordinates (normalized 0.0 to 1.0).
        """
        self.shelf_zones = shelf_zones

    def analyze_shelf(self, detections, img_width, img_height):
        """
        Analyzes detections against configured shelf zones.
        Returns:
            zone_results: dict containing results for each zone
            misplaced_products: list of misplaced detection objects
        """
        zone_results = {}
        # Initialize results for each zone
        for zone_name, zone_info in self.shelf_zones.items():
            zone_results[zone_name] = {
                "expected_product": zone_info["expected_product"],
                "min_stock": zone_info["min_stock"],
                "actual_count": 0,
                "detected_products": [],
                "status": "EMPTY",
                "misplaced_count": 0
            }

        misplaced_products = []

        for det in detections:
            # Normalize center coordinates
            norm_cx = det["center_x"] / img_width
            norm_cy = det["center_y"] / img_height

            assigned_zone = None
            for zone_name, zone_info in self.shelf_zones.items():
                if (zone_info["x_min"] <= norm_cx <= zone_info["x_max"] and
                        zone_info["y_min"] <= norm_cy <= zone_info["y_max"]):
                    assigned_zone = zone_name
                    break

            if assigned_zone:
                # Add to zone's detected products
                zone_results[assigned_zone]["detected_products"].append(det["class_name"])
                
                # Check for misplaced product
                if det["class_name"] != zone_results[assigned_zone]["expected_product"]:
                    zone_results[assigned_zone]["misplaced_count"] += 1
                    misplaced = det.copy()
                    # Add extra metadata
                    misplaced["assigned_zone"] = assigned_zone
                    misplaced["expected_product"] = zone_results[assigned_zone]["expected_product"]
                    misplaced_products.append(misplaced)
                else:
                    # Only count correct products for stock levels
                    zone_results[assigned_zone]["actual_count"] += 1

        # Determine overall status of each zone based on stock of correct items
        for zone_name, res in zone_results.items():
            actual = res["actual_count"]
            min_s = res["min_stock"]

            if actual == 0:
                res["status"] = "EMPTY"
            elif actual < min_s:
                res["status"] = "LOW STOCK"
            else:
                res["status"] = "AVAILABLE"

            # If there are any misplaced items, or if status needs adjusting,
            # we keep the misplaced count tracked separately.
            
        return zone_results, misplaced_products
