import numpy as np
import pandas as pd

from utils.helpers import safe_div
from utils.formatting import format_num, format_pct


def compute_fundamentals(bundle: dict):
    f = bundle["financials"]
    p = bundle["profile"]
    raw = bundle["raw"]

    # =========================================================
    # BALANCES MEDIOS
    # =========================================================
    avg_equity = (
        (f["total_equity"] + f["total_equity_prev"]) / 2
        if not np.isnan(f["total_equity"]) and not np.isnan(f["total_equity_prev"])
        else f["total_equity"]
    )

    avg_assets = (
        (f["total_assets"] + f["total_assets_prev"]) / 2
        if not np.isnan(f["total_assets"]) and not np.isnan(f["total_assets_prev"])
        else f["total_assets"]
    )

    # =========================================================
    # ROE / ROA ANUALES O TTM
    # =========================================================
    roe_calc = safe_div(f["net_income_now"], avg_equity)
    roa_calc = safe_div(f["net_income_now"], avg_assets)

    # Algunas fuentes como Yahoo/market data devuelven directamente returnOnEquity
    # y suele estar más alineado con el ROE (ttm) que ves publicado.
    roe_info = raw["info"].get("returnOnEquity", np.nan)

    # ROE principal:
    # - si viene el TTM directo del proveedor, úsalo
    # - si no, cae al cálculo propio
    roe = roe_info if not pd.isna(roe_info) else roe_calc
    roa = roa_calc

    # =========================================================
    # RESTO DE RATIOS
    # =========================================================
    net_margin = safe_div(f["net_income_now"], f["revenue_now"])
    operating_margin = safe_div(f["operating_income"], f["revenue_now"])
    current_ratio = safe_div(f["current_assets"], f["current_liabilities"])
    debt_to_equity = safe_div(f["total_debt"], f["total_equity"])
    interest_coverage = safe_div(f["operating_income"], f["interest_expense"])
    revenue_growth = safe_div(f["revenue_now"] - f["revenue_prev"], f["revenue_prev"])
    eps_growth = safe_div(f["net_income_now"] - f["net_income_prev"], abs(f["net_income_prev"]))
    per = p["trailing_pe"]

    ratios = {
        "ROE": roe,
        "ROA": roa,
        "Net Margin": net_margin,
        "Operating Margin": operating_margin,
        "Current Ratio": current_ratio,
        "Debt / Equity": debt_to_equity,
        "Interest Coverage": interest_coverage,
        "Revenue Growth": revenue_growth,
        "EPS Growth": eps_growth,
        "PER": per,
    }

    rows = []

    # Score principal usando el ROE que verá el usuario
    score_values = []

    for name, value in ratios.items():
        status, score = classify_ratio(name, value)
        score_values.append(score)

        if name in {"ROE", "ROA", "Net Margin", "Operating Margin", "Revenue Growth", "EPS Growth"}:
            display = format_pct(value)
        else:
            display = format_num(value)

        rows.append({
            "Ratio": name,
            "Valor": display,
            "Estado": status,
            "Puntuación": score,
            "Explicación": explanation_for_ratio(name),
        })

    # Añadimos métricas auxiliares para que puedas ver por qué no cuadra a veces
    rows.append({
        "Ratio": "ROE calculado internamente",
        "Valor": format_pct(roe_calc),
        "Estado": "Referencia",
        "Puntuación": np.nan,
        "Explicación": "ROE calculado como beneficio actual dividido entre equity medio."
    })

    if not pd.isna(roe_info):
        rows.append({
            "Ratio": "ROE TTM del proveedor",
            "Valor": format_pct(roe_info),
            "Estado": "Referencia",
            "Puntuación": np.nan,
            "Explicación": "ROE TTM publicado directamente por la fuente de mercado."
        })

    valid_scores = [s for s in score_values if not np.isnan(s)]
    total_score = float(np.mean(valid_scores)) if valid_scores else np.nan

    return {
        "ratios": ratios,
        "table": pd.DataFrame(rows),
        "score": total_score,
        "summary": build_fundamental_summary(ratios, roe_calc, roe_info),
    }


def classify_ratio(name, value):
    if pd.isna(value):
        return "No disponible", np.nan

    if name == "ROE":
        if value >= 0.15:
            return "Bueno", 1
        if value >= 0.08:
            return "Aceptable", 0.5
        return "Débil", 0

    if name == "ROA":
        if value >= 0.07:
            return "Bueno", 1
        if value >= 0.03:
            return "Aceptable", 0.5
        return "Débil", 0

    if name == "Net Margin":
        if value >= 0.15:
            return "Bueno", 1
        if value >= 0.08:
            return "Aceptable", 0.5
        return "Débil", 0

    if name == "Operating Margin":
        if value >= 0.20:
            return "Bueno", 1
        if value >= 0.10:
            return "Aceptable", 0.5
        return "Débil", 0

    if name == "Current Ratio":
        if value >= 1.5:
            return "Bueno", 1
        if value >= 1.0:
            return "Aceptable", 0.5
        return "Débil", 0

    if name == "Debt / Equity":
        if value <= 1.0:
            return "Bueno", 1
        if value <= 2.0:
            return "Aceptable", 0.5
        return "Débil", 0

    if name == "Interest Coverage":
        if value >= 5:
            return "Bueno", 1
        if value >= 2:
            return "Aceptable", 0.5
        return "Débil", 0

    if name == "Revenue Growth":
        if value >= 0.08:
            return "Bueno", 1
        if value >= 0.02:
            return "Aceptable", 0.5
        return "Débil", 0

    if name == "EPS Growth":
        if value >= 0.10:
            return "Bueno", 1
        if value >= 0.03:
            return "Aceptable", 0.5
        return "Débil", 0

    if name == "PER":
        if value <= 15:
            return "Bueno", 1
        if value <= 25:
            return "Aceptable", 0.5
        return "Débil", 0

    return "No disponible", np.nan


def explanation_for_ratio(name):
    explanations = {
        "ROE": "Mide la rentabilidad sobre el patrimonio. Si hay dato del proveedor, se prioriza el ROE TTM para acercarse a las plataformas de mercado.",
        "ROA": "Mide la eficiencia del negocio usando sus activos medios.",
        "Net Margin": "Indica qué parte de las ventas acaba convirtiéndose en beneficio neto.",
        "Operating Margin": "Refleja la fortaleza del negocio principal.",
        "Current Ratio": "Mide la capacidad de cubrir obligaciones a corto plazo.",
        "Debt / Equity": "Mide cuánta deuda tiene la empresa respecto a su patrimonio.",
        "Interest Coverage": "Mide cuántas veces el beneficio operativo cubre los intereses.",
        "Revenue Growth": "Mide el crecimiento de ingresos respecto al periodo anterior.",
        "EPS Growth": "Mide la evolución del beneficio.",
        "PER": "Indica cuántas veces se paga el beneficio anual actual.",
        "ROE calculado internamente": "Sirve para comparar tu cálculo interno con el valor publicado por la fuente.",
        "ROE TTM del proveedor": "Ayuda a alinear el programa con lo que ves en páginas financieras."
    }
    return explanations.get(name, "")


def build_fundamental_summary(ratios, roe_calc=np.nan, roe_info=np.nan):
    roe = ratios.get("ROE", np.nan)
    roa = ratios.get("ROA", np.nan)
    net_margin = ratios.get("Net Margin", np.nan)
    operating_margin = ratios.get("Operating Margin", np.nan)
    current_ratio = ratios.get("Current Ratio", np.nan)
    debt_to_equity = ratios.get("Debt / Equity", np.nan)
    interest_coverage = ratios.get("Interest Coverage", np.nan)
    revenue_growth = ratios.get("Revenue Growth", np.nan)
    eps_growth = ratios.get("EPS Growth", np.nan)
    per = ratios.get("PER", np.nan)

    parts = []

    profitability_text = "En rentabilidad, "
    profitability_details = []

    if not np.isnan(roe):
        if roe >= 0.15:
            profitability_details.append(
                "la empresa muestra una rentabilidad alta sobre el patrimonio"
            )
        elif roe >= 0.08:
            profitability_details.append(
                "la rentabilidad sobre el patrimonio es correcta, aunque no especialmente destacada"
            )
        else:
            profitability_details.append(
                "la rentabilidad sobre el patrimonio es floja"
            )

    if not np.isnan(roa):
        if roa >= 0.07:
            profitability_details.append(
                "además, el rendimiento sobre los activos es sólido"
            )
        elif roa >= 0.03:
            profitability_details.append(
                "el rendimiento sobre los activos es aceptable"
            )
        else:
            profitability_details.append(
                "el rendimiento sobre los activos es bajo"
            )

    if not np.isnan(net_margin):
        if net_margin >= 0.15:
            profitability_details.append(
                "el margen neto es fuerte"
            )
        elif net_margin >= 0.08:
            profitability_details.append(
                "el margen neto es razonable"
            )
        else:
            profitability_details.append(
                "el margen neto es ajustado"
            )

    if not np.isnan(operating_margin):
        if operating_margin >= 0.20:
            profitability_details.append(
                "y el negocio principal parece muy sólido a nivel operativo"
            )
        elif operating_margin >= 0.10:
            profitability_details.append(
                "y el negocio principal parece funcionar de forma correcta"
            )
        else:
            profitability_details.append(
                "y el negocio principal no destaca demasiado a nivel operativo"
            )

    if profitability_details:
        profitability_text += ". ".join(profitability_details) + "."
        parts.append(profitability_text)

    debt_text = "En solidez financiera, "
    debt_details = []

    if not np.isnan(debt_to_equity):
        if debt_to_equity <= 1:
            debt_details.append(
                "la deuda parece bien controlada en relación con el patrimonio"
            )
        elif debt_to_equity <= 2:
            debt_details.append(
                "la deuda es manejable, aunque conviene seguir vigilándola"
            )
        else:
            debt_details.append(
                "la deuda es elevada frente al patrimonio"
            )

    if not np.isnan(interest_coverage):
        if interest_coverage >= 5:
            debt_details.append(
                "y la cobertura de intereses es holgada"
            )
        elif interest_coverage >= 2:
            debt_details.append(
                "y la cobertura de intereses es aceptable"
            )
        else:
            debt_details.append(
                "y la cobertura de intereses es baja"
            )

    if debt_details:
        debt_text += ". ".join(debt_details) + "."
        parts.append(debt_text)

    liquidity_text = "En liquidez, "
    if not np.isnan(current_ratio):
        if current_ratio >= 1.5:
            liquidity_text += "la empresa parece tener una posición cómoda para cubrir obligaciones a corto plazo."
        elif current_ratio >= 1.0:
            liquidity_text += "la liquidez es aceptable, aunque no especialmente holgada."
        else:
            liquidity_text += "la liquidez es débil y puede generar cierta tensión a corto plazo."
        parts.append(liquidity_text)

    growth_text = "En crecimiento, "
    growth_details = []

    if not np.isnan(revenue_growth):
        if revenue_growth >= 0.08:
            growth_details.append("los ingresos avanzan a buen ritmo")
        elif revenue_growth >= 0.02:
            growth_details.append("los ingresos crecen, aunque de forma moderada")
        else:
            growth_details.append("el crecimiento de ingresos es flojo o prácticamente inexistente")

    if not np.isnan(eps_growth):
        if eps_growth >= 0.10:
            growth_details.append("y el beneficio también mejora con fuerza")
        elif eps_growth >= 0.03:
            growth_details.append("y el beneficio mejora de forma razonable")
        else:
            growth_details.append("pero el beneficio no está mostrando una mejora clara")

    if growth_details:
        growth_text += ". ".join(growth_details) + "."
        parts.append(growth_text)

    if not np.isnan(per):
        valuation_text = "En valoración, "
        if per <= 15:
            valuation_text += "el PER sugiere un precio razonable o contenido."
        elif per <= 25:
            valuation_text += "el PER muestra una valoración algo exigente, aunque todavía defendible."
        else:
            valuation_text += "el PER es elevado, así que el mercado está pagando un precio exigente."
        parts.append(valuation_text)

    if not np.isnan(roe_calc) and not np.isnan(roe_info):
        diff = abs(roe_info - roe_calc)
        if diff > 0.01:
            parts.append(
                "Además, el ROE publicado por la fuente de mercado y el ROE calculado internamente no coinciden exactamente, algo normal cuando distintas plataformas usan metodologías diferentes entre TTM, equity medio, equity de cierre o common equity."
            )

    if not parts:
        return "Con los datos disponibles no se puede construir una lectura fundamental suficientemente clara."

    return " ".join(parts)