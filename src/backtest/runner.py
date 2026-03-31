"""
Runner per executar backtests
Ús: python src/backtest/runner.py --symbol EURUSD --strategy momentum
"""

import sys
sys.path.insert(0, '/root/ftmo-trading/src')

import pandas as pd
import yaml
from pathlib import Path
import argparse

from backtest.engine import BacktestEngine
from strategy.momentum import MomentumStrategy
from strategy.nunchi_ensemble import NunchiEnsembleStrategy


def load_config():
    """Carrega configuració FTMO"""
    with open('/root/ftmo-trading/config/ftmo.yaml', 'r') as f:
        return yaml.safe_load(f)


def load_data(symbol: str, data_dir: str = '/root/ftmo-trading/data'):
    """Carrega dades històriques"""
    filepath = Path(data_dir) / f"{symbol}_H1.csv"
    
    if not filepath.exists():
        print(f"ERROR: No s'han trobat dades per {symbol}")
        print(f"Executa primer: python src/data/download_yahoo.py")
        return None
    
    df = pd.read_csv(filepath, index_col=0, parse_dates=True)
    print(f"✓ Carregades {len(df)} files per {symbol}")
    return df


def main():
    parser = argparse.ArgumentParser(description='FTMO Backtest Runner')
    parser.add_argument('--symbol', default='EURUSD', help='Símbol (EURUSD, GBPUSD, USDJPY)')
    parser.add_argument('--strategy', default='momentum', help='Estratègia (momentum)')
    parser.add_argument('--start', help='Data inici (YYYY-MM-DD)')
    parser.add_argument('--end', help='Data fi (YYYY-MM-DD)')
    
    args = parser.parse_args()
    
    print("="*60)
    print(f"FTMO BACKTEST - {args.symbol} - {args.strategy.upper()}")
    print("="*60)
    
    # Carrega config
    config = load_config()
    print(f"\n📊 Account Size: ${config['account_size']:,}")
    print(f"🎯 Profit Target: {config['rules']['profit_target_pct']}%")
    print(f"⚠️  Max Daily Loss: {config['rules']['max_daily_loss_pct']}%")
    print(f"⚠️  Max Total Loss: {config['rules']['max_total_loss_pct']}%")
    
    # Carrega dades
    print(f"\n📥 Carregant dades...")
    df = load_data(args.symbol)
    if df is None:
        return
    
    # Filtra per dates si s'especifica
    if args.start:
        df = df[df.index >= args.start]
    if args.end:
        df = df[df.index <= args.end]
    
    print(f"📅 Període: {df.index[0]} - {df.index[-1]}")
    
    # Prepara dades per backtest
    data = {args.symbol: df}
    
    # Crea estratègia
    print(f"\n🤖 Inicialitzant estratègia: {args.strategy}...")
    if args.strategy == 'momentum':
        strategy = MomentumStrategy(config.get('trading', {}))
    elif args.strategy == 'nunchi':
        strategy = NunchiEnsembleStrategy(config.get('trading', {}))
        strategy = MomentumStrategy(config.get('trading', {}))
    else:
        print(f"ERROR: Estratègia '{args.strategy}' no implementada")
        return
    
    # Executa backtest
    print(f"\n🚀 Executant backtest...")
    engine = BacktestEngine(config)
    result = engine.run(strategy, data)
    
    # Mostra resultats
    print("\n" + "="*60)
    print("RESULTATS DEL BACKTEST")
    print("="*60)
    print(f"📈 Total Return:    {result.total_return_pct:+.2f}%")
    print(f"📊 Sharpe Ratio:    {result.sharpe:.3f}")
    print(f"📉 Max Drawdown:    {result.max_drawdown_pct:.2f}%")
    print(f"🎯 Num Trades:      {result.num_trades}")
    print(f"✅ Win Rate:        {result.win_rate_pct:.1f}%")
    print(f"💰 Profit Factor:   {result.profit_factor:.2f}")
    print(f"⏱️  Backtest Time:   {result.backtest_seconds:.1f}s")
    
    # Verificació FTMO
    print("\n" + "="*60)
    print("VERIFICACIÓ FTMO")
    print("="*60)
    
    ftmo_pass = True
    
    # Max drawdown < 10%
    if abs(result.max_drawdown_pct) <= config['rules']['max_total_loss_pct']:
        print(f"✅ Max Drawdown ({result.max_drawdown_pct:.2f}%) ≤ {config['rules']['max_total_loss_pct']}%")
    else:
        print(f"❌ Max Drawdown ({result.max_drawdown_pct:.2f}%) > {config['rules']['max_total_loss_pct']}%")
        ftmo_pass = False
    
    # Profit target
    if result.total_return_pct >= config['rules']['profit_target_pct']:
        print(f"✅ Profit Target ASSOLIT ({result.total_return_pct:.2f}% ≥ {config['rules']['profit_target_pct']}%)")
    else:
        print(f"⚠️  Profit Target NO assolit ({result.total_return_pct:.2f}% < {config['rules']['profit_target_pct']}%)")
    
    print("\n" + "="*60)


if __name__ == '__main__':
    main()