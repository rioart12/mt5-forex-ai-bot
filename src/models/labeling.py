import pandas as pd
import numpy as np

def create_rigorous_labels(df, atr_col='ATR_14', sl_atr_multiplier=1.5, tp_atr_multiplier=3.0, window=48):
    """
    Membuat label realistis dengan mengecek masa depan (future N candles)
    untuk melihat apakah Take Profit (TP) atau Stop Loss (SL) tersentuh duluan.
    
    1  (BUY)  : Jika BUY TP tersentuh lebih dulu daripada SL
    -1 (SELL) : Jika SELL TP tersentuh lebih dulu daripada SL
    0  (HOLD) : Jika SL tersentuh duluan untuk kedua arah, atau window habis (time exit)
    """
    print("Mengeksekusi rigorous labeling (TP vs SL window)...")
    
    labels = np.zeros(len(df))
    
    highs = df['High'].values
    lows = df['Low'].values
    closes = df['Close'].values
    atrs = df[atr_col].values
    
    # Iterasi dari awal sampai (akhir - window)
    for i in range(len(df) - window):
        entry_price = closes[i]
        atr = atrs[i]
        
        if np.isnan(atr) or atr == 0:
            continue
            
        buy_sl = entry_price - (atr * sl_atr_multiplier)
        buy_tp = entry_price + (atr * tp_atr_multiplier)
        
        sell_sl = entry_price + (atr * sl_atr_multiplier)
        sell_tp = entry_price - (atr * tp_atr_multiplier)
        
        buy_hit_tp = False
        buy_hit_sl = False
        sell_hit_tp = False
        sell_hit_sl = False
        
        # Cek ke depan selama 'window' candle
        for j in range(1, window + 1):
            future_high = highs[i + j]
            future_low = lows[i + j]
            
            # Cek Skenario BUY
            if not buy_hit_tp and not buy_hit_sl:
                if future_low <= buy_sl:
                    buy_hit_sl = True
                elif future_high >= buy_tp:
                    buy_hit_tp = True
                    
            # Cek Skenario SELL
            if not sell_hit_tp and not sell_hit_sl:
                if future_high >= sell_sl:
                    sell_hit_sl = True
                elif future_low <= sell_tp:
                    sell_hit_tp = True
            
            # Jika kedua arah sudah menentukan nasib (hit TP atau SL)
            if (buy_hit_tp or buy_hit_sl) and (sell_hit_tp or sell_hit_sl):
                break
                
        # Tentukan Label
        if buy_hit_tp and not buy_hit_sl:
            labels[i] = 1
        elif sell_hit_tp and not sell_hit_sl:
            labels[i] = -1
        else:
            # Jika SL kena dua-duanya atau tidak kena apa-apa sampai time exit
            labels[i] = 0
            
    df_out = df.copy()
    df_out['Target'] = labels
    
    # Drop rows di ujung window karena tidak punya future data yang valid
    df_out = df_out.iloc[:-window]
    
    print(f"Distribusi Rigorous Labeling: \n{df_out['Target'].value_counts()}")
    return df_out

if __name__ == "__main__":
    # Test script jika dijalankan langsung
    pass
