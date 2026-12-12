// Interface language. Portuguese (Brazil) is the default; English is kept as
// an option. Source strings are English; i18n-pt.ts holds their translation.
// Changing language reloads the page so texts produced by the server (sent in
// the X-Language header) come back in the same language.
import { PT, PT_VALUES } from "./i18n-pt";

export type Lang = "pt" | "en";
export const LANGS: [Lang, string][] = [["pt", "Português"], ["en", "English"]];

export function getLang(): Lang {
  try {
    return localStorage.getItem("lang") === "en" ? "en" : "pt";
  } catch {
    return "pt";
  }
}

export function setLang(lang: Lang) {
  localStorage.setItem("lang", lang);
  window.location.reload();
}

function fill(text: string, params?: Record<string, unknown>): string {
  if (!params) return text;
  return text.replace(/\{(\w+)\}/g, (m, k) => (k in params ? String(params[k]) : m));
}

/** Translate an interface string (English source text as key). */
export function t(key: string, params?: Record<string, unknown>): string {
  return fill(getLang() === "pt" ? (PT[key] ?? key) : key, params);
}

/** Translate an enumerated value coming from the API (status, scope, severity…). */
export function tv(value: unknown): string {
  const v = String(value ?? "");
  return getLang() === "pt" ? (PT_VALUES[v] ?? v) : v;
}

export function locale(): string {
  return getLang() === "pt" ? "pt-BR" : "en-US";
}
