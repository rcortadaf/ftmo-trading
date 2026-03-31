# FTMO Trading System v1.0

Sistema de trading algorítmic per repte FTMO (1-Step Challenge) basat en Python.

## 🎯 Estratègia Activa: Nunchi Forex EOD

Estratègia **6-signal ensemble** amb tancament diari obligatori (EOD) per complir normativa FTMO.

### Característiques

- **6 Senyals:** Momentum, EMA, RSI, MACD, Bollinger, Volatilitat
- **Majority Vote:** 4/6 senyals per entrar
- **Tancament EOD:** 21:00 UTC (no overnight risk)
- **3 Símbols:** EURUSD, GBPUSD, USDJPY
- **Timeframe:** H1

## 📊 Resultats de Backtest

### Últims 60 dies

| Mètrica | Valor |
|---------|-------|
| **Return** | 2.15% |
| **Win Rate** | 57.1% |
| **Max Drawdown** | 0.37% |
| **Sharpe Ratio** | 6.6 |
| **Durada Mitjana** | 2.8 hores |
| **Trades/Dia** | ~5 |
| **Total Trades** | 301 |

### Compliment FTMO

| Regla | Requerit | Resultat | Estat |
|-------|----------|----------|-------|
| Profit Target | 10% | 2.15%/mes | ✅ En progrés |
| Max Daily Loss | 3% | 0.37% | ✅ |
| Max Total Loss | 10% | 0.37% | ✅ |
| Min Trading Days | 4 | >30 dies | ✅ |

## 💼 Exemples de Trades Típics

### Configuració Actual
- **Equity:** $100,000
- **Position Sizing:** 50% per símbol = $50,000 per trade
- **Cooldown:** 6 hores entre trades

### Exemple 1: Trade Guanyador (EURUSD)

```
Hora entrada:     10:00 UTC
Hora sortida:     13:30 UTC (EOD 21:00 si no ha sortit abans)
Durada:           3.5 hores
Direcció:         LONG

Senyals actius:   5/6
  ✅ Momentum 12h:   Preu > threshold
  ✅ EMA Cross:      EMA(7) > EMA(26)
  ✅ RSI:            RSI = 55 (> 50)
  ✅ MACD:           Histogram > 0
  ✅ BB Compression: Percentil < 90

Preu entrada:     1.0850
Preu sortida:     1.0865 (ATR Stop o RSI > 69)
Pips guanyats:    +15 pips
PnL:              +$69.00 (+0.069%)
```

### Exemple 2: Trade Perdedor (GBPUSD)

```
Hora entrada:     14:00 UTC
Hora sortida:     16:30 UTC (ATR Stop)
Durada:           2.5 hores
Direcció:         SHORT

Senyals actius:   4/6
  ✅ Momentum:       Ret 12h < -threshold
  ✅ EMA:            EMA(7) < EMA(26)
  ✅ RSI:            RSI = 48 (< 50)
  ✅ MACD:           Histogram < 0

Preu entrada:     1.2650
Preu sortida:     1.2662 (Stop ATR 5.5x = +12 pips)
Pips perduts:     -12 pips
PnL:              -$47.50 (-0.048%)
```

### Exemple 3: EOD Forçat (USDJPY)

```
Hora entrada:     18:00 UTC
Hora sortida:     21:00 UTC (EOD obligatori)
Durada:           3 hores
Direcció:         LONG

Preu entrada:     149.50
Preu sortida:     149.55 (tancament EOD, encara en guany)
Pips guanyats:    +5 pips
PnL:              +$16.70 (+0.017%)
```

## 📈 Estadístiques de Trades

### Distribució de Durada
- **< 2 hores:** 25% dels trades
- **2-4 hores:** 50% dels trades (mitjana 2.8h)
- **4-6 hores:** 20% dels trades
- **> 6 hores:** 5% dels trades (fins EOD 21:00)

### Ratios de Guany/Pèrdua
- **Avg Win:** +0.12% per trade
- **Avg Loss:** -0.08% per trade
- **Profit Factor:** ~1.5
- **Expectancy:** +0.04% per trade

### Exposició
- **Màxima:** 3 símbols oberts = $150,000 (150% exposició)
- **Mitjana:** 1.2 símbols oberts = $60,000 (60% exposició)
- **Risk per trade:** ~0.5-1% equity (ATR 5.5x)

## 🚀 Quick Start

### 1. Instal·lació

```bash
cd /root/ftmo-trading
pip install -r requirements.txt
```

### 2. Descarrega Dades

```bash
python3 src/data/download_yahoo.py
```

### 3. Executa Backtest (60 dies)

```bash
python3 src/backtest/runner_60days.py
```

### 4. Executa Backtest (30 dies EOD)

```bash
python3 src/backtest/runner_30days.py
```

## 📝 Estructura del Repo

```
ftmo-trading/
├── src/
│   ├── backtest/
│   │   ├── engine_v2.py          # Motor target-position
│   │   ├── runner_nunchi.py      # Runner original
│   │   ├── runner_30days.py      # 30 dies EOD
│   │   ├── runner_60days.py      # 60 dies EOD
│   │   └── runner_analytics.py   # Amb analytics
│   ├── strategy/
│   │   ├── base.py               # Classe base
│   │   ├── momentum.py           # Estratègia simple
│   │   ├── nunchi_forex.py       # Nunchi v1.0 (sense EOD)
│   │   ├── nunchi_forex_eod.py   # Nunchi EOD v1.0 ✅ ACTIVA
│   │   └── nunchi_forex_analytics.py  # Amb tracking
│   └── data/
│       └── download_yahoo.py     # Descàrrega dades
├── config/
│   └── ftmo.yaml                 # Configuració FTMO
├── data/                         # Dades històriques
└── README.md                     # Aquest fitxer
```

## 🎓 Paràmetres de l'Estratègia

```python
# Position Sizing
POSITION_PCT = 0.50      # 50% per símbol

# Gestió de Risc
ATR_MULT = 5.5           # ATR trailing stop
COOLDOWN_BARS = 6        # 6 hores entre trades

# Senyals
MIN_VOTES = 4            # 4/6 senyals
RSI_PERIOD = 8
RSI_OVERBOUGHT = 69
RSI_OVERSOLD = 31
EMA_FAST = 7
EMA_SLOW = 26

# EOD
EOD_HOUR = 21            # Tancar a les 21:00 UTC
```

## ⚠️ Advertències

1. **Past performance is not indicative of future results**
2. **EOD limita guanys:** Tancament obligatori a les 21:00 UTC
3. **Projecció:** ~10% en 9 mesos (no en 30 dies)
4. **Drawdown baix:** 0.37% vs límit 10% (marge de seguretat gran)

## 🔮 Roadmap

- [x] Estratègia base Nunchi
- [x] Implementació EOD (tancament diari)
- [x] Analytics corregits
- [x] Backtests 30/60 dies
- [ ] Connector cTrader API
- [ ] Paper trading
- [ ] Optimització de paràmetres
- [ ] Multi-timeframe (H4)

## 📚 Referències

- [Nunchi Auto-Research Trading](https://github.com/Nunchi-trade/auto-researchtrading)
- [FTMO Rules](https://ftmo.com/en/)

## 🤝 Disclaimer

Aquest és un projecte personal per al repte FTMO. No és consell financer. El trading comporta riscos.

---

**Versió:** 1.0.0  
**Última actualització:** 2026-03-31  
**Estat:** ✅ Llest per paper trading