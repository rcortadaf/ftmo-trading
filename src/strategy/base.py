"""
Base Strategy Class
Les estratègies han d'heredar d'aquesta classe
"""

from abc import ABC, abstractmethod
import pandas as pd
import numpy as np


class Strategy(ABC):
    """
    Classe base per a totes les estratègies de trading FTMO
    """
    
    def __init__(self, config: dict = None):
        self.config = config or {}
        self.name = self.__class__.__name__
        
    @abstractmethod
    def generate_signals(self, symbol: str, bar: pd.Series, 
                        historical_data: pd.DataFrame) -> str:
        """
        Genera senyals de trading
        
        Args:
            symbol: Símbol (ex: 'EURUSD')
            bar: Dades de la barra actual (open, high, low, close, volume)
            historical_data: DataFrame amb dades històriques fins ara
            
        Returns:
            str: 'buy', 'sell', o None (cap senyal)
        """
        pass
    
    def calculate_stop_loss(self, symbol: str, bar: pd.Series, 
                           signal: str) -> float:
        """
        Calcula nivell de stop loss
        Override per personalitzar
        """
        # Default: ATR-based stop
        atr = self._calculate_atr(bar)
        multiplier = self.config.get('atr_stop_multiplier', 1.5)
        
        if signal == 'buy':
            return bar['close'] - (atr * multiplier)
        else:  # sell
            return bar['close'] + (atr * multiplier)
    
    def calculate_take_profit(self, symbol: str, bar: pd.Series,
                             signal: str) -> float:
        """
        Calcula nivell de take profit
        Override per personalitzar
        """
        risk_reward = self.config.get('risk_reward_ratio', 2.0)
        stop_loss = self.calculate_stop_loss(symbol, bar, signal)
        
        risk = abs(bar['close'] - stop_loss)
        
        if signal == 'buy':
            return bar['close'] + (risk * risk_reward)
        else:  # sell
            return bar['close'] - (risk * risk_reward)
    
    def _calculate_atr(self, bar: pd.Series, period: int = 14) -> float:
        """Calcula ATR (simplificat, usa només la barra actual)"""
        tr = max(
            bar['high'] - bar['low'],
            abs(bar['high'] - bar['close']),
            abs(bar['low'] - bar['close'])
        )
        return tr
    
    def on_trade_closed(self, trade_result: dict):
        """
        Callback quan es tanca una trade
        Override per logging o aprenentatge
        """
        pass
    
    def get_indicators(self, data: pd.DataFrame) -> dict:
        """
        Retorna indicadors tècnics disponibles
        Override per afegir indicadors propis
        """
        indicators = {}
        
        # SMA
        for period in [20, 50, 200]:
            indicators[f'SMA_{period}'] = data['close'].rolling(period).mean()
        
        # EMA
        for period in [12, 26]:
            indicators[f'EMA_{period}'] = data['close'].ewm(span=period).mean()
        
        # RSI
        indicators['RSI'] = self._calculate_rsi(data['close'])
        
        # MACD
        ema12 = data['close'].ewm(span=12).mean()
        ema26 = data['close'].ewm(span=26).mean()
        indicators['MACD'] = ema12 - ema26
        indicators['MACD_signal'] = indicators['MACD'].ewm(span=9).mean()
        
        # ATR
        indicators['ATR'] = self._calculate_atr_series(data)
        
        # Bollinger Bands
        sma20 = indicators['SMA_20']
        std20 = data['close'].rolling(20).std()
        indicators['BB_upper'] = sma20 + (std20 * 2)
        indicators['BB_lower'] = sma20 - (std20 * 2)
        
        return indicators
    
    def _calculate_rsi(self, prices: pd.Series, period: int = 14) -> pd.Series:
        """Calcula RSI"""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        return 100 - (100 / (1 + rs))
    
    def _calculate_atr_series(self, data: pd.DataFrame, period: int = 14) -> pd.Series:
        """Calcula ATR per sèrie completa"""
        high_low = data['high'] - data['low']
        high_close = abs(data['high'] - data['close'].shift())
        low_close = abs(data['low'] - data['close'].shift())
        tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        return tr.rolling(window=period).mean()