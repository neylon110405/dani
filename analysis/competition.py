import numpy as np
import pandas as pd
import yfinance as yf


def compute_competition(bundle: dict, fundamentals: dict, manual_peers=None):
    symbol = bundle["profile"]["symbol"]
    peers = [p.strip().upper() for p in (manual_peers or []) if p.strip() and p.strip().upper() != symbol]

    if not peers:
        return {
            "peers": [],
            "table": pd.DataFrame(),
            "comparisons": {},
            "score": np.nan,
            "summary": "No se han introducido competidores manuales, así que esta parte aún no puede compararse de forma fiable."
        }

    rows = []
    for peer in peers[:5]:
        try:
            info = yf.Ticker(peer).info or {}
            rows.append({
                "Ticker": peer,
                "Nombre": info.get("shortName", peer),
                "ROE": info.get("returnOnEquity", np.nan),
                "Net Margin": info.get("profitMargins", np.nan),
                "Revenue Growth": info.get("revenueGrowth", np.nan),
                "Debt / Equity": info.get("debtToEquity", np.nan) / 100 if info.get("debtToEquity") is not None else np.nan,
                "PER": info.get("trailingPE", np.nan),
                "Market Cap": info.get("marketCap", np.nan),
            })
        except Exception:
            pass

    peer_df = pd.DataFrame(rows)
    if peer_df.empty:
        return {
            "peers": peers,
            "table": pd.DataFrame(),
            "comparisons": {},
            "score": np.nan,
            "summary": "No se pudieron obtener datos fiables de los competidores introducidos."
        }

    own = fundamentals["ratios"]

    comparisons = {
        "ROE": compare_higher_better(own["ROE"], peer_df["ROE"].mean()),
        "Net Margin": compare_higher_better(own["Net Margin"], peer_df["Net Margin"].mean()),
        "Revenue Growth": compare_higher_better(own["Revenue Growth"], peer_df["Revenue Growth"].mean()),
        "Debt / Equity": compare_lower_better(own["Debt / Equity"], peer_df["Debt / Equity"].mean()),
        "PER": compare_lower_better(own["PER"], peer_df["PER"].mean()),
    }

    valid_scores = [v["score"] for v in comparisons.values() if not np.isnan(v["score"])]
    score = float(np.mean(valid_scores)) if valid_scores else np.nan

    return {
        "peers": peers,
        "table": peer_df,
        "comparisons": comparisons,
        "score": score,
        "summary": build_competition_summary(bundle["profile"]["company_name"], comparisons),
    }


def compare_higher_better(value, sector_avg):
    if np.isnan(value) or np.isnan(sector_avg):
        return {"result": "No disponible", "score": np.nan}
    if value > sector_avg * 1.10:
        return {"result": "Superior al sector", "score": 1}
    if value >= sector_avg * 0.90:
        return {"result": "Similar al sector", "score": 0.5}
    return {"result": "Inferior al sector", "score": 0}


def compare_lower_better(value, sector_avg):
    if np.isnan(value) or np.isnan(sector_avg):
        return {"result": "No disponible", "score": np.nan}
    if value < sector_avg * 0.90:
        return {"result": "Mejor que el sector", "score": 1}
    if value <= sector_avg * 1.10:
        return {"result": "Similar al sector", "score": 0.5}
    return {"result": "Peor que el sector", "score": 0}


def build_competition_summary(company_name, comparisons):
    positives = []
    negatives = []

    for metric, result in comparisons.items():
        if result["result"] in {"Superior al sector", "Mejor que el sector"}:
            positives.append(metric)
        elif result["result"] in {"Inferior al sector", "Peor que el sector"}:
            negatives.append(metric)

    text = f"En la comparación competitiva de {company_name}, "
    if positives:
        text += "destacan como puntos relativamente fuertes " + ", ".join(positives) + ". "
    if negatives:
        text += "Como áreas donde queda por detrás aparecen " + ", ".join(negatives) + ". "
    if not positives and not negatives:
        text += "la lectura frente a competidores no es concluyente. "
    return text