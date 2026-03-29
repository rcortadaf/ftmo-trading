# FTMO Trading System

Sistema de trading algorítmic per repte FTMO (1-Step Challenge).

## Estructura

```
ftmo-trading/
├── src/              # Codi font
│   ├── backtest/     # Framework de backtesting (basat en Nunchi)
│   ├── strategy/     # Estratègies de trading
│   ├── connectors/   # Connectors a brokers (cTrader, etc.)
│   └── risk/         # Gestió de risc (FTMO compliance)
├── config/           # Configuracions
├── data/             # Dades històriques
├── tests/            # Tests
└── docs/             # Documentació
```

## Regles FTMO (1-Step Challenge)

| Regla | Valor |
|-------|-------|
| Profit Target | 10% |
| Max Daily Loss | 3% |
| Max Total Loss | 10% |
| Best Day Rule | 50% |
| Min Trading Days | 4 |

## Estratègies

- [ ] Momentum
- [ ] Mean Reversion
- [ ] Breakout

## Stack

- Python 3.10+
- Backtesting: custom (basat en Nunchi)
- Broker: cTrader (via API)
- Data: Dukascopy / TrueFX

## Quick Start

```bash
cd /root/ftmo-trading
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Backtest

```bash
python src/backtest/runner.py --strategy momentum --symbol EURUSD
```