import numpy as np
import pandas as pd


def safe_div(a, b):
    if a is None or b is None:
        return np.nan
    if pd.isna(a) or pd.isna(b) or b == 0:
        return np.nan
    return a / b


def normalize_index(df: pd.DataFrame) -> dict:
    if df is None or df.empty:
        return {}
    return {str(idx).strip().lower(): idx for idx in df.index}


def find_latest_value(df: pd.DataFrame, possible_labels: list[str]):
    if df is None or df.empty:
        return np.nan

    idx_map = normalize_index(df)
    for label in possible_labels:
        key = label.strip().lower()
        if key in idx_map:
            row = df.loc[idx_map[key]]
            if isinstance(row, pd.Series):
                valid = row.dropna()
                if not valid.empty:
                    return valid.iloc[0]
    return np.nan


def find_latest_two_values(df: pd.DataFrame, possible_labels: list[str]):
    if df is None or df.empty:
        return np.nan, np.nan

    idx_map = normalize_index(df)
    for label in possible_labels:
        key = label.strip().lower()
        if key in idx_map:
            row = df.loc[idx_map[key]]
            if isinstance(row, pd.Series):
                valid = row.dropna()
                if len(valid) >= 2:
                    return valid.iloc[0], valid.iloc[1]
                if len(valid) == 1:
                    return valid.iloc[0], np.nan
    return np.nan, np.nan