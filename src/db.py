import sqlite3
from pathlib import Path
import pandas as pd
from config import DB_PATH, SCHEMA_PATH, QUERIES_PATH


def connect(db_path=DB_PATH):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute('PRAGMA foreign_keys = ON;')
    return conn



def create_schema(conn):
    with open(SCHEMA_PATH, 'r') as f:
        schema = f.read()
    conn.executescript(schema)
    conn.commit()

def load_queries(path = QUERIES_PATH):
    sql_queries = {}
    with open(path, 'r') as f:
        content = f.read()
    queries = content.split('-- name:')
    for query in queries[1:]:
        lines = query.strip().splitlines()
        name = lines[0].strip()
        sql = '\n'.join(lines[1:]).strip()
        sql_queries[name] = sql
    return sql_queries


def run_query(conn, name, params=None):
    queries = load_queries()
    if name not in queries:
        raise KeyError(f"Query '{name}' not found.")
    sql = queries[name]
    if params is None:
        params = {}
    df = pd.read_sql_query(sql, conn, params=params)
    return df