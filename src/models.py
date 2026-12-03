import pandas as pd
from config import PROCESSED_DIR, HORIZON, RANDOM_SEED, TRAIN_END, VALID_END
from sklearn.metrics import mean_absolute_error
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor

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

if __name__ == '__main__':
    df = load_dataset()
    train_df, valid, test = split_data(df)
    for name, part in [('train', train_df), ('valid', valid), ('test', test)]:
        print(name, len(part), part['target_date'].min().date(), part['target_date'].max().date())
    base_pred = predict_baseline(valid)
    ALL_FEATURES = ['unrate_lag1', 'unrate_lag2', 'unrate_change_3m', 'inflation_yoy',
                    'indpro_growth_yoy', 'fedfunds_lag1', 'fedfunds_change_12m']
    lr_pred = fit_predict(LinearRegression(), train_df, valid, ALL_FEATURES)
    rf = RandomForestRegressor(n_estimators=500, max_depth=6, min_samples_leaf=5, random_state=RANDOM_SEED)
    rf_pred = fit_predict(rf, train_df, valid, ALL_FEATURES)

    print('Baseline', evaluate(valid, base_pred.loc[valid.index, 'baseline']))
    print('LR      ', evaluate(valid, lr_pred))
    print('RF      ', evaluate(valid, rf_pred))
