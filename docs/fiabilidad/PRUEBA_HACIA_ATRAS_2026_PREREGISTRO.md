# Prueba del motor 1.0 · corte anual del 5-nov-2026 · pre-registro (11-dic-2026)

`VERSION_1_0.md` fijó la próxima prueba en un corte anual nuevo, el 5-nov-2026, medido a 6 y a 12 meses (mayo y
noviembre de 2027), con las reglas de los pre-registros de 2025 y 2024. El corte no se capturó en vivo ese día. Se
reconstruye con el modo «fecha de corte» de 2025 (`backend/tests/hacia_atras/corte.py`). Este documento se escribe y se
commitea **antes de capturar los datos y de mirar un solo análisis o rendimiento**. Nada se cambia después; lo que no se
pueda medir queda «sin dato».

## Por qué se reconstruye, y con qué motor (decisión del usuario, 11-dic-2026)

- La captura en vivo del 5-nov-2026 no se hizo (`_CONTEXTO_IA/01_ESTADO_ACTUAL.md`, punto 2).
- Entre el 7-nov y el 11-dic de 2026, Yahoo dejó de dar la fila «Total Revenue» trimestral. Con la v1.0.1 tal cual, una
  reconstrucción caería a estados anuales en 460 de 543 empresas, cosa que el 5-nov no pasaba. Es un artefacto de
  la fuente, no del motor de entonces.
- El usuario decidió (11-dic-2026) evaluar el **motor arreglado**. Son las mismas reglas de la 1.0, con los arreglos
  de datos del congelamiento (`VERSION_1_0.md`, «Arreglos registrados»):
  - doce meses con los ingresos de SEC EDGAR;
  - relevo de concepto de ingresos solo con la misma definición;
  - split posterior al balance (SNDK).
- Ninguna regla de precio, calidad, consistencia ni alertas cambia respecto a la 1.0.

## 1. Fecha de corte: 5-nov-2026, después del cierre de Nueva York

Igual que en 2025 (§1 de `PRUEBA_HACIA_ATRAS_2025_PREREGISTRO.md`), con `HACIA_ATRAS_CORTE=2026-11-05`:

- Reloj congelado en 2026-11-05 18:00 (America/New_York).
- EDGAR por fecha de presentación ≤ corte.
- Yahoo:
  - series cortadas en el corte, con la ventana que pide el motor;
  - estados solo con las columnas cuyo informe se presentó ≤ corte;
  - `fast_info` recalculado;
  - `quoteSummary` 401, como en Render.
- Finnhub recortado igual.
- Consenso y noticias: sin dato.
- **Damodaran**:
  - industrias, betas, primas país y lista de empresas de **enero de 2026** (los de la config actual, sin cambios
    desde entonces);
  - par Rf–prima de **noviembre de 2026**: Rf 4,94 %, prima 4,41 %, `pair_as_of = 2026-11-01`.
  - Config del corte: `archivo-historico/evidencias-de-pruebas/hacia_atras_2026-11-05/config_2026/`
    (`valuation.toml` y `review.toml` del par de noviembre; `universe.tsv` del 5-nov). Solo cambian el par y el
    universo.
- **Referencia L1 al corte**: se calcula con los análisis de las 543 al corte, con `tools/precio_l1_universo.py`
  (como `precio_l1_2025-11-05.toml`). No se usa la del 7-nov ni la del 11-dic.
- **Universo** (`backend/tests/hacia_atras/universo_2026-11-05.tsv`, 543):
  - el S&P 500 de la revisión **1383776342** de Wikipedia (4-nov-2026, «OKTA replaced KVUE effective 4-Nov-2026»;
    ninguna revisión posterior hasta el 8-nov cambia la lista);
  - más los 40 ADR de `market.universe.adrs`, con su sector GICS de la config.

## 2. Versión del motor

- **V** = rama `salud/dic-2026-b` en el commit de este pre-registro: la v1.0.1 de producción más los arreglos de datos
  de arriba y el par de diciembre. El par no cuenta: en el corte manda el de noviembre de `config_2026`.
- Las versiones anteriores no se corren: la 1.0 ya se probó en los cortes de 2024 y 2025.

## 3. Muestra

- **Las 110** (`f13_banco110_2026-11-05/tickers110.txt`). 108 están en el universo del 5-nov: WBD y EA ya no lo están.
- **Control**: 300 del universo del 5-nov sin las 110, estratificadas por sector GICS. Mismo algoritmo que en 2025
  (`tests/muestra_control.py`: cuota proporcional, restos al mayor decimal) con la semilla **20261211**.
  - Reparto: Com. 10, Cons. disc. 30, Cons. básico 18, Energía 11, Financiero 55, Salud 37, Industria 50,
    Tecnología 50, Materiales 11, Inmobiliario 14, Utilities 14.
  - Lista en `universo_2026-11-05.tsv`, columna `grupo`.
- Se capturan las 543, porque la referencia L1 y L2 las necesita. Se informa siempre por separado. **Decide el control.**

## 4. Etiquetas que se evalúan

- **Precio**: `verdict.price_level`, la regla L1 de la 1.0.
  - Barata = atractivo; cara = exigente; razonable aparte.
  - Sin etiqueta: fuera de las medias, contadas.
- **Consistencia**: `verdict.consistency` («consistente» o «mixta»).
- **Calidad**: nivel y puntos de `score`. Solo información.
- **Alertas rojas**: la 1.0 no tiene ninguna. Se informa la lectura de valoración extrema como información.
- **Lecturas conductuales y señales** (`market_context`): como en 2025, criterio (e).

## 5. Línea base

- **L2**: rendimiento de caja libre = (flujo operativo − capex) TTM / capitalización.
  - Tercios en el universo: el más alto = barata, el más bajo = cara.
  - Un FCF negativo cae en cara.
- **L1** es ahora la regla de precio del motor, así que no se compara consigo misma.

## 6. Resultados reales (del 5-nov-2026 al 5-may-2027 y al 5-nov-2027)

Igual que en 2025 (§6):
- rendimiento total con dividendos frente al SPDR de su sector GICS;
- deslistadas según la operación;
- caída máxima en cada ventana;
- fundamentales de los dos trimestres siguientes en EDGAR;
- recortes de dividendo. Guía y calificación: sin dato.

## 7. Métricas y criterios

- **(a)** Relativo medio a 12 meses, barata − cara = D.
  - **Éxito**: D(V) ≥ 5 pp **y** D(V) > D(L2), en el control.
  - Información: 6 meses, intervalos por remuestreo y las 110.
- **(b)** Acierto de dirección por consistencia (C3 de 2024):
  - acierto = barata con relativo 12 m > 0, o cara con relativo 12 m < 0;
  - **éxito**: consistente > mixta, con n de cada una.
- **(c)** Caída máxima ≥ 40 % en 12 meses con la lectura de valoración extrema frente a sin ella (C2 de 2024).
  Información: la 1.0 no la usa como alerta.
- **(d)** Crecimiento y caja de `dcf` frente a los dos trimestres siguientes, por arquetipo, como en 2025.
- **(e)** Lecturas conductuales y momentum, como en 2025.

## 8. Regla de decisión

- Si (a) no se cumple en el control a 12 meses, la regla de precio de la 1.0 no se confirma fuera de muestra. La
  decisión sobre la v1.1 es del usuario, con el backlog.
- A 6 meses (mayo de 2027) solo se informa; no se decide.

## 9. Entregables

`archivo-historico/evidencias-de-pruebas/hacia_atras_2026-11-05/`:
- `config_2026/`;
- capturas (`fixtures_*`, registros del modo corte);
- `corridas/V/` (análisis al corte);
- `precio_l1_2026-11-05.toml`;
- en mayo y noviembre de 2027, `datos_reales/`, `empresas_*.csv` y `metricas.*`;
- el informe, en `informes-pdf/`.
