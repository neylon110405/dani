import numpy as np


def normalize_score(score):
    """
    Normaliza un score para asegurarse de que esté entre 0 y 1.
    Si no es válido, devuelve NaN.
    """
    try:
        if score is None or np.isnan(score):
            return np.nan

        score = float(score)

        if score < 0:
            return 0.0
        if score > 1:
            return 1.0

        return score
    except Exception:
        return np.nan


def compute_total_score(fundamentals: dict, valuation: dict, competition: dict, technical: dict):
    """
    Calcula la puntuación global sobre 100.
    Si algún bloque no tiene score válido, se excluye y se reajustan los pesos.
    """

    raw_scores = {
        "fundamentals": normalize_score(fundamentals.get("score", np.nan)),
        "valuation": normalize_score(valuation.get("score", np.nan)),
        "competition": normalize_score(competition.get("score", np.nan)),
        "technical": normalize_score(technical.get("score", np.nan)),
    }

    weights = {
        "fundamentals": 0.40,
        "valuation": 0.25,
        "competition": 0.20,
        "technical": 0.15,
    }

    available_scores = {k: v for k, v in raw_scores.items() if not np.isnan(v)}

    if not available_scores:
        return {
            "fundamentals_score": np.nan,
            "valuation_score": np.nan,
            "competition_score": np.nan,
            "technical_score": np.nan,
            "total_score_100": np.nan,
            "verdict": "No disponible",
            "confidence": "Baja",
            "used_blocks": 0,
        }

    total_available_weight = sum(weights[k] for k in available_scores.keys())

    weighted_score = 0.0
    for block, score in available_scores.items():
        adjusted_weight = weights[block] / total_available_weight
        weighted_score += score * adjusted_weight

    total_score_100 = weighted_score * 100
    used_blocks = len(available_scores)

    if used_blocks == 4:
        confidence = "Alta"
    elif used_blocks == 3:
        confidence = "Media"
    else:
        confidence = "Baja"

    return {
        "fundamentals_score": raw_scores["fundamentals"],
        "valuation_score": raw_scores["valuation"],
        "competition_score": raw_scores["competition"],
        "technical_score": raw_scores["technical"],
        "total_score_100": total_score_100,
        "verdict": verdict_from_score(total_score_100),
        "confidence": confidence,
        "used_blocks": used_blocks,
    }


def verdict_from_score(score):
    """
    Clasificación final según la puntuación global.
    """
    if score is None or np.isnan(score):
        return "No disponible"

    if score >= 80:
        return "Muy interesante"
    if score >= 67:
        return "Interesante"
    if score >= 52:
        return "Aceptable"
    if score >= 38:
        return "Débil"
    return "Poco atractiva"


def build_final_conclusion(bundle, fundamentals, technical, valuation, competition, investor_profile, future_outlook, scoring):
    company_name = bundle["profile"]["company_name"]
    total = scoring["total_score_100"]
    verdict = scoring["verdict"]
    confidence = scoring.get("confidence", "No disponible")
    investor_type = investor_profile["category"].lower()

    if total is None or np.isnan(total):
        intro = (
            f"No se ha podido calcular una puntuación global fiable para {company_name}. "
            f"Eso normalmente significa que faltan varios datos importantes, así que la lectura final debe tomarse con cautela."
        )
    else:
        intro = (
            f"{company_name} obtiene una puntuación global de {total:.1f} sobre 100, "
            f"con una clasificación final de '{verdict}' y un nivel de confianza {confidence.lower()} en el scoring."
        )

    conclusion = (
        intro + " "
        + fundamentals["summary"] + " "
        + technical["summary"] + " "
        + valuation["summary"] + " "
        + competition["summary"] + " "
        + future_outlook["text"] + " "
        + f"Por tipo de inversor, esta acción encaja mejor como propuesta {investor_profile['category'].lower()}. "
    )

    if total is not None and not np.isnan(total):
        if total >= 80:
            conclusion += (
                "En conjunto, la empresa deja una imagen bastante sólida y equilibrada, "
                "aunque eso no elimina la necesidad de revisar el precio de entrada y compararla con otras alternativas del sector."
            )
        elif total >= 67:
            conclusion += (
                "En conjunto, la empresa parece interesante, con varios elementos que apoyan la tesis de inversión, "
                "aunque todavía puede haber matices importantes en valoración, competencia o momento técnico."
            )
        elif total >= 52:
            conclusion += (
                "En conjunto, la empresa muestra una mezcla de aspectos favorables y otros más discutibles, "
                "así que puede merecer seguimiento, pero sin asumir de entrada que sea una oportunidad clara."
            )
        elif total >= 38:
            conclusion += (
                "En conjunto, el análisis deja bastantes dudas. "
                "No significa necesariamente que la empresa sea mala, pero sí que su perfil actual no destaca con suficiente claridad."
            )
        else:
            conclusion += (
                "En conjunto, la imagen que deja la empresa no es especialmente atractiva según los criterios actuales, "
                "por lo que convendría priorizar alternativas con mayor calidad o mejor equilibrio entre negocio y precio."
            )

    return conclusion