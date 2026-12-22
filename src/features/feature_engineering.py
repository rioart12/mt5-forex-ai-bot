import pandas as pd
import ta
import os

def create_features(df):
    """
    Fungsi untuk membuat fitur-fitur AI dari data mentah OHLC.
    Fitur yang dibuat meliputi:
    1. Trend: MA 10, MA 50
    2. Volatilitas: ATR
    3. Momentum: RSI, MACD, ADX
    4. Perubahan Harga: Return (Persentase perubahan harga)
    """
    print("Menghitung fitur teknikal...")
    
    # Copy dataframe agar tidak mengubah aslinya
    data = df.copy()
    
    # 1. Trend Features
    data['MA_10'] = ta.trend.sma_indicator(data['Close'], window=10)
    data['MA_50'] = ta.trend.sma_indicator(data['Close'], window=50)
    data['MA_200'] = ta.trend.sma_indicator(data['Close'], window=200)
    
    # 2. Volatilitas
    data['ATR_14'] = ta.volatility.average_true_range(data['High'], data['Low'], data['Close'], window=14)
    data['ATR_Mean_50'] = ta.trend.sma_indicator(data['ATR_14'], window=50)
    
    # 3. Momentum
    data['RSI_14'] = ta.momentum.rsi(data['Close'], window=14)
    
    data['MACD'] = ta.trend.macd(data['Close'])
    data['MACD_Signal'] = ta.trend.macd_signal(data['Close'])
    data['MACD_Hist'] = ta.trend.macd_diff(data['Close'])
        
    data['ADX_14'] = ta.trend.adx(data['High'], data['Low'], data['Close'], window=14)
    
    # 4. Perubahan Harga (Returns)
    data['Return'] = data['Close'].pct_change()
    
    # Membersihkan NaN values yang muncul akibat kalkulasi indikator
    data.dropna(inplace=True)
    
    print(f"Fitur selesai dihitung. Total data setelah drop NaN: {len(data)}")
    return data

if __name__ == "__main__":
    import sys
    # Tambahkan root directory (BotCrypto) ke dalam sys.path
    sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
    
    from src.data_collection.data_loader import load_csv_data
    
    csv_path = os.path.join("dataset forex", "eurusd_hour.csv")
    try:
        raw_data = load_csv_data(csv_path)
        feature_data = create_features(raw_data)
        
        # Simpan ke data/processed/
        processed_path = os.path.join("data", "processed", "eurusd_hour_features.csv")
        feature_data.to_csv(processed_path)
        print(f"Data fitur berhasil disimpan ke {processed_path}")
        print(feature_data.tail())
    except Exception as e:
        print(f"Error: {e}")
