import { PT } from "./i18n-pt";
import { t, tv } from "./i18n";

// Every source file except the catalogue and the tests, as text.
const files = import.meta.glob(["./**/*.{ts,tsx}", "!./**/*.test.*", "!./i18n*"], { query: "?raw", import: "default", eager: true }) as Record<string, string>;

const placeholders = (s: string) => [...s.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort();

describe("Portuguese catalogue", () => {
  const keys = new Set<string>();
  for (const text of Object.values(files)) {
    for (const m of text.matchAll(/\bt\(\s*(?:"((?:[^"\\]|\\.)*)"|'((?:[^'\\]|\\.)*)')/g)) {
      keys.add((m[1] ?? m[2]).replace(/\\(["'])/g, "$1"));
    }
  }
  it("finds the interface strings", () => expect(keys.size).toBeGreaterThan(100));
  it("translates every t() string with the same placeholders", () => {
    const missing = [...keys].filter((k) => !(k in PT));
    expect(missing).toEqual([]);
    const mismatched = [...keys].filter((k) => placeholders(k).join() !== placeholders(PT[k]).join());
    expect(mismatched).toEqual([]);
  });
  it("follows the chosen language", () => {
    localStorage.setItem("lang", "en");
    expect(t("Squad")).toBe("Squad");
    expect(tv("high")).toBe("high");
    localStorage.setItem("lang", "pt");
    expect(t("Squad")).toBe("Elenco");
    expect(t("{count} players", { count: 3 })).toBe("3 jogadores");
    expect(tv("high")).toBe("alta");
    expect(tv("something_unlisted")).toBe("something_unlisted");
  });
});
