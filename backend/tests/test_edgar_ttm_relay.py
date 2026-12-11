"""
11-dic-2026: ingresos de los doce meses del corte desde SEC EDGAR cuando el concepto preferido no llega al corte
(lib/sec_edgar.TTM_RELAY). El siguiente concepto que llegue se toma solo si coincide con el preferido en el último
periodo que presentan los dos (± history_relay_rel_tol); si no, no hay dato (HAS: dos etiquetas, dos definiciones).
"""
import datetime as dt

import sec_edgar as E


def _f(start, end, val, form="10-Q", filed=None):
    return {"start": start, "end": end, "val": val, "form": form, "filed": filed or end, "accn": f"{end}-{val}"}


def _facts(preferred, other):
    return {"facts": {"us-gaap": {
        "Revenues": {"units": {"USD": preferred}},
        "RevenueFromContractWithCustomerExcludingAssessedTax": {"units": {"USD": other}},
        "Assets": {"units": {"USD": [{"end": "2026-09-30", "val": 1.0, "form": "10-Q", "filed": "2026-10-30"}]}}}},
        "entityName": "ZZZ"}


FY = [_f("2025-01-01", "2025-12-31", 100.0, "10-K", "2026-02-15")]
YTD = [_f("2026-01-01", "2026-09-30", 80.0), _f("2025-01-01", "2025-09-30", 74.0, filed="2026-10-30")]
AT = dt.date(2026, 9, 30)


def test_relay_when_preferred_only_gives_the_year_and_both_coincide():
    r = E.field_value(_facts(FY, FY + YTD), "revenue", AT, 15)
    assert r is not None and r["value"] == 106.0
    assert r["concept"].endswith("RevenueFromContractWithCustomerExcludingAssessedTax")
    assert "relevo de Revenues" in r["how"] and "2025-01-01 a 2025-12-31" in r["how"]


def test_no_relay_when_the_definitions_differ():
    other = [_f("2025-01-01", "2025-12-31", 88.0, "10-K", "2026-02-15")] + YTD     # 12 % menos: otra definición
    assert E.field_value(_facts(FY, other), "revenue", AT, 15) is None


def test_no_relay_without_a_common_period():
    other = [_f("2024-01-01", "2024-12-31", 95.0, "10-K", "2025-02-15")] + YTD
    assert E.field_value(_facts(FY, other), "revenue", AT, 15) is None
