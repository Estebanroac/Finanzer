# Golden · ingresos del corte con relevo de concepto en SEC EDGAR (11-dic-2026)

Sigue al arreglo de los doce meses sin la fila «Total Revenue» de Yahoo (`dec07123`): los ingresos del corte salen de
SEC EDGAR. Medido en las 543 (`archivo-historico/evidencias-de-pruebas/ttm_sin_total_revenue_2026-12-11/`):

| | Sin arreglo | Con el arreglo de `dec07123` |
|---|---|---|
| Base de doce meses | 83 | 530 |
| Base anual | 460 | 13 |
| Ingresos de EDGAR alineados con el corte | — | 473 |
| Sin ingresos en el corte | — | 57 |

En esas 57, el concepto preferido de EDGAR (el que llega al último ejercicio, casi siempre `Revenues`) solo va en el
10-K y el trimestral está en otra etiqueta. `lib/sec_edgar.field_value` no salta de concepto, por definición distinta
(HSBC). Regla nueva (`TTM_RELAY`, solo ingresos): si el preferido no llega al corte, se toma el siguiente concepto que
llegue, **solo si coincide con el preferido en el último periodo que presentan los dos** (± `history_relay_rel_tol`,
2 %, la misma del relevo de la historia). El motivo queda en la procedencia.

Comprobado con EDGAR real: recuperan ingresos ADP, APH, APP, BBY, GD, HLT, JPM, KEYS, NTRS y ORCL. HAS no se toma
(`Revenues` 5,37 frente a 4,70 mil M$ en contratos con clientes: −12 %, otra definición). CLX, LHX, FITB, BNY, ASML
y los 20-F (NVO…) siguen sin ingresos en el corte: ningún concepto llega.

## Golden

Solo cambia JPM (local, panel y PDF v4 del panel). Para los bancos EDGAR es la fuente principal de los ingresos netos
(«ingresos netos totales de un banco»), y antes se saltaba porque `Revenues` no llegaba al corte. Ahora se usa la
cifra de la SEC (`RevenuesNetOfInterestExpense`, que coincide con `Revenues` en el ejercicio 2025): **199,41 mil M$**,
frente a 194,91 de la suma de trimestres de Yahoo. Cambian EV/ventas (5,71 → 5,58), la escalera de márgenes y la
procedencia. No cambia ningún veredicto.

Pruebas: `tests/test_edgar_ttm_relay.py` (relevo con coincidencia, sin relevo si difieren, sin relevo sin periodo común).
