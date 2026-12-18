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

Let $I(u)=u\,s(u)$ be the integrated continuously compounded Svensson Treasury spot rate. With rates quoted in percent,

$$
\begin{aligned}
A(x)&=\frac{1-e^{-x}}{x},\qquad A(0)=1,\qquad x=\frac{u}{\tau_1},\quad y=\frac{u}{\tau_2},\\
I(u)&=\frac{u}{100}\left[b_0+b_1A(x)+b_2(A(x)-e^{-x})+b_3(A(y)-e^{-y})\right].
\end{aligned}
$$

Let $\ell$ be the time from trade date to settlement and $t_j$ the time from settlement to payment, using ACT/365.25. With the contractual cash flow $CF_{ij}$ for issue $i$,

$$
DF(t_j)=e^{I(\ell)-I(t_j+\ell)},\qquad PV_{ij}=CF_{ij}DF(t_j).
$$

For recovery paid at default, the instantaneous forward rate is

$$
r_f(u)=I'(u)=\frac{b_0+b_1e^{-x}+b_2xe^{-x}+b_3ye^{-y}}{100}.
$$

Obtain the model Z-spread from the dirty price $P_i^{\mathrm{model}}$ under continuous compounding.

$$
P_i(z)=\sum_j PV_{ij}e^{-zt_j},\qquad P_i(z_i)=P_i^{\mathrm{model}},\qquad \widehat Z_i=10^4z_i.
$$

The safeguarded Newton step is

$$
z_{\mathrm{new}}=z+\frac{P_i(z)-P_i^{\mathrm{model}}}{\sum_j t_jPV_{ij}e^{-zt_j}}.
$$

The two bracket endpoints are $\ln(P_i(0)/P_i^{\mathrm{model}})/t_{\min}$ and $\ln(P_i(0)/P_i^{\mathrm{model}})/t_{\max}$.

## Aggregate debt schedule and equity inversion

Let $q_i$ be outstanding principal and $T_i$ the remaining maturity of issue $i$. Use $q_i^*=q_i$ for positive outstanding principal and maturity, and zero otherwise. Allocate SEC debt in excess of the known bond principal as follows.

$$
\begin{aligned}
B_{\mathrm{res}}&=\max\!\left(\mathrm{STD}+\mathrm{LTD}-\sum_i q_i^*,0\right),\\
B_S&=\min\!\left(\max\!\left(\mathrm{STD}-\sum_{T_i\le T_S}q_i^*,0\right),B_{\mathrm{res}}\right),\\
B_L&=B_{\mathrm{res}}-B_S.
\end{aligned}
$$

The assumed residual maturities are $T_S=1$ year and $T_L=5$ years. The aggregate debt maturity for the single-maturity equity inversions is

$$
T_D=\max\!\left(\max_{i:q_i^*>0}T_i,\ T_S\mathbf{1}_{\{B_S>0\}},\ T_L\mathbf{1}_{\{B_L>0\}},\ 0\right).
$$

An empty set of listed maturities contributes zero. Geske instead uses the issuer's full sequence of aggregate payments.

For a diffusion with equity option value $U(V,\sigma_V)$, observed market capitalization $E$ and equity volatility $\sigma_E$, recover assets by solving

$$
U(V,\sigma_V)=E,\qquad \sigma_V V U_V(V,\sigma_V)=\sigma_E E.
$$

The Merton and Black–Cox solvers use bracketed Newton iteration for $V$ and a safeguarded secant step for $\sigma_V$. Geske incorporates its calibrated volatility multiplier into the second equation.

## Stochastic interest rates (CDG and Zhou)

### Vasicek calibration

Under the pricing measure,

$$
dr_t=\kappa_r(\theta_r-r_t)dt+\eta\,dW_t^r,\qquad d\langle W^V,W^r\rangle_t=\rho\,dt.
$$

The three-month Treasury spot yield proxies for $r_0$. Estimate $\eta$ from trailing daily short-rate changes over `RATE_LOOKBACK` trading days and annualize by $\sqrt{252}$, using 1% until sufficient history is available. The Vasicek zero-coupon price and integrated-rate variance are

$$
\begin{aligned}
P_V(0,t)&=\exp\left[-\theta_r t-(r_0-\theta_r)B_r(t)+\tfrac12\operatorname{Var}\!\left(\int_0^t r_s\,ds\right)\right],\\
B_r(t)&=\frac{1-e^{-\kappa_rt}}{\kappa_r},\\
\operatorname{Var}\!\left(\int_0^t r_s\,ds\right)&=\frac{\eta^2}{\kappa_r^2}\left[t-2B_r(t)+\frac{1-e^{-2\kappa_rt}}{2\kappa_r}\right].
\end{aligned}
$$

Fit risk-neutral $\kappa_r$ and $\theta_r$ to the observed 1–30 year zero yields each day using a grid for $\kappa_r$ and bounded linear least squares for $\theta_r$. Estimate issuer-specific $\rho$ from the trailing correlation between daily equity returns and short-rate changes as a proxy for asset-rate correlation. Use zero correlation until sufficient history is available. These estimates use market data available on the valuation date, independently of bond Z-spreads.

### Shared initialization and coupon pricing

For $B=\mathrm{STD}+\mathrm{LTD}$, initialize assets using a constant-barrier Black–Cox down-and-out equity call with $K_0=\beta B DF(T_D)$.

$$
E=C_{\mathrm{DO}}(V,\sigma_V;B,K_0,T_D),\qquad \sigma_E E=\sigma_V V\,\partial_V C_{\mathrm{DO}}.
$$

For the joint diffusion of log-distance to default $x_t$, short rate and integrated short rate, use Gaussian conditional transitions and scrambled Sobol draws. A local Brownian-bridge approximation accounts for between-grid diffusion defaults.

If $w_\tau$ is the model-specific writedown at default time $\tau$, the expected writedown under the payment-forward measure is

$$
L(t)=\frac{\mathbb E^Q[e^{-\int_0^t r_s\,ds}\,w_\tau\mathbf{1}_{\{\tau\le t\}}]}{\mathbb E^Q[e^{-\int_0^t r_s\,ds}]}.
$$

Apply the Vasicek risky-to-risk-free price ratio to the observed Treasury discount curve to retain the observed Z-spread discount convention.

$$
P_i^{\mathrm{model}}=\sum_j CF_{ij}DF(t_j)[1-L(t_j)].
$$

## Stochastic asset variance (Merton–Heston and Merton–Bates)

### Equity option surface

Read hourly option IV parquets from `../Data/Options/theta_history/{ticker}/greeks_implied_volatility_1h_parquet/`. Use the latest valid daily snapshot of near-the-money and out-of-the-money strikes across expirations. Fit quoted Black-equivalent IVs with the QuantLib analytic Heston or Bates engine under $Q$.

$$
\widehat\psi=\arg\min_\psi\frac{1}{M}\sum_{j=1}^M\left(IV_j^{\mathrm{model}}(\psi)-IV_j^{\mathrm{market}}\right)^2.
$$

Fit the first valid snapshot in each `SURFACE_MONTHS` period and carry the last successful estimates forward. Use the specified initial values until the first successful fit. Dividend yield is based on trailing 365-day cash dividends divided by the current share price. Daily EWMA or ATM IV supplies the current volatility separately.

### Asset parameter mapping and inversion

Approximate equity elasticity by $g=\sigma_E/\sigma_{V,\mathrm{Merton}}$ from the Merton inversion. With $\xi$ denoting the volatility-of-volatility coefficient, map the equity surface coefficients to asset coefficients using a locally constant elasticity.

$$
\theta_V=\frac{\theta_E}{g^2},\qquad \xi_V=\frac{\xi_E}{g},\qquad \kappa_V=\kappa_E,\qquad \rho_V=\rho_E.
$$

The notebooks denote the asset variance diffusion coefficient $\xi_V$ by $\sigma$. For asset option value $C(V,v;B,T_D)$ and current asset variance $v$, recover $V$ and $v$ jointly.

$$
E=C(V,v;B,T_D),\qquad \sigma_E^2E^2=v\left[(VC_V)^2+\sigma^2C_v^2+2\rho\sigma VC_VC_v\right].
$$

The variance-state parameter from the equity surface initializes its calibration. Daily asset variance is recovered from the EWMA or IV input, interpreted as a proxy for instantaneous equity diffusion volatility. The local elasticity mapping is an empirical approximation for transforming the fitted equity-option parameters into asset parameters.

### Affine characteristic function and risky zero-coupon price

For the forward-normalized log return $X_T$, the continuous stochastic-variance component has the characteristic function $\varphi_H(u)=\exp(A(u,T)+B(u,T)v)$, with

$$
\begin{aligned}
h&=\kappa-\rho\sigma iu,\qquad d=\sqrt{h^2+\sigma^2(u^2+iu)},\qquad g_h=\frac{h-d}{h+d},\\
B(u,T)&=\frac{h-d}{\sigma^2}\frac{1-e^{-dT}}{1-g_he^{-dT}},\\
A(u,T)&=\frac{\kappa\theta}{\sigma^2}\left[(h-d)T-2\log\frac{1-g_he^{-dT}}{1-g_h}\right].
\end{aligned}
$$

Use COS quadrature to evaluate the risky zero-coupon price for effective face debt $B$, its risk-free present value $D=BDF(T)$ and $m=\log(V/D)$.

$$
D_{\mathrm{risky}}(T)=D\left(1-\mathbb E^Q[(1-e^{m+X_T})^+]\right).
$$

The [Eom, Helwege & Huang (2004)](https://doi.org/10.1093/rfs/hhg053) coupon-portfolio approach values each contractual payment as a pro rata risky zero at its own horizon.

$$
P_i^{\mathrm{model}}=\sum_j CF_{ij}DF(t_j)\frac{D_{\mathrm{risky}}(t_j)}{BDF(t_j)}.
$$

## Calibration and estimation windows

For issuer inputs $\mathbf x_t=(E_t,\sigma_{E,t},\mathbf B_t,\mathrm{date}_t,\mathbf r_t)$ and model parameters $\theta$, write $\widehat Z_{it}=f_i(\mathbf x_t;\theta)$. The pricing functions reuse valuations for identical inputs and parameters.

Let $\mathcal T_i$ be the paired observed and baseline model dates in the training sample, $n_i=|\mathcal T_i|$, and $N$ the number of represented issues. Jointly fit the parameters of each issuer by minimizing equally weighted issue MSEs.

$$
\widehat\theta=\underset{\theta\in\Theta}{\arg\min}\frac1N\sum_{i=1}^{N}\frac1{n_i}\sum_{t\in\mathcal T_i}(\widehat Z_{it}(\theta)-Z_{it})^2.
$$

Each observation has weight $1/(Nn_i)$. Use L-BFGS-B from the supplied initial parameters, or bounded scalar minimization for Zhou. Retain the candidate with the lowest loss across the optimizer solution, initial values and boundary corners. Fit each volatility specification and training window independently.

### In-sample

The uncalibrated and calibrated spreads for EWMA and IV are

$$
\widehat Z_{it}^{\,0}=f_i(\mathbf x_t;\theta_0),\qquad \widehat Z_{it}^{\,\mathrm{cal}}=f_i(\mathbf x_t;\widehat\theta_{\mathrm{full}}).
$$

### Walk-forward

Use IV. Let $d_0$ be the first paired IV date and $d(m)$ the date $m$ calendar months after $d_0$. With training length $L$, test length $H$ and step $S$, the windows for $k=0,1,\ldots$ are

$$
\begin{aligned}
\mathcal W_k^{\mathrm{rolling}}&=[d(kS),d(kS+L)),\\
\mathcal W_k^{\mathrm{expanding}}&=[d(0),d(kS+L)),\\
\mathcal W_k^{\mathrm{test}}&=[d(kS+L),d(kS+L+H)).
\end{aligned}
$$

Fit $\widehat\theta_k$ on the training window. Hold it fixed on the test window while updating daily inputs and recovering assets, then evaluate pooled test forecasts. Set the window lengths in months in each notebook.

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

For chronologically paired observations with spreads in bp, let $e_t=\widehat Z_t-Z_t$ and $n$ be the number of pairs.

$$
\begin{aligned}
\mathrm{MAE}&=\frac1n\sum_t|e_t|,&\mathrm{MSE}&=\frac1n\sum_t e_t^2,\\
\mathrm{Bias}&=\frac1n\sum_t e_t,&R^2&=1-\frac{\sum_t e_t^2}{\sum_t(Z_t-\bar Z)^2}.
\end{aligned}
$$

Use Pearson correlation for spread levels and first differences.

$$
\rho(x,y)=\frac{n\sum xy-(\sum x)(\sum y)}{\sqrt{[n\sum x^2-(\sum x)^2][n\sum y^2-(\sum y)^2]}}.
$$

Form first differences between consecutive paired dates within a CUSIP before bootstrapping. Daily moment sums allow the same metric formulas to be applied to every resample.

### Circular block bootstrap

For the issues $\mathcal I_t$ with paired observations on day $t$, compute daily mean squared error.

$$
L_t=\frac1{|\mathcal I_t|}\sum_{i\in\mathcal I_t}e_{it}^2.
$$

For the all-issuer panel, first average daily MSE within issuers, then across issuers. Choose the circular block length using the [corrected Politis–White method (2009)](https://doi.org/10.1080/07474930802459016) as implemented in [arch](https://arch.readthedocs.io/en/latest/bootstrap/generated/arch.bootstrap.optimal_block_length.html). Use a one-day block for constant series or fewer than 11 dates. Generate 1,000 circular-block resamples of dates, keeping all issues together. The percentile confidence interval for a metric $m$ is

$$
CI_{0.95}=\left[Q_{0.025}\{m^{*(b)}\},Q_{0.975}\{m^{*(b)}\}\right].
$$

### Issuer, sample and rating aggregation

Weight issues equally within each issuer and issuers equally within the sample or rating group. For each metric, the denominators count only defined estimates in the original sample or bootstrap draw.

$$
\begin{aligned}
m_{\mathrm{issuer}}&=\frac1N\sum_i m_i,& m_{\mathrm{issuer}}^{*(b)}&=\frac1{N_b}\sum_i m_i^{*(b)},\\
m_{\mathrm{all}}&=\frac1J\sum_j m_j,& m_{\mathrm{all}}^{*(b)}&=\frac1{J_b}\sum_j m_j^{*(b)}.
\end{aligned}
$$

Use synchronized calendar blocks across the aggregate panel. Calculate confidence intervals from the aggregated draws. Rating groups use the reported Fitch or S&P rating, including modifiers, from the 2025 issuer snapshot for retrospective analysis.

## Spread plots and historical Shapley attribution

Plot all six predictions against the observed spread for each CUSIP. Begin at the first uncalibrated IV estimate, or the first EWMA estimate or observed date when IV is absent. Use the same symmetric logarithmic scale with a linear range of ±100 bp.

For successive valid forecast dates $t^-$ and $t$, update factors in a subset $S$ from their previous values to their current values and evaluate $f_i(S;\theta_t)$ at the current calibrated parameters. For $p$ changing factors in the set $\mathcal F$, define

$$
\phi_{i,k,t}=\sum_{S\subseteq\mathcal F\setminus\{k\}}\frac{|S|!\,(p-|S|-1)!}{p!}\left[f_i(S\cup\{k\};\theta_t)-f_i(S;\theta_t)\right].
$$

The five factors are equity value, ATM IV, debt, time to maturity and the Treasury curve. In Heston and Bates the IV factor includes the fitted equity option surface. In CDG and Zhou the Treasury factor includes the fitted Vasicek coefficients and issuer-rate correlation, using the same Sobol draws across counterfactuals.

$$
\sum_{k\in\mathcal F}\phi_{i,k,t}=f_i(\mathbf x_t;\theta_t)-f_i(\mathbf x_{t^-};\theta_t).
$$

Recalibration shifts the baseline. For cumulative contributions $C_{i,k,t}$, the plotted decomposition is

$$
C_{i,k,t}=\sum_{t_0<s\le t}\phi_{i,k,s},\qquad b_{it}=\widehat Z_{it}-\sum_k C_{i,k,t},\qquad \widehat Z_{it}=b_{it}+\sum_k C_{i,k,t}.
$$

Plot weekly means of the baseline and cumulative contributions separately for rolling and expanding windows.

## Model comparison

[`Structure_models_comparison.ipynb`](Structure_models_comparison.ipynb) reads saved predictions and compares the selected models on matched issuer, issue and date observations within each specification. It uses the common metrics above, synchronized circular-block draws and pairwise centered-bootstrap tests with Bonferroni-adjusted p-values.
