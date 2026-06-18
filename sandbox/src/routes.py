from flask import Blueprint, request, jsonify
from src.executor import SandboxExecutor
from src.health import health_check

api = Blueprint("api", __name__)
executor = SandboxExecutor()


def register_routes(app):
    app.register_blueprint(api)


@api.route("/health", methods=["GET"])
def health():
    return jsonify(health_check())


@api.route("/execute", methods=["POST"])
def execute():
    payload = request.get_json()
    code = payload.get("code", "")
    language = payload.get("language", "python")
    timeout = payload.get("timeout", 30)
    context = payload.get("context", {})

    if not code:
        return jsonify({"error": "No code provided"}), 400

    result = executor.run(code, language=language, timeout=timeout, context=context)
    return jsonify(result)


@api.route("/analyze/portfolio", methods=["POST"])
def analyze_portfolio():
    payload = request.get_json()
    holdings = payload.get("holdings", [])
    analysis_type = payload.get("analysis_type", "summary")

    code = _generate_portfolio_analysis_code(holdings, analysis_type)
    result = executor.run(code, language="python", timeout=60, context={"holdings": holdings})
    return jsonify(result)


@api.route("/analyze/xirr", methods=["POST"])
def compute_xirr():
    payload = request.get_json()
    cashflows = payload.get("cashflows", [])

    code = _generate_xirr_code(cashflows)
    result = executor.run(code, language="python", timeout=30, context={"cashflows": cashflows})
    return jsonify(result)


def _generate_portfolio_analysis_code(holdings, analysis_type):
    return f"""
import numpy as np
import pandas as pd
from collections import defaultdict

holdings = context.get("holdings", [])

if analysis_type == "{analysis_type}":
    total_value = sum(h.get("current_value", 0) for h in holdings)
    sector_allocation = defaultdict(float)
    for h in holdings:
        sector = h.get("sector", "Unknown")
        sector_allocation[sector] += h.get("current_value", 0)

    result = {{
        "total_value": total_value,
        "sector_allocation": dict(sector_allocation),
        "holding_count": len(holdings),
    }}
"""


def _generate_xirr_code(cashflows):
    return """
import numpy_financial as npf
from datetime import datetime

cashflows = context.get("cashflows", [])
amounts = [cf["amount"] for cf in cashflows]
dates = [datetime.strptime(cf["date"], "%Y-%m-%d") for cf in cashflows]

xirr = npf.irr(amounts)
result = {"xirr": float(xirr) if xirr is not None else None}
"""