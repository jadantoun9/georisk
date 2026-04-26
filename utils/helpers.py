import pandas as pd
import numpy as np
import plotly.graph_objects as go


def pct_change_from_start(series: pd.Series) -> float:
    """Returns % change from first non-null value to last non-null value."""
    series = series.dropna()
    if len(series) < 2:
        return 0.0
    return ((series.iloc[-1] - series.iloc[0]) / series.iloc[0]) * 100


def rebase_to_100(df: pd.DataFrame) -> pd.DataFrame:
    """Rebase all columns to 100 at first non-null row."""
    result = pd.DataFrame(index=df.index)
    for col in df.columns:
        s = df[col].dropna()
        if len(s) == 0:
            result[col] = df[col]
        else:
            first_val = s.iloc[0]
            if first_val != 0:
                result[col] = df[col] / first_val * 100
            else:
                result[col] = df[col]
    return result


def add_event_markers(fig, milestones: list, color="#ff4444", row=None, col=None):
    """Add vertical dashed lines + annotations to a plotly figure."""
    kwargs = {}
    if row is not None:
        kwargs["row"] = row
    if col is not None:
        kwargs["col"] = col

    for date, label in milestones:
        fig.add_vline(
            x=date,
            line_dash="dash",
            line_color=color,
            opacity=0.6,
            **kwargs
        )
        fig.add_annotation(
            x=date,
            y=1.02,
            yref="paper",
            text=label,
            showarrow=False,
            font=dict(size=9, color=color),
            textangle=-45,
            xanchor="left",
        )
    return fig


def format_delta(value: float) -> str:
    """Returns formatted string like '+12.3%' or '-5.1%'."""
    if value >= 0:
        return f"+{value:.1f}%"
    else:
        return f"{value:.1f}%"


def synthetic_series(name: str, start, end, base: float, volatility: float, trend: float = 0) -> pd.Series:
    """Generate realistic synthetic price series using geometric Brownian motion."""
    dates = pd.date_range(start, end, freq='D')
    np.random.seed(42)
    returns = np.random.normal(trend / 252, volatility / np.sqrt(252), len(dates))
    prices = base * np.exp(np.cumsum(returns))
    return pd.Series(prices, index=dates, name=name)


SYNTHETIC_DEFAULTS = {
    "brent_oil":  {"base": 75,    "volatility": 0.30},
    "wti_oil":    {"base": 72,    "volatility": 0.32},
    "gold":       {"base": 1800,  "volatility": 0.15},
    "usd_index":  {"base": 100,   "volatility": 0.08},
    "vix":        {"base": 18,    "volatility": 0.60},
    "sp500":      {"base": 4000,  "volatility": 0.18},
    "us_cpi":     {"base": 260,   "volatility": 0.02, "trend": 0.03},
    "eur_usd":    {"base": 1.10,  "volatility": 0.07},
    "jpy_usd":    {"base": 110,   "volatility": 0.07},
    "gbp_usd":    {"base": 1.27,  "volatility": 0.08},
    "cny_usd":    {"base": 6.45,  "volatility": 0.03},
    "fed_funds":  {"base": 2.5,   "volatility": 0.05},
    "us_10yr":    {"base": 3.5,   "volatility": 0.10},
    "bdi":        {"base": 1500,  "volatility": 0.50},
}
