import numpy as np
import pandas as pd

from .constants import SPECS, curve_cols, market_cols
from .in_sample import in_sample
from .pricing_arrays import pricing_arrays
from .walk_forward import walk_forward


def estimate_spreads(predict, panels, output, tickers, parameter_names, theta0, bounds, window_months,
                     include_outstanding=True):
    columns = ["Date", "cusip_id", "Z_spread", "SettlementDate", "CouponDates", "Cashflows", *market_cols, *curve_cols]
    if include_outstanding:
        columns.append("bond_amt_outstanding")
    results, window_tables, shapley_inputs = {}, {}, {}
    for ticker in tickers:
        panel = pd.read_parquet(
            panels / f"{ticker}_final.parquet",
            columns=columns,
        )
        panel = panel.rename(columns={"cusip_id": "CUSIP"}).sort_values(["Date", "CUSIP"], ignore_index=True)
        result = panel[["Date", "CUSIP"]].assign(Z_spread=panel["Z_spread"] * 10_000)
        if panel.empty:
            for spec in SPECS:
                result[f"Z_pred_{spec}"] = np.nan
        else:
            dates = pd.DatetimeIndex(panel["Date"].unique())
            cusips = pd.Index(sorted(panel["CUSIP"].unique()))
            i, j = dates.get_indexer(panel["Date"]), cusips.get_indexer(panel["CUSIP"])
            actual = np.full((len(dates), len(cusips)), np.nan)
            present = np.zeros(actual.shape, dtype=bool)
            actual[i, j], present[i, j] = result["Z_spread"], True

            book = pricing_arrays(panel, cusips, include_outstanding)
            model, sample_windows, cache = in_sample(predict, book, dates, actual, present, theta0, bounds)
            wf, test_windows, theta = walk_forward(predict, book, dates, actual, present, model["in_sample_iv"],
                                                     cache, theta0, bounds, window_months)
            model.update(wf)
            for spec in SPECS:
                result[f"Z_pred_{spec}"] = model[spec][i, j]
            window_tables[ticker] = pd.DataFrame(
                sample_windows + test_windows,
                columns=["Specification", "Train start", "Train stop", "Test start", "Test stop",
                         "Train quotes", "Panel days", "IV baseline days", "Forecast days", *parameter_names],
            )
            shapley_inputs[ticker] = book, theta

        result.to_parquet(output / f"{ticker}.parquet", index=False)
        results[ticker] = result

    wide_results = {ticker: result.set_index(["Date", "CUSIP"]).unstack("CUSIP")
                    for ticker, result in results.items() if not result.empty}
    return results, wide_results, window_tables, shapley_inputs
