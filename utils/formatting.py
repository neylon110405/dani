import numpy as np
import pandas as pd


def format_num(x):
    if x is None or (isinstance(x, float) and np.isnan(x)) or pd.isna(x):
        return "No disponible"
    return f"{x:,.2f}"


def format_pct(x):
    if x is None or (isinstance(x, float) and np.isnan(x)) or pd.isna(x):
        return "No disponible"
    return f"{x * 100:.2f}%"


def format_large_number(x):
    if x is None or (isinstance(x, float) and np.isnan(x)) or pd.isna(x):
        return "No disponible"

    abs_x = abs(x)
    if abs_x >= 1_000_000_000_000:
        return f"{x / 1_000_000_000_000:.2f} T"
    if abs_x >= 1_000_000_000:
        return f"{x / 1_000_000_000:.2f} B"
    if abs_x >= 1_000_000:
        return f"{x / 1_000_000:.2f} M"
    if abs_x >= 1_000:
        return f"{x / 1_000:.2f} K"

    return f"{x:.2f}"