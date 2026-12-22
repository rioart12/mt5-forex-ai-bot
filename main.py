import os
import joblib
import numpy as np
from datetime import datetime

from src.execution.mt5_executor import MT5Executor
from src.features.feature_engineering import create_features
from src.monitoring.audit_logger import log_info, log_error

def main():
    log_info("=== Memulai AI Trading Bot Pipeline (Live MT5) ===")
    
    # Path konfigurasi
    model_path = os.path.join("src", "models", "rf_model.pkl")
    symbol = "EURUSD"
    
    # 1. Inisialisasi MT5
    executor = MT5Executor(symbol=symbol, magic_number=99999)
    if not executor.connect():
        return
        
    try:
        # Cek apakah sudah ada posisi terbuka untuk menghindari overtrading
        open_positions = executor.get_open_positions()
        if len(open_positions) > 0:
            log_info(f"Bot masih memiliki {len(open_positions)} posisi terbuka. Menunggu posisi ini ditutup sebelum mencari sinyal baru.")
            return

        # 2. Ambil Live Data (300 Candle terakhir H1)
        log_info(f"Mengambil data live {symbol} dari MT5...")
        # MT5 Timeframe H1 = 16385 (mt5.TIMEFRAME_H1)
        # Import local inside function to avoid dependency issues if mt5 is not installed globally
        import MetaTrader5 as mt5 
        raw_data = executor.get_latest_data(timeframe=mt5.TIMEFRAME_H1, n_candles=300)
        
        if raw_data is None or len(raw_data) < 200: # Butuh minimal 200 data untuk MA_200
            log_error("Data tidak cukup untuk menghitung indikator MA 200.")
            return
            
        # 3. Feature Engineering
        log_info("Menghitung indikator teknikal...")
        feature_data = create_features(raw_data)
        
        # 4. Load Model AI
        if not os.path.exists(model_path):
            log_error(f"Model {model_path} tidak ditemukan. Silakan run src/models/model_trainer.py dulu.")
            return
            
        model = joblib.load(model_path)
        log_info("Model AI berhasil dimuat.")
        
        # 5. Prediksi Sinyal Real-time (Candle terakhir yang sudah close / candle saat ini)
        features_list = ['Open', 'High', 'Low', 'Close', 'MA_10', 'MA_50', 'MA_200', 
                    'ATR_14', 'ATR_Mean_50', 'RSI_14', 'MACD', 'MACD_Signal', 'MACD_Hist', 'ADX_14', 'Return']
                    
        # Ambil baris terakhir (data terkini)
        last_candle = feature_data.iloc[-1:]
        last_features = last_candle[features_list]
        
        # Pastikan tidak ada NaN (kalau ada NaN artinya belum cukup history)
        if last_features.isnull().values.any():
            log_info("Fitur candle terakhir mengandung nilai kosong. Menunggu data candle terkumpul...")
            return
        
        # 6. Jalankan Logika Hybrid System
        prediction = model.predict(last_features)[0] # 1, 0, -1
        y_prob = model.predict_proba(last_features)
        confidence = np.max(y_prob, axis=1)[0]
        
        signal_map = {1: "BUY", -1: "SELL", 0: "HOLD"}
        signal = signal_map.get(prediction, "HOLD")
        
        log_info(f"[PREDIKSI AI] Signal: {signal} | Confidence: {confidence:.2f}")
        
        # Ekstrak indikator untuk filter
        adx = last_candle['ADX_14'].values[0]
        atr = last_candle['ATR_14'].values[0]
        atr_mean = last_candle['ATR_Mean_50'].values[0]
        ma50 = last_candle['MA_50'].values[0]
        ma200 = last_candle['MA_200'].values[0]
        current_price = last_candle['Close'].values[0]
        current_hour = datetime.utcnow().hour # Gunakan GMT
        
        log_info(f"[MARKET STATE] ADX: {adx:.2f} | ATR: {atr:.5f} | ATR_Mean: {atr_mean:.5f} | Jam GMT: {current_hour}")
        
        # --- HYBRID FILTER CHECK (PRODUCTION MODE) ---
        filter_passed = True
        reason = ""
        
        # 1. AI Confidence Filter (Minimal 55% yakin)
        if confidence < 0.55:
            filter_passed = False
            reason = f"Confidence terlalu rendah ({confidence:.2f} < 0.55)."
            
        # 2. Trend Strength Filter (ADX > 25 menandakan trend sedang kuat)
        elif adx < 25.0:
            filter_passed = False
            reason = f"Pasar Sideways/Trend Lemah (ADX {adx:.2f} < 25)."
            
        # 3. Macro Trend Alignment (Mengikuti arah MA 200)
        elif signal == "BUY" and current_price < ma200:
            filter_passed = False
            reason = "Melawan trend utama (Harga di bawah MA 200)."
        elif signal == "SELL" and current_price > ma200:
            filter_passed = False
            reason = "Melawan trend utama (Harga di atas MA 200)."
            
        # 4. Active Trading Hours (GMT 7 - 17: Sesi London & New York)
        elif current_hour < 7 or current_hour > 17:
            filter_passed = False
            reason = f"Di luar jam aktif trading (Jam GMT: {current_hour})."
            
        if not filter_passed:
            log_info(f"Sinyal ditolak oleh Hybrid Filter. Alasan: {reason}")
        else:
            log_info(f"Sinyal Valid! Mengirim order {signal} ke MetaTrader 5...")
            
            # Hitung lot (Misal saldo asumsi $1000 atau tarik dari API MT5 jika mau)
            account_info = mt5.account_info()
            balance = account_info.balance if account_info is not None else 1000.0
            
            # SL dan TP Dinamis (1.5x ATR dan 3.0x ATR)
            sl_pips = (atr * 1.5) / 0.0001
            from src.risk_management.risk_manager import calculate_lot_size
            lot = calculate_lot_size(balance, risk_percentage=2.0, stop_loss_pips=sl_pips)
            
            entry_price = last_candle['Close'].values[0]
            if signal == "BUY":
                sl_price = entry_price - (atr * 1.5)
                tp_price = entry_price + (atr * 3.0)
            else:
                sl_price = entry_price + (atr * 1.5)
                tp_price = entry_price - (atr * 3.0)
                
            executor.send_order(action=signal, lot=lot, sl_price=round(sl_price,5), tp_price=round(tp_price,5), confidence=confidence)
            
    except Exception as e:
        log_error(f"Terjadi kesalahan di eksekusi utama: {e}")
    finally:
        executor.disconnect()

if __name__ == "__main__":
    main()
