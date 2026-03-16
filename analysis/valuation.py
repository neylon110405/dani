import numpy as np
import pandas as pd

from utils.helpers import safe_div
from utils.formatting import format_num, format_pct


def compute_valuation(bundle: dict):
    p = bundle["profile"]
    f = bundle["financials"]

    price = p["current_price"]
    eps = p["trailing_eps"]
    shares = p["shares_outstanding"]

    net_debt = f["total_debt"] - f["cash"] if not np.isnan(f["total_debt"]) and not np.isnan(f["cash"]) else np.nan

    fair_pe = fair_value_per(eps, p["trailing_pe"])
    fair_ev_ebitda = fair_value_ev_ebitda(p["ebitda"], net_debt, shares)
    fair_dcf = fair_value_dcf(f["free_cash_flow"], shares)
    fair_graham = fair_value_graham(eps)

    values = [v for v in [fair_pe, fair_ev_ebitda, fair_dcf, fair_graham] if not np.isnan(v)]
    combined = float(np.mean(values)) if values else np.nan
    margin_of_safety = safe_div(combined - price, combined)

    rows = [
        {"Método": "PER", "Valor razonable estimado": format_num(fair_pe)},
        {"Método": "EV/EBITDA", "Valor razonable estimado": format_num(fair_ev_ebitda)},
        {"Método": "DCF Base", "Valor razonable estimado": format_num(fair_dcf)},
        {"Método": "Graham", "Valor razonable estimado": format_num(fair_graham)},
        {"Método": "Precio actual", "Valor razonable estimado": format_num(price)},
        {"Método": "Fair Value combinado", "Valor razonable estimado": format_num(combined)},
        {"Método": "Margen de seguridad", "Valor razonable estimado": format_pct(margin_of_safety)},
    ]

    return {
        "methods": {
            "PER": fair_pe,
            "EV/EBITDA": fair_ev_ebitda,
            "DCF": fair_dcf,
            "Graham": fair_graham,
        },
        "combined_fair_value": combined,
        "margin_of_safety": margin_of_safety,
        "table": pd.DataFrame(rows),
        "score": valuation_score(margin_of_safety),
        "summary": build_valuation_summary(price, combined, margin_of_safety),
    }


def fair_value_per(eps, current_pe):
    if np.isnan(eps) or eps <= 0:
        return np.nan
    target_pe = 18 if np.isnan(current_pe) else min(max(current_pe, 12), 22)
    return eps * target_pe


def fair_value_ev_ebitda(ebitda, net_debt, shares):
    if np.isnan(ebitda) or np.isnan(net_debt) or np.isnan(shares) or shares <= 0:
        return np.nan
    target_ev = ebitda * 10
    equity_value = target_ev - net_debt
    return equity_value / shares


def fair_value_dcf(fcf, shares):
    if np.isnan(fcf) or np.isnan(shares) or shares <= 0 or fcf <= 0:
        return np.nan

    growth = 0.06
    discount = 0.10
    terminal_growth = 0.025
    years = 5

    cashflows = []
    current = fcf
    for year in range(1, years + 1):
        current *= (1 + growth)
        cashflows.append(current / ((1 + discount) ** year))

    terminal_fcf = current * (1 + terminal_growth)
    terminal_value = terminal_fcf / max(discount - terminal_growth, 0.001)
    terminal_pv = terminal_value / ((1 + discount) ** years)

    total_value = sum(cashflows) + terminal_pv
    return total_value / shares


def fair_value_graham(eps):
    if np.isnan(eps) or eps <= 0:
        return np.nan
    return eps * 15


def valuation_score(margin):
    if np.isnan(margin):
        return np.nan
    if margin > 0.20:
        return 1
    if margin > 0.10:
        return 0.8
    if margin > 0:
        return 0.6
    if margin > -0.10:
        return 0.4
    return 0.2


def build_valuation_summary(price, fair_value, margin):
    if np.isnan(price) or np.isnan(fair_value):
        return "No hay suficientes datos para estimar una valoración razonable con un mínimo de fiabilidad."

    if margin > 0.20:
        return (
            "En valoración, la acción parece cotizar claramente por debajo del valor razonable estimado. "
            "Esto sugiere que podría existir un margen de seguridad interesante, es decir, que el precio actual estaría dejando cierto colchón frente a errores de estimación o posibles imprevistos. "
            "Aun así, una acción barata no siempre implica una buena oportunidad si el negocio no acompaña."
        )

    if margin > 0:
        return (
            "En valoración, la acción cotiza algo por debajo del valor razonable estimado. "
            "No parece una ganga muy clara, pero sí podría ofrecer un punto de entrada razonable si el negocio es sólido y las perspectivas siguen siendo buenas."
        )

    if margin > -0.10:
        return (
            "En valoración, la acción cotiza cerca de su valor razonable estimado. "
            "Eso suele significar que el mercado ya está reconociendo gran parte de la calidad del negocio, así que el atractivo dependerá más del futuro de la empresa que de una infravaloración evidente."
        )

    return (
        "En valoración, la acción parece cotizar por encima de su valor razonable estimado. "
        "Eso no significa necesariamente que sea una mala empresa, pero sí que el precio actual parece exigente y deja menos margen de seguridad para nuevos inversores."
    )