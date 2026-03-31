"""
Runner per Nunchi Forex v2.0 - 5 Símbols (60 dies)
"""

import sys
sys.path.insert(0, '/root/ftmo-trading/src')

import pandas as pd
from pathlib import Path

from backtest.engine_v2 import BacktestEngineV2
from strategy.nunchi_forex_v2 import NunchiForexV2


def load_data(symbol: str, days: int = 60, data_dir: str = '/root/ftmo-trading/data'):
    filepath = Path(data_dir) / f"{symbol}_H1.csv"
    if not filepath.exists():
        return None
    df = pd.read_csv(filepath, index_col=0, parse_dates=True)
    if len(df) > days * 24:
        df = df.iloc[-days * 24:]
    return df


def main():
    DAYS = 60
    
    print("="*70)
    print(f"FTMO SIMULACIÓ — NUNCHI FOREX v2.0 - 5 SÍMBOLS ({DAYS} DIES)")
    print("="*70)
    
    data = {}
    for symbol in ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD"]:
        df = load_data(symbol, days=DAYS)
        if df is not None:
            data[symbol] = df
            print(f"✓ {symbol}: {len(df)} files ({len(df)//24} dies)")
    
    if not data:
        print("ERROR: No hi ha dades")
        return
    
    strategy = NunchiForexV2()
    engine = BacktestEngineV2()
    
    print(f"\n🚀 Executant backtest v2.0 ({len(data)} símbols)...")
    result = engine.run(strategy, data)
    
    print("\n" + "="*70)
    print("RESULTATS v2.0")
    print("="*70)
    print(f"📈 Total Return:    {result.total_return_pct:+.2f}%")
    print(f"📊 Sharpe Ratio:    {result.sharpe:.3f}")
    print(f"📉 Max Drawdown:    {result.max_drawdown_pct:.2f}%")
    print(f"🎯 Num Trades:      {result.num_trades}")
    
    analytics = strategy.get_analytics()
    print(f"\n📊 Total Trades:    {analytics['total_trades']}")
    print(f"🎯 Win Rate:        {analytics['win_rate']:.1f}%")
    print(f"⏱️  Avg Durada:      {analytics['avg_duration_hours']:.1f} hores")
    print(f"💰 Return/mes:       {result.total_return_pct * 30/DAYS:.2f}%")
    
    # Comparativa
    print("\n" + "="*70)
    print("COMPARATIVA v1.0 vs v2.0")
    print("="*70)
    print("v1.0 (3 símbols):  Return 2.15%, WinRate 57.1%, MaxDD 0.37%")
    print(f"v2.0 (5 símbols):  Return {result.total_return_pct:.2f}%, WinRate {analytics['win_rate']:.1f}%, MaxDD {result.max_drawdown_pct:.2f}%")
    
    print("\n" + "="*70)
    print(f"RESULTAT FTMO: {'✅ PASS' if result.max_drawdown_pct <= 10 else '❌ FAIL'}")
    print("="*70)


if __name__ == '__main__':
    main()