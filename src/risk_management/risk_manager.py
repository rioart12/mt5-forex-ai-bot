def calculate_lot_size(balance, risk_percentage, stop_loss_pips, pip_value=10):
    """
    Menghitung lot size berdasarkan saldo, persentase risiko, dan jarak Stop Loss.
    pip_value default $10 untuk lot standar EURUSD (1.00 lot = $10 per pip).
    """
    risk_amount = balance * (risk_percentage / 100.0)
    
    if stop_loss_pips <= 0:
        return 0.01
        
    lot_size = risk_amount / (stop_loss_pips * pip_value)
    
    # MT5 minimal lot biasanya 0.01
    return max(0.01, round(lot_size, 2))

def calculate_sl_tp(entry_price, signal, sl_pips=20, rr_ratio=2):
    """
    Menghitung harga Stop Loss (SL) dan Take Profit (TP) berdasarkan signal dan Risk:Reward Ratio.
    Asumsi pip size untuk pair mayor seperti EURUSD = 0.0001
    """
    pip_size = 0.0001
    tp_pips = sl_pips * rr_ratio
    
    if signal == "BUY":
        sl_price = entry_price - (sl_pips * pip_size)
        tp_price = entry_price + (tp_pips * pip_size)
    elif signal == "SELL":
        sl_price = entry_price + (sl_pips * pip_size)
        tp_price = entry_price - (tp_pips * pip_size)
    else:
        return None, None
        
    return round(sl_price, 5), round(tp_price, 5)

if __name__ == "__main__":
    # Contoh penggunaan
    saldo = 1000 # $1000
    risiko = 2   # 2%
    sl = 20      # 20 pips
    
    lot = calculate_lot_size(saldo, risiko, sl)
    print(f"Saldo: ${saldo}, Risiko: {risiko}%, Jarak SL: {sl} pips")
    print(f"Rekomendasi Lot Size: {lot} lot")
    
    harga_sekarang = 1.10500
    sinyal = "BUY"
    sl_price, tp_price = calculate_sl_tp(harga_sekarang, sinyal, sl_pips=20, rr_ratio=2)
    print(f"\nSinyal: {sinyal} @ {harga_sekarang}")
    print(f"Stop Loss: {sl_price}")
    print(f"Take Profit: {tp_price}")
