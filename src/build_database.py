import pandas as pd
from config import SERIES, RAW_DIR
from db import connect, create_schema


def load_metadata(conn):
    metadata = []
    for series_id, meta_dict in SERIES.items():
        metadata.append((series_id, meta_dict['series_name'], meta_dict['frequency'], meta_dict['units'], meta_dict['seasonal_adjustment'], meta_dict['source']))
        conn.executemany("""
            INSERT INTO economic_series (series_id, series_name, frequency, units, seasonal_adjustment, source)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(series_id) DO UPDATE SET
                series_name=excluded.series_name,
                frequency=excluded.frequency,
                units=excluded.units,
                seasonal_adjustment=excluded.seasonal_adjustment,
                source=excluded.source
        """, metadata)

def load_observations(conn):
    for series_id in SERIES:
        df = pd.read_csv(RAW_DIR / f"{series_id}.csv")
        row = []
        for date, value in zip(df['observation_date'], df['value']):
            row.append((series_id, date, None if pd.isna(value) else float(value)))
        conn.executemany("""
            INSERT INTO observations (series_id, observation_date, value)
            VALUES (?, ?, ?)
            ON CONFLICT(series_id, observation_date) DO UPDATE SET
                value=excluded.value
        """, row)

def verify(conn):
    for series_id in SERIES:
        csv_count = len(pd.read_csv(RAW_DIR / f"{series_id}.csv"))
        db_count = conn.execute(
            "SELECT COUNT(*) FROM observations WHERE series_id = ?", (series_id,)
        ).fetchone()[0]
        status = "OK" if csv_count == db_count else "MISMATCH"
        print(f"{series_id:10} csv = {csv_count}, db = {db_count}  {status}")

    fk_problems = conn.execute("PRAGMA foreign_key_check;").fetchall()
    print('Foreign Key Problems:', len(fk_problems))

    integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
    print("Integrity check:", integrity)

def main():
    conn = connect()
    create_schema(conn)
    with conn:
        load_metadata(conn)
        load_observations(conn)
    verify(conn)
    conn.close()


if __name__ == "__main__":
    main()