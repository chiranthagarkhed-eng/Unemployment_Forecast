import pandas as pd
from config import PROCESSED_DIR, HORIZON, RANDOM_SEED, TRAIN_END, VALID_END, REPORTS_DIR
from sklearn.metrics import mean_absolute_error
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
import json
from db import connect

FEATURE_SETS = {
    'unemployment_only': ['unrate_lag1', 'unrate_lag2', 'unrate_change_3m'],
    'all_indicators': ['unrate_lag1', 'unrate_lag2', 'unrate_change_3m', 'inflation_yoy',
                       'indpro_growth_yoy', 'fedfunds_lag1', 'fedfunds_change_12m'],
}

def load_dataset():
    df = pd.read_csv(PROCESSED_DIR / 'model_dataset.csv', parse_dates=['forecast_origin', 'target_date'])
    return df


def split_data(df):
    train_df = df[df['target_date'] <= TRAIN_END]
    valid = df[(df['target_date'] > TRAIN_END) & (df['target_date'] <= VALID_END)]
    test = df[df['target_date'] > VALID_END]

    return train_df, valid, test

def predict_baseline(df):
    df = df.copy()
    df['baseline'] = df['unrate_lag1']
    return df

def fit_predict(model, train, new_rows, features):
    y_train = train['target'] - train['unrate_lag1']
    model.fit(train[features], y_train)
    change_pred = model.predict(new_rows[features])
    return new_rows['unrate_lag1'] + change_pred

def evaluate(rows, pred):
    pred = pd.Series(pred, index=rows.index)
    keep = rows['target_date'].dt.year != 2020
    return {
        'n': len(rows),
        'mae_all' : mean_absolute_error(rows['target'], pred),
        'mae_ex2020' : mean_absolute_error(rows['target'][keep], pred[keep])
    }

def run_validation(conn, train, valid):

    results = []

    base = evaluate(valid, valid['unrate_lag1'])
    results.append({'model': 'baseline', 'feature_set': '-', 'params': {}, **base})
    save_run(conn, 'baseline', 'validation', train, valid, valid['unrate_lag1'], {'feature_set':{}, 'params' : {}})

    for fs_name, features in FEATURE_SETS.items():
        lr_predict = fit_predict(LinearRegression(), train, valid, features)
        results.append({'model': 'LinearRegression', 'feature_set': fs_name, 'params': {}, **evaluate(valid, lr_predict)})
        save_run(conn, 'LinearRegression', 'validation', train, valid, lr_predict, {'feature_set' : fs_name, 'params' : {}})


        for depth in [3,6,None]:
            for leaf in [1,5]:
                rf = RandomForestRegressor(n_estimators=500, max_depth=depth, min_samples_leaf=leaf, random_state=RANDOM_SEED)
                rf_pred = fit_predict(rf, train, valid, features)
                results.append({'model': 'RandomForest', 'feature_set': fs_name, 'params': {'max_depth': depth, 'min_samples_leaf': leaf}, **evaluate(valid, rf_pred)})
                save_run(conn, 'RandomForest', 'validation', train, valid, rf_pred,
                         {'feature_set': fs_name, 'params':  {'max_depth': depth, 'min_samples_leaf': leaf}})

    return pd.DataFrame(results).sort_values(['mae_ex2020', 'mae_all']).reset_index(drop=True)

def select_best(table):
    best = {}
    for name in ['LinearRegression', 'RandomForest']:
        rows = table[table['model'] == name]
        best[name] = rows.iloc[0].to_dict()
    return best


def run_test(conn,train, valid, test, best):
    full_train = pd.concat([train, valid])

    results = [{'model': 'baseline', 'feature_set': '-', 'params': {},
                **evaluate(test, test['unrate_lag1'])}]
    save_run(conn, 'baseline', 'test', full_train, test, test['unrate_lag1'], {'feature_set':{}, 'params' : {}})
    predictions = {'baseline': test['unrate_lag1']}

    for name, row in best.items():
        features = FEATURE_SETS[row['feature_set']]
        if name == 'LinearRegression':
            model = LinearRegression(**row['params'])
        else:
            model = RandomForestRegressor(n_estimators=500, random_state=RANDOM_SEED,
                                          **row['params'])

        pred = fit_predict(model, full_train, test, features)
        save_model_details(name, model, features)
        results.append({'model': name, 'feature_set': row['feature_set'], 'params': row['params'], **evaluate(test, pred)})
        predictions[name] = pred
        save_run(conn, name, 'test', full_train, test, pred, {'feature_set' : row['feature_set'], 'params' : row['params']})

    return pd.DataFrame(results),predictions


def save_run(conn, model_name, split, train_rows, eval_rows, pred, params):
    cur = conn.execute(
        '''INSERT INTO model_runs (model_name, evaluation_split, training_start, training_end,
        test_start, test_end, forecast_horizon, parameters)
        VALUES(?,?,?,?,?,?,?,?)
    ''',
    (model_name, split,
     train_rows['target_date'].min().strftime('%Y-%m-%d'),
     train_rows['target_date'].max().strftime('%Y-%m-%d'),
     eval_rows['target_date'].min().strftime('%Y-%m-%d'),
     eval_rows['target_date'].max().strftime('%Y-%m-%d'),
     HORIZON,
     json.dumps(params)))

    run_id = cur.lastrowid

    rows = [(run_id, o.strftime('%Y-%m-%d'), t.strftime('%Y-%m-%d'), float(p), float(a))
            for o, t, p, a in zip(eval_rows['forecast_origin'], eval_rows['target_date'], pred, eval_rows['target'])]
    conn.executemany(
        '''INSERT INTO forecasts(run_id, forecast_origin, target_date, predicted_value, actual_value)
        VALUES(?,?,?,?,?)
    ''', rows)

    return run_id


def save_model_details(name, model, features):
    if name == 'LinearRegression':
        out = pd.DataFrame({'feature': features, 'coefficient': model.coef_})
        out.to_csv(REPORTS_DIR / 'lr_coefficients.csv', index=False)
    else:
        out = pd.DataFrame({'feature': features, 'importance': model.feature_importances_}).sort_values('importance', ascending=False)
        out.to_csv(REPORTS_DIR / 'rf_feature_importance.csv', index=False)
    print(f'\n{name}')
    print(out.round(4).to_string(index=False))


def main():
    df = load_dataset()
    train_df, valid, test = split_data(df)

    conn = connect()
    with conn:
        conn.execute('DELETE FROM model_runs')
        table = run_validation(conn,train_df, valid)
        print(table.round(4).to_string(index=False))
        table.to_csv(REPORTS_DIR / 'validation_results.csv', index=False)

        best = select_best(table)
        for name,row in best.items():
            print(f'Selected {name}: {row["feature_set"]} {row["params"]} mae_ex2020={row["mae_ex2020"]:.4f}')

        test_table, test_preds = run_test(conn, train_df, valid, test, best)
        print('\nTEST RESULTS (run once)')
        print(test_table.round(4).to_string(index=False))
        test_table.to_csv(REPORTS_DIR / 'test_results.csv', index=False)
    conn.close()

if __name__ == '__main__':
    main()