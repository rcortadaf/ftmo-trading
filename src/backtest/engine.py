"""
FTMO Backtesting Framework
Adaptat de Nunchi-trade/auto-researchtrading
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd


@dataclass
class Trade:
    """Representa una trade individual"""
    entry_time: pd.Timestamp
    exit_time: Optional[pd.Timestamp] = None
    entry_price: float = 0.0
    exit_price: float = 0.0
    side: str = ""  # 'long' o 'short'
    size: float = 0.0
    pnl: float = 0.0
    pnl_pct: float = 0.0
    exit_reason: str = ""  # 'stop_loss', 'take_profit', 'signal'


@dataclass  
class BacktestResult:
    """Resultats d'un backtest"""
    trades: List[Trade]
    equity_curve: pd.Series
    sharpe: float = 0.0
    total_return_pct: float = 0.0
    max_drawdown_pct: float = 0.0
    num_trades: int = 0
    win_rate_pct: float = 0.0
    profit_factor: float = 0.0
    annual_turnover: float = 0.0
    backtest_seconds: float = 0.0


class FTMORiskManager:
    """
    Gestor de risc complint regles FTMO
    """
    def __init__(self, config: dict):
        self.account_size = config.get('account_size', 100000)
        self.max_daily_loss_pct = config.get('max_daily_loss_pct', 3.0)
        self.max_total_loss_pct = config.get('max_total_loss_pct', 10.0)
        self.risk_per_trade_pct = config.get('risk_per_trade_pct', 1.0)
        
        self.daily_pnl = 0.0
        self.total_pnl = 0.0
        self.daily_trades = []
        
    def calculate_position_size(self, entry_price: float, stop_loss: float) -> float:
        """Calcula mida de posició basada en risc fix"""
        risk_amount = self.account_size * (self.risk_per_trade_pct / 100)
        price_risk = abs(entry_price - stop_loss)
        
        if price_risk == 0:
            return 0
            
        position_size = risk_amount / price_risk
        return position_size
    
    def check_daily_loss_limit(self, pnl: float) -> bool:
        """Comprova si s'ha excedit el límit diari de pèrdua"""
        max_daily_loss = self.account_size * (self.max_daily_loss_pct / 100)
        return (self.daily_pnl + pnl) >= -max_daily_loss
    
    def check_total_loss_limit(self, pnl: float) -> bool:
        """Comprova si s'ha excedit el límit total de pèrdua"""
        max_total_loss = self.account_size * (self.max_total_loss_pct / 100)
        return (self.total_pnl + pnl) >= -max_total_loss
    
    def update_pnl(self, pnl: float):
        """Actualitza P&L diari i total"""
        self.daily_pnl += pnl
        self.total_pnl += pnl
        
    def reset_daily(self):
        """Reseteja estadístiques diàries (cridar al final del dia)"""
        self.daily_pnl = 0.0
        self.daily_trades = []


class BacktestEngine:
    """
    Motor de backtesting per FTMO
    """
    def __init__(self, config: dict):
        self.config = config
        self.risk_manager = FTMORiskManager(config)
        
    def run(self, strategy, data: Dict[str, pd.DataFrame]) -> BacktestResult:
        """
        Executa backtest d'una estratègia sobre múltiples símbols
        
        Args:
            strategy: Instància d'Strategy amb mètodes generate_signals() i on_bar()
            data: Dict {symbol: DataFrame} amb columns [open, high, low, close, volume]
        
        Returns:
            BacktestResult amb mètriques
        """
        import time
        start_time = time.time()
        
        trades = []
        equity = [self.config['account_size']]
        current_equity = self.config['account_size']
        
        # Combina dades de tots els símbols per timestamp
        all_timestamps = self._get_all_timestamps(data)
        
        for timestamp in all_timestamps:
            # Per cada símbol en aquest timestamp
            for symbol, df in data.items():
                if timestamp not in df.index:
                    continue
                    
                bar = df.loc[timestamp]
                
                # Genera senyals
                signal = strategy.generate_signals(symbol, bar, df.loc[:timestamp])
                
                if signal:
                    # Calcula stop loss i take profit
                    stop_loss = strategy.calculate_stop_loss(symbol, bar, signal)
                    take_profit = strategy.calculate_take_profit(symbol, bar, signal)
                    
                    # Calcula mida de posició
                    position_size = self.risk_manager.calculate_position_size(
                        bar['close'], stop_loss
                    )
                    
                    if position_size > 0:
                        # Simula trade
                        trade = self._simulate_trade(
                            symbol, timestamp, bar, signal, position_size,
                            stop_loss, take_profit, df.loc[timestamp:]
                        )
                        
                        if trade:
                            trades.append(trade)
                            current_equity += trade.pnl
                            self.risk_manager.update_pnl(trade.pnl)
                            
            equity.append(current_equity)
        
        # Calcula mètriques
        equity_curve = pd.Series(equity[1:], index=all_timestamps)
        result = self._compute_metrics(trades, equity_curve)
        result.backtest_seconds = time.time() - start_time
        
        return result
    
    def _get_all_timestamps(self, data: Dict[str, pd.DataFrame]) -> List[pd.Timestamp]:
        """Obté tots els timestamps únics ordenats"""
        timestamps = set()
        for df in data.values():
            timestamps.update(df.index)
        return sorted(list(timestamps))
    
    def _simulate_trade(self, symbol: str, entry_time: pd.Timestamp,
                       entry_bar: pd.Series, signal: str, size: float,
                       stop_loss: float, take_profit: float,
                       future_bars: pd.DataFrame) -> Optional[Trade]:
        """Simula una trade fins exit"""
        entry_price = entry_bar['close']
        side = 'long' if signal == 'buy' else 'short'
        
        for timestamp, bar in future_bars.iloc[1:].iterrows():
            # Check stop loss
            if side == 'long':
                if bar['low'] <= stop_loss:
                    exit_price = stop_loss
                    pnl = (exit_price - entry_price) * size
                    pnl_pct = (exit_price - entry_price) / entry_price * 100
                    return Trade(
                        entry_time=entry_time, exit_time=timestamp,
                        entry_price=entry_price, exit_price=exit_price,
                        side=side, size=size, pnl=pnl, pnl_pct=pnl_pct,
                        exit_reason='stop_loss'
                    )
                elif bar['high'] >= take_profit:
                    exit_price = take_profit
                    pnl = (exit_price - entry_price) * size
                    pnl_pct = (exit_price - entry_price) / entry_price * 100
                    return Trade(
                        entry_time=entry_time, exit_time=timestamp,
                        entry_price=entry_price, exit_price=exit_price,
                        side=side, size=size, pnl=pnl, pnl_pct=pnl_pct,
                        exit_reason='take_profit'
                    )
            else:  # short
                if bar['high'] >= stop_loss:
                    exit_price = stop_loss
                    pnl = (entry_price - exit_price) * size
                    pnl_pct = (entry_price - exit_price) / entry_price * 100
                    return Trade(
                        entry_time=entry_time, exit_time=timestamp,
                        entry_price=entry_price, exit_price=exit_price,
                        side=side, size=size, pnl=pnl, pnl_pct=pnl_pct,
                        exit_reason='stop_loss'
                    )
                elif bar['low'] <= take_profit:
                    exit_price = take_profit
                    pnl = (entry_price - exit_price) * size
                    pnl_pct = (entry_price - exit_price) / entry_price * 100
                    return Trade(
                        entry_time=entry_time, exit_time=timestamp,
                        entry_price=entry_price, exit_price=exit_price,
                        side=side, size=size, pnl=pnl, pnl_pct=pnl_pct,
                        exit_reason='take_profit'
                    )
        
        return None
    
    def _compute_metrics(self, trades: List[Trade], equity_curve: pd.Series) -> BacktestResult:
        """Calcula mètriques de backtest"""
        if not trades:
            return BacktestResult(
                trades=[], equity_curve=equity_curve,
                sharpe=0, total_return_pct=0, max_drawdown_pct=0,
                num_trades=0, win_rate_pct=0, profit_factor=0
            )
        
        returns = equity_curve.pct_change().dropna()
        
        # Sharpe ratio (annualitzat, assumint 252 dies de trading)
        if returns.std() > 0:
            sharpe = (returns.mean() / returns.std()) * np.sqrt(252)
        else:
            sharpe = 0
        
        # Total return
        total_return = (equity_curve.iloc[-1] / equity_curve.iloc[0] - 1) * 100
        
        # Max drawdown
        rolling_max = equity_curve.cummax()
        drawdown = (equity_curve - rolling_max) / rolling_max
        max_drawdown = drawdown.min() * 100
        
        # Win rate
        winning_trades = sum(1 for t in trades if t.pnl > 0)
        win_rate = (winning_trades / len(trades)) * 100
        
        # Profit factor
        gross_profit = sum(t.pnl for t in trades if t.pnl > 0)
        gross_loss = abs(sum(t.pnl for t in trades if t.pnl < 0))
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
        
        return BacktestResult(
            trades=trades,
            equity_curve=equity_curve,
            sharpe=sharpe,
            total_return_pct=total_return,
            max_drawdown_pct=max_drawdown,
            num_trades=len(trades),
            win_rate_pct=win_rate,
            profit_factor=profit_factor
        )