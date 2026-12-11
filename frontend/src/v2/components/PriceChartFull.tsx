"use client";
import { useEffect, useRef, useState } from "react";
import { createChart, createSeriesMarkers, HistogramSeries, LineSeries, LineStyle, type IChartApi, type ISeriesApi, type MouseEventParams, type Time } from "lightweight-charts";
import { reducedMotion } from "@/v2/lib/motion";
import type { PricesPayload, SeriesRole } from "@/v2/lib/prices";
import { chartPoints, DEFAULT_RANGE, sessionsOf, windowOf, type RangeKey } from "@/v2/lib/returns";
import { EVENT_KINDS, marksOf } from "@/v2/lib/chartEvents";
import { tickLabel, crosshairLabel, DAY_TICK_RANGES } from "@/v2/lib/chartTime";
import { AXIS_PX, AXIS_PX_MOBILE, css, MARK_COLOR, MOBILE_QUERY, RangeButtons, useTheme } from "./PriceChartParts";
import { perShareCur, sinceStart, sinceStartTicks, sinceStartTone, volume as fmtVol } from "@/v2/lib/format";

const VOLUME_PANE_SHARE = 0.25;      // alto del panel de volumen frente al de precio
const BASE = 100;                    // la base del backend: el primer día del periodo vale 100 (en el eje, «0%»)
type LineApi = ISeriesApi<"Line">;
type HistApi = ISeriesApi<"Histogram">;
type Values = Partial<Record<SeriesRole, number>>;
const pad2 = (n: number) => String(n).padStart(2, "0");
/** El tiempo del cursor como "AAAA-MM-DD" (la librería lo devuelve como texto o como día hábil {year, month, day}). */
const isoOf = (t: Time | undefined): string =>
  typeof t === "string" ? t : t && typeof t === "object" ? `${t.year}-${pad2(t.month)}-${pad2(t.day)}` : "";

/** Cada línea: su color (token de /v2), su grosor y cómo se nombra. Colores que se distinguen también con daltonismo y
 *  en tema oscuro: la empresa en verde (la más gruesa), su sector en azul pizarra y el mercado en gris; todas continuas. */
const LINES: Array<{ role: SeriesRole; color: string; width: 2 | 3 }> = [
  { role: "company", color: "--good", width: 3 }, { role: "sector", color: "--pos", width: 2 }, { role: "market", color: "--text-3", width: 2 },
];
/** Lo que se pinta encima de la gráfica (spec §3.4, rediseño de dic-2026): cuánto ha subido o bajado cada línea desde
 *  el primer día del periodo, siempre a la vista; con el cursor, hasta ese día. */
function lastValues(data: PricesPayload, range: RangeKey): Values {
  const out: Values = {};
  for (const { role } of LINES) { const pts = chartPoints(data, role, range); if (pts.length) out[role] = pts[pts.length - 1].value; }
  return out;
}

/**
 * La acción a todo el ancho (spec §3.4): la gráfica del capítulo, que compara la empresa con su sector y con el S&P 500
 * diciendo cuánto ha subido o bajado cada una desde el primer día del periodo (con dividendos). Encima, las tres cifras
 * siempre visibles (con el cursor, hasta ese día) y el cierre en dólares; debajo, el volumen y las marcas de eventos con
 * su letra. La base 100 y las marcas vienen del backend: aquí solo se pintan (el eje la dice como «+50%», «0%»).
 * Verificación de la v4 (V3): sin la serie de la empresa pero con la del mercado, dibuja el S&P 500 (y el sector) como
 * referencia y dice en una línea por qué falta la empresa.
 */
export default function PriceChartFull({ data, symbol, currency }: { data: PricesPayload; symbol: string; currency: string | null }) {
  const box = useRef<HTMLDivElement>(null);
  const theme = useTheme();
  const [range, setRange] = useState<RangeKey>(DEFAULT_RANGE);
  const pts = data.company.points;
  const own = data.company.status === "ok";
  const lines = LINES.filter(({ role }) => (role === "company" ? own : data[role].status === "ok"));
  const [cursor, setCursor] = useState<{ t: string; values: Values } | null>(null);

  // v4.1 (movimiento): la gráfica se crea una vez (por serie y tema) y al cambiar de rango solo cambian sus datos, con un
  // fundido breve; antes se destruía y se volvía a crear (un fotograma en blanco y todo de golpe).
  const api = useRef<{ chart: IChartApi; lines: Partial<Record<SeriesRole, LineApi>>; vol?: HistApi;
    marks?: ReturnType<typeof createSeriesMarkers<Time>> } | null>(null);
  useEffect(() => {
    if (!box.current || (!own && data.market.status !== "ok")) return;
    const root = box.current.closest(".fz2") ?? document.body;
    const chart: IChartApi = createChart(box.current, {
      autoSize: true,
      layout: { background: { color: "transparent" }, textColor: css(root, "--text-2"), fontFamily: "inherit",
        fontSize: window.matchMedia(MOBILE_QUERY).matches ? AXIS_PX_MOBILE : AXIS_PX, attributionLogo: false,
        panes: { separatorColor: css(root, "--line") } },
      localization: { locale: "es-ES", timeFormatter: crosshairLabel },
      timeScale: { borderVisible: false, tickMarkFormatter: tickLabel },
      grid: { vertLines: { visible: false }, horzLines: { color: css(root, "--line-soft") } },
      rightPriceScale: { borderVisible: false, entireTextOnly: true, scaleMargins: { top: 0.1, bottom: 0.1 } },
      crosshair: { vertLine: { color: css(root, "--text-3"), labelBackgroundColor: css(root, "--ink") },
        horzLine: { visible: false, labelVisible: false } },
      // El zoom con los dedos es de la página (spec §5): el periodo se elige con las pestañas.
      // Táctil (E4 Task 3): arrastrar mueve el cursor y nunca bloquea el desplazamiento vertical de la página
      handleScroll: { mouseWheel: false, pressedMouseMove: false, horzTouchDrag: false, vertTouchDrag: false }, handleScale: false,
    });
    const a: NonNullable<typeof api.current> = { chart, lines: {} };
    // La empresa se añade la última: queda encima de las otras dos.
    for (const { role, color, width } of [...lines].reverse()) {
      a.lines[role] = chart.addSeries(LineSeries, { color: css(root, color), lineWidth: width, lineStyle: LineStyle.Solid,
        priceLineVisible: false, lastValueVisible: true, crosshairMarkerRadius: 5,
        crosshairMarkerBorderColor: css(root, "--surface"), crosshairMarkerBorderWidth: 2,
        priceFormat: { type: "custom", formatter: sinceStart, tickmarksFormatter: sinceStartTicks, minMove: 0.01 } });
    }
    // El primer día del periodo: la línea del «0%», más marcada que la rejilla y con su rótulo en el eje.
    const first = a.lines.company ?? a.lines.market;
    first?.createPriceLine({ price: BASE, color: css(root, "--text-3"), lineWidth: 1, lineStyle: LineStyle.Solid,
      axisLabelVisible: true, axisLabelColor: css(root, "--text-3"), axisLabelTextColor: css(root, "--surface"), title: "" });
    if (a.lines.company) {
      a.marks = createSeriesMarkers(a.lines.company, []);
      a.vol = chart.addSeries(HistogramSeries, { color: css(root, "--scale-neutral"), priceLineVisible: false, lastValueVisible: false,
        priceFormat: { type: "custom", formatter: fmtVol } }, 1);
      const panes = chart.panes();
      if (panes[1]) panes[1].setStretchFactor(VOLUME_PANE_SHARE);
    }
    chart.subscribeCrosshairMove((param: MouseEventParams<Time>) => {
      const t = isoOf(param.time);
      if (!t) { setCursor(null); return; }
      const values: Values = {};
      for (const [role, s] of Object.entries(a.lines) as Array<[SeriesRole, LineApi]>) {
        const d = param.seriesData.get(s);
        if (d && "value" in d) values[role] = d.value;
      }
      setCursor({ t, values });
    });
    api.current = a;
    return () => { api.current = null; chart.remove(); };
  // eslint-disable-next-line react-hooks/exhaustive-deps -- `lines` sale de `data` y `own`
  }, [data, theme, own]);
  const shownRange = useRef(range);
  useEffect(() => {
    const a = api.current;
    if (!a || !box.current) return;
    const root = box.current.closest(".fz2") ?? document.body;
    for (const [role, s] of Object.entries(a.lines) as Array<[SeriesRole, LineApi]>) s.setData(chartPoints(data, role, range));
    if (a.lines.company) {
      a.marks?.setMarkers(marksOf(data, range).map((m) => ({
        time: m.t, position: "belowBar" as const, shape: "circle" as const, color: css(root, MARK_COLOR[m.kind]), size: 1,
        text: EVENT_KINDS.find((k) => k.kind === m.kind)?.letter ?? "" })));
      const shown = sessionsOf(data, "company", range);
      a.vol?.setData(pts.filter((p) => shown.has(p.t) && p.v != null).map((p) => ({ time: p.t, value: p.v as number })));
    }
    const days = DAY_TICK_RANGES.includes(range);
    a.chart.applyOptions({ timeScale: { tickMarkFormatter: (t: Time, type: Parameters<typeof tickLabel>[1]) => tickLabel(t, type, days) } });
    a.chart.timeScale().fitContent();
    if (shownRange.current !== range && !reducedMotion()) {
      box.current.animate([{ opacity: 0.35 }, { opacity: 1 }], { duration: 220, easing: "cubic-bezier(0.23, 1, 0.32, 1)" });
    }
    shownRange.current = range;
  }, [data, range, theme, pts, own]);

  const marks = own ? marksOf(data, range) : [];
  const kinds = EVENT_KINDS.filter((k) => marks.some((m) => m.kind === k.kind));
  const startPts = chartPoints(data, own ? "company" : "market", range);
  const start = startPts[0]?.time ?? null;
  const end = startPts[startPts.length - 1]?.time ?? null;
  const values = cursor?.values ?? lastValues(data, range);
  const day = cursor?.t ?? end;
  const point = day ? pts.find((p) => p.t === day) : undefined;
  const win = windowOf(data, range);
  const sectorSym = data.sector.symbol ?? "ETF del sector";
  const NAMES: Record<SeriesRole, { name: string; sub: string }> = {
    company: { name: symbol, sub: point ? `cierre ${perShareCur(point.c, currency)}` : "la empresa" },
    sector: { name: sectorSym, sub: "ETF de su sector" },
    market: { name: "S&P 500", sub: "el mercado" },
  };
  return (
    <div className="pricechart full card surface">
      <div className="ranges">
        <RangeButtons data={data} range={range} onPick={setRange} />
      </div>
      {!own && <p className="note muted" data-testid="price-chart-reference">Sin la serie de {symbol}: {data.company.reason}. Como referencia, el S&P 500{data.sector.status === "ok" ? ` y ${data.sector.symbol}` : ""} en el mismo periodo.</p>}
      <p className="cursor-read num" aria-live="polite" data-testid="cursor-readout">
        {start && day ? <>Del <b>{crosshairLabel(start)}</b> {cursor ? "al" : "a la última sesión,"} <b>{crosshairLabel(day)}</b>
          {own && point && <> · volumen {fmtVol(point.v)}</>}</> : "Sin sesiones"}
        {win && !win.covered && win.start && <span className="muted"> · la serie empieza el {crosshairLabel(win.start)}</span>}
      </p>
      <ul className="series-reads" data-testid="series-reads">
        {lines.map(({ role, color }) => (
          <li key={role} data-role={role}>
            <i className="swl" style={{ borderTopColor: `var(${color})` }} aria-hidden />
            <span className="nm">{NAMES[role].name}<small className="num">{NAMES[role].sub}</small></span>
            <b className={`val num tone-${sinceStartTone(values[role])}`}>{sinceStart(values[role])}</b>
          </li>
        ))}
      </ul>
      <div ref={box} className="chart chart-full" data-testid="price-chart-full" role="group"
           aria-label={own
             ? `Cuánto ha subido o bajado ${symbol} en ${range} frente al S&P 500${data.sector.status === "ok" ? ` y a ${data.sector.symbol}` : ""}, desde el primer día y con dividendos, con el volumen debajo`
             : `Sin la serie de la empresa: S&P 500${data.sector.status === "ok" ? ` y ${data.sector.symbol}` : ""} en ${range}, desde el primer día y con dividendos`} />
      <p className="legend chart-legend">
        {kinds.map((k) => <span key={k.kind}><span className={`mark-letter ${k.kind}`} aria-hidden>{k.letter}</span>{k.legend}</span>)}
        {own && <span><i className="sw vol" />Barras grises: acciones negociadas cada día</span>}
      </p>
      <p className="note muted chart-note">
        {start ? <>Cada línea dice cuánto habría ganado o perdido quien comprara el {crosshairLabel(start)} (0%), contando los dividendos cobrados.</> : null}
      </p>
      <p className="attribution muted">
        Gráfica: <a href="https://www.tradingview.com/" target="_blank" rel="noreferrer">TradingView Lightweight Charts™</a> · Copyright (с) 2025 TradingView, Inc.
      </p>
    </div>
  );
}
