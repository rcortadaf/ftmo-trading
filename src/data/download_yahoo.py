"""
Descarrega dades històriques Forex des de Yahoo Finance
"""

import yfinance as yf
import pandas as pd
from pathlib import Path
import sys

# Símbols disponibles (10 parells majors)
SYMBOLS = {
    'EURUSD': 'EURUSD=X',
    'GBPUSD': 'GBPUSD=X', 
    'USDJPY': 'USDJPY=X',
    'AUDUSD': 'AUDUSD=X',
    'USDCAD': 'USDCAD=X',
    'EURGBP': 'EURGBP=X',
    'USDCHF': 'USDCHF=X',
    'AUDJPY': 'AUDJPY=X',
    'GBPJPY': 'GBPJPY=X',
    'NZDUSD': 'NZDUSD=X',
}

def download_data(symbol: str, period: str = '2y', interval: str = '1h') -> pd.DataFrame:
    """
    Descarrega dades històriques
    
    Args:
        symbol: Símbol (ex: 'EURUSD')
        period: Període (1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max)
        interval: Interval (1m, 2m, 5m, 15m, 30m, 60m, 90m, 1h, 1d, 5d, 1wk, 1mo, 3mo)
    """
    yf_symbol = SYMBOLS.get(symbol, symbol)
    
    print(f"Descarregant {symbol} ({yf_symbol})...")
    
    ticker = yf.Ticker(yf_symbol)
    df = ticker.history(period=period, interval=interval)
    
    if df.empty:
        print(f"ERROR: No s'han pogut obtenir dades per {symbol}")
        return None
    
    # Renombra columnes per match amb el nostre format
    df = df.rename(columns={
        'Open': 'open',
        'High': 'high', 
        'Low': 'low',
        'Close': 'close',
        'Volume': 'volume'
    })
    
    # Elimina columnes innecessàries
    if 'Dividends' in df.columns:
        df = df.drop(columns=['Dividends'])
    if 'Stock Splits' in df.columns:
        df = df.drop(columns=['Stock Splits'])
    
    print(f"  ✓ {len(df)} files descarregades ({df.index[0]} - {df.index[-1]})")
    
    return df

def save_data(df: pd.DataFrame, symbol: str, data_dir: str = 'data'):
    """Guarda dades a CSV"""
    path = Path(data_dir)
    path.mkdir(exist_ok=True)
    
    filename = path / f"{symbol}_H1.csv"
    df.to_csv(filename)
    print(f"  ✓ Guardat a {filename}")

def main():
    """Descarrega tots els símbols configurats"""
    
    data_dir = '/root/ftmo-trading/data'
    
    print("="*60)
    print("DESCÀRREGA DE DADES FOREX")
    print("="*60)
    
    for symbol in SYMBOLS.keys():
        print()
        df = download_data(symbol, period='2y', interval='1h')
        if df is not None:
            save_data(df, symbol, data_dir)
    
    print()
    print("="*60)
    print("DESCÀRREGA COMPLETADA")
    print("="*60)

if __name__ == '__main__':
    main()