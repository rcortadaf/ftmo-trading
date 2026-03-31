"""
Runner per Nunchi Forex amb Analytics
"""

import sys
sys.path.insert(0, '/root/ftmo-trading/src')

import pandas as pd
from pathlib import Path

from backtest.engine_v2 import BacktestEngineV2
from strategy.nunchi_forex_analytics import NunchiForexStrategyAnalytics


def load_data(symbol: str, data_dir: str = '/root/ftmo-trading/data'):
    filepath = Path(data_dir) / f"{symbol}_H1.csv"
    if not filepath.exists():
        return None
    df = pd.read_csv(filepath, index_col=0, parse_dates=True)
    return df


def main():
    print("="*70)
    print("FTMO BACKTEST — NUNCHI FOREX AMB ANALYTICS")
    print("="*70)
    
    data = {}
    for symbol in ["EURUSD", "GBPUSD", "USDJPY"]:
        df = load_data(symbol)
        if df is not None:
            data[symbol] = df
    
    if not data:
        print("ERROR: No hi ha dades")
        return
    
    strategy = NunchiForexStrategyAnalytics()
    engine = BacktestEngineV2()
    
    print("\n🚀 Executant backtest amb analytics...")
    result = engine.run(strategy, data)
    
    # Mostra resultats
    print("\n" + "="*70)
    print("RESULTATS FINANCIALS")
    print("="*70)
    print(f"📈 Total Return:    {result.total_return_pct:+.2f}%")
    print(f"📊 Sharpe Ratio:    {result.sharpe:.3f}")
    print(f"📉 Max Drawdown:    {result.max_drawdown_pct:.2f}%")
    print(f"🎯 Num Trades:      {result.num_trades}")
    print(f"⏱️  Backtest Time:   {result.backtest_seconds:.1f}s")
    
    # Analytics
    print("\n" + "="*70)
    print("ANALYTICS DE TRADES")
    print("="*70)
    
    analytics = strategy.get_analytics()
    if isinstance(analytics, dict):
        print(f"📊 Total Trades Tancats: {analytics['total_trades']}")
        print(f"⏱️  Durada Mitjana:      {analytics['avg_duration_hours']:.1f} hores")
        print(f"⏱️  Durada Màxima:       {analytics['max_duration_hours']:.0f} hores")
        print(f"⏱️  Durada Mínima:       {analytics['min_duration_hours']:.0f} hores")
        print(f"📈 Posicions Obertes (mitjana): {analytics['avg_positions_open']:.2f}")
        print(f"📈 Posicions Obertes (màxim):   {analytics['max_positions_open']}")
        
        print("\n" + "-"*70)
        print("PER SÍMBOL:")
        print("-"*70)
        for symbol, stats in analytics['by_symbol'].items():
            print(f"  {symbol}:")
            print(f"    Trades: {stats['count']}")
            print(f"    Durada mitjana: {stats['avg_duration']:.1f}h")
            print(f"    Win rate: {stats['win_rate']:.1f}%")
    else:
        print(analytics)
    
    # Verificació FTMO
    print("\n" + "="*70)
    print("VERIFICACIÓ FTMO")
    print("="*70)
    
    ftmo_pass = True
    if result.max_drawdown_pct <= 10.0:
        print(f"✅ Max Drawdown ({result.max_drawdown_pct:.2f}%) ≤ 10%")
    else:
        print(f"❌ Max Drawdown ({result.max_drawdown_pct:.2f}%) > 10%")
        ftmo_pass = False
    
    if result.total_return_pct >= 10.0:
        print(f"✅ Profit Target ({result.total_return_pct:.2f}% ≥ 10%)")
    else:
        print(f"⚠️  Profit Target ({result.total_return_pct:.2f}% < 10%)")
    
    print("\n" + "="*70)
    print(f"RESULTAT: {'✅ PASS' if ftmo_pass else '❌ FAIL'}")
    print("="*70)


if __name__ == '__main__':
    main()