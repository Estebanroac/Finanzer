import { describe, expect, it } from "vitest";
import { estimateCur, moneyCur, pct, perShareCur, signedPct, sinceStart, sinceStartTicks, sinceStartTone, volume } from "./format";

describe("formato como el motor", () => {
  it("importes con unidad y moneda", () => {
    expect(moneyCur(394328000000)).toBe("$394.33B");
    expect(moneyCur(-147780000000)).toBe("−$147.78B");
    expect(moneyCur(41270000000, "GBP")).toBe("GBP 41.27B");
    expect(moneyCur(null)).toBe("—");
  });
  it("por acción y porcentajes", () => {
    expect(perShareCur(8.72)).toBe("$8.72");
    expect(pct(0.2762)).toBe("27.6%");
    expect(signedPct(-0.0213)).toBe("−2.1%");
    expect(signedPct(0.054)).toBe("+5.4%");
  });
});

// Revisión de COST (hallazgo 6): el valor del DCF con una sola cifra en la web y el PDF, la de numfmt.estimate
describe("estimateCur", () => {
  it("dos cifras significativas, como el motor", () => {
    expect(estimateCur(116.08)).toBe("$120");
    expect(estimateCur(468.41)).toBe("$470");
    expect(estimateCur(7.13)).toBe("$7.1");
    expect(estimateCur(403.87, "EUR")).toBe("EUR 400");
    expect(estimateCur(1234.5)).toBe("$1,200");
    expect(estimateCur(-8.4)).toBe("−$8.4");
    expect(estimateCur(0.0456)).toBe("$0.046");
    expect(estimateCur(0)).toBe("$0");
    expect(estimateCur(null)).toBe("—");
  });
});

describe("volume", () => {
  it("unidades del volumen", () => {
    expect(volume(1_234_000_000)).toBe("1.23 mil M");
    expect(volume(45_600_000)).toBe("45.6 M");
    expect(volume(null)).toBe("Sin dato");
  });
});

describe("sinceStart (gráfica de «La acción»: base 100 dicha como subida o bajada desde el inicio)", () => {
  it("con signo y siempre un decimal (también si la cifra es redonda)", () => {
    expect(sinceStart(184.02)).toBe("+84.0%");
    expect(sinceStart(96.6)).toBe("−3.4%");
    expect(sinceStart(103)).toBe("+3.0%");
    expect(sinceStart(100)).toBe("0.0%");
    expect(sinceStart(null)).toBe("—");
  });
  it("las marcas del eje, redondas sin decimales", () => {
    expect(sinceStartTicks([150])).toEqual(["+50%"]);
    expect(sinceStartTicks([100])).toEqual(["0%"]);
    expect(sinceStartTicks([80])).toEqual(["−20%"]);
    expect(sinceStartTicks([112.5])).toEqual(["+12.5%"]);
  });
  it("tono por el signo, sin umbrales", () => {
    expect(sinceStartTone(104.2)).toBe("good");
    expect(sinceStartTone(99.9)).toBe("bad");
    expect(sinceStartTone(100)).toBe("neutral");
  });
});
