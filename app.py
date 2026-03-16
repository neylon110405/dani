import streamlit as st
import pandas as pd
import numpy as np

from deep_translator import GoogleTranslator

from data.data_fetcher import fetch_company_bundle
from analysis.fundamentals import compute_fundamentals
from analysis.technical import compute_technical, build_price_chart
from analysis.valuation import compute_valuation
from analysis.competition import compute_competition
from analysis.investor_profile import compute_investor_profile
from analysis.future_outlook import compute_future_outlook
from analysis.scoring import compute_total_score, build_final_conclusion
from utils.formatting import format_large_number, format_num


st.set_page_config(
    page_title="Stock Analyzer Pro",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown(
    """
    <style>
    html, body, [class*="css"] {
        font-family: Calibri, sans-serif;
    }

    .block-container {
        padding-top: 1.2rem;
        padding-bottom: 2rem;
        max-width: 1500px;
    }

    h1, h2, h3 {
        font-family: Calibri, sans-serif !important;
        letter-spacing: 0.2px;
    }

    .hero-box {
        border: 1px solid rgba(120, 120, 120, 0.18);
        border-radius: 16px;
        padding: 24px 24px 18px 24px;
        margin-bottom: 18px;
        background: linear-gradient(180deg, rgba(255,255,255,0.03), rgba(255,255,255,0.01));
    }

    .metric-card {
        border: 1px solid rgba(120, 120, 120, 0.15);
        border-radius: 14px;
        padding: 14px 16px;
        background: rgba(255,255,255,0.02);
        min-height: 92px;
    }

    .metric-label {
        font-size: 0.88rem;
        color: #7f8c8d;
        margin-bottom: 6px;
    }

    .metric-value {
        font-size: 1.35rem;
        font-weight: 700;
        line-height: 1.2;
    }

    .panel-box {
        border: 1px solid rgba(120, 120, 120, 0.18);
        border-radius: 14px;
        padding: 16px 18px;
        background: rgba(255,255,255,0.02);
        margin-bottom: 14px;
    }

    .small-note {
        color: #808b96;
        font-size: 0.90rem;
    }

    .section-title {
        font-size: 1.04rem;
        font-weight: 700;
        margin-bottom: 10px;
    }

    .verdict-box {
        border: 1px solid rgba(120, 120, 120, 0.22);
        border-radius: 14px;
        padding: 18px 20px;
        background: rgba(255,255,255,0.025);
        margin-top: 10px;
        margin-bottom: 14px;
    }

    .pill {
        display: inline-block;
        padding: 6px 12px;
        border-radius: 999px;
        border: 1px solid rgba(120, 120, 120, 0.20);
        font-size: 0.86rem;
        margin-right: 8px;
        margin-bottom: 8px;
    }

    div[data-testid="stDataFrame"] {
        border-radius: 12px;
        overflow: hidden;
    }

    .sidebar-box {
        border: 1px solid rgba(120, 120, 120, 0.18);
        border-radius: 12px;
        padding: 12px 14px;
        background: rgba(255,255,255,0.02);
        margin-bottom: 12px;
    }
    </style>
    """,
    unsafe_allow_html=True
)


def translate_to_spanish(text: str) -> str:
    if not text or text == "No disponible":
        return text
    try:
        return GoogleTranslator(source="auto", target="es").translate(text)
    except Exception:
        return text


def split_into_paragraphs(text: str):
    if not text or not isinstance(text, str):
        return []

    cleaned = text.replace("\n", " ").strip()

    markers = [
        " En rentabilidad,",
        " En solidez financiera,",
        " En liquidez,",
        " En crecimiento,",
        " En valoración,",
        " A nivel técnico,",
        " En la comparación competitiva",
        " Además,",
        " En conjunto,",
        " Desde el punto de vista",
        " Por tipo de inversor,",
        " Veredicto final:",
        " De cara al futuro,",
        " Esto significa que",
        " El bloque que más ha ayudado",
        " En cambio,",
    ]

    for marker in markers:
        cleaned = cleaned.replace(marker, "\n\n" + marker.strip())

    paragraphs = [p.strip() for p in cleaned.split("\n\n") if p.strip()]
    return paragraphs


def build_strengths_and_risks(scoring, investor_profile):
    strengths = []
    concerns = []

    f_score = scoring.get("fundamentals_score", np.nan)
    v_score = scoring.get("valuation_score", np.nan)
    c_score = scoring.get("competition_score", np.nan)
    t_score = scoring.get("technical_score", np.nan)

    if not np.isnan(f_score):
        if f_score >= 0.75:
            strengths.append("los fundamentales transmiten bastante solidez y apoyan bien la tesis del negocio")
        elif f_score >= 0.50:
            strengths.append("los fundamentales son razonablemente correctos, aunque no sobresalen en todo")
        else:
            concerns.append("los fundamentales no reflejan una fortaleza clara en los puntos más importantes")

    if not np.isnan(v_score):
        if v_score >= 0.75:
            strengths.append("la valoración parece bastante atractiva y deja un margen de seguridad razonable")
        elif v_score >= 0.50:
            strengths.append("la valoración no parece mala, aunque tampoco representa una ganga muy clara")
        else:
            concerns.append("la valoración parece exigente y deja menos margen de seguridad del deseable")

    if not np.isnan(c_score):
        if c_score >= 0.75:
            strengths.append("la comparación competitiva sugiere una posición fuerte frente a rivales")
        elif c_score >= 0.50:
            strengths.append("la empresa parece defenderse de forma aceptable dentro de su sector")
        else:
            concerns.append("la comparación con competidores no la deja especialmente bien posicionada")

    if not np.isnan(t_score):
        if t_score >= 0.75:
            strengths.append("el momento técnico acompaña y no contradice la tesis de inversión")
        elif t_score >= 0.50:
            strengths.append("la situación técnica es aceptable, aunque no especialmente brillante")
        else:
            concerns.append("el momento técnico no es especialmente favorable en este punto")

    investor_category = investor_profile.get("category", "No disponible")
    if investor_category == "Defensiva":
        strengths.append("encaja mejor con perfiles que valoran más la estabilidad que la agresividad")
    elif investor_category == "Agresiva":
        concerns.append("su perfil encaja peor con inversores que busquen estabilidad o menor volatilidad")

    if not strengths:
        strengths.append("hay algunos elementos rescatables, pero ninguno destaca con claridad suficiente por sí solo")

    if not concerns:
        concerns.append("no aparecen señales especialmente graves, aunque eso no elimina la necesidad de revisar precio, sector y competencia")

    return strengths, concerns


def build_final_reading(scoring, bundle):
    company_name = bundle["profile"]["company_name"]
    total = scoring.get("total_score_100", np.nan)
    verdict = scoring.get("verdict", "No disponible")
    confidence = scoring.get("confidence", "No disponible")

    if total is None or np.isnan(total):
        return (
            f"Para {company_name}, la lectura final todavía es poco firme porque faltan datos en algunos bloques importantes del análisis. "
            f"Eso obliga a interpretar el resultado como una orientación inicial y no como una conclusión cerrada."
        )

    if total >= 82:
        return (
            f"{company_name} deja una imagen global bastante convincente. La combinación de negocio, "
            f"calidad financiera y lectura general del análisis sugiere una empresa seria, aunque "
            f"sigue siendo clave revisar el precio de entrada. El nivel de confianza del scoring es "
            f"{confidence.lower()} y el veredicto final es '{verdict}'."
        )

    if total >= 68:
        return (
            f"{company_name} parece una candidata interesante, con suficientes elementos positivos como "
            f"para justificar un análisis más profundo o un seguimiento cercano. El punto decisivo aquí "
            f"suele estar en cuánto de esa calidad ya está recogido en el precio actual. El nivel de confianza "
            f"del scoring es {confidence.lower()} y el veredicto final es '{verdict}'."
        )

    if total >= 55:
        return (
            f"{company_name} ofrece una lectura mixta. Hay argumentos para seguirla, pero también dudas "
            f"suficientes como para no defender una tesis de inversión fuerte sin más contexto. El nivel "
            f"de confianza del scoring es {confidence.lower()} y el veredicto final es '{verdict}'."
        )

    if total >= 40:
        return (
            f"{company_name} deja bastantes dudas en el conjunto del análisis. Puede tener algún aspecto "
            f"aprovechable, pero la imagen general no transmite suficiente consistencia como para destacar "
            f"frente a otras alternativas. El nivel de confianza del scoring es {confidence.lower()} y "
            f"el veredicto final es '{verdict}'."
        )

    return (
        f"{company_name} no deja una imagen especialmente atractiva según los criterios actuales. No implica "
        f"que el negocio sea inviable, pero sí que hoy por hoy cuesta justificarlo como opción prioritaria. "
        f"El nivel de confianza del scoring es {confidence.lower()} y el veredicto final es '{verdict}'."
    )


def build_scoring_explanation(scoring):
    total = scoring.get("total_score_100", np.nan)
    confidence = scoring.get("confidence", "No disponible")

    block_scores = {
        "fundamentales": scoring.get("fundamentals_score", np.nan),
        "valoración": scoring.get("valuation_score", np.nan),
        "competencia": scoring.get("competition_score", np.nan),
        "técnico": scoring.get("technical_score", np.nan),
    }

    available = {k: v for k, v in block_scores.items() if not np.isnan(v)}

    if not available or np.isnan(total):
        return (
            "No se ha podido interpretar bien la puntuación global porque faltan varios bloques o no se han calculado de forma fiable."
        )

    best_block = max(available, key=available.get)
    worst_block = min(available, key=available.get)

    def label(score):
        if score >= 0.75:
            return "muy fuerte"
        if score >= 0.50:
            return "correcto"
        if score >= 0.30:
            return "flojo"
        return "débil"

    if total >= 80:
        opening = "El resultado global ha sido claramente bueno."
    elif total >= 67:
        opening = "El resultado global ha sido bueno en líneas generales."
    elif total >= 52:
        opening = "El resultado global ha sido aceptable, aunque con varios matices."
    elif total >= 38:
        opening = "El resultado global ha sido más bien flojo."
    else:
        opening = "El resultado global ha sido claramente débil."

    explanation = (
        f"{opening} El bloque que más ha ayudado al scoring ha sido {best_block}, "
        f"con un comportamiento {label(available[best_block])}. "
        f"En cambio, el bloque que más ha frenado la puntuación ha sido {worst_block}, "
        f"con una lectura {label(available[worst_block])}. "
        f"Esto significa que la nota final no depende solo de una cifra aislada, sino del equilibrio entre calidad del negocio, precio, contexto competitivo y momento técnico. "
        f"Además, la confianza del scoring en este caso es {confidence.lower()}, así que conviene interpretar el resultado con ese nivel de seguridad."
    )

    return explanation


def show_metric_card(label, value):
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


with st.sidebar:
    st.markdown('<div class="sidebar-box">', unsafe_allow_html=True)
    st.markdown("### Stock Analyzer Pro")
    st.write("Interfaz mejorada para análisis integral de empresas.")
    st.markdown('</div>', unsafe_allow_html=True)

    ticker_input = st.text_input(
        "Ticker",
        placeholder="Ejemplo: AAPL"
    )

    manual_peers_input = st.text_input(
        "Competidores manuales",
        placeholder="MSFT, GOOGL, ORCL"
    )

    analyze = st.button("Analizar", use_container_width=True)

    st.markdown('<div class="sidebar-box">', unsafe_allow_html=True)
    st.markdown("**Qué analiza**")
    st.write(
        "Fundamentales, técnico, fair value, competencia, perfil de inversor, visión futura y scoring global."
    )
    st.markdown('</div>', unsafe_allow_html=True)


st.markdown(
    """
    <div class="hero-box">
        <h1 style="margin-bottom:6px;">Stock Analyzer Pro</h1>
        <div class="small-note">
            Plataforma de análisis con enfoque en calidad del negocio, valoración, contexto competitivo y lectura técnica.
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

if analyze:
    if not ticker_input.strip():
        st.warning("Introduce un ticker válido.")
        st.stop()

    manual_peers = [x.strip().upper() for x in manual_peers_input.split(",") if x.strip()] if manual_peers_input else []

    try:
        with st.spinner("Construyendo análisis completo..."):
            bundle = fetch_company_bundle(ticker_input.strip().upper())
            fundamentals = compute_fundamentals(bundle)
            technical = compute_technical(bundle)
            valuation = compute_valuation(bundle)
            competition = compute_competition(bundle, fundamentals, manual_peers)
            investor_profile = compute_investor_profile(bundle, fundamentals, technical, valuation)
            future_outlook = compute_future_outlook(bundle, competition)
            scoring = compute_total_score(fundamentals, valuation, competition, technical)
            final_conclusion = build_final_conclusion(
                bundle=bundle,
                fundamentals=fundamentals,
                technical=technical,
                valuation=valuation,
                competition=competition,
                investor_profile=investor_profile,
                future_outlook=future_outlook,
                scoring=scoring,
            )

        profile = bundle["profile"]

        st.subheader("Resumen ejecutivo")

        m1, m2, m3, m4, m5 = st.columns(5)
        with m1:
            show_metric_card("Empresa", profile["company_name"])
        with m2:
            show_metric_card("Ticker", profile["symbol"])
        with m3:
            show_metric_card("Precio actual", format_num(profile["current_price"]))
        with m4:
            show_metric_card("Capitalización", format_large_number(profile["market_cap"]))
        with m5:
            show_metric_card("Veredicto", scoring["verdict"])

        st.markdown("<br>", unsafe_allow_html=True)

        p1, p2, p3, p4 = st.columns(4)
        with p1:
            show_metric_card(
                "Fundamentales",
                round(scoring["fundamentals_score"] * 10, 2)
                if scoring["fundamentals_score"] == scoring["fundamentals_score"] else "N/D"
            )
        with p2:
            show_metric_card(
                "Valoración",
                round(scoring["valuation_score"] * 10, 2)
                if scoring["valuation_score"] == scoring["valuation_score"] else "N/D"
            )
        with p3:
            show_metric_card(
                "Competencia",
                round(scoring["competition_score"] * 10, 2)
                if scoring["competition_score"] == scoring["competition_score"] else "N/D"
            )
        with p4:
            show_metric_card(
                "Técnico",
                round(scoring["technical_score"] * 10, 2)
                if scoring["technical_score"] == scoring["technical_score"] else "N/D"
            )

        st.divider()

        tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
            "Perfil",
            "Fundamentales",
            "Técnico",
            "Valoración",
            "Competencia",
            "Conclusión"
        ])

        with tab1:
            left, right = st.columns([1, 1])

            with left:
                st.markdown('<div class="panel-box">', unsafe_allow_html=True)
                st.markdown('<div class="section-title">Identificación</div>', unsafe_allow_html=True)
                st.markdown(f"**Nombre:** {profile['company_name']}")
                st.markdown(f"**Ticker:** {profile['symbol']}")
                st.markdown(f"**Ticker para TradingView:** {profile['tradingview_ticker']}")
                st.markdown(f"**Bolsa / Exchange:** {profile['exchange']}")
                st.markdown(f"**País:** {profile['country']}")
                st.markdown(f"**Moneda:** {profile['currency']}")
                st.markdown('</div>', unsafe_allow_html=True)

            with right:
                st.markdown('<div class="panel-box">', unsafe_allow_html=True)
                st.markdown('<div class="section-title">Clasificación empresarial</div>', unsafe_allow_html=True)
                st.markdown(f"**Sector:** {profile['sector']}")
                st.markdown(f"**Industria:** {profile['industry']}")
                st.markdown(f"**CEO:** {profile['ceo_name']}")
                st.markdown(f"**Empleados:** {profile['full_time_employees']}")
                st.markdown('</div>', unsafe_allow_html=True)

            st.markdown('<div class="panel-box">', unsafe_allow_html=True)
            st.markdown('<div class="section-title">Descripción del negocio</div>', unsafe_allow_html=True)
            descripcion_es = translate_to_spanish(profile["summary"])
            st.write(descripcion_es)
            if profile["website"] != "No disponible":
                st.markdown(f"**Web:** {profile['website']}")
            st.markdown('</div>', unsafe_allow_html=True)

        with tab2:
            st.markdown('<div class="panel-box">', unsafe_allow_html=True)
            st.markdown('<div class="section-title">Ratios fundamentales</div>', unsafe_allow_html=True)
            st.dataframe(fundamentals["table"], use_container_width=True)
            st.write(fundamentals["summary"])
            st.markdown('</div>', unsafe_allow_html=True)

        with tab3:
            st.markdown('<div class="panel-box">', unsafe_allow_html=True)
            st.markdown('<div class="section-title">Análisis técnico</div>', unsafe_allow_html=True)

            price_chart = build_price_chart(bundle)
            if price_chart is not None:
                st.pyplot(price_chart)

            st.dataframe(technical["table"], use_container_width=True)
            st.write(technical["summary"])
            st.markdown('</div>', unsafe_allow_html=True)

        with tab4:
            st.markdown('<div class="panel-box">', unsafe_allow_html=True)
            st.markdown('<div class="section-title">Fair value y valoración</div>', unsafe_allow_html=True)
            st.dataframe(valuation["table"], use_container_width=True)
            st.write(valuation["summary"])
            st.markdown('</div>', unsafe_allow_html=True)

        with tab5:
            st.markdown('<div class="panel-box">', unsafe_allow_html=True)
            st.markdown('<div class="section-title">Comparación competitiva</div>', unsafe_allow_html=True)

            if competition["table"].empty:
                st.write(competition["summary"])
            else:
                st.markdown(
                    f"<div class='small-note'>Competidores utilizados: {', '.join(competition['peers'])}</div>",
                    unsafe_allow_html=True
                )
                st.dataframe(competition["table"], use_container_width=True)

                if "comparisons" in competition and competition["comparisons"]:
                    comparison_rows = [
                        {"Métrica": k, "Lectura": v["result"]}
                        for k, v in competition["comparisons"].items()
                    ]
                    st.dataframe(pd.DataFrame(comparison_rows), use_container_width=True)

                st.write(competition["summary"])

            st.markdown('</div>', unsafe_allow_html=True)

        with tab6:
            st.markdown('<div class="panel-box">', unsafe_allow_html=True)
            st.markdown('<div class="section-title">Scoring global</div>', unsafe_allow_html=True)

            score_rows = [
                {
                    "Bloque": "Fundamentales",
                    "Puntuación": round(scoring["fundamentals_score"] * 10, 2)
                    if scoring["fundamentals_score"] == scoring["fundamentals_score"] else "No disponible",
                    "Interpretación": "Mide la calidad financiera del negocio: rentabilidad, márgenes, deuda, liquidez y crecimiento."
                },
                {
                    "Bloque": "Valoración",
                    "Puntuación": round(scoring["valuation_score"] * 10, 2)
                    if scoring["valuation_score"] == scoring["valuation_score"] else "No disponible",
                    "Interpretación": "Indica si el precio actual parece atractivo o exigente frente al valor razonable estimado."
                },
                {
                    "Bloque": "Competencia",
                    "Puntuación": round(scoring["competition_score"] * 10, 2)
                    if scoring["competition_score"] == scoring["competition_score"] else "No disponible",
                    "Interpretación": "Sirve para ver cómo queda la empresa frente a sus rivales directos dentro del sector."
                },
                {
                    "Bloque": "Técnico",
                    "Puntuación": round(scoring["technical_score"] * 10, 2)
                    if scoring["technical_score"] == scoring["technical_score"] else "No disponible",
                    "Interpretación": "Evalúa si el momento del precio acompaña o no mediante tendencia, momentum y estructura del gráfico."
                },
                {
                    "Bloque": "Total",
                    "Puntuación": round(scoring["total_score_100"], 2)
                    if scoring["total_score_100"] == scoring["total_score_100"] else "No disponible",
                    "Interpretación": "Resume el análisis completo en una nota global para valorar el atractivo general de la acción."
                },
                {
                    "Bloque": "Bloques usados",
                    "Puntuación": scoring["used_blocks"],
                    "Interpretación": "Indica cuántos módulos del análisis han podido calcularse realmente para construir la nota final."
                },
                {
                    "Bloque": "Confianza del scoring",
                    "Puntuación": scoring["confidence"],
                    "Interpretación": "Refleja qué fiabilidad tiene la puntuación global según la cantidad y calidad de datos disponibles."
                },
            ]

            st.dataframe(pd.DataFrame(score_rows), use_container_width=True)
            st.write(build_scoring_explanation(scoring))
            st.markdown('</div>', unsafe_allow_html=True)

            st.markdown('<div class="panel-box">', unsafe_allow_html=True)
            st.markdown('<div class="section-title">Perfil de inversor</div>', unsafe_allow_html=True)
            st.markdown(f"**Tipo de acción según riesgo:** {investor_profile['category']}")
            st.markdown(
                f"**Risk Score aproximado:** {investor_profile['risk_score']:.2f}"
                if investor_profile["risk_score"] == investor_profile["risk_score"]
                else "**Risk Score aproximado:** No disponible"
            )
            st.markdown("<div class='pill'>Perfil conservador</div>", unsafe_allow_html=True)
            st.write(investor_profile["texts"]["conservador"])
            st.markdown("<div class='pill'>Perfil moderado</div>", unsafe_allow_html=True)
            st.write(investor_profile["texts"]["moderado"])
            st.markdown("<div class='pill'>Perfil agresivo</div>", unsafe_allow_html=True)
            st.write(investor_profile["texts"]["agresivo"])
            st.markdown('</div>', unsafe_allow_html=True)

            st.markdown('<div class="panel-box">', unsafe_allow_html=True)
            st.markdown('<div class="section-title">Visión futura</div>', unsafe_allow_html=True)
            st.write(future_outlook["text"])
            st.markdown('</div>', unsafe_allow_html=True)

            st.markdown('<div class="verdict-box">', unsafe_allow_html=True)
            st.markdown('<div class="section-title">Veredicto final</div>', unsafe_allow_html=True)
            st.markdown(f"**{scoring['verdict']}**")
            st.caption(f"Confianza del scoring: {scoring['confidence']}")
            st.markdown('</div>', unsafe_allow_html=True)

            strengths, concerns = build_strengths_and_risks(scoring, investor_profile)
            final_reading = build_final_reading(scoring, bundle)

            a, b = st.columns(2)

            with a:
                st.markdown('<div class="panel-box">', unsafe_allow_html=True)
                st.markdown('<div class="section-title">Qué gusta</div>', unsafe_allow_html=True)
                for item in strengths:
                    st.write(f"- {item}")
                st.markdown('</div>', unsafe_allow_html=True)

            with b:
                st.markdown('<div class="panel-box">', unsafe_allow_html=True)
                st.markdown('<div class="section-title">Qué preocupa</div>', unsafe_allow_html=True)
                for item in concerns:
                    st.write(f"- {item}")
                st.markdown('</div>', unsafe_allow_html=True)

            st.markdown('<div class="panel-box">', unsafe_allow_html=True)
            st.markdown('<div class="section-title">Lectura final</div>', unsafe_allow_html=True)
            st.write(final_reading)
            st.markdown('</div>', unsafe_allow_html=True)

            st.markdown('<div class="panel-box">', unsafe_allow_html=True)
            st.markdown('<div class="section-title">Conclusión final completa</div>', unsafe_allow_html=True)

            conclusion_paragraphs = split_into_paragraphs(final_conclusion)
            if conclusion_paragraphs:
                for paragraph in conclusion_paragraphs:
                    st.write(paragraph)
            else:
                st.write(final_conclusion)

            st.markdown('</div>', unsafe_allow_html=True)

    except Exception as e:
        st.error(f"No se pudo completar el análisis. Error: {e}")