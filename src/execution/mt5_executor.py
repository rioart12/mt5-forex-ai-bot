import MetaTrader5 as mt5
from src.monitoring.audit_logger import log_info, log_error, log_trade

class MT5Executor:
    def __init__(self, symbol="EURUSD", magic_number=123456):
        self.symbol = symbol
        self.magic_number = magic_number
        
    def connect(self):
        """Menghubungkan ke terminal MetaTrader 5"""
        if not mt5.initialize():
            log_error(f"Gagal inisialisasi MT5. Error: {mt5.last_error()}")
            return False
            
        # Pastikan symbol tersedia di market watch
        if not mt5.symbol_select(self.symbol, True):
            log_error(f"Symbol {self.symbol} tidak ditemukan di Market Watch.")
            mt5.shutdown()
            return False
            
        log_info(f"Berhasil terhubung ke MT5. Symbol: {self.symbol}")
        return True
        
    def disconnect(self):
        """Menutup koneksi MT5"""
        mt5.shutdown()
        log_info("Koneksi MT5 ditutup.")
        
    def send_order(self, action, lot, sl_price, tp_price, confidence=None):
        """
        Mengirim order Buy atau Sell
        action: 'BUY' atau 'SELL'
        """
        if action == 'BUY':
            order_type = mt5.ORDER_TYPE_BUY
            price = mt5.symbol_info_tick(self.symbol).ask
        elif action == 'SELL':
            order_type = mt5.ORDER_TYPE_SELL
            price = mt5.symbol_info_tick(self.symbol).bid
        else:
            log_error(f"Action tidak valid: {action}")
            return None
            
        # Menggunakan standar FOK untuk Forex
        filling_mode = mt5.ORDER_FILLING_FOK
                
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": self.symbol,
            "volume": float(lot),
            "type": order_type,
            "price": price,
            "sl": float(sl_price),
            "tp": float(tp_price),
            "deviation": 20, # Slippage tolerance 20 points (2 pips)
            "magic": self.magic_number,
            "comment": "AI Bot V2.0",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": filling_mode,
        }
        
        # Kirim Order
        result = mt5.order_send(request)
        
        # Jika unsupported filling mode, coba fallback ke ORDER_FILLING_RETURN atau ORDER_FILLING_IOC
        if result.retcode == 10030:
            log_info("Filling mode FOK tidak disupport. Fallback ke ORDER_FILLING_RETURN...")
            request["type_filling"] = mt5.ORDER_FILLING_RETURN
            result = mt5.order_send(request)
            if result.retcode == 10030:
                log_info("Filling mode RETURN tidak disupport. Fallback ke ORDER_FILLING_IOC...")
                request["type_filling"] = mt5.ORDER_FILLING_IOC
                result = mt5.order_send(request)
                
        if result.retcode != mt5.TRADE_RETCODE_DONE:
            log_error(f"Gagal mengirim order {action}. Retcode: {result.retcode} - {result.comment}")
            return None
            
        log_trade(action, self.symbol, lot, price, sl_price, tp_price, confidence, self.magic_number, result.order)
        return result.order
        
    def get_open_positions(self):
        """Mengambil posisi terbuka khusus untuk bot ini"""
        positions = mt5.positions_get(symbol=self.symbol)
        if positions is None:
            return []
            
        # Filter berdasarkan magic number bot ini
        bot_positions = [p for p in positions if p.magic == self.magic_number]
        return bot_positions
        
    def close_all_positions(self):
        """Menutup semua posisi milik bot (berguna jika drawdown limit tercapai atau ganti arah)"""
        positions = self.get_open_positions()
        for pos in positions:
            tick = mt5.symbol_info_tick(self.symbol)
            
            # Jika posisi BUY, tutup dengan harga Bid (SELL)
            if pos.type == mt5.ORDER_TYPE_BUY:
                close_type = mt5.ORDER_TYPE_SELL
                price = tick.bid
            # Jika posisi SELL, tutup dengan harga Ask (BUY)
            else:
                close_type = mt5.ORDER_TYPE_BUY
                price = tick.ask
                
            request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": self.symbol,
                "volume": pos.volume,
                "type": close_type,
                "position": pos.ticket,
                "price": price,
                "deviation": 20,
                "magic": self.magic_number,
                "comment": "AI Bot Auto Close",
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": filling_mode,
            }
            
            result = mt5.order_send(request)
            if result.retcode != mt5.TRADE_RETCODE_DONE:
                log_error(f"Gagal menutup posisi {pos.ticket}. Error: {result.retcode}")
            else:
                log_info(f"Berhasil menutup posisi {pos.ticket} pada harga {price}")
                
    def get_latest_data(self, timeframe=mt5.TIMEFRAME_H1, n_candles=300):
        """Mengambil N candle terakhir untuk dianalisis model AI"""
        rates = mt5.copy_rates_from_pos(self.symbol, timeframe, 0, n_candles)
        if rates is None:
            log_error("Gagal mengambil data dari MT5")
            return None
            
        import pandas as pd
        df = pd.DataFrame(rates)
        df['Datetime'] = pd.to_datetime(df['time'], unit='s')
        
        # Rename kolom agar sesuai dengan format lama (Open, High, Low, Close)
        df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'tick_volume': 'Volume'})
        df = df.set_index('Datetime')
        return df
