import pandas as pd
import numpy as np
from src.risk_management.risk_manager import calculate_lot_size, calculate_sl_tp

class BacktestEngine:
    def __init__(self, initial_balance=1000.0, base_risk_per_trade=2.0, spread_pips=1.5, slippage_pips=0.5):
        self.initial_balance = initial_balance
        self.balance = initial_balance
        self.equity = initial_balance
        self.base_risk_per_trade = base_risk_per_trade
        self.current_risk_per_trade = base_risk_per_trade
        self.max_drawdown = 0.0
        
        # 1 pip = 0.0001 (untuk pair non-JPY)
        self.pip_size = 0.0001
        self.spread = spread_pips * self.pip_size
        self.slippage = slippage_pips * self.pip_size
        
        self.position = None # None, 'BUY', 'SELL'
        self.entry_price = 0.0
        self.sl_price = 0.0
        self.tp_price = 0.0
        self.lot_size = 0.0
        self.peak_equity = initial_balance
        
        # Trailing stop variables
        self.risk_amount_price = 0.0
        self.trailing_activated = False
        
        self.trades = []
        self.equity_curve = []
        
    def _update_risk_management(self):
        """Dynamic Risk Management berdasarkan Drawdown"""
        if self.equity > self.peak_equity:
            self.peak_equity = self.equity
            
        current_dd = (self.peak_equity - self.equity) / self.peak_equity * 100
        self.max_drawdown = max(self.max_drawdown, current_dd)
        
        if current_dd > 20.0:
            self.current_risk_per_trade = 0.0 # Stop trading
        elif current_dd > 10.0:
            self.current_risk_per_trade = 0.5 # Kurangi risiko
        else:
            self.current_risk_per_trade = self.base_risk_per_trade
            
    def run(self, df):
        """
        Menjalankan simulasi candle-by-candle pada DataFrame.
        """
        print(f"Memulai backtest Hybrid System... Saldo Awal: ${self.initial_balance}")
        
        for index, row in df.iterrows():
            # Update Equity curve
            self.equity_curve.append({
                'Datetime': index,
                'Balance': self.balance,
                'Equity': self.equity
            })
            
            # Cek jika ada posisi berjalan
            if self.position is not None:
                self._check_exit(row, index)
                
            # Cek apakah ada sinyal untuk open posisi
            if self.position is None and row.get('Signal', 0) != 0:
                self._update_risk_management()
                
                # Jika risiko > 0 (tidak stop trading)
                if self.current_risk_per_trade > 0:
                    self._check_entry_filters(row, index)
                
        print(f"Backtest selesai. Saldo Akhir: ${self.balance:.2f}")
        return self._generate_report()
        
    def _check_entry_filters(self, row, index):
        """Hybrid Filter System: Trend, Market Regime, Time, Confidence"""
        signal_val = row['Signal']
        confidence = row.get('Confidence', 1.0)
        
        # 1. Confidence Threshold Filter
        if confidence < 0.45:
            return
            
        # 2. Time Filter (London & NY Session: 07:00 - 17:00 GMT)
        hour = index.hour
        if hour < 7 or hour > 17:
            return
            
        # 3. Market Regime Filter
        adx = row.get('ADX_14', 0)
        atr = row.get('ATR_14', 0)
        atr_mean = row.get('ATR_Mean_50', 0)
        
        if adx < 25 or atr < atr_mean:
            return
            
        # 4. Trend Filter (MA 50 vs MA 200)
        ma50 = row.get('MA_50', 0)
        ma200 = row.get('MA_200', 0)
        
        if signal_val == 1 and ma50 > ma200:
            self._open_position(row, index, 1)
        elif signal_val == -1 and ma50 < ma200:
            self._open_position(row, index, -1)

    def _open_position(self, row, index, direction):
        atr = row['ATR_14']
        
        if np.isnan(atr): return
            
        sl_pips = (atr * 1.5) / self.pip_size
        tp_pips = (atr * 3.0) / self.pip_size
        
        # Hitung Lot
        self.lot_size = calculate_lot_size(self.balance, self.current_risk_per_trade, sl_pips)
        self.risk_amount_price = atr * 1.5 # 1R distance in price
        self.trailing_activated = False
        
        if direction == 1:
            self.position = 'BUY'
            self.entry_price = row['Open'] + self.spread + self.slippage
            self.sl_price = self.entry_price - self.risk_amount_price
            self.tp_price = self.entry_price + (atr * 3.0)
            
        elif direction == -1:
            self.position = 'SELL'
            self.entry_price = row['Open'] - self.slippage
            self.sl_price = self.entry_price + self.risk_amount_price
            self.tp_price = self.entry_price - (atr * 3.0)
            
    def _check_exit(self, row, index):
        high = row['High']
        low = row['Low']
        
        exit_price = 0.0
        reason = ""
        
        if self.position == 'BUY':
            # Trailing Stop Logic (Move to BE if 1R, Trail if >1R)
            if high >= self.entry_price + self.risk_amount_price:
                # Move SL to Entry (Break Even) if not already trailed further
                if self.sl_price < self.entry_price:
                    self.sl_price = self.entry_price
                    self.trailing_activated = True
                    
            if low <= self.sl_price:
                exit_price = self.sl_price - self.slippage
                reason = "SL/Trail"
            elif high >= self.tp_price:
                exit_price = self.tp_price
                reason = "TP"
                
        elif self.position == 'SELL':
            actual_high = high + self.spread
            actual_low = low + self.spread
            
            # Trailing Stop Logic
            if actual_low <= self.entry_price - self.risk_amount_price:
                if self.sl_price > self.entry_price:
                    self.sl_price = self.entry_price
                    self.trailing_activated = True
            
            if actual_high >= self.sl_price:
                exit_price = self.sl_price + self.slippage
                reason = "SL/Trail"
            elif actual_low <= self.tp_price:
                exit_price = self.tp_price
                reason = "TP"
                
        if reason != "":
            self._close_position(exit_price, index, reason)
            
    def _close_position(self, exit_price, index, reason):
        contract_size = 100000
        
        if self.position == 'BUY':
            pnl = (exit_price - self.entry_price) * contract_size * self.lot_size
        else:
            pnl = (self.entry_price - exit_price) * contract_size * self.lot_size
            
        self.balance += pnl
        self.equity = self.balance
        
        self.trades.append({
            'Datetime': index,
            'Type': self.position,
            'Entry': self.entry_price,
            'Exit': exit_price,
            'Lot': self.lot_size,
            'PnL': pnl,
            'Reason': reason
        })
        
        self.position = None
        self.entry_price = 0.0
        
    def _generate_report(self):
        trades_df = pd.DataFrame(self.trades)
        equity_df = pd.DataFrame(self.equity_curve).set_index('Datetime')
        
        if len(trades_df) == 0:
            return None, equity_df
            
        wins = trades_df[trades_df['PnL'] > 0]
        losses = trades_df[trades_df['PnL'] <= 0]
        
        winrate = len(wins) / len(trades_df) * 100
        gross_profit = wins['PnL'].sum()
        gross_loss = abs(losses['PnL'].sum())
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
        
        # Max Drawdown
        equity_df['Peak'] = equity_df['Equity'].cummax()
        equity_df['Drawdown'] = (equity_df['Peak'] - equity_df['Equity']) / equity_df['Peak'] * 100
        max_dd = equity_df['Drawdown'].max()
        
        report = {
            'Total Trades': len(trades_df),
            'Winrate (%)': round(winrate, 2),
            'Gross Profit': round(gross_profit, 2),
            'Gross Loss': round(gross_loss, 2),
            'Profit Factor': round(profit_factor, 2),
            'Net Profit': round(self.balance - self.initial_balance, 2),
            'Max Drawdown (%)': round(max_dd, 2)
        }
        
        return report, equity_df
