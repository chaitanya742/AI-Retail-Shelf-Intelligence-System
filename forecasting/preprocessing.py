import pandas as pd
import numpy as np

def prepare_time_series(logs, product_name):
    """
    Filters and aggregates logs to compile daily inventory levels and daily sales for a product.
    Returns:
        pd.DataFrame with columns: date, stock, daily_consumption
    """
    if not logs:
        return pd.DataFrame(columns=["date", "stock", "daily_consumption"])

    # Convert to DataFrame
    df = pd.DataFrame(logs)
    
    # Filter for target product
    df = df[df["product"] == product_name].copy()
    if df.empty:
        return pd.DataFrame(columns=["date", "stock", "daily_consumption"])

    # Parse timestamps
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df["date"] = df["timestamp"].dt.date
    
    # Sort chronologically
    df = df.sort_values("timestamp")
    
    # Group by date to get the final stock level of each day
    daily_stock = df.groupby("date").last()["quantity"].reset_index()
    daily_stock.columns = ["date", "stock"]
    
    # Calculate daily consumption (change in stock if decreased, else 0 or use sales records if present)
    # Since logs might contain refills, consumption is positive when stock decreases day-to-day.
    daily_stock["date"] = pd.to_datetime(daily_stock["date"])
    daily_stock = daily_stock.set_index("date").resample("D").ffill().reset_index()
    
    # Compute consumption as max(0, stock[t-1] - stock[t])
    stock_series = daily_stock["stock"].values
    consumption = [0.0]
    for i in range(1, len(stock_series)):
        diff = stock_series[i-1] - stock_series[i]
        consumption.append(max(0.0, float(diff)))
        
    daily_stock["daily_consumption"] = consumption
    
    return daily_stock
