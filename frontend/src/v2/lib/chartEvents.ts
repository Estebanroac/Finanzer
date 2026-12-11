import type { ChartMark, PriceEvent, PricesPayload } from "./prices";
import { windowOf, type RangeKey } from "./returns";

export type EventKind = PriceEvent["kind"];
/** Orden y rótulo de cada tipo de evento en la leyenda de la gráfica. */
/** `letter` es la letra de la marca sobre la gráfica completa y `legend`, lo que significa en llano. */
export const EVENT_KINDS: Array<{ kind: EventKind; label: string; letter: string; legend: string }> = [
  { kind: "earnings", label: "Resultados", letter: "R", legend: "Presentó resultados trimestrales" },
  { kind: "dividend", label: "Dividendos", letter: "D", legend: "Pagó un dividendo" },
  { kind: "split", label: "Splits", letter: "S", legend: "Dividió sus acciones (split)" },
];

/** Marcas de eventos del periodo, ya colocadas por el backend en su sesión (revisión V6, F1): solo se pintan. */
export function marksOf(data: PricesPayload, key: RangeKey): ChartMark[] {
  return (windowOf(data, key)?.marks ?? []).filter((m) => EVENT_KINDS.some((k) => k.kind === m.kind));
}
