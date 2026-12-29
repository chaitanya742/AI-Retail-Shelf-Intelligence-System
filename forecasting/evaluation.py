import numpy as np

def calculate_mae(actual, predicted):
    """
    Computes Mean Absolute Error.
    """
    actual = np.array(actual)
    predicted = np.array(predicted)
    if len(actual) == 0 or len(predicted) == 0:
        return float('inf')
    return float(np.mean(np.abs(actual - predicted)))

def calculate_rmse(actual, predicted):
    """
    Computes Root Mean Squared Error.
    """
    actual = np.array(actual)
    predicted = np.array(predicted)
    if len(actual) == 0 or len(predicted) == 0:
        return float('inf')
    return float(np.sqrt(np.mean((actual - predicted) ** 2)))
