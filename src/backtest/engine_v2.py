"""
FTMO Backtest Engine v2 — Basat en Nunchi (Simplificat)
Target-position based, mark-to-market
"""

import time
import numpy as np
import pandas as pd
from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class BarData:
    """Dades d'una barra"""
    symbol: str
    timestamp: pd.Timestamp
    open: float
    high: float
    low: float
    close: float
    volume: float
    history: pd.DataFrame


@dataclass
class PortfolioState:
    """Estat del portfolio"""
    cash: float
    positions: Dict[str, float]
    entry_prices: Dict[str, float]
    equity: float = 0.0
    timestamp: pd.Timestamp = None


@dataclass
class BacktestResult:
    """Resultats"""
    sharpe: float = 0.0
    total_return_pct: float = 0.0
    max_drawdown_pct: float = 0.0
    num_trades: int = 0
    win_rate_pct: float = 0.0
    profit_factor: float = 0.0
    backtest_seconds: float = 0.0
    equity_curve: List[float] = field(default_factory=list)


class BacktestEngineV2:
    """Motor simplificat"""
    
    INITIAL_CAPITAL = 100_000.0
    SPREAD_PCT = 0.0002  # 2 pips = 0.02%
    
    def __init__(self, config: dict = None):
        self.config = config or {}
        
    def run(self, strategy, data: Dict[str, pd.DataFrame]) -> BacktestResult:
        """Executa backtest"""
        t_start = time.time()
        
        # Troba el símbol amb menys dades per començar
        min_len = min(len(df) for df in data.values())
        
        # Usa el primer símbol com a referència temporal
        ref_symbol = list(data.keys())[0]
        ref_df = data[ref_symbol]
        
        portfolio = PortfolioState(
            cash=self.INITIAL_CAPITAL,
            positions={},
            entry_prices={},
            equity=self.INITIAL_CAPITAL
        )
        
        equity_curve = [self.INITIAL_CAPITAL]
        returns = []
        num_trades = 0
        
        # Itera per cada barra del símbol de referència
        for i in range(50, len(ref_df)):  # Comença amb prou història
            timestamp = ref_df.index[i]
            
            # Construeix bar_data per tots els símbols
            bar_data = {}
            for symbol, df in data.items():
                if i >= len(df):
                    continue
                    
                row = df.iloc[i]
                hist = df.iloc[max(0, i-50):i]
                
                bar_data[symbol] = BarData(
                    symbol=symbol,
                    timestamp=timestamp,
                    open=row['open'],
                    high=row['high'],
                    low=row['low'],
                    close=row['close'],
                    volume=row['volume'],
                    history=hist
                )
            
            if len(bar_data) < len(data):
                continue
            
            # Mark-to-market
            unrealized = 0
            for sym, pos in portfolio.positions.items():
                if sym in bar_data:
                    entry = portfolio.entry_prices.get(sym, bar_data[sym].close)
                    if entry > 0:
                        chg = (bar_data[sym].close - entry) / entry
                        unrealized += pos * chg
            
            portfolio.equity = portfolio.cash + sum(abs(v) for v in portfolio.positions.values()) + unrealized
            
            # Senyals
            try:
                signals = strategy.on_bar(bar_data, portfolio)
            except Exception as e:
                print(f"Error: {e}")
                signals = []
            
            # Executa
            for sig in (signals or []):
                if sig.symbol not in bar_data:
                    continue
                
                price = bar_data[sig.symbol].close
                curr_pos = portfolio.positions.get(sig.symbol, 0)
                delta = sig.target_position - curr_pos
                
                if abs(delta) < 1:
                    continue
                
                # Aplica spread
                if delta > 0:
                    exec_price = price * (1 + self.SPREAD_PCT)
                else:
                    exec_price = price * (1 - self.SPREAD_PCT)
                
                num_trades += 1
                
                # Actualitza posició
                if sig.target_position == 0:
                    # Tanca
                    if sig.symbol in portfolio.entry_prices:
                        entry = portfolio.entry_prices[sig.symbol]
                        if entry > 0:
                            pnl = curr_pos * (exec_price - entry) / entry
                            portfolio.cash += abs(curr_pos) + pnl
                        del portfolio.entry_prices[sig.symbol]
                    if sig.symbol in portfolio.positions:
                        del portfolio.positions[sig.symbol]
                else:
                    if curr_pos == 0:
                        # Obre
                        portfolio.cash -= abs(sig.target_position)
                        portfolio.positions[sig.symbol] = sig.target_position
                        portfolio.entry_prices[sig.symbol] = exec_price
                    else:
                        # Modifica
                        portfolio.positions[sig.symbol] = sig.target_position
            
            # Equity final
            unrealized = 0
            for sym, pos in portfolio.positions.items():
                if sym in bar_data:
                    entry = portfolio.entry_prices.get(sym, bar_data[sym].close)
                    if entry > 0:
                        chg = (bar_data[sym].close - entry) / entry
                        unrealized += pos * chg
            
            curr_equity = portfolio.cash + sum(abs(v) for v in portfolio.positions.values()) + unrealized
            equity_curve.append(curr_equity)
            
            if len(equity_curve) > 1:
                ret = (curr_equity - equity_curve[-2]) / equity_curve[-2]
                returns.append(ret)
        
        # Mètriques
        eq = np.array(equity_curve)
        total_ret = (eq[-1] - self.INITIAL_CAPITAL) / self.INITIAL_CAPITAL * 100
        
        peak = np.maximum.accumulate(eq)
        dd = (peak - eq) / peak
        max_dd = dd.max() * 100
        
        if len(returns) > 1 and np.std(returns) > 0:
            sharpe = (np.mean(returns) / np.std(returns)) * np.sqrt(8760)
        else:
            sharpe = 0
        
        return BacktestResult(
            sharpe=sharpe,
            total_return_pct=total_ret,
            max_drawdown_pct=max_dd,
            num_trades=num_trades,
            backtest_seconds=time.time() - t_start,
            equity_curve=equity_curve
        )