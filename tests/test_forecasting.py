import pytest
from datetime import datetime, timedelta
from forecasting.forecaster import StockForecaster

def test_stock_forecaster():
    # Construct 10 days of synthetic sales/refills logs
    now = datetime.now()
    logs = []
    
    # Simulate steady daily sales of 2 bottles per day starting at stock level 20
    stock = 20
    for day in range(10):
        stock -= 2
        logs.append({
            "product": "bottle",
            "quantity": stock,
            "timestamp": (now - timedelta(days=10 - day)).isoformat(),
            "source": "detection",
            "shelf": "Zone A"
        })

    # Forecast stockout date
    forecast = StockForecaster.forecast_product(logs, "bottle", current_stock=10, forecast_days=14)
    
    # 10 stock / 2.0 daily consumption = 5.0 days remaining
    assert forecast["daily_consumption"] == 2.0
    assert forecast["days_remaining"] == 5.0
    
    # Predicted date should be roughly 5 days from now
    expected_stockout_dt = now + timedelta(days=5)
    assert forecast["predicted_stockout_date"] == expected_stockout_dt.strftime("%Y-%m-%d")
