import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from sklearn.linear_model import LinearRegression
from forecasting.preprocessing import prepare_time_series
from forecasting.evaluation import calculate_mae

class StockForecaster:
    """
    StockForecaster predicts product consumption rates and potential stockout dates.
    Uses Moving Average and Linear Regression, selecting the best model based on validation error.
    """
    
    @staticmethod
    def forecast_product(logs, product_name, current_stock, forecast_days=14):
        """
        Calculates the forecast for a specific product.
        Returns:
            dict containing: product, current_stock, daily_consumption, days_remaining,
                            predicted_stockout_date, confidence, method_used, predicted_series
        """
        # 1. Prepare timeseries
        df = prepare_time_series(logs, product_name)
        
        # Default fallback values
        default_res = {
            "product": product_name,
            "current_stock": current_stock,
            "daily_consumption": 0.0,
            "days_remaining": 999.0,  # Or represent as infinite/safe high number
            "predicted_stockout_date": "No stockout predicted (no sales history)",
            "confidence": 0.0,
            "method_used": "None (No History)",
            "predicted_series": []
        }
        
        if df.empty or len(df) < 2:
            return default_res

        # Extract values
        consumptions = df["daily_consumption"].values
        stocks = df["stock"].values
        dates = df["date"].values

        # If all consumption values are 0, we can't forecast stockout
        if np.sum(consumptions) == 0:
            return default_res

        # Check if we have enough history to perform model validation (> 7 days)
        if len(df) >= 8:
            # Time-based validation split: last 3 days as validation
            train_df = df.iloc[:-3]
            val_df = df.iloc[-3:]

            # Model 1: Moving Average (window of 3 days)
            ma_val_pred = [np.mean(train_df["daily_consumption"].values[-3:])] * len(val_df)
            ma_mae = calculate_mae(val_df["daily_consumption"].values, ma_val_pred)

            # Model 2: Linear Regression on stock trend
            X_train = np.arange(len(train_df)).reshape(-1, 1)
            y_train = train_df["stock"].values
            lr_model = LinearRegression()
            lr_model.fit(X_train, y_train)
            
            # Predict validation stock
            X_val = np.arange(len(train_df), len(df)).reshape(-1, 1)
            lr_val_pred_stock = lr_model.predict(X_val)
            # Convert predicted stock to daily consumption: diffs
            lr_val_pred_stock_padded = np.insert(lr_val_pred_stock, 0, train_df["stock"].values[-1])
            lr_val_pred_consumption = np.maximum(0.0, -np.diff(lr_val_pred_stock_padded))
            lr_mae = calculate_mae(val_df["daily_consumption"].values, lr_val_pred_consumption)

            # Select better model
            if lr_mae < ma_mae and lr_model.coef_[0] < 0: # Negative coefficient means stock is decreasing
                method = "Linear Regression"
                daily_consumption = max(0.01, -float(lr_model.coef_[0]))
                mae = lr_mae
            else:
                method = "Moving Average"
                daily_consumption = max(0.01, float(np.mean(consumptions[-5:])))
                mae = ma_mae
                
            confidence = max(0.1, min(1.0, 1.0 - (mae / (daily_consumption + 1e-5))))
        else:
            # Simple fallback model: Moving Average on all available history
            method = "Moving Average (Simple)"
            daily_consumption = max(0.01, float(np.mean(consumptions)))
            confidence = 0.5

        # 2. Calculate remaining days
        if daily_consumption > 0:
            days_remaining = float(current_stock) / daily_consumption
        else:
            days_remaining = 999.0

        # Bound check
        if days_remaining > 365:
            predicted_stockout_date = "Over 1 year"
            days_remaining = 365.0
        else:
            stockout_dt = datetime.now() + timedelta(days=days_remaining)
            predicted_stockout_date = stockout_dt.strftime("%Y-%m-%d")

        # 3. Create predicted stock series for visual plotting
        predicted_series = []
        temp_stock = current_stock
        current_date = datetime.now()
        
        # Add today
        predicted_series.append({
            "date": current_date.strftime("%Y-%m-%d"),
            "stock": temp_stock,
            "type": "Forecast"
        })

        for day in range(1, forecast_days + 1):
            temp_stock = max(0.0, temp_stock - daily_consumption)
            pred_date = current_date + timedelta(days=day)
            predicted_series.append({
                "date": pred_date.strftime("%Y-%m-%d"),
                "stock": temp_stock,
                "type": "Forecast"
            })

        return {
            "product": product_name,
            "current_stock": current_stock,
            "daily_consumption": round(daily_consumption, 2),
            "days_remaining": round(days_remaining, 1),
            "predicted_stockout_date": predicted_stockout_date,
            "confidence": round(confidence * 100, 1),
            "method_used": method,
            "predicted_series": predicted_series
        }
