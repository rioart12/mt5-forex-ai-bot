import logging
import os
from datetime import datetime

def setup_logger():
    """Setup konfigurasi logging untuk audit trail"""
    log_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'logs')
    os.makedirs(log_dir, exist_ok=True)
    
    # Format nama file log per hari
    date_str = datetime.now().strftime('%Y-%m-%d')
    log_file = os.path.join(log_dir, f'trading_bot_{date_str}.log')
    
    logger = logging.getLogger('TradingBot')
    logger.setLevel(logging.INFO)
    
    # Mencegah duplikasi handler jika dipanggil berkali-kali
    if not logger.handlers:
        # File handler
        fh = logging.FileHandler(log_file)
        fh.setLevel(logging.INFO)
        
        # Console handler
        ch = logging.StreamHandler()
        ch.setLevel(logging.INFO)
        
        # Formatter
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        fh.setFormatter(formatter)
        ch.setFormatter(formatter)
        
        logger.addHandler(fh)
        logger.addHandler(ch)
        
    return logger

logger = setup_logger()

def log_trade(action, symbol, lot, price, sl, tp, confidence=None, magic_number=None, ticket=None):
    """Mencatat aktivitas Open Position ke log"""
    msg = f"TRADE {action} | Symbol: {symbol} | Lot: {lot} | Price: {price} | SL: {sl} | TP: {tp}"
    if confidence is not None:
        msg += f" | Conf: {confidence:.2f}"
    if ticket is not None:
        msg += f" | Ticket: {ticket}"
        
    logger.info(msg)
    
def log_info(message):
    logger.info(message)

def log_error(message):
    logger.error(message)
