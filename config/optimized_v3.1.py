"""
Nunchi Forex Strategy v3.1 - OPTIMITZAT (Grid Search)
Millors paràmetres trobats: Return 8.91%, Sharpe 20.73, MaxDD 0.21%
"""

# ========== CONFIGURACIÓ OPTIMITZADA ==========
# Grid Search Results - 144 combinacions provades

SYMBOLS = [
    "EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", 
    "EURGBP", "USDCHF", "GBPJPY", "NZDUSD"
]

# Paràmetres optimitzats (TOP 1 del grid search)
POSITION_PCT = 0.70      # 70% per símbol (abans 50%)
COOLDOWN_BARS = 4        # 4 hores (abans 6h)
MIN_VOTES = 3            # 3/6 vots (abans 4/6)
ATR_MULT = 5.5           # 5.5x ATR (igual)

# Altres paràmetres (no optimitzats, valors estàndard)
RSI_PERIOD = 8
RSI_OVERBOUGHT = 69
RSI_OVERSOLD = 31
EMA_FAST = 7
EMA_SLOW = 26
MACD_FAST = 14
MACD_SLOW = 23
MACD_SIGNAL = 9
BB_PERIOD = 7
BB_THRESHOLD = 90
BASE_THRESHOLD = 0.012
VOL_LOOKBACK = 36
TARGET_VOL = 0.015
EOD_HOUR = 21

# ========== RESULTATS ESPERATS ==========
# Basat en backtest 60 dies amb 9 símbols:
# - Return: +8.91%
# - Sharpe: 20.73
# - Max Drawdown: 0.21%
# - Win Rate: 58.3%
# - Projecció FTMO: ~4.45% mensual = 10% en ~2.2 mesos
