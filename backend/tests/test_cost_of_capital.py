"""Etapa 8: WACC real, inputs del DCF, fiabilidad, DCF en el score y confianza."""
import pytest

import fixture_backend as fb
import cost_of_capital as cc
from financial_ratios import dcf_multi_stage, dcf_sensitivity_analysis, score_valoracion
from settings import cfg
from valuation_confidence import (convergence, dcf_reliability, stability_dimension, source_dimension,
                                  verdict_confidence)

RF = {"value": 0.045, "source": "config", "fallback": True, "reason": "test", "as_of": None}
TAX = {"rate": 0.20, "source": "efectiva", "reason": None}
C = cfg("valuation.capm")
MRP = C["market_risk_premium"]


def _ke(raw_beta):
    return 0.045 + (C["blume_weight"] * raw_beta + C["blume_prior"]) * MRP


def _envs():
    import conftest
    return conftest.BOUND_ENVS


# ─────────────────────────── WACC ───────────────────────────
def test_wacc_without_debt_is_ke():
    w = cc.wacc(beta=1.2, rf=RF, market_cap=100.0, total_debt=0.0, interest_coverage=None,
                coverage_state=None, tax=TAX)
    assert w["value"] == pytest.approx(_ke(1.2)) and w["kd"] is None
    assert w["weights"] == {"equity": 1.0, "debt": 0.0}


def test_wacc_with_debt_weights_kd_after_tax():
    w = cc.wacc(beta=1.2, rf=RF, market_cap=6e9, total_debt=3e9, interest_coverage=5.0,
                coverage_state=None, tax=TAX)
    ke, kd = _ke(1.2), 0.045 + 0.0078                     # grande, cobertura 5.0 -> A (spread ene-2026)
    assert w["rating"]["rating"] == "A" and w["kd"] == pytest.approx(kd)
    assert w["value"] == pytest.approx(2 / 3 * ke + 1 / 3 * kd * 0.8)
    assert w["value"] < ke                                 # ya no es solo el coste del equity (C4)


def test_wacc_single_clamp_range_and_default_beta():
    W = cfg("valuation.wacc")
    w = cc.wacc(beta=6.0, rf=RF, market_cap=1.0, total_debt=0.0, interest_coverage=None,
                coverage_state=None, tax=TAX)                      # β ajustada 4.35 -> Ke > 20%
    assert w["clamped"] and w["value"] == W["clamp_max"] and w["raw"] > W["clamp_max"]
    assert w["bounds"] == [W["clamp_min"], W["clamp_max"]]
    w = cc.wacc(beta=None, rf=RF, market_cap=1.0, total_debt=0.0, interest_coverage=None,
                coverage_state=None, tax=TAX)
    assert w["beta_default"] and w["ke"] == pytest.approx(0.045 + MRP)    # Blume(1.0) = 1.0
    assert cc.wacc(beta=1.0, rf=RF, market_cap=None, total_debt=1.0, interest_coverage=None,
                   coverage_state=None, tax=TAX)["value"] is None


def test_blume_adjusted_beta_and_implied_erp():
    assert (C["blume_weight"], C["blume_prior"]) == (0.67, 0.33)
    assert cc.adjusted_beta(1.61) == pytest.approx(0.67 * 1.61 + 0.33)
    assert cc.adjusted_beta(None) == pytest.approx(1.0)
    w = cc.wacc(beta=1.61, rf=RF, market_cap=1.0, total_debt=0.0, interest_coverage=None,
                coverage_state=None, tax=TAX)
    assert w["beta_raw"] == 1.61 and w["beta"] == pytest.approx(1.4087) and w["beta_method"] == "Blume"
    assert MRP == 0.0462           # Damodaran, ERP implícita a 1-dic-2026 (tools/damodaran_erp.py; config: fuente y fecha)


def test_synthetic_rating_spreads_damodaran_jan_2026():
    R = cfg("valuation.synthetic_rating")
    sp = dict(zip(R["ratings"], R["spreads"]))
    assert (sp["AAA"], sp["A"], sp["BBB"], sp["B-"], sp["D"]) == (0.0040, 0.0078, 0.0111, 0.0509, 0.19)
    assert list(R["large_coverage_bounds"])[:3] == [8.5, 6.5, 5.5]
    assert list(R["small_coverage_bounds"])[:3] == [12.5, 9.5, 7.5]


def test_synthetic_rating_tables_and_rule_m():
    assert cc.synthetic_rating(7.0, 10e9)["rating"] == "AA"            # grandes: 6.5-8.5
    assert cc.synthetic_rating(7.0, 1e9)["rating"] == "A"              # pequeñas: 6-7.5
    assert cc.synthetic_rating(0.1, 10e9)["rating"] == "D"
    r = cc.synthetic_rating(-5.0, 10e9, "no_significativo")
    assert r["rating"] == cfg("valuation.synthetic_rating.net_cash_rating") and "caja neta" in r["flag"]
    r = cc.synthetic_rating(-5.0, 10e9, "negativa")
    assert r["rating"] == "D" and "peor tramo" in r["flag"]
    r = cc.synthetic_rating(None, 10e9)
    assert r["rating"] == cfg("valuation.synthetic_rating.no_coverage_rating") and r["flag"]
    R = cfg("valuation.synthetic_rating")
    assert len(R["ratings"]) == len(R["spreads"]) == len(R["large_coverage_bounds"]) + 1
    assert list(R["spreads"]) == sorted(R["spreads"])


def test_effective_tax_rate_bounded_with_statutory_fallback():
    lo, hi = cfg("valuation.tax.effective_bounds")
    assert cc.effective_tax_rate(100.0, 17.0)["rate"] == pytest.approx(0.17)
    t = cc.effective_tax_rate(100.0, 5.0)
    assert t["rate"] == lo and t["bounded"] and t["raw"] == pytest.approx(0.05)
    assert cc.effective_tax_rate(100.0, 60.0)["rate"] == hi
    t = cc.effective_tax_rate(-50.0, 2.0)
    assert t["source"] == "legal" and t["rate"] == cfg("valuation.tax.statutory_rate")
    assert cc.effective_tax_rate(None, None)["source"] == "legal"


def test_risk_free_reads_tnx_cached_or_falls_back(monkeypatch):
    cc.reset_cache()
    calls = []
    monkeypatch.setattr(cc, "_fetch_risk_free", lambda: calls.append(1) or {"value": 0.0412, "as_of": "2026-10-09"})
    r = cc.risk_free(now=1000.0)
    assert (r["value"], r["source"], r["fallback"]) == (0.0412, "^TNX", False)
    cc.risk_free(now=1000.0 + 23 * 3600)
    assert len(calls) == 1                                               # caché de 24 h
    cc.risk_free(now=1000.0 + 25 * 3600)
    assert len(calls) == 2
    cc.reset_cache()

    def boom():
        raise ConnectionError("bloqueado")
    monkeypatch.setattr(cc, "_fetch_risk_free", boom)
    r = cc.risk_free()
    assert r["fallback"] and r["value"] == cfg("valuation.capm.risk_free_rate") and "ConnectionError" in r["reason"]
    monkeypatch.setattr(cc, "_fetch_risk_free", lambda: {"value": 0.9, "as_of": "x"})
    assert cc.risk_free()["fallback"]                                    # fuera de rango
    cc.reset_cache()


def test_one_wacc_everywhere(outputs_by_env):
    """El WACC mostrado es el usado: key_metrics, DCF, base del grid y spread ROIC−WACC."""
    for env in _envs():
        for sym in ("NFLX", "V", "FCX"):   # fase 3: SNOW sin DCF (FCF − SBC ≤ 0)
            a = outputs_by_env(env)[sym][0]
            w = a["wacc"]["value"]
            assert a["key_metrics"]["wacc"] == w == a["dcf"]["wacc"], (env, sym)
            assert a["sensitivity"]["base_case"]["discount_rate"] == pytest.approx(w)
            if a["key_metrics"].get("roic_reason"):   # etapa 9a, regla M: ROIC no significativo
                assert a["key_metrics"]["roic"] is None and a["key_metrics"]["roic_wacc_spread"] is None
            elif a["classification"]["archetype"] == "GROWTH_PRE_PROFIT":   # etapa 9a: ROIC−WACC no aplica
                assert a["key_metrics"]["roic_wacc_spread"] is None
            else:
                assert a["key_metrics"]["roic_wacc_spread"] == pytest.approx(a["key_metrics"]["roic"] - w)
        jpm = outputs_by_env(env)["JPM"][0]
        assert jpm["wacc"]["applicable"] is False and jpm["key_metrics"]["wacc"] is None
        o = outputs_by_env(env)["O"][0]
        assert o["wacc"]["value"] is not None and o.get("dcf") is None       # REIT: WACC sin DCF


def test_roic_uses_the_wacc_tax_rate(outputs_by_env):
    a = outputs_by_env("panel")["NFLX"][0]
    t = a["tax_rate"]
    assert t["source"] == "efectiva" and a["wacc"]["tax_rate"] == t["rate"]
    # provisión / BAI de los 4 últimos trimestres (TTM) del fixture del panel (antes: FY2025 de prod).
    import fixture_backend as fb
    st = fb.FixtureStore(fb.fixtures_dir("panel"))
    st.load("NFLX")
    q = fb.obj_to_df(st.yf["NFLX"]["quarterly_income_stmt"])
    tax, pretax = q.loc["Tax Provision"].iloc[:4].sum(), q.loc["Pretax Income"].iloc[:4].sum()
    assert t["period"] == "TTM" and t["rate"] == pytest.approx(tax / pretax, rel=1e-6)


def test_beta_raw_and_adjusted_exposed_and_used_by_financial(outputs_by_env):
    for env in _envs():
        a = outputs_by_env(env)["NFLX"][0]
        assert a["beta"]["raw"] == a["wacc"]["beta_raw"] and a["beta"]["adjusted"] == pytest.approx(a["wacc"]["beta"])
        jpm, pdf = outputs_by_env(env)["JPM"]
        xm = jpm["archetype_metrics"]
        assert xm["beta_adjusted"] == pytest.approx(cc.adjusted_beta(jpm["beta"]["raw"]))
        # F9 · R1: más la prima de riesgo país (JPM: su geografía de ingresos)
        assert xm["cost_of_equity"] == pytest.approx(cfg("valuation.capm.risk_free_rate") + xm["beta_adjusted"] * MRP
                                                     + (jpm["cost_of_equity"].get("crp") or 0))
        assert "β ajustada" in fb.pdf_text(pdf)


def test_rf_is_the_dated_pair_in_replay(outputs_by_env):
    """F8 · E1: el Rf del análisis es el del par Rf–ERP (misma fecha); sin ^TNX en el replay, sin referencia de
    mercado (antes: el de config marcado como respaldo)."""
    a = outputs_by_env("panel")["NFLX"][0]
    rf = a["risk_free"]
    assert not rf["fallback"] and rf["market"] is None and rf["as_of"] == cfg("valuation.capm.pair_as_of")
    assert a["wacc"]["rf"] == rf["value"] == cfg("valuation.capm.risk_free_rate")


# ─────────────────────────── DCF: inputs ───────────────────────────
def test_cyclical_dcf_uses_maintenance_fcf(outputs_by_env):
    for env in _envs():
        a = outputs_by_env(env)["FCX"][0]
        nz = a["dcf"]["normalized"]
        # Fase 3 (T3): FCF de mantenimiento − SBC de los mismos ejercicios (§8.4).
        net = a["archetype_metrics"]["fcf_maintenance_minus_sbc"]
        assert a["dcf"]["fcf_basis"] == "FCF − SBC" and net is not None
        assert nz["fcf_used"] == "mantenimiento" and a["dcf"]["fcf_input"] == pytest.approx(net)
        assert net < nz["fcf_maintenance"]
        assert nz["fcf_maintenance"] > nz["fcf"]           # el normalizado incluye el capex de expansión
        assert nz["fcf_maintenance_years"] >= 3


def test_grid_trimmed_at_growth_cap_and_wacc_range():
    s = dcf_sensitivity_analysis(fcf=100.0, shares_outstanding=10.0, current_price=50.0,
                                 base_growth_rate=0.30, base_discount_rate=0.065)
    assert s["growth_rates"] == pytest.approx([0.25, 0.275, 0.30])          # sin 32.5% ni 35%
    assert s["discount_rates"] == pytest.approx([0.065, 0.075, 0.085])      # sin 4.5% ni 5.5% (< 6%)
    assert s["trimmed"]["growth"] == pytest.approx([0.325, 0.35])
    assert s["trimmed"]["discount"] == pytest.approx([0.045, 0.055])
    assert "crecimiento recortado" in s["trimmed"]["note"] and "WACC recortado" in s["trimmed"]["note"]
    assert s["base_growth_idx"] == 2 and s["discount_rates"][s["base_discount_idx"]] == pytest.approx(0.065)
    assert max(s["growth_rates"]) <= cfg("valuation.dcf.source_cap_revenue") + 1e-9
    base = dcf_multi_stage(fcf=100.0, shares_outstanding=10.0, high_growth_rate=0.30, discount_rate=0.065,
                           terminal_growth=0.025)
    assert s["base_case"]["fair_value"] == base["fair_value_per_share"]


def test_short_term_growth_below_terminal_is_kept_and_converges():
    low = dcf_multi_stage(fcf=100.0, shares_outstanding=10.0, high_growth_rate=0.016, discount_rate=0.10,
                          terminal_growth=0.025, decay_type="step")
    floor = dcf_multi_stage(fcf=100.0, shares_outstanding=10.0, high_growth_rate=0.025, discount_rate=0.10,
                            terminal_growth=0.025, decay_type="step")
    r1, r2 = low["stages"]["high_growth"]["rates"], low["stages"]["transition"]["rates"]
    assert r1[0] == pytest.approx(0.016) and r2[-1] == pytest.approx(0.025)        # converge en la etapa 2
    assert all(a <= b + 1e-12 for a, b in zip(r2, r2[1:]))
    assert low["fair_value_per_share"] < floor["fair_value_per_share"]


def test_terminal_growth_at_or_above_wacc_is_sin_dato():
    r = dcf_multi_stage(fcf=100.0, shares_outstanding=10.0, high_growth_rate=0.05, discount_rate=0.025,
                        terminal_growth=0.025)
    assert r["is_valid"] is False and r["fair_value_per_share"] is None and "g >= WACC" in r["warnings"][0]
    assert "no está definido" in r["invalid_reason"]


# ─────────────────────────── fiabilidad del DCF ───────────────────────────
def _grid(price=50.0, base_g=0.10):
    return dcf_sensitivity_analysis(fcf=100.0, shares_outstanding=10.0, current_price=price,
                                    base_growth_rate=base_g, base_discount_rate=0.10)


def _rel(price, sens=None, tv=50.0, arch="MATURE", pc=False, flags=(), src="yfinance_statements"):
    s = sens or _grid(price)
    dcf = {"fair_value": s["base_case"]["fair_value"], "value_composition": {"terminal_pct": tv}}
    return dcf_reliability(dcf=dcf, sensitivity=s, price=price, archetype=arch, possible_cyclical=pc,
                           fcf_flags=list(flags), fcf_source=src)


def test_reliability_rules():
    """F8 · E8: la fiabilidad no mira el precio (fuera de la tabla o fuera del bloque central: solo informa)."""
    base = _grid()["base_case"]["fair_value"]
    assert _rel(base)["level"] == "alta"
    r = _rel(base * 10)
    assert r["level"] == "alta" and r["grid_contains_price"] is False and r["reasons"] == []
    assert _rel(base, tv=86.0)["level"] == "baja"
    assert _rel(base, tv=80.0)["level"] == "media"
    assert _rel(base, flags=["freeCashflow: fcf_supera_ocf"])["level"] == "baja"
    assert _rel(base, src="finnhub")["level"] == "baja"
    m = _grid()["matrix"]
    corner = m[0][-1]       # mínimo del grid (menor crecimiento, mayor WACC): fuera del bloque central ±1
    r = _rel(corner)
    assert r["level"] == "alta" and r["central_contains_price"] is False
    assert _rel(base, arch="CYCLICAL")["level"] == "media"
    assert _rel(base, pc=True)["level"] == "media"
    assert dcf_reliability(dcf=None, sensitivity=None, price=1.0, archetype=None, possible_cyclical=False,
                           fcf_flags=[], fcf_source=None) is None


# ─────────────────────────── DCF en el score ───────────────────────────
def _val(dcf):
    return score_valoracion(pe=None, p_fcf=None, ev_ebitda=None, peg=None, archetype="MATURE", dcf=dcf)


def _dcf_row(v):
    return next((a for a in v["adjustments"] if a.get("key") == "dcf"), None)


def test_dcf_component_bounded_by_reliability():
    T = cfg("thresholds.score.valoracion")
    assert _dcf_row(_val({"upside": 0.40, "reliability": "alta"}))["adjustment"] == T["dcf_points_high"][0] == 4
    assert _dcf_row(_val({"upside": 0.40, "reliability": "media"}))["adjustment"] == T["dcf_points_medium"][0] == 2
    assert _dcf_row(_val({"upside": -0.50, "reliability": "alta"}))["adjustment"] == -4
    assert _dcf_row(_val({"upside": 0.05, "reliability": "alta"}))["adjustment"] == 0
    low = _dcf_row(_val({"upside": -0.50, "reliability": "baja", "grid_contains_price": False}))
    assert low["adjustment"] == 0
    assert low["reason"].startswith("DCF de fiabilidad baja: no se usa en el score")   # F8 · E8: no por el precio
    v = _val({"na": "No aplica a REIT"})
    assert _dcf_row(v) is None and "DCF" in v["coverage"]["not_applicable"]
    v = _val({"missing_reason": "FCF <= 0"})
    assert "DCF" in v["coverage"]["missing"]


def test_dcf_subtracts_in_valuation(outputs_by_env):
    """Fallo 1 del spec: el DCF resta. V del panel (−29% con FCF − SBC desde la fase 3; fiabilidad alta) resta, y
    Valoración es la suma de sus ajustes. Antes NFLX del panel (−22%); desde la fase 2b (T6) su beta propia (0.96,
    frente a 1.61 de Finnhub) baja el WACC y su DCF queda en precio."""
    a = outputs_by_env("panel")["V"][0]
    val = a["score"]["breakdown"]["Valoración"]
    row = _dcf_row(val)
    # F8 · E8: con la fiabilidad por los insumos, la de V es alta (antes media por la distancia al precio).
    assert a["dcf"]["reliability"]["level"] == "alta" and a["dcf"]["upside"] < -10 and row["adjustment"] < 0
    # Etapa 9a: los miembros del bloque de múltiplos puntúan a través del bloque.
    assert val["score"] == min(20, 10 + sum(x["adjustment"] for x in val["adjustments"] if not x.get("in_block")))


def test_low_reliability_dcf_explicit_in_report(outputs_by_env):
    # F8 · E8: DOW, baja por sus insumos (bloque central de 0,32 a 17,69 y margen FCF inestable), no por el precio.
    a, pdf = outputs_by_env("panel")["DOW"]
    assert a["dcf"]["reliability"]["level"] == "baja"
    text = fb.pdf_text(pdf).replace("\n", " ")
    assert "DCF de fiabilidad baja: no se usa en el score" in text


# ─────────────────────────── confianza del veredicto ───────────────────────────
def _m(name, s, rel=None):
    return {"method": name, "signal": s, "reliability": rel}


def test_convergence_by_direction():
    assert cfg("thresholds.confidence.convergence_spread_max") == 0.6
    assert convergence([_m("DCF", -0.9), _m("múltiplos", 0.4)])["level"] == "baja"           # opuestas
    assert convergence([_m("DCF", -0.5), _m("múltiplos", -0.4)])["level"] == "alta"          # misma, cerca
    assert convergence([_m("DCF", -0.3), _m("múltiplos", -0.95)])["level"] == "media"        # misma, lejos
    assert convergence([_m("DCF", -0.1), _m("múltiplos", -0.9)])["level"] == "media"         # en precio / cara
    assert convergence([_m("DCF", 0.05), _m("múltiplos", -0.1)])["level"] == "alta"          # ambas en precio


def test_single_evaluable_method_is_not_evaluable_and_does_not_cap_confidence():
    c = convergence([_m("múltiplos", 0.3)])
    assert c["level"] == "no_evaluable" and "un solo método evaluable" in c["reasons"][0]
    c = convergence([_m("DCF", -0.5, "baja"), _m("múltiplos", -0.4)])     # el DCF no fiable no vota
    assert c["level"] == "no_evaluable" and "DCF (fiabilidad baja)" in c["reasons"][1]

    def d(level):
        return {"level": level, "reasons": [level]}
    # Fase 3 (T3, opción 3 de RECON §7.17): sin segundo método no hay techo; la discrepancia sí lo pone.
    r = verdict_confidence({"convergence": c, "coverage": d("alta"), "source": d("alta"), "stability": d("alta")})
    assert r["score"] == 1.0 and r["level"] == "alta" and r["capped_from"] is None
    m = convergence([_m("DCF", -0.1), _m("múltiplos", -0.9)])                   # en precio frente a cara
    r = verdict_confidence({"convergence": m, "coverage": d("alta"), "source": d("alta"), "stability": d("alta")})
    assert m["level"] == "media" and r["level"] == "media" and r["capped_from"] == "alta"


def test_graham_does_not_vote_and_financial_has_two_methods(outputs_by_env):
    for env in _envs():
        out = outputs_by_env(env)
        for sym in ("NFLX", "V"):
            names = [m["method"] for m in out[sym][0]["confidence"]["dimensions"]["convergence"]["methods"]]
            assert "Graham" not in names and "DCF" in names
            assert "referencia del inversor defensivo (P/E 15 × P/B 1.5)" in fb.pdf_text(out[sym][1])
        conv = out["JPM"][0]["confidence"]["dimensions"]["convergence"]
        assert [m["method"] for m in conv["methods"]] == ["P/B justificado (Gordon)", "P/B frente al sector"]
        assert conv["level"] in ("alta", "media", "baja")
        # Fase 3 (T3, §8.7): REIT con dos métodos, el DCF inverso sobre el FFO por acción y los múltiplos (con FFO
        # según Nareit, F8 · E3: sin él, en el juego sin Finnhub, no hay DCF inverso sobre el FFO).
        if out["O"][0]["reit_ffo"]["ffo"] is None:
            continue
        o = out["O"][0]["confidence"]
        assert [m["method"] for m in o["dimensions"]["convergence"]["methods"]][0] == "DCF inverso"
        assert o["dimensions"]["convergence"]["level"] != "no_evaluable"


def test_verdict_confidence_weights():
    def d(level):
        return {"level": level, "reasons": [level]}
    assert verdict_confidence({"convergence": d("alta"), "coverage": d("alta"), "source": d("alta"),
                               "stability": d("alta")})["level"] == "alta"
    r = verdict_confidence({"convergence": d("baja"), "coverage": d("alta"), "source": d("media"),
                            "stability": d("alta")})
    # F8 · E11: la más baja manda (antes, la media ponderada daba «media»)
    assert r["level"] == "baja" and r["limits_score"] is False and r["reasons"][0].startswith("convergencia baja")
    r = verdict_confidence({"convergence": d("alta"), "coverage": d("alta"), "source": d("media"),
                            "stability": d("alta")})
    assert r["level"] == "media" and r["reasons"][0].startswith("calidad de fuente media")
    assert verdict_confidence({"convergence": d("baja"), "coverage": d("media"), "source": d("baja"),
                               "stability": d("baja")})["level"] == "baja"
    assert stability_dimension("CYCLICAL", {})["level"] == "baja"
    assert stability_dimension("MATURE", {"alerts": [{"code": "posible_ciclica"}]})["level"] == "media"
    s = source_dimension(input_flags=[], normalization=None, ttm={"basis": "anual"}, provenance_fields={})
    assert s["level"] == "media" and "sin TTM" in s["reasons"][0]


def test_valuation_contradiction_lowers_confidence(outputs_by_env):
    """Fallo 1 del spec: si los métodos se oponen, la convergencia es baja. Etapa 9b: el
    único caso real (V local) se debía a un DCF alimentado por el interanual inflado de la
    fuente (23.8%); con el CAGR de los estados ya no hay oposición, así que la regla se fija
    con un caso sintético. DUK prod: convergencia media."""
    from valuation_confidence import convergence, verdict_confidence
    conv = convergence([{"method": "DCF", "signal": 0.8}, {"method": "múltiplos frente al sector", "signal": -0.8}])
    assert conv["level"] == "baja" and "direcciones opuestas" in conv["reasons"][0]
    alta = {"level": "alta", "reasons": []}
    v = verdict_confidence({"convergence": conv, "coverage": alta, "source": alta, "stability": alta})
    assert v["level"] != "alta" and v["limits_score"] is False
    # Caso real con convergencia media (fase 4/7: PG, el de antes, pasó a convergencia alta con su industria, Household
    # Products de Damodaran; F13 · paso 9: MSFT, el siguiente, también, con el DCF de la reinversión del crecimiento;
    # F13 · paso 11: UL pasa a confianza baja por el escalón de Ke y el caso es NFLX; par Rf–ERP de dic-2026: NFLX pasa
    # a convergencia alta y el caso es DUK).
    n = outputs_by_env("panel")["DUK"][0]["confidence"]
    assert n["dimensions"]["convergence"]["level"] == "media" and n["contraction_basis"] == "media"


def test_f4_confidence_counts_only_real_causes():
    """Fase 4 (T2): la fuente mide el dato usado; "alta" no convive con una dimensión baja."""
    def d(level):
        return {"level": level, "reasons": [level]}
    flags = [{"field": "beta", "rule": "beta_discrepante", "action": "aviso"},
             {"field": "interestExpense", "rule": "periodo_incoherente", "action": "sin_dato"},
             {"field": "x", "rule": "crecimiento_financiera_estados", "action": "politica"}]
    s = source_dimension(input_flags=flags, normalization=None, ttm={"basis": "ttm"},
                         provenance_fields={"forwardPE": {"source": "finnhub"}})
    assert s["level"] == "alta" and s["finnhub_fields"] == ["forwardPE"]
    s = source_dimension(input_flags=[{"field": "trailingEps", "rule": "pe_implausible", "action": "invalido"}],
                         normalization=None, ttm=None, provenance_fields={})
    assert s["issues"] == 1
    # Revisión F4 (hallazgo 1): un dato imposible rechazado ("sin_dato") cuenta.
    s = source_dimension(input_flags=[{"field": "totalAssets", "rule": "valor_imposible", "action": "sin_dato"}],
                         normalization=None, ttm=None, provenance_fields={})
    assert s["issues"] == 1
    r = verdict_confidence({"convergence": d("alta"), "coverage": d("alta"), "source": d("alta"),
                            "stability": d("baja")})
    # F8 · E11: la más baja manda (antes, el tope `weak_dimension_cap` dejaba «media»)
    assert r["level"] == "baja" and r["capped_from"] == "alta"
    assert any("estabilidad baja" in x for x in r["reasons"])


def test_reverse_label_names_the_flow_it_solves():
    """Revisión de código F3 (hallazgo 5): con el directo no significativo por la deuda, el inverso sobre FCF − SBC
    no se rotula como flujo de mantenimiento."""
    rv = {"band": "exigente", "points": -2, "text": "El precio actual exige…", "metric": "DCF inverso (FCF − SBC)"}
    r = _val({"not_significant": "valor por acción ≤ 0 (la deuda neta supera el valor de la empresa)", "reverse": rv})
    m = [a["metric"] for a in r["adjustments"] if "inverso" in a["metric"]]
    assert m == ["DCF inverso (FCF − SBC)"]
