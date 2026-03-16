def compute_future_outlook(bundle: dict, competition: dict):
    company_name = bundle["profile"]["company_name"]
    sector = bundle["profile"]["sector"]
    industry = bundle["profile"]["industry"]

    base = (
        f"{company_name} opera en el sector {sector} y en la industria {industry}. "
        "De cara al futuro, la viabilidad del negocio dependerá de su capacidad para adaptarse a cambios tecnológicos, automatización, evolución de la demanda y presión competitiva. "
    )

    sector_lower = str(sector).lower()
    industry_lower = str(industry).lower()

    if "technology" in sector_lower or "software" in industry_lower or "semiconductor" in industry_lower:
        sector_text = (
            "En este tipo de empresas suele ser clave mantener la innovación, lanzar productos competitivos y no quedarse atrás frente a cambios rápidos del mercado. "
        )
    elif "financial" in sector_lower or "bank" in industry_lower:
        sector_text = (
            "En este sector pesan mucho la digitalización, la regulación y la capacidad de mantener eficiencia operativa sin perder competitividad frente a nuevos actores. "
        )
    elif "industrial" in sector_lower or "transport" in industry_lower or "logistics" in industry_lower:
        sector_text = (
            "Aquí la automatización, la mejora de procesos y la eficiencia de costes pueden marcar una gran diferencia en los próximos años. "
        )
    elif "consumer" in sector_lower or "retail" in industry_lower:
        sector_text = (
            "En este tipo de negocio será importante adaptarse a cambios en el comportamiento del consumidor, mantener marca y defender márgenes frente a la competencia. "
        )
    else:
        sector_text = (
            "Como ocurre en muchos sectores, su capacidad de adaptación y ejecución será decisiva para sostener el crecimiento a medio y largo plazo. "
        )

    comp_score = competition.get("score")
    if comp_score == comp_score:
        if comp_score >= 0.75:
            comp_text = (
                "Además, la comparación con competidores sugiere una posición relativamente fuerte, lo que puede darle cierta ventaja para defender su negocio en el futuro."
            )
        elif comp_score >= 0.45:
            comp_text = (
                "Su posición competitiva parece aceptable, aunque no claramente dominante, así que una parte importante del futuro dependerá de cómo ejecute frente a sus rivales."
            )
        else:
            comp_text = (
                "La comparación con competidores no refleja una posición especialmente fuerte, así que su futuro exigirá mejoras claras en eficiencia, diferenciación o crecimiento."
            )
    else:
        comp_text = (
            "Aun así, todavía faltaría una comparación competitiva más sólida para afinar mejor esta visión futura."
        )

    return {"text": base + sector_text + comp_text}