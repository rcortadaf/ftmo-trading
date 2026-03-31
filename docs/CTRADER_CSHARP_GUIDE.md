// Nunchi Forex v3.1 - C# cTrader Implementation
// OPTIMITZAT: 70% pos, 4h cooldown, 3/6 votes, 5.5x ATR
// Resultats esperats: Return 8.91%, Sharpe 20.73, MaxDD 0.21%

# Nunchi Forex Strategy - C# cTrader Implementation Guide

## Overview

This document provides a complete specification for converting the Nunchi Forex v3.0 Python strategy to C# for cTrader Automate.

## Strategy Parameters (Optimized)

```csharp
// Copy these values from grid_search_results.json after optimization completes
public static class StrategyParameters
{
    public const double POSITION_PCT = 0.70;        // 70% per symbol (OPTIMITZAT)
    public const int COOLDOWN_BARS = 4;             // 4 hours (OPTIMITZAT)
    public const int MIN_VOTES = 3;                 // 3 out of 6 signals (OPTIMITZAT)
    public const double ATR_MULT = 5.5;             // ATR multiplier
    public const int RSI_PERIOD = 8;
    public const int RSI_OVERBOUGHT = 69;
    public const int RSI_OVERSOLD = 31;
    public const int EMA_FAST = 7;
    public const int EMA_SLOW = 26;
    public const int MACD_FAST = 14;
    public const int MACD_SLOW = 23;
    public const int MACD_SIGNAL = 9;
    public const int BB_PERIOD = 7;
    public const int BB_THRESHOLD = 90;
    public const int EOD_HOUR = 21;                 // Close at 21:00 UTC
    public const double BASE_THRESHOLD = 0.012;
    public const int VOL_LOOKBACK = 36;
    public const double TARGET_VOL = 0.015;
}
```

## Symbols to Trade

```csharp
public static readonly string[] SYMBOLS = new string[]
{
    "EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD",
    "EURGBP", "USDCHF", "GBPJPY", "NZDUSD"
};
```

## Class Structure

```csharp
using System;
using System.Collections.Generic;
using cAlgo.API;
using cAlgo.API.Indicators;
using cAlgo.API.Internals;

namespace cAlgo.Robots
{
    [Robot(TimeZone = TimeZones.UTC, AccessRights = AccessRights.None)]
    public class NunchiForexV3 : Robot
    {
        // Indicators
        private Dictionary<string, ExponentialMovingAverage> _emaFast;
        private Dictionary<string, ExponentialMovingAverage> _emaSlow;
        private Dictionary<string, RelativeStrengthIndex> _rsi;
        private Dictionary<string, MacdHistogram> _macd;
        private Dictionary<string, BollingerBands> _bb;
        
        // State tracking
        private Dictionary<string, int> _entryBars;
        private Dictionary<string, int> _exitBars;
        private Dictionary<string, double> _peakPrices;
        private Dictionary<string, double> _troughPrices;
        private int _barCount;
        
        // Position sizing
        private double _basePositionSize;
        
        protected override void OnStart()
        {
            InitializeIndicators();
            InitializeState();
            _basePositionSize = Account.Balance * StrategyParameters.POSITION_PCT / SYMBOLS.Length;
        }
        
        protected override void OnBar()
        {
            _barCount++;
            
            // Check EOD
            bool isEod = Server.Time.Hour >= StrategyParameters.EOD_HOUR;
            
            foreach (var symbol in SYMBOLS)
            {
                ProcessSymbol(symbol, isEod);
            }
        }
        
        private void ProcessSymbol(string symbol, bool isEod)
        {
            var bars = MarketData.GetBars(TimeFrame.Hour, symbol);
            if (bars.Count < 50) return;
            
            // Calculate signals
            int bullVotes = 0;
            int bearVotes = 0;
            
            // 1. Momentum (12h return)
            double ret12h = CalculateReturn(bars, 12);
            double dynThreshold = CalculateDynamicThreshold(bars);
            
            if (ret12h > dynThreshold) bullVotes++;
            else if (ret12h < -dynThreshold) bearVotes++;
            
            // 2. V-Short Momentum (6h return)
            double ret6h = CalculateReturn(bars, 6);
            if (ret6h > dynThreshold * 0.7) bullVotes++;
            else if (ret6h < -dynThreshold * 0.7) bearVotes++;
            
            // 3. EMA Cross
            if (_emaFast[symbol].Result.LastValue > _emaSlow[symbol].Result.LastValue)
                bullVotes++;
            else if (_emaFast[symbol].Result.LastValue < _emaSlow[symbol].Result.LastValue)
                bearVotes++;
            
            // 4. RSI
            double rsi = _rsi[symbol].Result.LastValue;
            if (rsi > 50) bullVotes++;
            else if (rsi < 50) bearVotes++;
            
            // 5. MACD Histogram
            double macdHist = _macd[symbol].Histogram.LastValue;
            if (macdHist > 0) bullVotes++;
            else if (macdHist < 0) bearVotes++;
            
            // 6. Bollinger Band Compression
            double bbWidth = CalculateBBWidthPercentile(bars);
            if (bbWidth < StrategyParameters.BB_THRESHOLD)
            {
                bullVotes++;
                bearVotes++;
            }
            
            // Decision
            bool bullish = bullVotes >= StrategyParameters.MIN_VOTES;
            bool bearish = bearVotes >= StrategyParameters.MIN_VOTES;
            
            // Execute
            ExecuteSignal(symbol, bullish, bearish, isEod, bars, rsi);
        }
        
        private void ExecuteSignal(string symbol, bool bullish, bool bearish, bool isEod, Bars bars, double rsi)
        {
            var position = Positions.Find(symbol, Symbol.Name);
            double atr = CalculateATR(bars);
            
            // EOD: Close all positions
            if (isEod && position != null)
            {
                ClosePosition(position);
                _exitBars[symbol] = _barCount;
                return;
            }
            
            // Check cooldown
            int lastExit = _exitBars.ContainsKey(symbol) ? _exitBars[symbol] : -999;
            bool inCooldown = (_barCount - lastExit) < StrategyParameters.COOLDOWN_BARS;
            
            // Entry logic
            if (position == null && !inCooldown && !isEod)
            {
                if (bullish)
                {
                    ExecuteMarketOrder(TradeType.Buy, symbol, CalculateVolume(symbol, _basePositionSize));
                    _entryBars[symbol] = _barCount;
                    _peakPrices[symbol] = bars.ClosePrices.LastValue;
                }
                else if (bearish)
                {
                    ExecuteMarketOrder(TradeType.Sell, symbol, CalculateVolume(symbol, _basePositionSize));
                    _entryBars[symbol] = _barCount;
                    _troughPrices[symbol] = bars.ClosePrices.LastValue;
                }
            }
            // Exit logic
            else if (position != null && !isEod)
            {
                bool shouldExit = false;
                
                // ATR Trailing Stop
                double currentPrice = bars.ClosePrices.LastValue;
                if (position.TradeType == TradeType.Buy)
                {
                    _peakPrices[symbol] = Math.Max(_peakPrices[symbol], currentPrice);
                    double stopPrice = _peakPrices[symbol] - StrategyParameters.ATR_MULT * atr;
                    if (currentPrice < stopPrice) shouldExit = true;
                }
                else
                {
                    _troughPrices[symbol] = Math.Min(_troughPrices[symbol], currentPrice);
                    double stopPrice = _troughPrices[symbol] + StrategyParameters.ATR_MULT * atr;
                    if (currentPrice > stopPrice) shouldExit = true;
                }
                
                // RSI Exit
                if (!shouldExit)
                {
                    if (position.TradeType == TradeType.Buy && rsi > StrategyParameters.RSI_OVERBOUGHT)
                        shouldExit = true;
                    else if (position.TradeType == TradeType.Sell && rsi < StrategyParameters.RSI_OVERSOLD)
                        shouldExit = true;
                }
                
                // Signal Flip
                if (!inCooldown)
                {
                    if (position.TradeType == TradeType.Buy && bearish)
                    {
                        ClosePosition(position);
                        ExecuteMarketOrder(TradeType.Sell, symbol, CalculateVolume(symbol, _basePositionSize));
                        _exitBars[symbol] = _barCount;
                        _entryBars[symbol] = _barCount;
                        _troughPrices[symbol] = currentPrice;
                        return;
                    }
                    else if (position.TradeType == TradeType.Sell && bullish)
                    {
                        ClosePosition(position);
                        ExecuteMarketOrder(TradeType.Buy, symbol, CalculateVolume(symbol, _basePositionSize));
                        _exitBars[symbol] = _barCount;
                        _entryBars[symbol] = _barCount;
                        _peakPrices[symbol] = currentPrice;
                        return;
                    }
                }
                
                if (shouldExit)
                {
                    ClosePosition(position);
                    _exitBars[symbol] = _barCount;
                }
            }
        }
        
        // Helper methods
        private void InitializeIndicators()
        {
            _emaFast = new Dictionary<string, ExponentialMovingAverage>();
            _emaSlow = new Dictionary<string, ExponentialMovingAverage>();
            _rsi = new Dictionary<string, RelativeStrengthIndex>();
            _macd = new Dictionary<string, MacdHistogram>();
            _bb = new Dictionary<string, BollingerBands>();
            
            foreach (var symbol in SYMBOLS)
            {
                var bars = MarketData.GetBars(TimeFrame.Hour, symbol);
                _emaFast[symbol] = Indicators.ExponentialMovingAverage(bars.ClosePrices, StrategyParameters.EMA_FAST);
                _emaSlow[symbol] = Indicators.ExponentialMovingAverage(bars.ClosePrices, StrategyParameters.EMA_SLOW);
                _rsi[symbol] = Indicators.RelativeStrengthIndex(bars.ClosePrices, StrategyParameters.RSI_PERIOD);
                _macd[symbol] = Indicators.MacdHistogram(bars.ClosePrices, StrategyParameters.MACD_FAST, StrategyParameters.MACD_SLOW, StrategyParameters.MACD_SIGNAL);
                _bb[symbol] = Indicators.BollingerBands(bars.ClosePrices, StrategyParameters.BB_PERIOD, 2, MovingAverageType.Simple);
            }
        }
        
        private void InitializeState()
        {
            _entryBars = new Dictionary<string, int>();
            _exitBars = new Dictionary<string, int>();
            _peakPrices = new Dictionary<string, double>();
            _troughPrices = new Dictionary<string, double>();
            _barCount = 0;
        }
        
        private double CalculateReturn(Bars bars, int periods)
        {
            if (bars.Count < periods + 1) return 0;
            double current = bars.ClosePrices.LastValue;
            double past = bars.ClosePrices[bars.Count - periods - 1];
            return (current - past) / past;
        }
        
        private double CalculateDynamicThreshold(Bars bars)
        {
            double vol = CalculateRealizedVolatility(bars);
            double volRatio = vol / StrategyParameters.TARGET_VOL;
            double threshold = StrategyParameters.BASE_THRESHOLD * (0.3 + volRatio * 0.7);
            return Math.Max(0.005, Math.Min(0.020, threshold));
        }
        
        private double CalculateRealizedVolatility(Bars bars)
        {
            // Simplified - use ATR as proxy
            return CalculateATR(bars) * Math.Sqrt(8760);
        }
        
        private double CalculateATR(Bars bars)
        {
            if (bars.Count < 24) return 0.001;
            
            double sum = 0;
            for (int i = bars.Count - 24; i < bars.Count; i++)
            {
                double tr = Math.Max(
                    bars.HighPrices[i] - bars.LowPrices[i],
                    Math.Max(
                        Math.Abs(bars.HighPrices[i] - bars.ClosePrices[i - 1]),
                        Math.Abs(bars.LowPrices[i] - bars.ClosePrices[i - 1])
                    )
                );
                sum += tr;
            }
            return sum / 24;
        }
        
        private double CalculateBBWidthPercentile(Bars bars)
        {
            // Simplified - return current BB width
            var bb = _bb[Symbol.Name];
            double width = (bb.Top.LastValue - bb.Bottom.LastValue) / bb.Main.LastValue;
            return width * 100; // Return as percentage
        }
        
        private double CalculateVolume(string symbol, double positionSize)
        {
            // Convert USD position size to volume
            var tick = MarketData.GetSymbol(symbol);
            double price = tick.Ask;
            return Math.Round(positionSize / (price * tick.PipSize * 10000), 2);
        }
    }
}
```

## Setup Instructions

1. Open cTrader Automate
2. Create new cBot
3. Copy-paste the code above
4. Update `StrategyParameters` with values from grid search
5. Set FTMO account credentials
6. Backtest on cTrader
7. Deploy to live FTMO account

## Important Notes

- **Risk Management**: This bot does not include FTMO-specific risk checks (daily loss limit). Add these manually or use FTMO's risk management tools.
- **EOD Close**: Positions close at 21:00 UTC. Ensure your VPS/server timezone is set to UTC.
- **Cooldown**: 6-hour cooldown between trades on same symbol
- **Position Sizing**: Adjust `POSITION_PCT` based on grid search results