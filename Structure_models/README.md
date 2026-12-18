
# Structural credit models

| Model notebook | Forecast directory |
| --- | --- |
| [Merton](MERTON.ipynb) | `Merton/` |
| [Black–Cox](BLACK_COX.ipynb) | `BlackCox/` |
| [Geske](GESKE.ipynb) | `Geske/` |
| [CreditGrades](CREDITGRADES.ipynb) | `CreditGrades/` |
| [Collin–Dufresne & Goldstein](COLLIN_DUFRESNE_GOLDSTEIN.ipynb) | `CollinDufresneGoldstein/` |
| [Zhou](ZHOU.ipynb) | `Zhou/` |
| [Merton–Heston](MERTON_HESTON.ipynb) | `MertonHeston/` |
| [Merton–Bates](MERTON_BATES.ipynb) | `MertonBates/` |

Each notebook specifies its model, parameters and estimation settings. The shared valuation, calibration, evaluation and plotting functions are in [`utils/`](utils/).

## Data and conventions

Read `../Data/aggregation/{ticker}_final.parquet`, containing daily equity capitalization, SEC debt, EWMA, ATM IV, issue-level Z-spreads, settlement dates, Treasury curve coefficients and contractual cash flows. SEC inputs become available after the filing date. Equity and issuer debt are expressed in USD millions for valuation, cash flows and dirty prices per 100 of face, volatilities and interest rates in annualized decimal units, and observed and predicted Z-spreads in basis points. The existing market spread is produced in [`get_Z_spread.ipynb`](../Data/Z_spreads/get_Z_spread.ipynb).

An issuer has a common asset value and asset volatility on each date. Each CUSIP retains its own coupon schedule and maturity. Missing walk-forward forecasts are retained as NaN.

## Risk-free discounting and model Z-spread

Let ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20I%28u%29%3Du%5C%2Cs%28u%29) be the integrated continuously compounded Svensson Treasury spot rate. With rates quoted in percent,

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20%5Cbegin%7Baligned%7D%20A%28x%29%26%3D%5Cfrac%7B1-e%5E%7B-x%7D%7D%7Bx%7D%2C%5Cqquad%20A%280%29%3D1%2C%5Cqquad%20x%3D%5Cfrac%7Bu%7D%7B%5Ctau_1%7D%2C%5Cquad%20y%3D%5Cfrac%7Bu%7D%7B%5Ctau_2%7D%2C%5C%5C%20I%28u%29%26%3D%5Cfrac%7Bu%7D%7B100%7D%5Cleft%5Bb_0%2Bb_1A%28x%29%2Bb_2%28A%28x%29-e%5E%7B-x%7D%29%2Bb_3%28A%28y%29-e%5E%7B-y%7D%29%5Cright%5D.%20%5Cend%7Baligned%7D)

Let ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20%5Cell) be the time from trade date to settlement and ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20t_j) the time from settlement to payment, using ACT/365.25. With the contractual cash flow ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20CF_%7Bij%7D) for issue ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20i),

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20DF%28t_j%29%3De%5E%7BI%28%5Cell%29-I%28t_j%2B%5Cell%29%7D%2C%5Cqquad%20PV_%7Bij%7D%3DCF_%7Bij%7DDF%28t_j%29.)

For recovery paid at default, the instantaneous forward rate is

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20r_f%28u%29%3DI%27%28u%29%3D%5Cfrac%7Bb_0%2Bb_1e%5E%7B-x%7D%2Bb_2xe%5E%7B-x%7D%2Bb_3ye%5E%7B-y%7D%7D%7B100%7D.)

Obtain the model Z-spread from the dirty price ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20P_i%5E%7B%5Cmathrm%7Bmodel%7D%7D) under continuous compounding.

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20P_i%28z%29%3D%5Csum_j%20PV_%7Bij%7De%5E%7B-zt_j%7D%2C%5Cqquad%20P_i%28z_i%29%3DP_i%5E%7B%5Cmathrm%7Bmodel%7D%7D%2C%5Cqquad%20%5Cwidehat%20Z_i%3D10%5E4z_i.)

The safeguarded Newton step is

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20z_%7B%5Cmathrm%7Bnew%7D%7D%3Dz%2B%5Cfrac%7BP_i%28z%29-P_i%5E%7B%5Cmathrm%7Bmodel%7D%7D%7D%7B%5Csum_j%20t_jPV_%7Bij%7De%5E%7B-zt_j%7D%7D.)

The two bracket endpoints are ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20%5Cln%28P_i%280%29%2FP_i%5E%7B%5Cmathrm%7Bmodel%7D%7D%29%2Ft_%7B%5Cmin%7D) and ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20%5Cln%28P_i%280%29%2FP_i%5E%7B%5Cmathrm%7Bmodel%7D%7D%29%2Ft_%7B%5Cmax%7D).

## Aggregate debt schedule and equity inversion

Let ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20q_i) be outstanding principal and ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20T_i) the remaining maturity of issue ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20i). Use ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20q_i%5E%2A%3Dq_i) for positive outstanding principal and maturity, and zero otherwise. Allocate SEC debt in excess of the known bond principal as follows.

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20%5Cbegin%7Baligned%7D%20B_%7B%5Cmathrm%7Bres%7D%7D%26%3D%5Cmax%5C%21%5Cleft%28%5Cmathrm%7BSTD%7D%2B%5Cmathrm%7BLTD%7D-%5Csum_i%20q_i%5E%2A%2C0%5Cright%29%2C%5C%5C%20B_S%26%3D%5Cmin%5C%21%5Cleft%28%5Cmax%5C%21%5Cleft%28%5Cmathrm%7BSTD%7D-%5Csum_%7BT_i%5Cle%20T_S%7Dq_i%5E%2A%2C0%5Cright%29%2CB_%7B%5Cmathrm%7Bres%7D%7D%5Cright%29%2C%5C%5C%20B_L%26%3DB_%7B%5Cmathrm%7Bres%7D%7D-B_S.%20%5Cend%7Baligned%7D)

The assumed residual maturities are ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20T_S%3D1) year and ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20T_L%3D5) years. The aggregate debt maturity for the single-maturity equity inversions is

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20T_D%3D%5Cmax%5C%21%5Cleft%28%5Cmax_%7Bi%3Aq_i%5E%2A%3E0%7DT_i%2C%5C%20T_S%5Cmathbf%7B1%7D_%7B%5C%7BB_S%3E0%5C%7D%7D%2C%5C%20T_L%5Cmathbf%7B1%7D_%7B%5C%7BB_L%3E0%5C%7D%7D%2C%5C%200%5Cright%29.)

An empty set of listed maturities contributes zero. Geske instead uses the issuer's full sequence of aggregate payments.

For a diffusion with equity option value ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20U%28V%2C%5Csigma_V%29), observed market capitalization ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20E) and equity volatility ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20%5Csigma_E), recover assets by solving

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20U%28V%2C%5Csigma_V%29%3DE%2C%5Cqquad%20%5Csigma_V%20V%20U_V%28V%2C%5Csigma_V%29%3D%5Csigma_E%20E.)

The Merton and Black–Cox solvers use bracketed Newton iteration for ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20V) and a safeguarded secant step for ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20%5Csigma_V). Geske incorporates its calibrated volatility multiplier into the second equation.

## Stochastic interest rates (CDG and Zhou)

### Vasicek calibration

Under the pricing measure,

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20dr_t%3D%5Ckappa_r%28%5Ctheta_r-r_t%29dt%2B%5Ceta%5C%2CdW_t%5Er%2C%5Cqquad%20d%5Clangle%20W%5EV%2CW%5Er%5Crangle_t%3D%5Crho%5C%2Cdt.)

The three-month Treasury spot yield proxies for ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20r_0). Estimate ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20%5Ceta) from trailing daily short-rate changes over `RATE_LOOKBACK` trading days and annualize by ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20%5Csqrt%7B252%7D), using 1% until sufficient history is available. The Vasicek zero-coupon price and integrated-rate variance are

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20%5Cbegin%7Baligned%7D%20P_V%280%2Ct%29%26%3D%5Cexp%5Cleft%5B-%5Ctheta_r%20t-%28r_0-%5Ctheta_r%29B_r%28t%29%2B%5Ctfrac12%5Coperatorname%7BVar%7D%5C%21%5Cleft%28%5Cint_0%5Et%20r_s%5C%2Cds%5Cright%29%5Cright%5D%2C%5C%5C%20B_r%28t%29%26%3D%5Cfrac%7B1-e%5E%7B-%5Ckappa_rt%7D%7D%7B%5Ckappa_r%7D%2C%5C%5C%20%5Coperatorname%7BVar%7D%5C%21%5Cleft%28%5Cint_0%5Et%20r_s%5C%2Cds%5Cright%29%26%3D%5Cfrac%7B%5Ceta%5E2%7D%7B%5Ckappa_r%5E2%7D%5Cleft%5Bt-2B_r%28t%29%2B%5Cfrac%7B1-e%5E%7B-2%5Ckappa_rt%7D%7D%7B2%5Ckappa_r%7D%5Cright%5D.%20%5Cend%7Baligned%7D)

Fit risk-neutral ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20%5Ckappa_r) and ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20%5Ctheta_r) to the observed 1–30 year zero yields each day using a grid for ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20%5Ckappa_r) and bounded linear least squares for ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20%5Ctheta_r). Estimate issuer-specific ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20%5Crho) from the trailing correlation between daily equity returns and short-rate changes as a proxy for asset-rate correlation. Use zero correlation until sufficient history is available. These estimates use market data available on the valuation date, independently of bond Z-spreads.

### Shared initialization and coupon pricing

For ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20B%3D%5Cmathrm%7BSTD%7D%2B%5Cmathrm%7BLTD%7D), initialize assets using a constant-barrier Black–Cox down-and-out equity call with ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20K_0%3D%5Cbeta%20B%20DF%28T_D%29).

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20E%3DC_%7B%5Cmathrm%7BDO%7D%7D%28V%2C%5Csigma_V%3BB%2CK_0%2CT_D%29%2C%5Cqquad%20%5Csigma_E%20E%3D%5Csigma_V%20V%5C%2C%5Cpartial_V%20C_%7B%5Cmathrm%7BDO%7D%7D.)

For the joint diffusion of log-distance to default ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20x_t), short rate and integrated short rate, use Gaussian conditional transitions and scrambled Sobol draws. A local Brownian-bridge approximation accounts for between-grid diffusion defaults.

If ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20w_%5Ctau) is the model-specific writedown at default time ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20%5Ctau), the expected writedown under the payment-forward measure is

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20L%28t%29%3D%5Cfrac%7B%5Cmathbb%20E%5EQ%5Be%5E%7B-%5Cint_0%5Et%20r_s%5C%2Cds%7D%5C%2Cw_%5Ctau%5Cmathbf%7B1%7D_%7B%5C%7B%5Ctau%5Cle%20t%5C%7D%7D%5D%7D%7B%5Cmathbb%20E%5EQ%5Be%5E%7B-%5Cint_0%5Et%20r_s%5C%2Cds%7D%5D%7D.)

Apply the Vasicek risky-to-risk-free price ratio to the observed Treasury discount curve to retain the observed Z-spread discount convention.

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20P_i%5E%7B%5Cmathrm%7Bmodel%7D%7D%3D%5Csum_j%20CF_%7Bij%7DDF%28t_j%29%5B1-L%28t_j%29%5D.)

## Stochastic asset variance (Merton–Heston and Merton–Bates)

### Equity option surface

Read hourly option IV parquets from `../Data/Options/theta_history/{ticker}/greeks_implied_volatility_1h_parquet/`. Use the latest valid daily snapshot of near-the-money and out-of-the-money strikes across expirations. Fit quoted Black-equivalent IVs with the QuantLib analytic Heston or Bates engine under ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20Q).

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20%5Cwidehat%5Cpsi%3D%5Carg%5Cmin_%5Cpsi%5Cfrac%7B1%7D%7BM%7D%5Csum_%7Bj%3D1%7D%5EM%5Cleft%28IV_j%5E%7B%5Cmathrm%7Bmodel%7D%7D%28%5Cpsi%29-IV_j%5E%7B%5Cmathrm%7Bmarket%7D%7D%5Cright%29%5E2.)

Fit the first valid snapshot in each `SURFACE_MONTHS` period and carry the last successful estimates forward. Use the specified initial values until the first successful fit. Dividend yield is based on trailing 365-day cash dividends divided by the current share price. Daily EWMA or ATM IV supplies the current volatility separately.

### Asset parameter mapping and inversion

Approximate equity elasticity by ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20g%3D%5Csigma_E%2F%5Csigma_%7BV%2C%5Cmathrm%7BMerton%7D%7D) from the Merton inversion. With ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20%5Cxi) denoting the volatility-of-volatility coefficient, map the equity surface coefficients to asset coefficients using a locally constant elasticity.

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20%5Ctheta_V%3D%5Cfrac%7B%5Ctheta_E%7D%7Bg%5E2%7D%2C%5Cqquad%20%5Cxi_V%3D%5Cfrac%7B%5Cxi_E%7D%7Bg%7D%2C%5Cqquad%20%5Ckappa_V%3D%5Ckappa_E%2C%5Cqquad%20%5Crho_V%3D%5Crho_E.)

The notebooks denote the asset variance diffusion coefficient ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20%5Cxi_V) by ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20%5Csigma). For asset option value ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20C%28V%2Cv%3BB%2CT_D%29) and current asset variance ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20v), recover ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20V) and ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20v) jointly.

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20E%3DC%28V%2Cv%3BB%2CT_D%29%2C%5Cqquad%20%5Csigma_E%5E2E%5E2%3Dv%5Cleft%5B%28VC_V%29%5E2%2B%5Csigma%5E2C_v%5E2%2B2%5Crho%5Csigma%20VC_VC_v%5Cright%5D.)

The variance-state parameter from the equity surface initializes its calibration. Daily asset variance is recovered from the EWMA or IV input, interpreted as a proxy for instantaneous equity diffusion volatility. The local elasticity mapping is an empirical approximation for transforming the fitted equity-option parameters into asset parameters.

### Affine characteristic function and risky zero-coupon price

For the forward-normalized log return ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20X_T), the continuous stochastic-variance component has the characteristic function ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20%5Cvarphi_H%28u%29%3D%5Cexp%28A%28u%2CT%29%2BB%28u%2CT%29v%29), with

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20%5Cbegin%7Baligned%7D%20h%26%3D%5Ckappa-%5Crho%5Csigma%20iu%2C%5Cqquad%20d%3D%5Csqrt%7Bh%5E2%2B%5Csigma%5E2%28u%5E2%2Biu%29%7D%2C%5Cqquad%20g_h%3D%5Cfrac%7Bh-d%7D%7Bh%2Bd%7D%2C%5C%5C%20B%28u%2CT%29%26%3D%5Cfrac%7Bh-d%7D%7B%5Csigma%5E2%7D%5Cfrac%7B1-e%5E%7B-dT%7D%7D%7B1-g_he%5E%7B-dT%7D%7D%2C%5C%5C%20A%28u%2CT%29%26%3D%5Cfrac%7B%5Ckappa%5Ctheta%7D%7B%5Csigma%5E2%7D%5Cleft%5B%28h-d%29T-2%5Clog%5Cfrac%7B1-g_he%5E%7B-dT%7D%7D%7B1-g_h%7D%5Cright%5D.%20%5Cend%7Baligned%7D)

Use COS quadrature to evaluate the risky zero-coupon price for effective face debt ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20B), its risk-free present value ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20D%3DBDF%28T%29) and ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20m%3D%5Clog%28V%2FD%29).

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20D_%7B%5Cmathrm%7Brisky%7D%7D%28T%29%3DD%5Cleft%281-%5Cmathbb%20E%5EQ%5B%281-e%5E%7Bm%2BX_T%7D%29%5E%2B%5D%5Cright%29.)

The [Eom, Helwege & Huang (2004)](https://doi.org/10.1093/rfs/hhg053) coupon-portfolio approach values each contractual payment as a pro rata risky zero at its own horizon.

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20P_i%5E%7B%5Cmathrm%7Bmodel%7D%7D%3D%5Csum_j%20CF_%7Bij%7DDF%28t_j%29%5Cfrac%7BD_%7B%5Cmathrm%7Brisky%7D%7D%28t_j%29%7D%7BBDF%28t_j%29%7D.)

## Calibration and estimation windows

For issuer inputs ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20%5Cmathbf%20x_t%3D%28E_t%2C%5Csigma_%7BE%2Ct%7D%2C%5Cmathbf%20B_t%2C%5Cmathrm%7Bdate%7D_t%2C%5Cmathbf%20r_t%29) and model parameters ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20%5Ctheta), write ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20%5Cwidehat%20Z_%7Bit%7D%3Df_i%28%5Cmathbf%20x_t%3B%5Ctheta%29). The pricing functions reuse valuations for identical inputs and parameters.

Let ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20%5Cmathcal%20T_i) be the paired observed and baseline model dates in the training sample, ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20n_i%3D%7C%5Cmathcal%20T_i%7C), and ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20N) the number of represented issues. Jointly fit the parameters of each issuer by minimizing equally weighted issue MSEs.

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20%5Cwidehat%5Ctheta%3D%5Cunderset%7B%5Ctheta%5Cin%5CTheta%7D%7B%5Carg%5Cmin%7D%5Cfrac1N%5Csum_%7Bi%3D1%7D%5E%7BN%7D%5Cfrac1%7Bn_i%7D%5Csum_%7Bt%5Cin%5Cmathcal%20T_i%7D%28%5Cwidehat%20Z_%7Bit%7D%28%5Ctheta%29-Z_%7Bit%7D%29%5E2.)

Each observation has weight ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%201%2F%28Nn_i%29). Use L-BFGS-B from the supplied initial parameters, or bounded scalar minimization for Zhou. Retain the candidate with the lowest loss across the optimizer solution, initial values and boundary corners. Fit each volatility specification and training window independently.

### In-sample

The uncalibrated and calibrated spreads for EWMA and IV are

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20%5Cwidehat%20Z_%7Bit%7D%5E%7B%5C%2C0%7D%3Df_i%28%5Cmathbf%20x_t%3B%5Ctheta_0%29%2C%5Cqquad%20%5Cwidehat%20Z_%7Bit%7D%5E%7B%5C%2C%5Cmathrm%7Bcal%7D%7D%3Df_i%28%5Cmathbf%20x_t%3B%5Cwidehat%5Ctheta_%7B%5Cmathrm%7Bfull%7D%7D%29.)

### Walk-forward

Use IV. Let ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20d_0) be the first paired IV date and ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20d%28m%29) the date ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20m) calendar months after ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20d_0). With training length ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20L), test length ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20H) and step ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20S), the windows for ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20k%3D0%2C1%2C%5Cldots) are

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20%5Cbegin%7Baligned%7D%20%5Cmathcal%20W_k%5E%7B%5Cmathrm%7Brolling%7D%7D%26%3D%5Bd%28kS%29%2Cd%28kS%2BL%29%29%2C%5C%5C%20%5Cmathcal%20W_k%5E%7B%5Cmathrm%7Bexpanding%7D%7D%26%3D%5Bd%280%29%2Cd%28kS%2BL%29%29%2C%5C%5C%20%5Cmathcal%20W_k%5E%7B%5Cmathrm%7Btest%7D%7D%26%3D%5Bd%28kS%2BL%29%2Cd%28kS%2BL%2BH%29%29.%20%5Cend%7Baligned%7D)

Fit ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20%5Cwidehat%5Ctheta_k) on the training window. Hold it fixed on the test window while updating daily inputs and recovering assets, then evaluate pooled test forecasts. Set the window lengths in months in each notebook.

### Saved predictions

One parquet per ticker and model contains one row per Date/CUSIP pair with the following fields.

| Column | Specification |
| --- | --- |
| `Date`, `CUSIP`, `Z_spread` | Date, issue, observed spread (bp) |
| `Z_pred_in_sample_ewma` | EWMA in-sample, initial parameters |
| `Z_pred_in_sample_iv` | IV in-sample, initial parameters |
| `Z_pred_in_sample_calib_ewma` | EWMA in-sample, calibrated |
| `Z_pred_in_sample_calib_iv` | IV in-sample, calibrated |
| `Z_pred_wf_rolling_iv` | IV rolling walk-forward |
| `Z_pred_wf_expanding_iv` | IV expanding walk-forward |

The parquets contain forecasts. Parameter tables, option surfaces and Shapley attribution use the intermediate model state. In Merton–Heston, set `RECALCULATE = False` to load saved forecasts and regenerate metrics and spread charts.

## Metrics and confidence intervals

For chronologically paired observations with spreads in bp, let ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20e_t%3D%5Cwidehat%20Z_t-Z_t) and ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20n) be the number of pairs.

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20%5Cbegin%7Baligned%7D%20%5Cmathrm%7BMAE%7D%26%3D%5Cfrac1n%5Csum_t%7Ce_t%7C%2C%26%5Cmathrm%7BMSE%7D%26%3D%5Cfrac1n%5Csum_t%20e_t%5E2%2C%5C%5C%20%5Cmathrm%7BBias%7D%26%3D%5Cfrac1n%5Csum_t%20e_t%2C%26R%5E2%26%3D1-%5Cfrac%7B%5Csum_t%20e_t%5E2%7D%7B%5Csum_t%28Z_t-%5Cbar%20Z%29%5E2%7D.%20%5Cend%7Baligned%7D)

Use Pearson correlation for spread levels and first differences.

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20%5Crho%28x%2Cy%29%3D%5Cfrac%7Bn%5Csum%20xy-%28%5Csum%20x%29%28%5Csum%20y%29%7D%7B%5Csqrt%7B%5Bn%5Csum%20x%5E2-%28%5Csum%20x%29%5E2%5D%5Bn%5Csum%20y%5E2-%28%5Csum%20y%29%5E2%5D%7D%7D.)

Form first differences between consecutive paired dates within a CUSIP before bootstrapping. Daily moment sums allow the same metric formulas to be applied to every resample.

### Circular block bootstrap

For the issues ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20%5Cmathcal%20I_t) with paired observations on day ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20t), compute daily mean squared error.

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20L_t%3D%5Cfrac1%7B%7C%5Cmathcal%20I_t%7C%7D%5Csum_%7Bi%5Cin%5Cmathcal%20I_t%7De_%7Bit%7D%5E2.)

For the all-issuer panel, first average daily MSE within issuers, then across issuers. Choose the circular block length using the [corrected Politis–White method (2009)](https://doi.org/10.1080/07474930802459016) as implemented in [arch](https://arch.readthedocs.io/en/latest/bootstrap/generated/arch.bootstrap.optimal_block_length.html). Use a one-day block for constant series or fewer than 11 dates. Generate 1,000 circular-block resamples of dates, keeping all issues together. The percentile confidence interval for a metric ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20m) is

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20CI_%7B0.95%7D%3D%5Cleft%5BQ_%7B0.025%7D%5C%7Bm%5E%7B%2A%28b%29%7D%5C%7D%2CQ_%7B0.975%7D%5C%7Bm%5E%7B%2A%28b%29%7D%5C%7D%5Cright%5D.)

### Issuer, sample and rating aggregation

Weight issues equally within each issuer and issuers equally within the sample or rating group. For each metric, the denominators count only defined estimates in the original sample or bootstrap draw.

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20%5Cbegin%7Baligned%7D%20m_%7B%5Cmathrm%7Bissuer%7D%7D%26%3D%5Cfrac1N%5Csum_i%20m_i%2C%26%20m_%7B%5Cmathrm%7Bissuer%7D%7D%5E%7B%2A%28b%29%7D%26%3D%5Cfrac1%7BN_b%7D%5Csum_i%20m_i%5E%7B%2A%28b%29%7D%2C%5C%5C%20m_%7B%5Cmathrm%7Ball%7D%7D%26%3D%5Cfrac1J%5Csum_j%20m_j%2C%26%20m_%7B%5Cmathrm%7Ball%7D%7D%5E%7B%2A%28b%29%7D%26%3D%5Cfrac1%7BJ_b%7D%5Csum_j%20m_j%5E%7B%2A%28b%29%7D.%20%5Cend%7Baligned%7D)

Use synchronized calendar blocks across the aggregate panel. Calculate confidence intervals from the aggregated draws. Rating groups use the reported Fitch or S&P rating, including modifiers, from the 2025 issuer snapshot for retrospective analysis.

## Spread plots and historical Shapley attribution

Plot all six predictions against the observed spread for each CUSIP. Begin at the first uncalibrated IV estimate, or the first EWMA estimate or observed date when IV is absent. Use the same symmetric logarithmic scale with a linear range of ±100 bp.

For successive valid forecast dates ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20t%5E-) and ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20t), update factors in a subset ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20S) from their previous values to their current values and evaluate ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20f_i%28S%3B%5Ctheta_t%29) at the current calibrated parameters. For ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20p) changing factors in the set ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20%5Cmathcal%20F), define

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20%5Cphi_%7Bi%2Ck%2Ct%7D%3D%5Csum_%7BS%5Csubseteq%5Cmathcal%20F%5Csetminus%5C%7Bk%5C%7D%7D%5Cfrac%7B%7CS%7C%21%5C%2C%28p-%7CS%7C-1%29%21%7D%7Bp%21%7D%5Cleft%5Bf_i%28S%5Ccup%5C%7Bk%5C%7D%3B%5Ctheta_t%29-f_i%28S%3B%5Ctheta_t%29%5Cright%5D.)

The five factors are equity value, ATM IV, debt, time to maturity and the Treasury curve. In Heston and Bates the IV factor includes the fitted equity option surface. In CDG and Zhou the Treasury factor includes the fitted Vasicek coefficients and issuer-rate correlation, using the same Sobol draws across counterfactuals.

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20%5Csum_%7Bk%5Cin%5Cmathcal%20F%7D%5Cphi_%7Bi%2Ck%2Ct%7D%3Df_i%28%5Cmathbf%20x_t%3B%5Ctheta_t%29-f_i%28%5Cmathbf%20x_%7Bt%5E-%7D%3B%5Ctheta_t%29.)

Recalibration shifts the baseline. For cumulative contributions ![math](https://latex.codecogs.com/svg.image?%5Ctextstyle%20C_%7Bi%2Ck%2Ct%7D), the plotted decomposition is

![formula](https://latex.codecogs.com/svg.image?%5Cdisplaystyle%20C_%7Bi%2Ck%2Ct%7D%3D%5Csum_%7Bt_0%3Cs%5Cle%20t%7D%5Cphi_%7Bi%2Ck%2Cs%7D%2C%5Cqquad%20b_%7Bit%7D%3D%5Cwidehat%20Z_%7Bit%7D-%5Csum_k%20C_%7Bi%2Ck%2Ct%7D%2C%5Cqquad%20%5Cwidehat%20Z_%7Bit%7D%3Db_%7Bit%7D%2B%5Csum_k%20C_%7Bi%2Ck%2Ct%7D.)

Plot weekly means of the baseline and cumulative contributions separately for rolling and expanding windows.

## Model comparison

[`Structure_models_comparison.ipynb`](Structure_models_comparison.ipynb) reads saved predictions and compares the selected models on matched issuer, issue and date observations within each specification. It uses the common metrics above, synchronized circular-block draws and pairwise centered-bootstrap tests with Bonferroni-adjusted p-values.
