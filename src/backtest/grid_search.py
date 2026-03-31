"""
Grid Search Optimization per Nunchi Forex v3.0
Prova combinacions de paràmetres per trobar la millor configuració
"""

import sys
sys.path.insert(0, '/root/ftmo-trading/src')

import pandas as pd
from pathlib import Path
from itertools import product
import json

from backtest.engine_v2 import BacktestEngineV2
from strategy.nunchi_forex_v3 import NunchiForexV3


def load_data(symbol: str, days: int = 60):
    filepath = Path('/root/ftmo-trading/data') / f"{symbol}_H1.csv"
    if not filepath.exists():
        return None
    df = pd.read_csv(filepath, index_col=0, parse_dates=True)
    if len(df) > days * 24:
        df = df.iloc[-days * 24:]
    return df


def run_backtest_with_params(params, data):
    """Executa backtest amb paràmetres específics"""
    
    # Crea classe temporal amb paràmetres modificats
    class TestStrategy(NunchiForexV3):
        POSITION_PCT = params['position_pct']
        COOLDOWN_BARS = params['cooldown']
        MIN_VOTES = params['min_votes']
        ATR_MULT = params['atr_mult']
    
    strategy = TestStrategy()
    engine = BacktestEngineV2()
    
    try:
        result = engine.run(strategy, data)
        analytics = strategy.get_analytics()
        
        return {
            'return': result.total_return_pct,
            'sharpe': result.sharpe,
            'max_dd': result.max_drawdown_pct,
            'win_rate': analytics['win_rate'],
            'trades': analytics['total_trades'],
            'success': True
        }
    except Exception as e:
        return {'success': False, 'error': str(e)}


def main():
    print("="*70)
    print("GRID SEARCH - OPTIMITZACIÓ NUNCHI FOREX v3.0")
    print("="*70)
    
    # Carrega dades
    symbols = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", 
               "EURGBP", "USDCHF", "GBPJPY", "NZDUSD"]
    
    data = {}
    for symbol in symbols:
        df = load_data(symbol, days=60)
        if df is not None:
            data[symbol] = df
    
    print(f"\n📊 Símbols carregats: {len(data)}/9")
    
    # Grid de paràmetres
    param_grid = {
        'position_pct': [0.40, 0.50, 0.60, 0.70],  # 40%, 50%, 60%, 70%
        'cooldown': [4, 6, 8, 12],  # 4h, 6h, 8h, 12h
        'min_votes': [3, 4, 5],  # 3/6, 4/6, 5/6
        'atr_mult': [4.0, 5.5, 7.0]  # ATR 4x, 5.5x, 7x
    }
    
    # Genera totes les combinacions
    combinations = list(product(
        param_grid['position_pct'],
        param_grid['cooldown'],
        param_grid['min_votes'],
        param_grid['atr_mult']
    ))
    
    total_combinations = len(combinations)
    print(f"🔍 Total combinacions a provar: {total_combinations}")
    print(f"⏱️  Temps estimat: {total_combinations * 45} segons (~{total_combinations * 45 // 60} minuts)")
    print("\n" + "="*70)
    
    results = []
    best_score = -999
    best_params = None
    
    for i, (pos, cool, votes, atr) in enumerate(combinations, 1):
        params = {
            'position_pct': pos,
            'cooldown': cool,
            'min_votes': votes,
            'atr_mult': atr
        }
        
        print(f"\n[{i}/{total_combinations}] Pos:{pos} Cool:{cool}h Votes:{votes}/6 ATR:{atr}x")
        
        result = run_backtest_with_params(params, data)
        
        if result['success']:
            # Score: Sharpe * (return / 10) - penalització per DD > 5%
            dd_penalty = max(0, result['max_dd'] - 5) * 0.5
            score = result['sharpe'] * (result['return'] / 10) - dd_penalty
            
            result['score'] = score
            result['params'] = params
            results.append(result)
            
            print(f"  Return: {result['return']:+.2f}% | Sharpe: {result['sharpe']:.2f} | "
                  f"MaxDD: {result['max_dd']:.2f}% | WinRate: {result['win_rate']:.1f}% | "
                  f"Score: {score:.3f}")
            
            if score > best_score:
                best_score = score
                best_params = params
                print(f"  🏆 NOU MILLOR!")
        else:
            print(f"  ❌ Error: {result.get('error', 'Unknown')}")
    
    # Resultats finals
    print("\n" + "="*70)
    print("RESULTATS DEL GRID SEARCH")
    print("="*70)
    
    # Top 5
    results_sorted = sorted([r for r in results if r['success']], key=lambda x: x['score'], reverse=True)
    
    print("\n🏆 TOP 5 CONFIGURACIONS:")
    print("-"*70)
    for i, r in enumerate(results_sorted[:5], 1):
        p = r['params']
        print(f"\n{i}. Score: {r['score']:.3f}")
        print(f"   Position: {p['position_pct']*100:.0f}% | Cooldown: {p['cooldown']}h | "
              f"Votes: {p['min_votes']}/6 | ATR: {p['atr_mult']}x")
        print(f"   Return: {r['return']:+.2f}% | Sharpe: {r['sharpe']:.2f} | "
              f"MaxDD: {r['max_dd']:.2f}% | WinRate: {r['win_rate']:.1f}%")
    
    # Millor configuració
    if best_params:
        print("\n" + "="*70)
        print("🎯 MILLOR CONFIGURACIÓ FINAL:")
        print("="*70)
        print(f"Position PCT: {best_params['position_pct']*100:.0f}%")
        print(f"Cooldown:     {best_params['cooldown']} hores")
        print(f"Min Votes:    {best_params['min_votes']}/6")
        print(f"ATR Mult:     {best_params['atr_mult']}x")
        print(f"\nScore:        {best_score:.3f}")
        
        # Guarda resultats
        with open('/root/ftmo-trading/grid_search_results.json', 'w') as f:
            json.dump({
                'best_params': best_params,
                'best_score': best_score,
                'top_5': [{k: v for k, v in r.items() if k != 'params'} for r in results_sorted[:5]]
            }, f, indent=2)
        
        print(f"\n💾 Resultats guardats a: grid_search_results.json")
    
    print("\n" + "="*70)


if __name__ == '__main__':
    main()