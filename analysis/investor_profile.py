import numpy as np


def compute_investor_profile(bundle: dict, fundamentals: dict, technical: dict, valuation: dict):
    beta = bundle["profile"]["beta"]
    debt = fundamentals["ratios"]["Debt / Equity"]
    growth = fundamentals["ratios"]["Revenue Growth"]
    margin = valuation["margin_of_safety"]
    tech_score = technical["score"]

    points = []

    if not np.isnan(beta):
        points.append(1 if beta < 0.9 else 2 if beta <= 1.2 else 3)

    if not np.isnan(debt):
        points.append(1 if debt <= 1 else 2 if debt <= 2 else 3)

    if not np.isnan(growth):
        points.append(1 if growth < 0.04 else 2 if growth < 0.10 else 3)

    if not np.isnan(margin):
        points.append(1 if margin > 0.10 else 2 if margin >= -0.05 else 3)

    if not np.isnan(tech_score):
        points.append(1 if tech_score >= 0.75 else 2 if tech_score >= 0.45 else 3)

    risk_score = float(np.mean(points)) if points else np.nan

    if np.isnan(risk_score):
        category = "No disponible"
    elif risk_score <= 1.6:
        category = "Defensiva"
    elif risk_score <= 2.3:
        category = "Equilibrada"
    else:
        category = "Agresiva"

    return {
        "risk_score": risk_score,
        "category": category,
        "texts": {
            "conservador": f"Para un perfil conservador, esta acción {'podría encajar relativamente bien' if category == 'Defensiva' else 'solo encajaría con matices' if category == 'Equilibrada' else 'no parece la opción más cómoda'}.",
            "moderado": f"Para un perfil moderado, esta acción {'puede ser razonable' if category in {'Defensiva', 'Equilibrada'} else 'puede interesar, pero exigiendo más tolerancia al riesgo'}.",
            "agresivo": f"Para un perfil agresivo, esta acción {'puede resultar menos estimulante si se busca mucho crecimiento' if category == 'Defensiva' else 'puede encajar si se busca equilibrio' if category == 'Equilibrada' else 'sí encaja mejor por su perfil de riesgo más alto'}.",
        }
    }