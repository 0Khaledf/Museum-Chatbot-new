import os

basedir = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = 'your-secret-key-here'
    DATA_DIR = os.path.join(basedir, 'data')
    IMAGE_DIR = os.path.join(basedir, 'pic')
    
    # Excel file paths
    EXCEL_PATH_EN = os.path.join(DATA_DIR, 'artifacts_en.xlsx')
    EXCEL_PATH_AR = os.path.join(DATA_DIR, 'artifacts_ar.xlsx')