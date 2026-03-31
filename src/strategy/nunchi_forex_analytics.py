"""
Nunchi Forex Strategy amb Analytics
Versió amb tracking de durada i estadístiques
"""

import pandas as pd
import numpy as np
from typing import Dict, List
from datetime import datetime


class Signal:
    def __init__(self, symbol: str, target_position: float, order_type: str = "market"):
        self.symbol = symbol
        self.target_position = target_position
        self.order_type = order_type


class NunchiForexStrategyAnalytics:
    """Nunchi Forex amb analytics de durada i posicions"""
    
    # Paràmetres (els mateixos que v1.0)
    SYMBOLS = ["EURUSD", "GBPUSD", "USDJPY"]
    POSITION_PCT = 0.30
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
    COOLDOWN_BARS = 6
    MIN_VOTES = 4
    BASE_THRESHOLD = 0.012
    VOL_LOOKBACK = 36
    TARGET_VOL = 0.015
    
    def __init__(self, config: dict = None):
        self.config = config or {}
        self.name = "NunchiForex_Analytics"
        
        # Tracking per analytics
        self.peak_prices = {}
        self.trough_prices = {}
        self.entry_bars = {}
        self.exit_bars = {}
        self.bar_count = 0
        
        # Analytics
        self.trades_history = []  # (symbol, entry_bar, exit_bar, pnl, duration_bars)
        self.positions_open_count = []  # (bar_num, num_positions_open)
        
    def on_bar(self, bar_data: dict, portfolio) -> List[Signal]:
        self.bar_count += 1
        signals = []
        
        # Compta posicions obertes
        num_open = sum(1 for pos in portfolio.positions.values() if pos != 0)
        self.positions_open_count.append((self.bar_count, num_open))
        
        for symbol in self.SYMBOLS:
            if symbol not in bar_data:
                continue
                
            bar = bar_data[symbol]
            hist = bar.history
            
            if len(hist) < 50:
                continue
            
            # Calcula indicadors
            closes = hist['close'].values
            
            realized_vol = self._realized_vol(closes)
            vol_ratio = realized_vol / self.TARGET_VOL
            dyn_threshold = self.BASE_THRESHOLD * (0.3 + vol_ratio * 0.7)
            dyn_threshold = np.clip(dyn_threshold, 0.005, 0.020)
            
            ret_6h = (closes[-1] - closes[-6]) / closes[-6] if len(closes) >= 6 else 0
            ret_12h = (closes[-1] - closes[-12]) / closes[-12] if len(closes) >= 12 else 0
            
            ema_fast = self._ema(closes, self.EMA_FAST)
            ema_slow = self._ema(closes, self.EMA_SLOW)
            rsi = self._rsi(closes, self.RSI_PERIOD)
            macd_hist = self._macd_histogram(closes)
            bb_pctile = self._bb_percentile(closes)
            atr = self._atr(hist)
            
            # Vota senyals
            bull_votes = 0
            bear_votes = 0
            
            if ret_12h > dyn_threshold:
                bull_votes += 1
            elif ret_12h < -dyn_threshold:
                bear_votes += 1
            
            if ret_6h > dyn_threshold * 0.7:
                bull_votes += 1
            elif ret_6h < -dyn_threshold * 0.7:
                bear_votes += 1
            
            if ema_fast > ema_slow:
                bull_votes += 1
            elif ema_fast < ema_slow:
                bear_votes += 1
            
            if rsi > 50:
                bull_votes += 1
            elif rsi < 50:
                bear_votes += 1
            
            if macd_hist > 0:
                bull_votes += 1
            elif macd_hist < 0:
                bear_votes += 1
            
            if bb_pctile < self.BB_THRESHOLD:
                bull_votes += 1
                bear_votes += 1
            
            bullish = bull_votes >= self.MIN_VOTES
            bearish = bear_votes >= self.MIN_VOTES
            
            current_pos = portfolio.positions.get(symbol, 0)
            
            target = self._calculate_target(
                symbol, bar, current_pos, bullish, bearish,
                rsi, atr, portfolio.equity
            )
            
            # Track trade closes for analytics
            if current_pos != 0 and target == 0:
                # Tancant posició
                entry_bar = self.entry_bars.get(symbol, self.bar_count)
                duration = self.bar_count - entry_bar
                # Pnl aproximat (simplificat)
                entry_price = self.peak_prices.get(symbol, bar.close) if current_pos > 0 else self.trough_prices.get(symbol, bar.close)
                pnl = 0
                if entry_price and entry_price > 0:
                    pnl = (bar.close - entry_price) / entry_price * (1 if current_pos > 0 else -1)
                self.trades_history.append((symbol, entry_bar, self.bar_count, pnl, duration))
            
            if abs(target - current_pos) > 1.0:
                signals.append(Signal(symbol, target))
        
        return signals
    
    def get_analytics(self):
        """Retorna estadístiques del backtest"""
        if not self.trades_history:
            return "Cap trade registrat"
        
        # Durada mitjana
        durations = [t[4] for t in self.trades_history]
        avg_duration = np.mean(durations) if durations else 0
        max_duration = max(durations) if durations else 0
        min_duration = min(durations) if durations else 0
        
        # Posicions obertes simultànies
        if self.positions_open_count:
            avg_positions = np.mean([p[1] for p in self.positions_open_count])
            max_positions = max([p[1] for p in self.positions_open_count])
        else:
            avg_positions = 0
            max_positions = 0
        
        # Per símbol
        by_symbol = {}
        for symbol in self.SYMBOLS:
            symbol_trades = [t for t in self.trades_history if t[0] == symbol]
            if symbol_trades:
                by_symbol[symbol] = {
                    'count': len(symbol_trades),
                    'avg_duration': np.mean([t[4] for t in symbol_trades]),
                    'win_rate': sum(1 for t in symbol_trades if t[3] > 0) / len(symbol_trades) * 100
                }
        
        return {
            'total_trades': len(self.trades_history),
            'avg_duration_hours': avg_duration,
            'max_duration_hours': max_duration,
            'min_duration_hours': min_duration,
            'avg_positions_open': avg_positions,
            'max_positions_open': max_positions,
            'by_symbol': by_symbol
        }
    
    def _calculate_target(self, symbol, bar, current_pos, bullish, bearish,
                         rsi, atr, equity):
        base_size = equity * self.POSITION_PCT * (1.0 / len(self.SYMBOLS))
        
        last_exit = self.exit_bars.get(symbol, -999)
        in_cooldown = (self.bar_count - last_exit) < self.COOLDOWN_BARS
        
        target = current_pos
        
        if current_pos == 0 and not in_cooldown:
            if bullish:
                target = base_size
                self._record_entry(symbol, bar.close, self.bar_count)
            elif bearish:
                target = -base_size
                self._record_entry(symbol, bar.close, self.bar_count)
        
        elif current_pos != 0:
            should_exit = False
            
            if current_pos > 0:
                self.peak_prices[symbol] = max(self.peak_prices.get(symbol, bar.close), bar.close)
                stop_price = self.peak_prices[symbol] - self.ATR_MULT * atr
                if bar.close < stop_price:
                    should_exit = True
            else:
                self.trough_prices[symbol] = min(self.trough_prices.get(symbol, bar.close), bar.close)
                stop_price = self.trough_prices[symbol] + self.ATR_MULT * atr
                if bar.close > stop_price:
                    should_exit = True
            
            if not should_exit:
                if current_pos > 0 and rsi > self.RSI_OVERBOUGHT:
                    should_exit = True
                elif current_pos < 0 and rsi < self.RSI_OVERSOLD:
                    should_exit = True
            
            if not in_cooldown:
                if current_pos > 0 and bearish:
                    target = -base_size
                    self._record_exit(symbol, self.bar_count)
                    self._record_entry(symbol, bar.close, self.bar_count)
                elif current_pos < 0 and bullish:
                    target = base_size
                    self._record_exit(symbol, self.bar_count)
                    self._record_entry(symbol, bar.close, self.bar_count)
            
            if should_exit and target == current_pos:
                target = 0
                self._record_exit(symbol, self.bar_count)
        
        return target
    
    def _record_entry(self, symbol, price, bar_num):
        self.entry_bars[symbol] = bar_num
        self.peak_prices[symbol] = price
        self.trough_prices[symbol] = price
    
    def _record_exit(self, symbol, bar_num):
        self.exit_bars[symbol] = bar_num
        if symbol in self.peak_prices:
            del self.peak_prices[symbol]
        if symbol in self.trough_prices:
            del self.trough_prices[symbol]
    
    # Indicadors (mateixos que abans)
    def _ema(self, data, period):
        alpha = 2 / (period + 1)
        ema = data[0]
        for price in data[1:]:
            ema = alpha * price + (1 - alpha) * ema
        return ema
    
    def _rsi(self, data, period):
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
        ema_fast = self._ema(data, self.MACD_FAST)
        ema_slow = self._ema(data, self.MACD_SLOW)
        macd_line = ema_fast - ema_slow
        macd_values = []
        for i in range(self.MACD_SIGNAL, 0, -1):
            if len(data) >= i + self.MACD_SLOW:
                ef = self._ema(data[:-i], self.MACD_FAST)
                es = self._ema(data[:-i], self.MACD_SLOW)
                macd_values.append(ef - es)
        signal = np.mean(macd_values) if macd_values else 0
        return macd_line - signal
    
    def _bb_percentile(self, data):
        if len(data) < self.BB_PERIOD * 2:
            return 50
        window = data[-self.BB_PERIOD:]
        sma = np.mean(window)
        std = np.std(window)
        current_width = 2 * std / sma if sma > 0 else 0
        widths = []
        for i in range(self.BB_PERIOD * 2, len(data)):
            w = data[i-self.BB_PERIOD:i]
            s = np.mean(w)
            v = np.std(w)
            if s > 0:
                widths.append(2 * v / s)
        if not widths:
            return 50
        percentile = 100 * sum(1 for w in widths if w <= current_width) / len(widths)
        return percentile
    
    def _atr(self, hist_df):
        if len(hist_df) < 2:
            return 0.001
        highs = hist_df['high'].values[-24:]
        lows = hist_df['low'].values[-24:]
        closes = hist_df['close'].values[-25:]
        tr_list = []
        for i in range(len(highs)):
            tr = max(highs[i] - lows[i], abs(highs[i] - closes[i]), abs(lows[i] - closes[i]))
            tr_list.append(tr)
        return np.mean(tr_list) if tr_list else 0.001
    
    def _realized_vol(self, closes):
        if len(closes) < self.VOL_LOOKBACK + 1:
            return self.TARGET_VOL
        log_returns = np.diff(np.log(closes[-self.VOL_LOOKBACK:]))
        return np.std(log_returns) * np.sqrt(8760)