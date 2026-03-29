"""
Momentum Strategy
Estratègia basada en momentum amb filtres de tendència
"""

import pandas as pd
from .base import Strategy


class MomentumStrategy(Strategy):
    """
    Estratègia de momentum:
    - Entra quan preu > SMA_20 > SMA_50 (uptrend)
    - RSI entre 50 i 70 (momentum però no sobrecomprat)
    - MACD > Signal
    """
    
    def __init__(self, config: dict = None):
        super().__init__(config)
        self.lookback = config.get('lookback', 20) if config else 20
        
    def generate_signals(self, symbol: str, bar: pd.Series,
                        historical_data: pd.DataFrame) -> str:
        """Genera senyal de trading"""
        
        if len(historical_data) < 50:
            return None
            
        # Calcula indicadors
        indicators = self.get_indicators(historical_data)
        
        # Últims valors
        close = bar['close']
        sma20 = indicators['SMA_20'].iloc[-1]
        sma50 = indicators['SMA_50'].iloc[-1]
        rsi = indicators['RSI'].iloc[-1]
        macd = indicators['MACD'].iloc[-1]
        macd_signal = indicators['MACD_signal'].iloc[-1]
        
        # Checks per evitar NaN
        if pd.isna([sma20, sma50, rsi, macd, macd_signal]).any():
            return None
        
        # Senyal BUY
        if (close > sma20 and 
            sma20 > sma50 and 
            50 < rsi < 70 and 
            macd > macd_signal):
            return 'buy'
        
        # Senyal SELL
        if (close < sma20 and 
            sma20 < sma50 and 
            30 < rsi < 50 and 
            macd < macd_signal):
            return 'sell'
        
        return None
    
    def calculate_stop_loss(self, symbol: str, bar: pd.Series,
                           signal: str) -> float:
        """Stop loss basat en ATR"""
        atr = self._calculate_atr(bar)
        multiplier = self.config.get('atr_stop_multiplier', 2.0) if self.config else 2.0
        
        if signal == 'buy':
            return bar['close'] - (atr * multiplier)
        else:
            return bar['close'] + (atr * multiplier)
    
    def calculate_take_profit(self, symbol: str, bar: pd.Series,
                             signal: str) -> float:
        """Take profit 1:3 risk:reward"""
        stop = self.calculate_stop_loss(symbol, bar, signal)
        risk = abs(bar['close'] - stop)
        
        if signal == 'buy':
            return bar['close'] + (risk * 3)
        else:
            return bar['close'] - (risk * 3)