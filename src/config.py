from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT/ 'data' / 'raw'
PROCESSED_DIR = ROOT / 'data' / 'processed'
FIGURES_DIR = ROOT / 'reports' / 'figures'
DB_PATH = ROOT / 'database' / 'forecast.db'
SCHEMA_PATH = ROOT / 'database' / 'schema.sql'
QUERIES_PATH = ROOT / 'database' / 'queries.sql'


SERIES = {
    "UNRATE": {
        'series_name' : 'Unemployment Rate',
        'frequency' : 'Monthly',
        'units' : 'Percent',
        'seasonal_adjustment' : 'SA',
        'source' : 'FRED'
    },
    'CPIAUCSL' : {
        'series_name' : 'Consumer Price Index for All Urban Consumers: All Items in U.S. City Average',
        'frequency' : 'Monthly',
        'units' : 'Index 1982-1984=100',
        'seasonal_adjustment' : 'SA',
        'source' : 'FRED'
    },
    'INDPRO' : {
        'series_name' : 'Industrial Production Index',
        'frequency' : 'Monthly',
        'units' : 'Index 2017=100',
        'seasonal_adjustment' : 'SA',
        'source' : 'FRED'
    },
    'FEDFUNDS' : {
        'series_name' : 'Effective Federal Funds Rate',
        'frequency' : 'Monthly',
        'units' : 'Percent',
        'seasonal_adjustment' : 'NSA',
        'source' : 'FRED'
    }
}

START_DATE = "1990-01-01"   
HORIZON = 3   
TRAIN_END = "2017-12-01"
VALID_END = "2021-12-01"    
RANDOM_SEED = 42
FRED_URL = "https://api.stlouisfed.org/fred/series/observations"

RECESSIONS = [("1990-07-01", "1991-03-01"), ("2001-03-01", "2001-11-01"),
              ("2007-12-01", "2009-06-01"), ("2020-02-01", "2020-04-01")]

REPORTS_DIR = ROOT / 'reports'

