import numpy as np

from .fit_parameters import fit_parameters
from .predict_at import predict_at
from .walk_forward_windows import walk_forward_windows


def walk_forward(predict, data, dates, actual, present, baseline, cache, theta0, bounds, window_months):
    model, windows, parameters = {}, [], {}
    paired = (np.isfinite(baseline) & np.isfinite(actual)).any(axis=1)
    for mode in ["rolling", "expanding"]:
        name = f"wf_{mode}_iv"
        predictions = np.full_like(actual, np.nan)
        parameters[name] = np.full((len(dates), len(theta0)), np.nan)
        model[name] = predictions
        if not paired.any():
            continue

        origin = dates[paired][0]
        for start, cutoff, stop in walk_forward_windows(dates, origin, mode, window_months):
            train = np.flatnonzero((dates >= start) & (dates < cutoff))
            test = np.flatnonzero((dates >= cutoff) & (dates < stop))
            if not len(test):
                continue
            iv_days = np.isfinite(baseline[test]).any(axis=1).sum()
            theta, n_quotes = fit_parameters(predict, data, 4, train, actual, baseline, cache, theta0, bounds)
            if n_quotes:
                forecast = predict_at(predict, data, test, 4, theta, actual.shape, cache)
                predictions[test] = np.where(present[test], forecast, np.nan)
                parameters[name][test] = theta
            forecast_days = np.isfinite(predictions[test]).any(axis=1).sum()
            windows.append([name, start, cutoff, cutoff, stop, n_quotes, len(test), iv_days, forecast_days, *theta])
    return model, windows, parameters
