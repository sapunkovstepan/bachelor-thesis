library(urca)
library(tseries)
library(vars)

df <- read.csv('/Users/stepan/Documents/ВКР/Scripts/Structure_models/BA.csv')

df <- df[, c("Date", "Z_spread_bps", "Merton_IV_spread_bps")]
df$Date <- as.Date(df$Date)

matplot(df$Date, df[-1], type = "l")

# Тесты на стационарность
lapply(df[-1], kpss.test, null = "Level")
lapply(df[-1], \(x) summary(ur.df(x, type = "drift", selectlags = "AIC")))

# Проверка на коинтеграцию
lags <- VARselect(df[-1], lag.max = 100, type = "const")$selection

K <- max(2, lags["SC(n)"])
K
johansen <- ca.jo(df[-1],
                  type = "trace", ecdet = "const",
                  K = as.integer(K))

summary(johansen)

# Оценка VECM
jo <- ca.jo(df[, c("Z_spread_bps", "Merton_IV_spread_bps")],
            type = "trace", ecdet = "const", K = 6)

vecm <- cajorls(jo, r = 1)
summary(vecm$rlm)

jo@V

v <- vec2var(jo, r = 1)

# Проверка автокорреляции остатков
serial.test(v, lags.pt = 40, type = "PT.adjusted")

res <- residuals(v)
acf(res[, "Z_spread_bps"], main = "Residuals of Z-spread")
acf(res[, "Merton_IV_spread_bps"], main = "Residuals of Merton spread")

# Импульсные отклики
plot(irf(v, impulse = "Z_spread_bps",
         response = "Merton_IV_spread_bps",
         n.ahead = 150, boot = TRUE, runs = 1000))

plot(irf(v, impulse = "Merton_IV_spread_bps",
         response = "Z_spread_bps",
         n.ahead = 150, boot = TRUE, runs = 1000))

# Проверка устойчивости к порядку переменных
# при разложении по Холецкому
jo2 <- ca.jo(df[, c("Merton_IV_spread_bps", "Z_spread_bps")],
             type = "trace", ecdet = "const", K = 12)

vecm2 <- cajorls(jo2, r = 1)
summary(vecm2$rlm)

v2 <- vec2var(jo2, r = 1)

serial.test(v2, lags.pt = 40, type = "PT.adjusted")

plot(irf(v2, impulse = "Z_spread_bps",
         response = "Merton_IV_spread_bps",
         n.ahead = 150, boot = TRUE, runs = 1000))

plot(irf(v2, impulse = "Merton_IV_spread_bps",
         response = "Z_spread_bps",
         n.ahead = 150, boot = TRUE, runs = 1000))