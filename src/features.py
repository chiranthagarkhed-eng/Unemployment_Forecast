import pandas as pd
from db import connect, run_query
from config import PROCESSED_DIR, HORIZON


def load_panel(conn):
    df = run_query(conn, 'monthly_panel')
    df['observation_date'] = pd.to_datetime(df['observation_date'])
    df = df.set_index('observation_date')
    date_range = pd.date_range(start=df.index.min(), end=df.index.max(), freq='MS')
    df = df.reindex(date_range)
    return df   

def build_features(panel):
    u,cpi,ip,ff = panel['unrate'], panel['cpi'], panel['indpro'], panel['fedfunds']
    df = pd.DataFrame(index=panel.index)
    df.index.name = 'forecast_origin'

    df['unrate_lag1'] = u.shift(1)
    df['unrate_lag2'] = u.shift(2)
    df['unrate_change_3m'] = u.shift(1) - u.shift(4)
    df['inflation_yoy'] = 100 * (cpi.shift(1)/cpi.shift(13) - 1)
    df['indpro_growth_yoy'] = 100 * (ip.shift(1)/ip.shift(13) - 1)
    df['fedfunds_lag1'] = ff.shift(1)
    df['fedfunds_change_12m'] = ff.shift(1) - ff.shift(13)
    df['target'] = u.shift(-HORIZON)
    df['target_date'] = df.index + pd.DateOffset(months=HORIZON)
    return df

def make_model_dataset():
    conn = connect()
    panel = load_panel(conn)
    conn.close()
    df = build_features(panel)

    missing = df.isna().any(axis=1)
    missing_count = missing.sum()
    missing_months = df.index[missing].strftime('%Y-%m').tolist()
    print(f'Dropped {missing_count} rows: {missing_months}')
    df = df[~missing]
    df.to_csv(PROCESSED_DIR / 'model_dataset.csv')
    print(len(df), df.index.min(), df.index.max())
    return df


if __name__ == '__main__':
    make_model_dataset()




    
