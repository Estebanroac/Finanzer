# Par Rf–ERP de diciembre (11-dic-2026)

## Qué cambia

- **Par de Damodaran a 1-dic-2026**, leído de su hoja mensual (`ERPbymonth.xlsx`) con `tools/damodaran_erp.py --write`:
  Rf (T.Bond Rate) **4,96 %** (antes 4,94 % a 1-nov) y prima implícita **4,62 %** (antes 4,41 %). El Rf no repite el del
  mes anterior, así que no hizo falta `--igual-comprobado`.
- Actualizados `config/valuation.toml` (valores, `pair_as_of` y comentarios), `config/review.toml` (published 2026-12-01,
  consulted 2026-12-11), `tests/fixtures/damodaran/erp_by_month.csv` y `tests/test_cost_of_capital.py` (MRP).
- La revisión venció el 1-dic. Durante el congelamiento del motor, actualizarla lo decidió el usuario el 11-dic-2026.

## Efecto en los golden

- Ke +0,23 pp × β (prima +0,21 pp, Rf +0,02 pp); WACC +0,1–0,25 pp: valores razonables del DCF algo más bajos y textos
  con el Ke y el WACC.
- **La calidad y la etiqueta de precio (L1) no cambian en ninguna** de las 37 empresas del panel ni en las 6 locales: la
  L1 no usa la prima.
- Cambia **NFLX**: consistencia «mixta» → «consistente» (la coincidencia de métodos pasa de media a alta). El caso real de convergencia media de `test_valuation_contradiction_lowers_confidence` pasa a ser DUK. AAPL: margen de seguridad −182 % → −192 % (`test_p3_presentacion`).
- Cambia la lectura del DCF inverso de **BAC** y **BRK-B**: «En precio» → «Exigente». BAC: una nota de portada de 8 a 7.
- Sin cambios de estructura. Regenerados: `tests/diff_golden.py --regenerate` (local y panel), `tests/pdf_v2_golden.py
  --regenerate` y `tests/contract_forced.py --write`.
