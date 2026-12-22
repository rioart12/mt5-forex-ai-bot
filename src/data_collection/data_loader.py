import pandas as pd
import os

def load_csv_data(file_path):
    """
    Load data dari file CSV mentah (seperti eurusd_hour.csv)
    dan mengonversi format BO, BH, BL, BC menjadi standar Open, High, Low, Close.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File {file_path} tidak ditemukan.")
        
    print(f"Loading data from {file_path}...")
    df = pd.read_csv(file_path)
    
    # Buat kolom Datetime dari Date dan Time
    if 'Date' in df.columns and 'Time' in df.columns:
        df['Datetime'] = pd.to_datetime(df['Date'] + ' ' + df['Time'])
        df.set_index('Datetime', inplace=True)
        df.drop(['Date', 'Time'], axis=1, inplace=True)
        
    # Menggunakan harga Bid (BO, BH, BL, BC) sebagai representasi OHLC
    # Anda juga bisa menggunakan Ask (AO, AH, AL, AC) jika dibutuhkan.
    rename_cols = {
        'BO': 'Open',
        'BH': 'High',
        'BL': 'Low',
        'BC': 'Close'
    }
    
    df.rename(columns=rename_cols, inplace=True)
    
    # Hanya menyimpan kolom OHLC (jika kolom BCh, ACh, dll tidak diperlukan untuk basic)
    # Namun kita bisa biarkan saja dulu jika ke depannya butuh fitur tambahan.
    # Untuk mempermudah, kita ambil OHLC saja.
    cols_to_keep = ['Open', 'High', 'Low', 'Close']
    df = df[cols_to_keep]
    
    # Urutkan index datetime
    df.sort_index(inplace=True)
    
    return df

if __name__ == "__main__":
    # Test loader dengan eurusd_hour.csv
    # Script ini diasumsikan berjalan dari root directory BotCrypto
    csv_path = os.path.join("dataset forex", "eurusd_hour.csv")
    try:
        data = load_csv_data(csv_path)
        print("Data berhasil diload!")
        print(data.head())
        print(f"Total bars: {len(data)}")
    except Exception as e:
        print(f"Error: {e}")
