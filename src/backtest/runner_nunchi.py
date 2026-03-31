"""
Runner per Nunchi Forex Strategy
Ús: python src/backtest/runner_nunchi.py
"""

import sys
sys.path.insert(0, '/root/ftmo-trading/src')

import pandas as pd
from pathlib import Path

from backtest.engine_v2 import BacktestEngineV2
from strategy.nunchi_forex import NunchiForexStrategy


def load_data(symbol: str, data_dir: str = '/root/ftmo-trading/data'):
    """Carrega dades històriques"""
    filepath = Path(data_dir) / f"{symbol}_H1.csv"
    
    if not filepath.exists():
        print(f"ERROR: No s'han trobat dades per {symbol}")
        print(f"Executa primer: python src/data/download_yahoo.py")
        return None
    
    df = pd.read_csv(filepath, index_col=0, parse_dates=True)
    print(f"✓ {symbol}: {len(df)} files carregades")
    return df


def main():
    print("="*70)
    print("FTMO BACKTEST — NUNCHI FOREX STRATEGY")
    print("="*70)
    
    # Carrega dades
    print("\n📥 Carregant dades...")
    data = {}
    for symbol in ["EURUSD", "GBPUSD", "USDJPY"]:
        df = load_data(symbol)
        if df is not None:
            data[symbol] = df
    
    if not data:
        print("ERROR: No hi ha dades disponibles")
        return
    
    # Crea estratègia i motor
    print("\n🤖 Inicialitzant estratègia Nunchi Forex...")
    strategy = NunchiForexStrategy()
    
    print("🚀 Executant backtest...")
    engine = BacktestEngineV2()
    result = engine.run(strategy, data)
    
    # Mostra resultats
    print("\n" + "="*70)
    print("RESULTATS DEL BACKTEST")
    print("="*70)
    print(f"📈 Total Return:    {result.total_return_pct:+.2f}%")
    print(f"📊 Sharpe Ratio:    {result.sharpe:.3f}")
    print(f"📉 Max Drawdown:    {result.max_drawdown_pct:.2f}%")
    print(f"🎯 Num Trades:      {result.num_trades}")
    print(f"💰 Profit Factor:   {result.profit_factor:.2f}")
    print(f"📊 Win Rate:        {result.win_rate_pct:.1f}%")
    print(f"🔄 Annual Turnover: ${getattr(result, 'annual_turnover', 0):,.0f}")
    print(f"⏱️  Backtest Time:   {result.backtest_seconds:.1f}s")
    
    # Verificació FTMO
    print("\n" + "="*70)
    print("VERIFICACIÓ FTMO")
    print("="*70)
    
    ftmo_pass = True
    
    # Max drawdown < 10%
    if result.max_drawdown_pct <= 10.0:
        print(f"✅ Max Drawdown ({result.max_drawdown_pct:.2f}%) ≤ 10%")
    else:
        print(f"❌ Max Drawdown ({result.max_drawdown_pct:.2f}%) > 10%")
        ftmo_pass = False
    
    # Profit target 10%
    if result.total_return_pct >= 10.0:
        print(f"✅ Profit Target ASSOLIT ({result.total_return_pct:.2f}% ≥ 10%)")
    else:
        print(f"⚠️  Profit Target NO assolit ({result.total_return_pct:.2f}% < 10%)")
    
    # Sharpe ratio > 1
    if result.sharpe >= 1.0:
        print(f"✅ Sharpe Ratio ({result.sharpe:.2f}) ≥ 1.0")
    else:
        print(f"⚠️  Sharpe Ratio ({result.sharpe:.2f}) < 1.0")
    
    print("\n" + "="*70)
    print(f"RESULTAT GLOBAL: {'✅ PASS' if ftmo_pass else '❌ FAIL'}")
    print("="*70)


if __name__ == '__main__':
    main()