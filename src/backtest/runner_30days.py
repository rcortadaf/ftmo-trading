"""
Runner per Nunchi Forex EOD - Període 30 dies (simulació FTMO)
"""

import sys
sys.path.insert(0, '/root/ftmo-trading/src')

import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta

from backtest.engine_v2 import BacktestEngineV2
from strategy.nunchi_forex_eod import NunchiForexEOD


def load_data(symbol: str, days: int = 30, data_dir: str = '/root/ftmo-trading/data'):
    """Carrega últims N dies de dades"""
    filepath = Path(data_dir) / f"{symbol}_H1.csv"
    if not filepath.exists():
        return None
    
    df = pd.read_csv(filepath, index_col=0, parse_dates=True)
    
    # Només últims 'days' dies
    if len(df) > days * 24:
        df = df.iloc[-days * 24:]
    
    return df


def main():
    DAYS = 30  # Període FTMO típic
    
    print("="*70)
    print(f"FTMO SIMULACIÓ — NUNCHI FOREX EOD ({DAYS} DIES)")
    print("="*70)
    
    data = {}
    for symbol in ["EURUSD", "GBPUSD", "USDJPY"]:
        df = load_data(symbol, days=DAYS)
        if df is not None:
            data[symbol] = df
            print(f"✓ {symbol}: {len(df)} files ({len(df)//24} dies)")
    
    if not data:
        print("ERROR: No hi ha dades")
        return
    
    strategy = NunchiForexEOD()
    engine = BacktestEngineV2()
    
    print(f"\n🚀 Executant backtest ({DAYS} dies, tancament 21:00 UTC)...")
    result = engine.run(strategy, data)
    
    # Resultats
    print("\n" + "="*70)
    print("RESULTATS FINANCIALS")
    print("="*70)
    print(f"📈 Total Return:    {result.total_return_pct:+.2f}%")
    print(f"📊 Sharpe Ratio:    {result.sharpe:.3f}")
    print(f"📉 Max Drawdown:    {result.max_drawdown_pct:.2f}%")
    print(f"🎯 Num Trades:      {result.num_trades}")
    print(f"⏱️  Backtest Time:   {result.backtest_seconds:.1f}s")
    
    # Analytics corregits
    print("\n" + "="*70)
    print("ANALYTICS DE TRADES (CORREGIT)")
    print("="*70)
    
    analytics = strategy.get_analytics()
    print(f"📊 Total Trades:      {analytics['total_trades']}")
    print(f"✅ Wins:              {analytics['win_count']}")
    print(f"❌ Losses:            {analytics['loss_count']}")
    print(f"🎯 Win Rate:          {analytics['win_rate']:.1f}%")
    print(f"💰 Avg PnL per trade: {analytics['avg_pnl']:.2f}%")
    print(f"⏱️  Avg Durada:        {analytics['avg_duration_hours']:.1f} hores")
    print(f"📊 Trades/dia:        {analytics['total_trades']/DAYS:.1f}")
    
    # Verificació FTMO
    print("\n" + "="*70)
    print("VERIFICACIÓ FTMO (30 DIES)")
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
    
    if analytics['win_rate'] >= 40:
        print(f"✅ Win Rate ({analytics['win_rate']:.1f}% ≥ 40%)")
    else:
        print(f"⚠️  Win Rate ({analytics['win_rate']:.1f}% < 40%)")
    
    print("\n" + "="*70)
    print(f"RESULTAT: {'✅ PASS' if ftmo_pass else '❌ FAIL'}")
    print("="*70)


if __name__ == '__main__':
    main()