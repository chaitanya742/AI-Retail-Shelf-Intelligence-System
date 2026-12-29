class ProductCounter:
    """
    ProductCounter aggregates counts from detection outputs.
    """
    @staticmethod
    def count_products(detections):
        """
        Counts products from standard detections.
        Returns:
            total_count (int)
            counts_by_class (dict): class_name -> count
        """
        counts_by_class = {}
        total_count = 0
        for det in detections:
            cls_name = det["class_name"]
            counts_by_class[cls_name] = counts_by_class.get(cls_name, 0) + 1
            total_count += 1
        return total_count, counts_by_class
