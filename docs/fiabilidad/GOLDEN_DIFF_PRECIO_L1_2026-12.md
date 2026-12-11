# Golden · referencia L1 del 11-dic-2026

Refresco mensual de `config/precio_l1.toml` (la anterior era del 7-nov-2026). Escaneo de las 543 con `--render-sim`
y con los arreglos de la rama `salud/dic-2026` (doce meses con ingresos de SEC EDGAR, relevo de concepto, split de
SNDK, par de Damodaran de diciembre): `archivo-historico/evidencias-de-pruebas/precio_l1_2026-12-11/escaneo_final/`.
EXC y EXE dieron un 404 puntual de Yahoo y se repitieron por separado (las dos, ok).

| | 7-nov-2026 | 11-dic-2026 |
|---|---|---|
| Empresas con P/E | 514 | 512 |
| Mediana del mercado | 22,05 | 21,33 |
| Cortes de los tercios | 0,839 y 1,190 | 0,840 y 1,174 |
| Bancos y aseguradoras («Financieras») | 12,06 | 10,85 (n = 50) |
| REIT (P/FFO) | presente | 18,3 (n = 20) |

La bajada de las financieras viene de que casi todas tienen ahora beneficio de doce meses (antes, el anual: Yahoo había
dejado de dar «Total Revenue» trimestral y el corte caía al ejercicio).

## Golden

Cambian en todos los análisis la fecha, los cortes y las medianas de la referencia, y los textos que las citan. Una
sola etiqueta: **JPM (fixture local), precio de «razonable» a «exigente»**: P/E 14,3 frente a 10,9 de su grupo
(1,32 veces; antes 1,19 frente a 12,1). Diferencias completas: `diff_golden_referencia_{local,panel}.txt` en la carpeta
de evidencias. Regenerados: local, panel, PDF v4 del panel y muestras forzadas.

Nota de operación: `tools/precio_l1_universo.py` se ejecuta **una sola vez** por refresco. La segunda vez toma la
primera como «anterior», ve los mismos cortes y salta la alarma en todos los análisis (el aviso alarga la página 2 del
PDF por debajo de 0,85 en seis empresas del panel).
