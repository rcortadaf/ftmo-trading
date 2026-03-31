"""
Nunchi Forex Strategy — Adaptació per FTMO
Estratègia 6-signal ensemble amb majority vote (4/6)
Basat en: https://github.com/Nunchi-trade/auto-researchtrading (exp251)

Adaptacions per Forex:
- 3 símbols: EURUSD, GBPUSD, USDJPY (equal weight)
- Position sizing ajustat per volatilitat forex
- Sense funding rates (no aplica a forex spot)
- Spread comissions (2-3 pips)
"""

import pandas as pd
import numpy as np
from typing import Dict, List


class Signal:
    """Representa un senyal de trading per un símbol"""
    def __init__(self, symbol: str, target_position: float, order_type: str = "market"):
        self.symbol = symbol
        self.target_position = target_position  # USD notional (signed: +long, -short)
        self.order_type = order_type


class NunchiForexStrategy:
    """
    Estratègia Nunchi adaptada per Forex/FTMO
    
    6-signal ensemble amb majority vote (4/6 senyals)
    """
    
    # Paràmetres finals de Nunchi (exp251)
    SYMBOLS = ["EURUSD", "GBPUSD", "USDJPY"]
    POSITION_PCT = 0.08  # 8% per símbol (2.64% total per cada símbol dels 3)
    ATR_MULT = 5.5
    RSI_PERIOD = 8
    RSI_OVERBOUGHT = 69
    RSI_OVERSOLD = 31
    EMA_FAST = 7
    EMA_SLOW = 26
    MACD_FAST = 14
    MACD_SLOW = 23
    MACD_SIGNAL = 9
    BB_PERIOD = 7
    BB_THRESHOLD = 90
    COOLDOWN_BARS = 2
    MIN_VOTES = 4  # Out of 6
    BASE_THRESHOLD = 0.012
    VOL_LOOKBACK = 36
    TARGET_VOL = 0.015
    
    def __init__(self, config: dict = None):
        self.config = config or {}
        self.name = "NunchiForex_v1"
        
        # Estat del portfolio per tracking
        self.peak_prices = {}      # symbol -> max price since entry
        self.trough_prices = {}    # symbol -> min price since entry
        self.entry_bars = {}       # symbol -> bar count at entry
        self.exit_bars = {}        # symbol -> bar count at exit (for cooldown)
        self.bar_count = 0
        
    def on_bar(self, bar_data: dict, portfolio) -> List[Signal]:
        """
        Genera senyals per cada barra
        
        Args:
            bar_data: dict {symbol: BarData} amb OHLCV + history
            portfolio: PortfolioState amb equity, positions, etc.
            
        Returns:
            List[Signal] amb target_position per cada símbol
        """
        self.bar_count += 1
        signals = []
        
        for symbol in self.SYMBOLS:
            if symbol not in bar_data:
                continue
                
            bar = bar_data[symbol]
            hist = bar.history
            
            if len(hist) < 50:  # Need enough history
                continue
            
            # Calcula indicadors
            closes = hist['close'].values
            
            # 1. Volatilitat i threshold dinàmic
            realized_vol = self._realized_vol(closes)
            vol_ratio = realized_vol / self.TARGET_VOL
            dyn_threshold = self.BASE_THRESHOLD * (0.3 + vol_ratio * 0.7)
            dyn_threshold = np.clip(dyn_threshold, 0.005, 0.020)
            
            # 2. Retorns
            ret_6h = (closes[-1] - closes[-6]) / closes[-6] if len(closes) >= 6 else 0
            ret_12h = (closes[-1] - closes[-12]) / closes[-12] if len(closes) >= 12 else 0
            
            # 3. EMA
            ema_fast = self._ema(closes, self.EMA_FAST)
            ema_slow = self._ema(closes, self.EMA_SLOW)
            
            # 4. RSI
            rsi = self._rsi(closes, self.RSI_PERIOD)
            
            # 5. MACD
            macd_hist = self._macd_histogram(closes)
            
            # 6. Bollinger Band percentile
            bb_pctile = self._bb_percentile(closes)
            
            # 7. ATR
            atr = self._atr(hist)
            
            # Vota senyals
            bull_votes = 0
            bear_votes = 0
            
            # Signal 1: Momentum 12h
            if ret_12h > dyn_threshold:
                bull_votes += 1
            elif ret_12h < -dyn_threshold:
                bear_votes += 1
            
            # Signal 2: V-Short Momentum 6h
            if ret_6h > dyn_threshold * 0.7:
                bull_votes += 1
            elif ret_6h < -dyn_threshold * 0.7:
                bear_votes += 1
            
            # Signal 3: EMA Crossover
            if ema_fast > ema_slow:
                bull_votes += 1
            elif ema_fast < ema_slow:
                bear_votes += 1
            
            # Signal 4: RSI
            if rsi > 50:
                bull_votes += 1
            elif rsi < 50:
                bear_votes += 1
            
            # Signal 5: MACD Histogram
            if macd_hist > 0:
                bull_votes += 1
            elif macd_hist < 0:
                bear_votes += 1
            
            # Signal 6: BB Compression (directionally neutral)
            if bb_pctile < self.BB_THRESHOLD:
                bull_votes += 1
                bear_votes += 1
            
            # Determina direcció
            bullish = bull_votes >= self.MIN_VOTES
            bearish = bear_votes >= self.MIN_VOTES
            
            # Posició actual
            current_pos = portfolio.positions.get(symbol, 0)
            
            # Calcula target position
            target = self._calculate_target(
                symbol, bar, current_pos, bullish, bearish,
                rsi, atr, portfolio.equity
            )
            
            if abs(target - current_pos) > 1.0:  # Mínim $1 de canvi
                signals.append(Signal(symbol, target))
        
        return signals
    
    def _calculate_target(self, symbol, bar, current_pos, bullish, bearish,
                         rsi, atr, equity):
        """Calcula target position amb exits i cooldown"""
        
        # Mida base de posició (8% * 33.3% = 2.64% per símbol)
        base_size = equity * self.POSITION_PCT * (1.0 / len(self.SYMBOLS))
        
        # Cooldown check
        last_exit = self.exit_bars.get(symbol, -999)
        in_cooldown = (self.bar_count - last_exit) < self.COOLDOWN_BARS
        
        target = current_pos
        
        # Entry logic
        if current_pos == 0 and not in_cooldown:
            if bullish:
                target = base_size
                self._record_entry(symbol, bar.close, self.bar_count)
            elif bearish:
                target = -base_size
                self._record_entry(symbol, bar.close, self.bar_count)
        
        # Exit logic (priority order)
        elif current_pos != 0:
            should_exit = False
            exit_reason = ""
            
            # 1. ATR Trailing Stop
            if current_pos > 0:  # Long
                self.peak_prices[symbol] = max(self.peak_prices.get(symbol, bar.close), bar.close)
                stop_price = self.peak_prices[symbol] - self.ATR_MULT * atr
                if bar.close < stop_price:
                    should_exit = True
                    exit_reason = "atr_stop"
            else:  # Short
                self.trough_prices[symbol] = min(self.trough_prices.get(symbol, bar.close), bar.close)
                stop_price = self.trough_prices[symbol] + self.ATR_MULT * atr
                if bar.close > stop_price:
                    should_exit = True
                    exit_reason = "atr_stop"
            
            # 2. RSI Mean-Reversion Exit
            if not should_exit:
                if current_pos > 0 and rsi > self.RSI_OVERBOUGHT:
                    should_exit = True
                    exit_reason = "rsi_overbought"
                elif current_pos < 0 and rsi < self.RSI_OVERSOLD:
                    should_exit = True
                    exit_reason = "rsi_oversold"
            
            # 3. Signal Flip (exit + reverse)
            if not in_cooldown:
                if current_pos > 0 and bearish:
                    target = -base_size  # Flip to short
                    self._record_exit(symbol, self.bar_count)
                    self._record_entry(symbol, bar.close, self.bar_count)
                elif current_pos < 0 and bullish:
                    target = base_size  # Flip to long
                    self._record_exit(symbol, self.bar_count)
                    self._record_entry(symbol, bar.close, self.bar_count)
            
            # Regular exit (no flip)
            if should_exit and target == current_pos:
                target = 0
                self._record_exit(symbol, self.bar_count)
        
        return target
    
    def _record_entry(self, symbol, price, bar_num):
        """Record entry for tracking"""
        self.entry_bars[symbol] = bar_num
        self.peak_prices[symbol] = price
        self.trough_prices[symbol] = price
    
    def _record_exit(self, symbol, bar_num):
        """Record exit for cooldown"""
        self.exit_bars[symbol] = bar_num
        if symbol in self.peak_prices:
            del self.peak_prices[symbol]
        if symbol in self.trough_prices:
            del self.trough_prices[symbol]
    
    # ========== Indicadors matemàtics ==========
    
    def _ema(self, data, period):
        """Calcula EMA"""
        alpha = 2 / (period + 1)
        ema = data[0]
        for price in data[1:]:
            ema = alpha * price + (1 - alpha) * ema
        return ema
    
    def _rsi(self, data, period):
        """Calcula RSI"""
        deltas = np.diff(data[-(period+1):])
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        avg_gain = np.mean(gains)
        avg_loss = np.mean(losses)
        if avg_loss == 0:
            return 100
        rs = avg_gain / avg_loss
        return 100 - 100 / (1 + rs)
    
    def _macd_histogram(self, data):
        """Calcula MACD histogram"""
        ema_fast = self._ema(data, self.MACD_FAST)
        ema_slow = self._ema(data, self.MACD_SLOW)
        macd_line = ema_fast - ema_slow
        # Signal line (EMA of MACD)
        # Simplified: use EMA of last MACD values
        macd_values = []
        for i in range(self.MACD_SIGNAL, 0, -1):
            if len(data) >= i + self.MACD_SLOW:
                ef = self._ema(data[:-i], self.MACD_FAST)
                es = self._ema(data[:-i], self.MACD_SLOW)
                macd_values.append(ef - es)
        if macd_values:
            signal = np.mean(macd_values)
        else:
            signal = 0
        return macd_line - signal
    
    def _bb_percentile(self, data):
        """Calcula Bollinger Band width percentile"""
        if len(data) < self.BB_PERIOD * 2:
            return 50
        
        # Current BB width
        window = data[-self.BB_PERIOD:]
        sma = np.mean(window)
        std = np.std(window)
        current_width = 2 * std / sma if sma > 0 else 0
        
        # Historical widths
        widths = []
        for i in range(self.BB_PERIOD * 2, len(data)):
            w = data[i-self.BB_PERIOD:i]
            s = np.mean(w)
            v = np.std(w)
            if s > 0:
                widths.append(2 * v / s)
        
        if not widths:
            return 50
        
        # Percentile
        percentile = 100 * sum(1 for w in widths if w <= current_width) / len(widths)
        return percentile
    
    def _atr(self, hist_df):
        """Calcula ATR(24)"""
        if len(hist_df) < 2:
            return 0.001
        
        highs = hist_df['high'].values[-24:]
        lows = hist_df['low'].values[-24:]
        closes = hist_df['close'].values[-25:]  # One extra for previous close
        
        tr_list = []
        for i in range(len(highs)):
            tr = max(
                highs[i] - lows[i],
                abs(highs[i] - closes[i]),
                abs(lows[i] - closes[i])
            )
            tr_list.append(tr)
        
        return np.mean(tr_list) if tr_list else 0.001
    
    def _realized_vol(self, closes):
        """Calcula volatilitat realitzada (log returns std)"""
        if len(closes) < self.VOL_LOOKBACK + 1:
            return self.TARGET_VOL
        
        log_returns = np.diff(np.log(closes[-self.VOL_LOOKBACK:]))
        return np.std(log_returns) * np.sqrt(8760)  # Annualized