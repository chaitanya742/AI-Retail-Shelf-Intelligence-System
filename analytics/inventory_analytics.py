import pandas as pd
import numpy as np
from forecasting.preprocessing import prepare_time_series

class InventoryAnalytics:
    """
    InventoryAnalytics calculates key business metrics and KPIs based on current stock and sales histories.
    """
    
    @staticmethod
    def calculate_kpis(products, logs):
        """
        Calculates KPIs.
        products: dict of products (product_id -> product_info)
        logs: list of inventory log records
        """
        total_products = len(products)
        low_stock_count = 0
        out_of_stock_count = 0
        in_stock_count = 0
        total_valuation = 0.0

        for p_id, p_info in products.items():
            stock = p_info.get("stock", 0)
            min_stock = p_info.get("min_stock", 0)
            price = p_info.get("price", 0.0)
            
            total_valuation += (stock * price)

            if stock == 0:
                out_of_stock_count += 1
            elif stock < min_stock:
                low_stock_count += 1
                in_stock_count += 1
            else:
                in_stock_count += 1

        # Calculate daily consumption for each product to find fastest/slowest selling
        product_consumptions = {}
        for p_id in products.keys():
            df = prepare_time_series(logs, p_id)
            if not df.empty and len(df) >= 2:
                product_consumptions[p_id] = float(np.mean(df["daily_consumption"].values))
            else:
                product_consumptions[p_id] = 0.0

        # Sort product consumptions
        sorted_consumption = sorted(product_consumptions.items(), key=lambda x: x[1], reverse=True)
        
        fastest_selling = [k for k, v in sorted_consumption[:3] if v > 0]
        slowest_selling = [k for k, v in sorted_consumption[-3:] if v >= 0]

        # Stock turnover ratio = Total sales / Average inventory
        # For simplicity, let's estimate average daily sales * 30 / average stock
        total_daily_sales = sum(product_consumptions.values())
        total_stock = sum(p.get("stock", 0) for p in products.values())
        avg_stock = max(1.0, total_stock)
        
        # Simple monthly turnover estimation
        stock_turnover = round((total_daily_sales * 30) / avg_stock, 2)

        return {
            "total_products": total_products,
            "in_stock": in_stock_count,
            "low_stock": low_stock_count,
            "out_of_stock": out_of_stock_count,
            "total_valuation": round(total_valuation, 2),
            "fastest_selling": fastest_selling,
            "slowest_selling": slowest_selling,
            "average_daily_consumption": round(total_daily_sales, 2),
            "stock_turnover": stock_turnover,
            "product_consumptions": product_consumptions
        }

    @staticmethod
    def get_historical_trends(logs, days=30):
        """
        Aggregates logs to display a trend of overall stock level.
        """
        if not logs:
            return pd.DataFrame(columns=["date", "stock"])

        df = pd.DataFrame(logs)
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df["date"] = df["timestamp"].dt.date
        
        # Group by date and product to get the last stock level of each product on each date
        df_sorted = df.sort_values("timestamp")
        daily_prod_stock = df_sorted.groupby(["date", "product"]).last()["quantity"].reset_index()
        
        # Group by date to get sum of all products stock
        total_daily_stock = daily_prod_stock.groupby("date")["quantity"].sum().reset_index()
        total_daily_stock.columns = ["date", "total_stock"]
        
        # Sort and limit
        total_daily_stock = total_daily_stock.sort_values("date")
        
        return total_daily_stock
