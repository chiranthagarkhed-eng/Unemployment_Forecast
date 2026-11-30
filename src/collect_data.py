import os
import requests
import pandas as pd
from dotenv import load_dotenv
from config import SERIES, START_DATE, FRED_URL, RAW_DIR

def get_api_key():
    # Load the FRED API key from environment variables
    load_dotenv()
    # Get the FRED API key from environment variables
    key = os.getenv("FRED_API_KEY")
    # Check if the key is None or empty
    if key is None or key.strip() == "":
        raise ValueError("FRED_API_KEY not found in environment variables.")
    return key

def fetch_series(series_id):
    params = {
        "series_id": series_id,
        "api_key": get_api_key(),
        "file_type": "json",
        "observation_start": START_DATE
    }
    r = requests.get(FRED_URL, params=params, timeout=30)
    r.raise_for_status()


    observations = r.json()['observations']
    df = pd.DataFrame(observations)

    df = df[['date', 'value']]
    df = df.rename(columns={'date': 'observation_date'})
    df['observation_date'] = pd.to_datetime(df['observation_date'])
    df['value'] = pd.to_numeric(df['value'], errors='coerce')
    return df




def validate(df, series_id):
    print(f"\n=== {series_id} ===")
    print("Rows:", len(df))
    print("First Month:", df['observation_date'].min().date())
    print("Last Month:", df['observation_date'].max().date())

    missing = df[df['value'].isna()]
    print("Missing Values:", len(missing), list(missing['observation_date'].dt.strftime('%Y-%m')))


    dupes = df['observation_date'].duplicated().sum()
    print("Duplicate Dates:", dupes)

    full = pd.date_range(df['observation_date'].min(), df['observation_date'].max(), freq='MS')
    absent = full.difference(df['observation_date'])
    print("Absent Dates:", len(absent), list(absent.strftime('%Y-%m')))

          

def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for series_id in SERIES.keys():
        df = fetch_series(series_id)
        validate(df, series_id)
        path = RAW_DIR / f"{series_id}.csv"
        df.to_csv(path, index=False)
        print('Saved', path.name)


if __name__ == "__main__":
    main()