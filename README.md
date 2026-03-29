# FTMO Trading System

Sistema de trading algorítmic per repte FTMO (1-Step Challenge) basat en Python.

## 🎯 Objectiu

Passar el repte FTMO de $100k amb trading 100% algorítmic, complint totes les regles de la prop firm.

## 📋 Regles FTMO (1-Step Challenge)

| Regla | Valor | Estat |
|-------|-------|-------|
| Profit Target | 10% | ✅ Fàcil |
| Max Daily Loss | 3% | ⚠️ Estricte |
| Max Total Loss | 10% | ⚠️ Estricte |
| Best Day Rule | 50% | ⚠️ Moderat |
| Min Trading Days | 4 | ✅ Fàcil |

## 🏗️ Arquitectura

```
ftmo-trading/
├── src/
│   ├── backtest/
│   │   ├── engine.py          # Motor de backtesting FTMO-compliant
│   │   └── runner.py          # CLI per executar backtests
│   ├── strategy/
│   │   ├── base.py            # Classe base Strategy
│   │   └── momentum.py        # Estratègia momentum (exemple)
│   └── data/
│       └── download_yahoo.py  # Descarrega dades des de Yahoo Finance
├── config/
│   └── ftmo.yaml              # Configuració FTMO (regles, risc, símbols)
├── data/                      # Dades històriques (no incloses al git)
├── tests/                     # Tests unitaris
└── docs/                      # Documentació
```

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

Descarrega dades H1 per EURUSD, GBPUSD, USDJPY (2 anys) des de Yahoo Finance.

### 3. Executa Backtest

```bash
python3 src/backtest/runner.py --symbol EURUSD --strategy momentum
```

**Opcions:**
- `--symbol`: EURUSD, GBPUSD, USDJPY
- `--strategy`: momentum (més estratègies pròximament)
- `--start`: Data inici (YYYY-MM-DD)
- `--end`: Data fi (YYYY-MM-DD)

### 4. Exemple de Sortida

```
============================================================
FTMO BACKTEST - EURUSD - MOMENTUM
============================================================

📊 Account Size: $100,000
🎯 Profit Target: 10.0%
⚠️  Max Daily Loss: 3.0%
⚠️  Max Total Loss: 10.0%

📥 Carregant dades...
✓ Carregades 12353 files per EURUSD
📅 Període: 2024-03-28 - 2026-03-27

🤖 Inicialitzant estratègia: momentum...
🚀 Executant backtest...

============================================================
RESULTATS DEL BACKTEST
============================================================
📈 Total Return:    +167.00%
📊 Sharpe Ratio:    0.000
📉 Max Drawdown:    -157.98%
🎯 Num Trades:      2613
✅ Win Rate:        26.6%
💰 Profit Factor:   1.09
⏱️  Backtest Time:   72.7s

============================================================
VERIFICACIÓ FTMO
============================================================
❌ Max Drawdown (-157.98%) > 10.0%
✅ Profit Target ASSOLIT (167.00% ≥ 10.0%)

============================================================
```

## 🧠 Estratègies

### Momentum Strategy (Inclosa)

Senyals d'entrada:
- Preu > SMA_20 > SMA_50 (uptrend)
- RSI entre 50 i 70 (momentum però no sobrecomprat)
- MACD > Signal

Gestió de risc:
- Position sizing: 1% risc per trade
- Stop loss: ATR x 2
- Take profit: Risk:Reward 1:3

## ⚙️ Configuració

Edita `config/ftmo.yaml`:

```yaml
account_size: 100000

rules:
  profit_target_pct: 10.0
  max_daily_loss_pct: 3.0
  max_total_loss_pct: 10.0

trading:
  symbols:
    - EURUSD
    - GBPUSD
    - USDJPY
  position_sizing:
    risk_per_trade_pct: 1.0
    max_positions: 3
```

## 📝 Crear Nova Estratègia

```python
from src.strategy.base import Strategy
import pandas as pd

class MyStrategy(Strategy):
    def generate_signals(self, symbol, bar, historical_data):
        # La teva lògica aquí
        # Retorna: 'buy', 'sell', o None
        pass
    
    def calculate_stop_loss(self, symbol, bar, signal):
        # Personalitza stop loss
        pass
```

## 📚 Referències

- Repositoris inspiradors: [Nunchi](https://github.com/Nunchi-trade/auto-researchtrading), [TradingAgents](https://github.com/TauricResearch/TradingAgents)
- FTMO Rules: https://ftmo.com/en/

## 🤝 Contribucions

Aquest és un projecte personal per al repte FTMO. Suggeriments benvinguts!

---

**Estat:** 🚧 En desenvolupament | **Versió:** 0.1.0