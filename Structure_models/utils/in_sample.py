import numpy as np
import pandas as pd

from .fit_parameters import fit_parameters
from .predict_at import predict_at


def in_sample(predict, data, dates, actual, present, theta0, bounds):
    model, windows, cache = {}, [], {}
    all_days = np.arange(len(dates))
    for vol_col, suffix in [(3, "ewma"), (4, "iv")]:
        baseline = predict_at(predict, data, all_days, vol_col, theta0, actual.shape, cache)
        baseline[~present] = np.nan
        model[f"in_sample_{suffix}"] = baseline
        theta, n_quotes = fit_parameters(predict, data, vol_col, all_days, actual, baseline, cache, theta0, bounds)
        name = f"in_sample_calib_{suffix}"
        if n_quotes:
            model[name] = predict_at(predict, data, all_days, vol_col, theta, actual.shape, cache)
        else:
            model[name] = np.full_like(actual, np.nan)
        model[name][~present] = np.nan
        windows.append([name, dates[0], dates[-1] + pd.Timedelta(days=1), pd.NaT, pd.NaT, n_quotes,
                        np.nan, np.nan, np.nan, *theta])
    return model, windows, cache
