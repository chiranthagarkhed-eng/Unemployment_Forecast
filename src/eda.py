import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
from config import FIGURES_DIR, RECESSIONS, TRAIN_END, PROCESSED_DIR, HORIZON
from db import connect
from features import load_panel


def plot_indicators(panel):
    fig, ax = plt.subplots(4,1, figsize=(10, 8), sharex=True)

    columns = ['unrate', 'cpi', 'indpro', 'fedfunds']
    titles = ['Unemployment Rate (%)', 'CPI (index 1982-84 = 100)', 'Industrial Production (Index 2017 = 100)', 'Effective Federal Funds Rate (%)']

    for axis, col, title in zip(ax, columns, titles):
        axis.plot(panel.index, panel[col], linewidth = 1)
        axis.set_title(title)
        for start, end in RECESSIONS:
            axis.axvspan(pd.to_datetime(start), pd.to_datetime(end), color='gray', alpha=0.25)


    fig.suptitle('US Economic indicators, 1990-2026(grey = Recession Periods)')
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / '01_indicators.png', dpi = 150)
    plt.close(fig)

def plot_features(df):
    cols = ['unrate_change_3m', 'inflation_yoy', 'indpro_growth_yoy', 'fedfunds_change_12m']
    titles = ['Unemployment Rate Change (3m)', 'Inflation (YoY)', 'Industrial Production Growth (YoY)', 'Effective Federal Funds Rate Change (12m)']

    fig, ax = plt.subplots(4,1, figsize=(10, 8), sharex=True)

    for axis, col, title in zip(ax, cols, titles):
        axis.plot(df.index, df[col], linewidth = 1)
        axis.set_title(title)
        for start, end in RECESSIONS:
            axis.axvspan(pd.to_datetime(start), pd.to_datetime(end), color='gray', alpha=0.25)
            axis.axhline(0, color='black', linewidth=0.5)

    fig.suptitle('Features for Forecasting Unemployment Rate, 1990-2026(grey = Recession Periods)')
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / '02_features.png', dpi = 150)
    plt.close(fig)

def plot_correlations(data):
    train = data[data['target_date'] <= TRAIN_END].copy()
    train['future_change'] = train['target'] - train['unrate_lag1']
    cols = ['unrate_lag1', 'unrate_lag2', 'unrate_change_3m', 'inflation_yoy', 'indpro_growth_yoy', 'fedfunds_lag1', 'fedfunds_change_12m'] + ['future_change']
    corr = train[cols].corr()

    fig, ax = plt.subplots(figsize=(8, 7))
    im = ax.imshow(corr, cmap='RdBu_r', vmin=-1, vmax=1)
    ax.set_xticks(range(len(cols)), cols, rotation = 45, ha = 'right')
    ax.set_yticks(range(len(cols)), cols)

    for i in range(len(cols)):
        for j in range(len(cols)):
            text = ax.text(j, i, f"{corr.iloc[i, j]:.2f}", ha="center", va="center", fontsize = 8)
    fig.colorbar(im)
    ax.set_title('Feature Correlations, Training Period Only(targets <= 2017)')
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / '03_correlations.png', dpi = 150)
    plt.close(fig)
def main():
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    conn = connect()
    panel = load_panel(conn)
    conn.close()
    plot_indicators(panel)

    data = pd.read_csv(PROCESSED_DIR / 'model_dataset.csv', index_col='forecast_origin',
                    parse_dates=['forecast_origin', 'target_date'])
    plot_features(data)
    plot_correlations(data)
    


if __name__ == '__main__':
    main()
    