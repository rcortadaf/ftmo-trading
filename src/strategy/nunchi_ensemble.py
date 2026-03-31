"""
Nunchi Ensemble Strategy
6-signal ensemble amb majority vote (4/6 senyals)
Basat en: https://github.com/Nunchi-trade/auto-researchtrading
"""

import pandas as pd
import numpy as np
from .base import Strategy


class NunchiEnsembleStrategy(Strategy):
    """
    Estratègia 6-signal ensemble de Nunchi:
    
    Senyals:
    1. Momentum — preu > SMA20 > SMA50
    2. EMA Cross — EMA12 > EMA26
    3. RSI — 50 < RSI < 70 (evita sobrecomprat/vendit)
    4. MACD — MACD > Signal
    5. Bollinger — preu toca BB lower (mean reversion) o BB upper
    6. Volatility — ATR > threshold (suficient volatilitat)
    
    Entrada: Majority vote (4/6 senyals)
    Stop Loss: ATR trailing stop 5.5x
    Position Sizing: 8% del capital
    """
    
    def __init__(self, config: dict = None):
        super().__init__(config)
        self.vote_threshold = 4  # Necessitem 4/6 senyals
        self.position_size_pct = 0.08  # 8% del capital
        self.atr_stop_multiplier = 5.5  # ATR trailing stop 5.5x
        
    def generate_signals(self, symbol: str, bar: pd.Series,
                        historical_data: pd.DataFrame) -> str:
        """Genera senyal basat en majority vote de 6 indicadors"""
        
        if len(historical_data) < 50:
            return None
            
        # Calcula indicadors
        indicators = self.get_indicators(historical_data)
        
        # Últims valors
        close = bar['close']
        sma20 = indicators['SMA_20'].iloc[-1]
        sma50 = indicators['SMA_50'].iloc[-1]
        ema12 = indicators['EMA_12'].iloc[-1]
        ema26 = indicators['EMA_26'].iloc[-1]
        rsi = indicators['RSI'].iloc[-1]
        macd = indicators['MACD'].iloc[-1]
        macd_signal = indicators['MACD_signal'].iloc[-1]
        bb_upper = indicators['BB_upper'].iloc[-1]
        bb_lower = indicators['BB_lower'].iloc[-1]
        atr = indicators['ATR'].iloc[-1]
        
        # Checks per evitar NaN
        if pd.isna([sma20, sma50, ema12, ema26, rsi, macd, macd_signal, 
                    bb_upper, bb_lower, atr]).any():
            return None
        
        # Compta senyals BULLISH
        bullish_votes = 0
        
        # 1. Momentum: preu > SMA20 > SMA50
        if close > sma20 > sma50:
            bullish_votes += 1
            
        # 2. EMA Cross: EMA12 > EMA26
        if ema12 > ema26:
            bullish_votes += 1
            
        # 3. RSI: 50 < RSI < 70 (momentum però no sobrecomprat)
        if 50 < rsi < 70:
            bullish_votes += 1
            
        # 4. MACD: MACD > Signal
        if macd > macd_signal:
            bullish_votes += 1
            
        # 5. Bollinger: preu toca BB lower (mean reversion bullish)
        # O preu entre lower i upper (no extrem)
        if bb_lower <= close <= bb_upper:
            bullish_votes += 1
            
        # 6. Volatility: ATR > 0.0001 (suficient moviment)
        # Per forex, ATR típic H1 és 0.001-0.01
        if atr > 0.0005:
            bullish_votes += 1
        
        # Compta senyals BEARISH
        bearish_votes = 0
        
        # 1. Momentum: preu < SMA20 < SMA50
        if close < sma20 < sma50:
            bearish_votes += 1
            
        # 2. EMA Cross: EMA12 < EMA26
        if ema12 < ema26:
            bearish_votes += 1
            
        # 3. RSI: 30 < RSI < 50 (momentum baixista però no sobrevenut)
        if 30 < rsi < 50:
            bearish_votes += 1
            
        # 4. MACD: MACD < Signal
        if macd < macd_signal:
            bearish_votes += 1
            
        # 5. Bollinger: preu entre lower i upper
        if bb_lower <= close <= bb_upper:
            bearish_votes += 1
            
        # 6. Volatility: ATR > threshold
        if atr > 0.0005:
            bearish_votes += 1
        
        # Majority vote
        if bullish_votes >= self.vote_threshold:
            return 'buy'
        elif bearish_votes >= self.vote_threshold:
            return 'sell'
        
        return None
    
    def calculate_stop_loss(self, symbol: str, bar: pd.Series,
                           signal: str) -> float:
        """
        ATR trailing stop 5.5x (de Nunchi)
        """
        atr = self._calculate_atr(bar)
        
        if signal == 'buy':
            return bar['close'] - (atr * self.atr_stop_multiplier)
        else:  # sell
            return bar['close'] + (atr * self.atr_stop_multiplier)
    
    def calculate_take_profit(self, symbol: str, bar: pd.Series,
                             signal: str) -> float:
        """
        Take profit basat en 1:2 risk:reward
        (Nunchi usa ATR trailing, però per FTMO necessitem target definit)
        """
        stop = self.calculate_stop_loss(symbol, bar, signal)
        risk = abs(bar['close'] - stop)
        
        if signal == 'buy':
            return bar['close'] + (risk * 2)
        else:
            return bar['close'] - (risk * 2)
    
    def calculate_position_size(self, account_size: float, 
                                entry_price: float, 
                                stop_loss: float) -> float:
        """
        Position sizing 8% del capital (de Nunchi)
        """
        position_value = account_size * self.position_size_pct
        return position_value / entry_price