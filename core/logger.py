import logging
from logging.handlers import RotatingFileHandler

def setup_logger():
    logger = logging.getLogger("uyo")
    logger.setLevel(logging.INFO)
    # Консоль
    ch = logging.StreamHandler()
    ch.setLevel(logging.DEBUG)
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    ch.setFormatter(formatter)
    logger.addHandler(ch)
    # Файл
    fh = RotatingFileHandler("logs/app.log", maxBytes=10*1024*1024, backupCount=5)
    fh.setLevel(logging.INFO)
    fh.setFormatter(formatter)
    logger.addHandler(fh)
    return logger

logger = setup_logger()