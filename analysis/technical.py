import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import mplfinance as mpf

from utils.formatting import format_num, format_pct


def compute_technical(bundle: dict):
    history = bundle["raw"]["history"]

    if history is None or history.empty or "Close" not in history.columns:
        return {
            "metrics": {},
            "table": pd.DataFrame(),
            "score": np.nan,
            "summary": "No hay historial suficiente para el análisis técnico."
        }

    close = history["Close"].dropna()
    current_price = close.iloc[-1]

    ma50 = close.rolling(50).mean().iloc[-1] if len(close) >= 50 else np.nan
    ma200 = close.rolling(200).mean().iloc[-1] if len(close) >= 200 else np.nan
    rsi = compute_rsi(close)

    high_52w = close.max() if not close.empty else np.nan
    low_52w = close.min() if not close.empty else np.nan

    dist_high = (current_price - high_52w) / high_52w if high_52w and not np.isnan(high_52w) else np.nan
    dist_low = (current_price - low_52w) / low_52w if low_52w and not np.isnan(low_52w) else np.nan

    scores = []

    if not np.isnan(ma50):
        scores.append(1 if current_price > ma50 else 0)

    if not np.isnan(ma200):
        scores.append(1 if current_price > ma200 else 0)

    if not np.isnan(rsi):
        if 40 <= rsi <= 70:
            scores.append(1)
        elif 30 <= rsi < 40 or 70 < rsi <= 75:
            scores.append(0.5)
        else:
            scores.append(0)

    score = float(np.mean(scores)) if scores else np.nan

    rows = [
        {"Indicador": "Precio actual", "Valor": format_num(current_price), "Lectura": "Dato base"},
        {"Indicador": "MA50", "Valor": format_num(ma50), "Lectura": "Favorable" if not np.isnan(ma50) and current_price > ma50 else "Débil"},
        {"Indicador": "MA200", "Valor": format_num(ma200), "Lectura": "Favorable" if not np.isnan(ma200) and current_price > ma200 else "Débil"},
        {"Indicador": "RSI", "Valor": format_num(rsi), "Lectura": rsi_text(rsi)},
        {"Indicador": "Distancia al máximo 52 semanas", "Valor": format_pct(dist_high), "Lectura": "Cerca de máximos" if not np.isnan(dist_high) and dist_high >= -0.10 else "No especialmente cerca"},
        {"Indicador": "Distancia al mínimo 52 semanas", "Valor": format_pct(dist_low), "Lectura": "Alejada del mínimo" if not np.isnan(dist_low) and dist_low >= 0.30 else "Cercana al mínimo"},
    ]

    return {
        "metrics": {
            "current_price": current_price,
            "ma50": ma50,
            "ma200": ma200,
            "rsi": rsi,
            "dist_high": dist_high,
            "dist_low": dist_low,
        },
        "table": pd.DataFrame(rows),
        "score": score,
        "summary": build_technical_summary(current_price, ma50, ma200, rsi, dist_high),
    }


def compute_rsi(series: pd.Series, period: int = 14):
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.rolling(period).mean()
    avg_loss = loss.rolling(period).mean()

    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    return rsi.iloc[-1] if not rsi.empty else np.nan


def rsi_text(rsi):
    if np.isnan(rsi):
        return "No disponible"
    if rsi > 70:
        return "Sobrecompra"
    if rsi < 30:
        return "Sobreventa"
    if 40 <= rsi <= 70:
        return "Zona saludable"
    return "Neutral"


def build_technical_summary(price, ma50, ma200, rsi, dist_high):
    parts = []

    if not np.isnan(ma50):
        if price > ma50:
            parts.append(
                "el precio se mantiene por encima de la media de 50 días, lo que suele interpretarse como una señal positiva en el corto y medio plazo"
            )
        else:
            parts.append(
                "el precio cotiza por debajo de la media de 50 días, lo que refleja una situación técnica más débil en el corto plazo"
            )

    if not np.isnan(ma200):
        if price > ma200:
            parts.append(
                "además, sigue por encima de la media de 200 días, así que la estructura general de largo plazo continúa siendo alcista"
            )
        else:
            parts.append(
                "además, está por debajo de la media de 200 días, lo que sugiere que la estructura de largo plazo no es especialmente fuerte"
            )

    if not np.isnan(rsi):
        if 40 <= rsi <= 70:
            parts.append(
                "el RSI se encuentra en una zona razonable, sin señales claras de sobrecompra extrema ni de sobreventa"
            )
        elif rsi > 70:
            parts.append(
                "el RSI apunta a una situación de sobrecompra, por lo que el precio podría estar algo recalentado en el corto plazo"
            )
        elif rsi < 30:
            parts.append(
                "el RSI sugiere una situación de sobreventa, lo que a veces aparece cuando el precio ha sufrido demasiada presión bajista"
            )
        else:
            parts.append(
                "el RSI está en una zona intermedia, sin una señal especialmente clara"
            )

    if not np.isnan(dist_high):
        if dist_high >= -0.10:
            parts.append(
                "la cotización se mueve relativamente cerca de sus máximos anuales, lo que suele ser una señal de fortaleza, aunque también puede implicar una entrada menos cómoda"
            )
        else:
            parts.append(
                "la cotización no está especialmente cerca de máximos anuales, así que el precio no parece demasiado extendido por ese lado"
            )

    if not parts:
        return "No hay suficientes datos para construir una lectura técnica útil."

    return (
        "A nivel técnico, " + ". ".join(parts) + ". "
        "Esto no determina por sí solo si la empresa es una buena inversión, pero sí ayuda a valorar si el momento del precio acompaña o no."
    )


def build_price_chart(bundle):
    """
    Genera un gráfico técnico más profesional con:
    - velas japonesas
    - volumen
    - MA50
    - MA200
    - RSI
    """
    history = bundle["raw"]["history"]

    if history is None or history.empty:
        return None

    required_cols = {"Open", "High", "Low", "Close", "Volume"}
    if not required_cols.issubset(set(history.columns)):
        return None

    df = history.copy().dropna(subset=["Open", "High", "Low", "Close"])
    if df.empty:
        return None

    df["MA50"] = df["Close"].rolling(50).mean()
    df["MA200"] = df["Close"].rolling(200).mean()
    df["RSI"] = compute_rsi_series(df["Close"])

    # Nos quedamos con aprox. 6 meses para que se vea mejor
    df_plot = df.tail(130).copy()

    apds = [
        mpf.make_addplot(df_plot["MA50"], panel=0, width=1.0),
        mpf.make_addplot(df_plot["MA200"], panel=0, width=1.0),
        mpf.make_addplot(df_plot["RSI"], panel=2, ylabel="RSI", width=1.0),
        mpf.make_addplot(pd.Series(70, index=df_plot.index), panel=2, linestyle="--", width=0.8),
        mpf.make_addplot(pd.Series(30, index=df_plot.index), panel=2, linestyle="--", width=0.8),
    ]

    fig, _ = mpf.plot(
        df_plot,
        type="candle",
        style="yahoo",
        volume=True,
        addplot=apds,
        panel_ratios=(6, 2, 2),
        figsize=(12, 8),
        title="Precio, Volumen y RSI",
        returnfig=True
    )

    return fig


def compute_rsi_series(series: pd.Series, period: int = 14):
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.rolling(period).mean()
    avg_loss = loss.rolling(period).mean()

    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    return rsi