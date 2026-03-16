import numpy as np
import yfinance as yf

from utils.helpers import find_latest_value, find_latest_two_values


def fetch_company_bundle(ticker_symbol: str) -> dict:
    ticker = yf.Ticker(ticker_symbol)

    info = ticker.info or {}

    # Estados financieros
    financials_yearly = ticker.financials
    financials_ttm = ticker.ttm_income_stmt
    financials_quarterly = ticker.quarterly_income_stmt

    balance_sheet_yearly = ticker.balance_sheet
    balance_sheet_quarterly = ticker.quarterly_balance_sheet

    cashflow_yearly = ticker.cashflow
    cashflow_ttm = ticker.ttm_cashflow
    cashflow_quarterly = ticker.quarterly_cashflow

    history = ticker.history(period="1y", interval="1d", auto_adjust=False)

    # Perfil
    company_name = info.get("longName") or info.get("shortName") or ticker_symbol.upper()
    symbol = info.get("symbol", ticker_symbol.upper())
    exchange = info.get("exchange", "No disponible")
    country = info.get("country", "No disponible")
    currency = info.get("currency", "No disponible")
    sector = info.get("sector", "No disponible")
    industry = info.get("industry", "No disponible")
    website = info.get("website", "No disponible")
    summary = info.get("longBusinessSummary", "No disponible")
    market_cap = info.get("marketCap", np.nan)
    current_price = info.get("currentPrice", np.nan)
    trailing_pe = info.get("trailingPE", np.nan)
    beta = info.get("beta", np.nan)
    shares_outstanding = info.get("sharesOutstanding", np.nan)
    enterprise_value = info.get("enterpriseValue", np.nan)
    ebitda_info = info.get("ebitda", np.nan)
    fifty_two_week_high = info.get("fiftyTwoWeekHigh", np.nan)
    fifty_two_week_low = info.get("fiftyTwoWeekLow", np.nan)
    forward_eps = info.get("forwardEps", np.nan)
    trailing_eps = info.get("trailingEps", np.nan)
    full_time_employees = info.get("fullTimeEmployees", "No disponible")

    company_officers = info.get("companyOfficers", [])
    ceo_name = "No disponible"
    if isinstance(company_officers, list) and company_officers:
        ceo_name = company_officers[0].get("name", "No disponible")

    tradingview_ticker = f"{exchange}:{symbol}" if exchange != "No disponible" else symbol

    # =========================
    # CUENTA DE RESULTADOS
    # =========================
    # Prioridad:
    # 1) TTM (últimos 12 meses)
    # 2) Si no hay, anual
    revenue_now = find_latest_value(
        financials_ttm, ["Total Revenue", "Operating Revenue", "Revenue"]
    )
    if np.isnan(revenue_now):
        revenue_now = find_latest_value(
            financials_yearly, ["Total Revenue", "Operating Revenue", "Revenue"]
        )

    net_income_now = find_latest_value(
        financials_ttm, ["Net Income", "Net Income Common Stockholders"]
    )
    if np.isnan(net_income_now):
        net_income_now = find_latest_value(
            financials_yearly, ["Net Income", "Net Income Common Stockholders"]
        )

    operating_income = find_latest_value(
        financials_ttm, ["Operating Income", "EBIT"]
    )
    if np.isnan(operating_income):
        operating_income = find_latest_value(
            financials_yearly, ["Operating Income", "EBIT"]
        )

    interest_expense = find_latest_value(
        financials_ttm, ["Interest Expense", "Net Interest Income"]
    )
    if np.isnan(interest_expense):
        interest_expense = find_latest_value(
            financials_yearly, ["Interest Expense", "Net Interest Income"]
        )

    # Valores previos para crecimiento
    # Aquí usamos trimestral / anual según disponibilidad
    revenue_q_now, revenue_q_prev = find_latest_two_values(
        financials_quarterly, ["Total Revenue", "Operating Revenue", "Revenue"]
    )
    revenue_y_now, revenue_y_prev = find_latest_two_values(
        financials_yearly, ["Total Revenue", "Operating Revenue", "Revenue"]
    )

    net_income_q_now, net_income_q_prev = find_latest_two_values(
        financials_quarterly, ["Net Income", "Net Income Common Stockholders"]
    )
    net_income_y_now, net_income_y_prev = find_latest_two_values(
        financials_yearly, ["Net Income", "Net Income Common Stockholders"]
    )

    revenue_prev = revenue_q_prev if not np.isnan(revenue_q_prev) else revenue_y_prev
    net_income_prev = net_income_q_prev if not np.isnan(net_income_q_prev) else net_income_y_prev

    # =========================
    # BALANCE
    # =========================
    # Prioridad: trimestral reciente, porque quieres datos de este año
    total_assets = find_latest_value(balance_sheet_quarterly, ["Total Assets"])
    if np.isnan(total_assets):
        total_assets = find_latest_value(balance_sheet_yearly, ["Total Assets"])

    total_equity = find_latest_value(
        balance_sheet_quarterly, ["Stockholders Equity", "Total Equity Gross Minority Interest"]
    )
    if np.isnan(total_equity):
        total_equity = find_latest_value(
            balance_sheet_yearly, ["Stockholders Equity", "Total Equity Gross Minority Interest"]
        )

    current_assets = find_latest_value(
        balance_sheet_quarterly, ["Current Assets", "Total Current Assets"]
    )
    if np.isnan(current_assets):
        current_assets = find_latest_value(
            balance_sheet_yearly, ["Current Assets", "Total Current Assets"]
        )

    current_liabilities = find_latest_value(
        balance_sheet_quarterly, ["Current Liabilities", "Total Current Liabilities"]
    )
    if np.isnan(current_liabilities):
        current_liabilities = find_latest_value(
            balance_sheet_yearly, ["Current Liabilities", "Total Current Liabilities"]
        )

    total_debt = find_latest_value(
        balance_sheet_quarterly,
        ["Total Debt", "Long Term Debt", "Current Debt And Capital Lease Obligation"]
    )
    if np.isnan(total_debt):
        total_debt = find_latest_value(
            balance_sheet_yearly,
            ["Total Debt", "Long Term Debt", "Current Debt And Capital Lease Obligation"]
        )

    cash = find_latest_value(
        balance_sheet_quarterly,
        ["Cash And Cash Equivalents", "Cash Cash Equivalents And Short Term Investments", "Cash"]
    )
    if np.isnan(cash):
        cash = find_latest_value(
            balance_sheet_yearly,
            ["Cash And Cash Equivalents", "Cash Cash Equivalents And Short Term Investments", "Cash"]
        )

    # Para medias de balance (ROE y ROA mejores)
    total_assets_now, total_assets_prev = find_latest_two_values(
        balance_sheet_quarterly, ["Total Assets"]
    )
    if np.isnan(total_assets_prev):
        total_assets_now, total_assets_prev = find_latest_two_values(
            balance_sheet_yearly, ["Total Assets"]
        )

    total_equity_now, total_equity_prev = find_latest_two_values(
        balance_sheet_quarterly, ["Stockholders Equity", "Total Equity Gross Minority Interest"]
    )
    if np.isnan(total_equity_prev):
        total_equity_now, total_equity_prev = find_latest_two_values(
            balance_sheet_yearly, ["Stockholders Equity", "Total Equity Gross Minority Interest"]
        )

    # =========================
    # CASH FLOW
    # =========================
    operating_cash_flow = find_latest_value(
        cashflow_ttm,
        ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities"]
    )
    if np.isnan(operating_cash_flow):
        operating_cash_flow = find_latest_value(
            cashflow_yearly,
            ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities"]
        )

    capex = find_latest_value(
        cashflow_ttm, ["Capital Expenditure", "Capital Expenditure Reported"]
    )
    if np.isnan(capex):
        capex = find_latest_value(
            cashflow_yearly, ["Capital Expenditure", "Capital Expenditure Reported"]
        )

    if not np.isnan(operating_cash_flow) and not np.isnan(capex):
        free_cash_flow = operating_cash_flow - abs(capex)
    else:
        free_cash_flow = info.get("freeCashflow", np.nan)

    return {
        "raw": {
            "info": info,
            "financials_yearly": financials_yearly,
            "financials_ttm": financials_ttm,
            "financials_quarterly": financials_quarterly,
            "balance_sheet_yearly": balance_sheet_yearly,
            "balance_sheet_quarterly": balance_sheet_quarterly,
            "cashflow_yearly": cashflow_yearly,
            "cashflow_ttm": cashflow_ttm,
            "cashflow_quarterly": cashflow_quarterly,
            "history": history,
        },
        "profile": {
            "company_name": company_name,
            "symbol": symbol,
            "exchange": exchange,
            "country": country,
            "currency": currency,
            "sector": sector,
            "industry": industry,
            "website": website,
            "summary": summary,
            "market_cap": market_cap,
            "current_price": current_price,
            "trailing_pe": trailing_pe,
            "beta": beta,
            "shares_outstanding": shares_outstanding,
            "enterprise_value": enterprise_value,
            "ebitda": ebitda_info,
            "fifty_two_week_high": fifty_two_week_high,
            "fifty_two_week_low": fifty_two_week_low,
            "forward_eps": forward_eps,
            "trailing_eps": trailing_eps,
            "full_time_employees": full_time_employees,
            "ceo_name": ceo_name,
            "tradingview_ticker": tradingview_ticker,
        },
        "financials": {
            "revenue_now": revenue_now,
            "revenue_prev": revenue_prev,
            "net_income_now": net_income_now,
            "net_income_prev": net_income_prev,
            "operating_income": operating_income,
            "interest_expense": abs(interest_expense) if not np.isnan(interest_expense) else np.nan,
            "total_assets": total_assets,
            "total_assets_prev": total_assets_prev,
            "total_equity": total_equity,
            "total_equity_prev": total_equity_prev,
            "current_assets": current_assets,
            "current_liabilities": current_liabilities,
            "total_debt": total_debt,
            "cash": cash,
            "operating_cash_flow": operating_cash_flow,
            "capex": capex,
            "free_cash_flow": free_cash_flow,
        }
    }