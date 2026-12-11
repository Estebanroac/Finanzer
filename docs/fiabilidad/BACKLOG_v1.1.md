# Finanzer · pendientes para la v1.1

Solo anotados, sin implementar (decisión del usuario, 9-nov-2026, al cerrar la 1.0). Los hallazgos nuevos van a esta
lista, no al ciclo de la 1.0.

| # | Pendiente | Origen | Qué hay que hacer |
|---|---|---|---|
| 1 | Las fabricantes de equipos de telecomunicaciones o de redes con margen inestable caen en «madura por defecto» | Informe de CIEN (9-nov-2026): «Clasificada como MATURE por defecto: no es financiera, REIT, pre-beneficio con crecimiento, cíclica ni de crecimiento rentable»; su margen FCF va de −7,1 % a 13,9 % en 5 ejercicios | Revisar la regla de cíclicas (`lib/classify.py`): por qué un margen tan inestable no la marca como cíclica, y si hace falta otra señal además de la historia de 18 ejercicios |
| 2 | La sección «Esta lectura sería errónea si…» solo compara con el crecimiento histórico | Informe de CIEN: compara el 18,6 % anual que exige el precio con el 4,9 % de su historia | Añadir «qué tiene que pasar para justificar el precio» con el guidance de la empresa y la cartera de pedidos (CIEN habla de +30 % de ingresos en el FY27 y de una cartera que crece). Solo fuentes gratuitas y fiables |
| 3 | Comprobar si Lumentum (LITE) sigue sin beneficio en el periodo de los datos | Tabla de rivales de CIEN: LITE «sin nota de valoración: beneficio normalizado de doce meses ≤ 0» | Verificar en EDGAR el beneficio de doce meses al último periodo presentado; si ya es positivo, ver por qué la L1 no lo recoge (periodo antiguo, 10-Q sin leer…) |

## Hallazgos nuevos

| # | Hallazgo | Origen | Qué hay que hacer |
|---|---|---|---|
| 4 | En los REIT, la fila «P/FFO (REIT)» de la tabla de múltiplos lleva todavía la lectura de la rama del sistema anterior («Favorable», «Exigente») junto a la etiqueta de la regla L1 (baja / en línea / alta) | Golden de O, AMT y PLD (9-nov-2026), al cerrar la 1.0 | Decidir si esa fila se rotula como la del P/E de la L1 (mediana de los REIT y etiqueta L1) o si su lectura se queda como lectura sin color |
| 5 | Una fabricante de memoria (SNDK) sale «madura» y no «cíclica», así que la L1 no avisa de que el P/E puede ser bajo por estar en lo alto del ciclo | Revisión de SNDK (11-dic-2026): margen neto del 67 % y beneficio de doce meses muy por encima de sus ejercicios previos (pérdidas en FY2023–FY2025), pero `revenue_drawdown` 0 y solo 4 ejercicios desde la escisión de Western Digital (feb-2025). El aviso de pico de ciclo (`l1_cycle_peak`) solo se aplica a las `CYCLICAL` | Junto con el punto 1: revisar en `lib/classify.py` si las pérdidas recientes o un salto de margen así deben marcar la ciclicidad cuando la historia es corta, o si el aviso de pico debe depender de la medida (beneficio de doce meses frente a la mediana de los ejercicios) y no del tipo. Medir en las 543 antes de decidir |
| 6 | Si Yahoo deja de bloquear a Render, los REIT pierden el P/FFO | Escaneo de la L1 del 11-dic-2026 en local (ruta de quoteSummary): `lib/reit_ffo` no encuentra el corte («sin corte identificable», `_as_of` ausente) y la mediana REIT queda vacía. En producción no pasa (plan B) | Dar a `reit_ffo` el corte también en la ruta de quoteSummary, y probar las dos rutas. Mientras tanto, el escaneo de la referencia L1 exige `--render-sim` |
| 7 | 57 empresas sin ingresos de doce meses en el corte tras quitar Yahoo «Total Revenue» trimestral; el relevo de concepto (11-dic) recupera la mayoría | Medición de las 543 (`evidencias-de-pruebas/ttm_sin_total_revenue_2026-12-11/`) | Siguen sin ingresos en el corte los emisores de 20-F (NVO, ASML…: EDGAR sin trimestres), HAS (dos etiquetas con definiciones distintas), CLX, LHX, FITB y BNY. Estudiar el 6-K semestral de los extranjeros y cada etiqueta de los demás |
| 8 | El recorte a un 10-Q de EDGAR posterior se descarta si Yahoo no tiene balance a esa fecha | WMT (11-dic-2026): el 10-Q de octubre se presentó el 30-nov; el corte se queda en julio | Valorar tomar el balance del 10-Q de EDGAR cuando Yahoo no lo tenga (mismo criterio de la reserva de EDGAR) |
| 9 | AMZN se queda con el corte de marzo por un hueco de columnas en Yahoo | Escaneo del 11-dic-2026 | Ver si el corte puede saltar el hueco con EDGAR |
