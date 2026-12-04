import numpy as np
import pandas as pd
from config import REPORTS_DIR
from db import connect, run_query
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from config import FIGURES_DIR


def accuracy_table(conn):
    acc = run_query(conn, 'forecast_accuracy')
    acc['rmse'] = np.sqrt(acc['mse'])
    return acc


def check_matches_models(acc):
    sql_test = acc[acc['evaluation_split'] == 'test'].set_index('model_name')
    py_test = pd.read_csv(REPORTS_DIR / 'test_results.csv').set_index('model')
    sql_mae = sql_test.loc[py_test.index, 'mae']
    ok = np.allclose(sql_mae, py_test['mae_all'])
    print(f"SQL and Python test MAE match: {ok}")
    return ok

def plot_actual_vs_predicted(conn):
    fva = run_query(conn, 'forecast_vs_actual', {'split': 'test'})
    fva['target_date'] = pd.to_datetime(fva['target_date'])

    fig, ax = plt.subplots(figsize=(10, 5))
    actual = fva[fva['model_name'] == 'baseline']
    ax.plot(actual['target_date'], actual['actual_value'], label='Actual', color='black', linewidth=2.5)


    for name, group in fva.groupby('model_name'):
        ax.plot(group['target_date'], group['predicted_value'], label=f'{name} forecast')

    ax.set_title('Unemployment Rate: Actual vs Predicted 3-month Forecasts(test,2022-2026)')
    ax.set_ylabel('Unemployment Rate(%)')
    ax.legend()
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / '04_actual_vs_predicted.png', dpi=150)
    plt.close(fig)

def plot_error_bars(acc):
    test_acc = acc[acc['evaluation_split'] == 'test']
    names = test_acc['model_name']

    x = np.arange(len(names))

    fig, ax = plt.subplots(figsize = (8,5))
    ax.bar(x-0.2, test_acc['mae'], width=0.4, label='MAE')
    ax.bar(x+0.2, test_acc['rmse'], width=0.4, label='RMSE')
    ax.set_xticks(x, labels=names)
    ax.set_ylabel('Error(% Points)')
    ax.set_title('Forecast Accuracy by Model (test, 2022-2026)')
    ax.legend()
    fig.tight_layout()
    plt.savefig(FIGURES_DIR / '05_forecast_accuracy.png', dpi=150)
    plt.close(fig)

def plot_errors_over_time(conn):
    fva = run_query(conn, 'forecast_vs_actual', {'split': 'test'})
    fva['target_date'] = pd.to_datetime(fva['target_date'])

    fig, ax = plt.subplots(figsize=(10, 5))
    for name, group in fva.groupby('model_name'):
        ax.plot(group['target_date'], group['error'], label=name, marker='.')

    ax.axhline(0, color='black', linewidth=1)
    ax.set_ylabel('Error = predicted - actual(pp)\n(above 0 = over-predict)')
    ax.set_title('Forecast Errors by Model (test, 2022-2026)')
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / '06_forecast_errors.png', dpi=150)
    plt.close(fig)


def plot_rf_importance():
    imp = pd.read_csv(REPORTS_DIR / 'rf_feature_importance.csv')
    imp = imp.iloc[::-1]

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(imp['feature'], imp['importance'])
    ax.set_xlabel('Importance(share of total)')
    ax.set_title('Random Forest Feature Importance(trained 1991-2021)')
    fig.tight_layout()
    plt.savefig(FIGURES_DIR / '07_rf_feature_importance.png', dpi=150)
    plt.close(fig)

def main():
    conn = connect()
    acc = accuracy_table(conn)
    test_acc = acc[acc['evaluation_split'] == 'test']
    print(test_acc[['model_name', 'n', 'mae', 'rmse']].round(4).to_string(index=False))
    check_matches_models(acc)

    acc.to_csv(REPORTS_DIR / 'accuracy_table.csv', index=False)
    by_year = run_query(conn, 'accuracy_by_year', {'split': 'test'})
    by_year.to_csv(REPORTS_DIR / 'accuracy_by_year.csv', index=False)
    plot_actual_vs_predicted(conn)
    plot_error_bars(acc)
    plot_errors_over_time(conn)
    plot_rf_importance()
    conn.close()
if __name__ == '__main__':
    main()


