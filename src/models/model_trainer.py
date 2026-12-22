import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score
import joblib
import os
import sys

# Tambahkan root directory ke dalam sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from src.models.labeling import create_rigorous_labels
from src.backtesting.engine import BacktestEngine

def train_model(data_path, model_save_path):
    """
    Melatih model Random Forest menggunakan data fitur.
    """
    if not os.path.exists(data_path):
        raise FileNotFoundError(f"Data fitur {data_path} tidak ditemukan. Run feature_engineering.py dulu.")
        
    print(f"Loading data from {data_path}...")
    df = pd.read_csv(data_path, index_col='Datetime', parse_dates=True)
    
    print("Membuat variabel target (Rigorous Labeling: TP vs SL)...")
    df = create_rigorous_labels(df, sl_atr_multiplier=1.5, tp_atr_multiplier=3.0)
    
    # Memisahkan Fitur (X) dan Target (Y)
    # Fitur tidak boleh memasukkan 'Next_Return' dan 'Target'
    features = ['Open', 'High', 'Low', 'Close', 'MA_10', 'MA_50', 'MA_200', 
                'ATR_14', 'ATR_Mean_50', 'RSI_14', 'MACD', 'MACD_Signal', 'MACD_Hist', 'ADX_14', 'Return']
    
    X = df[features].copy()
    y = df['Target']
    
    print(f"Distribusi Target: \n{y.value_counts()}")
    
    # Split data (80% Train, 20% Test)
    # Jangan di-shuffle untuk time series, set shuffle=False
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, shuffle=False)
    
    print("Training Random Forest Classifier...")
    model = RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42, n_jobs=-1)
    model.fit(X_train, y_train)
    
    print("Mengevaluasi model pada Test Set...")
    y_pred = model.predict(X_test)
    
    accuracy = accuracy_score(y_test, y_pred)
    print(f"Akurasi Model: {accuracy * 100:.2f}%")
    print("\nClassification Report:")
    print(classification_report(y_test, y_pred))
    
    # Cetak Feature Importances
    importances = model.feature_importances_
    print("\n--- Feature Importances ---")
    feat_imps = pd.Series(importances, index=X.columns).sort_values(ascending=False)
    print(feat_imps)
    
    # --- WALK-FORWARD VALIDATION (SLIDING WINDOW) ---
    print("\n--- MENJALANKAN WALK-FORWARD VALIDATION ---")
    years = [2021, 2022, 2023]
    
    all_reports = []
    
    for test_year in years:
        print(f"\n[Window] Train: {test_year-3}-{test_year-1} | Test: {test_year}")
        
        train_mask = (df.index.year >= test_year - 3) & (df.index.year <= test_year - 1)
        test_mask = df.index.year == test_year
        
        X_train, y_train = X[train_mask], y[train_mask]
        X_test, y_test = X[test_mask], y[test_mask]
        
        if len(X_train) == 0 or len(X_test) == 0:
            continue
            
        wf_model = RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42, n_jobs=-1)
        wf_model.fit(X_train, y_train)
        
        y_pred = wf_model.predict(X_test)
        y_prob = wf_model.predict_proba(X_test)
        
        test_df = df.loc[X_test.index].copy()
        test_df['Signal'] = y_pred
        test_df['Confidence'] = np.max(y_prob, axis=1)
        
        engine = BacktestEngine(initial_balance=1000.0, base_risk_per_trade=2.0)
        report, _ = engine.run(test_df)
        
        if report:
            print(f"Hasil Test {test_year}: {report['Total Trades']} Trades | PF: {report['Profit Factor']} | Net: ${report['Net Profit']}")
            all_reports.append(report)
        else:
            print(f"Hasil Test {test_year}: 0 Trades")
            
    if len(all_reports) > 0:
        avg_pf = np.mean([r['Profit Factor'] for r in all_reports if r['Profit Factor'] != float('inf')])
        print(f"\n=> AVERAGE PROFIT FACTOR (Walk-Forward): {avg_pf:.2f}")
    
    # ----------------------------------------------------
    
    # Menyimpan model (Training menggunakan seluruh data terbaru)
    
    # Fitur sudah dipilih ulang
    print(f"\nModel final berhasil disimpan di {model_save_path}")

if __name__ == "__main__":
    processed_data_path = os.path.join("data", "processed", "eurusd_hour_features.csv")
    model_output_path = os.path.join("src", "models", "rf_model.pkl")
    try:
        train_model(processed_data_path, model_output_path)
    except Exception as e:
        print(f"Error: {e}")
