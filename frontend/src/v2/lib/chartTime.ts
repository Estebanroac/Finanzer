import { TickMarkType, isBusinessDay, isUTCTimestamp, type Time } from "lightweight-charts";

const MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"];
const MS_PER_S = 1000;
/** Periodos cortos: en ellos el eje del tiempo lleva días («3 Mar»); en los largos, solo meses y años. */
export const DAY_TICK_RANGES = ["1S", "1M", "3M"];

/** Fecha de la gráfica (día hábil, marca de tiempo o "AAAA-MM-DD") → año, mes (0–11) y día. */
function parts(t: Time): { y: number; m: number; d: number } {
  if (isBusinessDay(t)) return { y: t.year, m: t.month - 1, d: t.day };
  const date = isUTCTimestamp(t) ? new Date(t * MS_PER_S) : new Date(`${t}T00:00:00Z`);
  return { y: date.getUTCFullYear(), m: date.getUTCMonth(), d: date.getUTCDate() };
}

/** Rótulo de las marcas del eje temporal, en español y homogéneo: el cambio de año se dice con su mes («Ene 2026»,
 *  no «2026» suelto entre meses) y los días («3 Mar») solo en los periodos cortos. En los largos la librería pone a
 *  veces una marca de día en la primera sesión de un mes (el 2 de diciembre): se rotula con el mes, para no mezclar
 *  «Feb», «3 Mar», «Abr». */
export function tickLabel(t: Time, type: TickMarkType, days = true): string {
  const { y, m, d } = parts(t);
  if (type === TickMarkType.Year) return `${MESES[m]} ${y}`;
  if (type === TickMarkType.Month) return MESES[m];
  return days ? `${d} ${MESES[m]}` : MESES[m];
}

/** Fecha completa para la etiqueta del cursor: "14 May 2026". */
export function crosshairLabel(t: Time): string {
  const { y, m, d } = parts(t);
  return `${d} ${MESES[m]} ${y}`;
}

