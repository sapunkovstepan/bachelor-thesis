import numpy as np

from .predict_at import predict_at


def calibration_loss(theta, predict, data, vol_col, rows, observed, paired, weights, cache):
    model = predict_at(predict, data, rows, vol_col, theta, observed.shape, cache)
    error = model[paired] - observed[rows][paired]
    return np.dot(weights, error**2) if np.isfinite(error).all() else 1e20
