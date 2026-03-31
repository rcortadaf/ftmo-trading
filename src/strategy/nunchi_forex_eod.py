"""
Nunchi Forex Strategy amb EOD Close i Analytics
Versió FTMO compliant: tanca cada dia a les 21:00 UTC
"""

import pandas as pd
import numpy as np
from typing import Dict, List


class Signal:
    def __init__(self, symbol: str, target_position: float, order_type: str = "market"):
        self.symbol = symbol
        self.target_position = target_position
        self.order_type = order_type


class NunchiForexEOD:
    """
    Nunchi Forex per FTMO:
    - Tanca posicions cada dia a les 21:00 UTC (EOD)
    - Màxim 24h de durada
    - Analytics corregits
    """
    
    SYMBOLS = ["EURUSD", "GBPUSD", "USDJPY"]
    POSITION_PCT = 0.50  # 50% per símbol (16.6% total)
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
    
    # EOD: Tancar a les 21:00 UTC (última hora de sessió forex)
    EOD_HOUR = 21
    
    def __init__(self, config: dict = None):
        self.config = config or {}
        self.name = "NunchiForex_EOD"
        
        # Tracking
        self.peak_prices = {}
        self.trough_prices = {}
        self.entry_bars = {}
        self.exit_bars = {}
        self.bar_count = 0
        
        # Analytics corregits
        self.trades_history = []  # (symbol, entry_bar, exit_bar, pnl_pct, duration_bars, win)
        self.win_count = 0
        self.loss_count = 0
        self.total_pnl = 0
        
    def on_bar(self, bar_data: dict, portfolio) -> List[Signal]:
        self.bar_count += 1
        signals = []
        
        # Hora actual (del primer símbol disponible)
        current_hour = 12  # Default
        for symbol in self.SYMBOLS:
            if symbol in bar_data:
                ts = bar_data[symbol].timestamp
                if hasattr(ts, 'hour'):
                    current_hour = ts.hour
                break
        
        is_eod = (current_hour >= self.EOD_HOUR)
        
        for symbol in self.SYMBOLS:
            if symbol not in bar_data:
                continue
                
            bar = bar_data[symbol]
            hist = bar.history
            
            if len(hist) < 50:
                continue
            
            closes = hist['close'].values
            
            # Indicadors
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
            
            # Vota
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
                rsi, atr, portfolio.equity, is_eod
            )
            
            # Track closes
            if current_pos != 0 and target == 0:
                entry_bar = self.entry_bars.get(symbol, self.bar_count)
                duration = self.bar_count - entry_bar
                
                # Calcular PnL real
                entry_price = self.entry_prices.get(symbol, bar.close)
                pnl_pct = 0
                if entry_price and entry_price > 0:
                    if current_pos > 0:  # Long
                        pnl_pct = (bar.close - entry_price) / entry_price * 100
                    else:  # Short
                        pnl_pct = (entry_price - bar.close) / entry_price * 100
                
                is_win = pnl_pct > 0
                if is_win:
                    self.win_count += 1
                else:
                    self.loss_count += 1
                self.total_pnl += pnl_pct
                
                self.trades_history.append((symbol, entry_bar, self.bar_count, pnl_pct, duration, is_win))
            
            if abs(target - current_pos) > 1.0:
                signals.append(Signal(symbol, target))
        
        return signals
    
    def _calculate_target(self, symbol, bar, current_pos, bullish, bearish,
                         rsi, atr, equity, is_eod):
        
        base_size = equity * self.POSITION_PCT * (1.0 / len(self.SYMBOLS))
        
        last_exit = self.exit_bars.get(symbol, -999)
        in_cooldown = (self.bar_count - last_exit) < self.COOLDOWN_BARS
        
        target = current_pos
        
        # EOD: Tancar SEMPRE a les 21:00
        if is_eod and current_pos != 0:
            target = 0
            self._record_exit(symbol, self.bar_count)
            return target
        
        # Entry (només si no és EOD)
        if current_pos == 0 and not in_cooldown and not is_eod:
            if bullish:
                target = base_size
                self._record_entry(symbol, bar.close, self.bar_count)
            elif bearish:
                target = -base_size
                self._record_entry(symbol, bar.close, self.bar_count)
        
        # Exit (només si no és EOD)
        elif current_pos != 0 and not is_eod:
            should_exit = False
            
            # ATR Stop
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
            
            # RSI Exit
            if not should_exit:
                if current_pos > 0 and rsi > self.RSI_OVERBOUGHT:
                    should_exit = True
                elif current_pos < 0 and rsi < self.RSI_OVERSOLD:
                    should_exit = True
            
            # Flip (si no cooldown)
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
        self.entry_prices = getattr(self, 'entry_prices', {})
        self.entry_prices[symbol] = price
        self.peak_prices[symbol] = price
        self.trough_prices[symbol] = price
    
    def _record_exit(self, symbol, bar_num):
        self.exit_bars[symbol] = bar_num
        if symbol in self.peak_prices:
            del self.peak_prices[symbol]
        if symbol in self.trough_prices:
            del self.trough_prices[symbol]
    
    def get_analytics(self):
        total_trades = self.win_count + self.loss_count
        win_rate = (self.win_count / total_trades * 100) if total_trades > 0 else 0
        
        durations = [t[4] for t in self.trades_history]
        avg_duration = np.mean(durations) if durations else 0
        
        return {
            'total_trades': total_trades,
            'win_count': self.win_count,
            'loss_count': self.loss_count,
            'win_rate': win_rate,
            'avg_pnl': self.total_pnl / total_trades if total_trades > 0 else 0,
            'avg_duration_hours': avg_duration,
            'by_symbol': {}
        }
    
    # Indicadors (mateixos)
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